create table sarkaripulse.processed_jobs(id text primary key, processed bigint not null);
alter table sarkaripulse.processed_jobs enable row level security;
revoke all on sarkaripulse.processed_jobs from public, anon, authenticated, service_role;
grant select,insert,update on sarkaripulse.processed_jobs to sarkaripulse_runtime;
create policy runtime_access on sarkaripulse.processed_jobs for all to sarkaripulse_runtime using(true) with check(true);
insert into sarkaripulse.sources(org) values ('NTA') on conflict do nothing;

-- Inputs are untrusted. Only the fixed feeds below can produce download jobs.
create function sarkaripulse.listings(board text, body text) returns setof jsonb
language plpgsql immutable security invoker set search_path = pg_catalog as $$
declare r jsonb; links jsonb; a text[]; href text; label text; seen text[] := '{}';
begin
 if board='SSC' then
  for r in select value from jsonb_array_elements(body::jsonb->'data') limit 30 loop
   select jsonb_agg(distinct 'https://ssc.gov.in/api/attachment/'||p order by 'https://ssc.gov.in/api/attachment/'||p)
   into links from (select replace(value->>'path',chr(92),'/') p from jsonb_array_elements(r->'attachments')) f
   where p ~* '^[a-z0-9_/-][^?#:]*[.]pdf$' and p !~* '([.][.]|%2e|%5c|%2f|^/|[[:cntrl:]])';
   if links is not null and length(r->>'id') between 1 and 200 and length(r->>'headline') between 1 and 2000 then
    return next jsonb_build_object('key',r->>'id','title',r->>'headline','published',r->>'createdAt','links',links);
   end if;
  end loop;
 elsif board in ('BPSC','NTA') then
  for a in select regexp_matches(body,'<a[[:space:]][^>]*?[[:space:]]?href[[:space:]]*=[[:space:]]*["'']([^"'']+[.]pdf)["''][^>]*>(.*?)</a[[:space:]]*>','gi') loop
   href:=a[1];
   if board='NTA' and href like '/Download/Notice/%' then href:='https://nta.ac.in'||href; end if;
   if board='BPSC' and href like '/wp-content/uploads/%' then href:='https://bpsc.bihar.gov.in'||href; end if;
   if (board='BPSC' and href not like 'https://bpsc.bihar.gov.in/wp-content/uploads/BPSC_content/Notices/%')
    or (board='NTA' and href not like 'https://nta.ac.in/Download/Notice/%')
    or href ~* '([.][.]|%2e|%5c|%2f|[?#[:cntrl:]]|\\)' or length(href)>1600 or href=any(seen) then continue; end if;
   label:=btrim(regexp_replace(regexp_replace(a[2],'<[^>]*>',' ','g'),'[[:space:]]+',' ','g'));
   label:=replace(replace(replace(label,'&amp;','&'),'&nbsp;',' '),'&#8211;','–');
   if label='' then label:=regexp_replace(href,'^.*/',''); end if;
   seen:=array_append(seen,href);
   return next jsonb_build_object('key',href,'title',left(label,2000),'links',jsonb_build_array(href));
   exit when cardinality(seen)>=20;
  end loop;
 end if;
end $$;
revoke execute on function sarkaripulse.listings(text,text) from public,anon,authenticated,service_role;

create function sarkaripulse.check_board(board text) returns text
language plpgsql security invoker set search_path=pg_catalog,sarkaripulse
as $$
declare address text; t bigint:=floor(extract(epoch from clock_timestamp()));
 n int:=0; added int:=0; result pulse_http.http_response; item jsonb; jid text; detail text;
 previous sources%rowtype;
begin
 address:=case board
 when 'SSC' then 'https://ssc.gov.in/api/general-website/portal/notice-boards?page=1&limit=20&contentType=notice-boards&key=createdAt&order=DESC&isAttachment=true&language=english&attributes=id,headline,examId,contentType,startDate,endDate,language,createdAt'
 when 'BPSC' then 'https://bpsc.bihar.gov.in/'
 when 'NTA' then 'https://nta.ac.in/' end;
 if address is null then raise exception 'Unknown board'; end if;
 select * into previous from sources where org=board for update skip locked;
 if not found or previous.due>t then return 'Not due'; end if;
 begin
  result:=pulse_http.http_get(address);
  if result.status<>200 then raise exception 'HTTP %',result.status; end if;
  if octet_length(result.content)>3000000 then raise exception 'Size limit'; end if;
  for item in select * from listings(board,result.content) loop
   jid:=encode(sha256(convert_to(board||item::text,'UTF8')),'hex');
   insert into jobs(id,org,payload,due)
    select jid,board,item::text,t+n*8
    where not exists (select 1 from processed_jobs where id=jid and processed>t-86400)
    on conflict do nothing;
   if found then added:=added+1; end if;
   n:=n+1;
  end loop;
  if n=0 then raise exception 'No supported announcements'; end if;
  detail:=n||' listed, '||added||' queued';
  update sources set checked=t,success=t,failures=0,error=null,due=t+case board when 'SSC' then 900 else 1800 end where org=board;
 exception when others then
  detail:=case when sqlstate='P0001' then left(sqlerrm,100) else 'Feed check failed ('||sqlstate||')' end;
  update sources set checked=t,failures=failures+1,error=detail,
    due=t+least(21600,300*(1<<least(failures,7)))+floor(random()*60)::int where org=board;
 end;
 insert into polls values(gen_random_uuid()::text,board,t,detail);
 return detail;
end $$;
revoke execute on function sarkaripulse.check_board(text) from public,anon,authenticated,service_role;
