-- NTA uses generic button labels. Accept only an adjacent headline.
alter function sarkaripulse.listings(text,text) rename to raw_listings;
create function sarkaripulse.listings(board text, body text) returns setof jsonb
language plpgsql immutable security invoker set search_path=pg_catalog,sarkaripulse as $$
declare item jsonb; heading text; nearby text;
begin
 for item in select * from raw_listings(board,body) loop
  if board='NTA' and lower(btrim(item->>'title')) in ('read more','download','click here') then
   nearby:=right(split_part(body,replace(item->>'key','https://nta.ac.in',''),1),3000);
   heading:=(regexp_match(nearby,'<content[^>]*>([^<]+)</content>[[:space:]]*<a[^>]*$','i'))[1];
   heading:=btrim(regexp_replace(replace(heading,'&nbsp;',' '),'[[:space:]]+',' ','g'));
   if coalesce(length(heading),0)<3 then continue; end if;
   item:=jsonb_set(item,'{title}',to_jsonb(heading));
  end if;
  return next item;
 end loop;
end $$;
revoke execute on function sarkaripulse.listings(text,text) from public,anon,authenticated,service_role;

-- Publish only board attribution, headline and allowlisted original PDF links.
-- No database grants to browser roles. Publication uses the existing catalog.
create function sarkaripulse.publish_bulletin(board text, job_key text, item jsonb)
returns void language plpgsql security invoker set search_path=pg_catalog,sarkaripulse as $$
declare
 identity_key text:=item->>'key';
 headline text:=btrim(item->>'title');
 urls jsonb:=item->'links';
 prefix text:=case board
  when 'SSC' then 'https://ssc.gov.in/api/attachment/'
  when 'BPSC' then 'https://bpsc.bihar.gov.in/wp-content/uploads/BPSC_content/Notices/'
  when 'NTA' then 'https://nta.ac.in/Download/Notice/' end;
 page_slug text:=lower(board)||'-notice-'||left(encode(sha256(convert_to(identity_key,'utf8')),'hex'),32);
 bulletin text:='auto-'||job_key;
 stamp bigint:=floor(extract(epoch from clock_timestamp())*1000000);
begin
 if prefix is null or job_key is distinct from encode(sha256(convert_to(board||item::text,'UTF8')),'hex')
 or coalesce(length(identity_key),0) not between 1 and 1600
 or lower(headline) in ('read more','download','click here') or coalesce(length(headline),0) not between 3 and 2000 or headline ~ '[<>[:cntrl:]]'
 or jsonb_typeof(urls) is distinct from 'array' then return; end if;
 if jsonb_array_length(urls) not between 1 and 20 or exists (
   select 1 from jsonb_array_elements_text(urls) u
   where u is null or not starts_with(u,prefix) or length(u)>2048 or u !~* '[.]pdf$'
   or u ~* '([.][.]|%(2e|25|2f|5c|00|0a|0d)|[?#<>[:cntrl:]]|\\)'
 ) then return; end if;
 -- A hold survives rescans and title changes. Never undo an editorial decision.
 if exists(select 1 from holds h join events e on e.slug=h.slug
     where h.demo=0 and (h.slug=page_slug or (e.content::jsonb->'links') ?| array(select jsonb_array_elements_text(urls))))
 or exists(select 1 from notices n where n.demo=0 and n.org=board and n.source_id=identity_key
     and (n.status='rejected' or (n.status='published' and n.id not like 'auto-%')))
 or exists(select 1 from events e where e.slug=page_slug and e.content::jsonb->>'automatic' is distinct from 'true')
 then return; end if;
 headline:=replace(replace(replace(headline,'&#038;','&'),'&amp;','&'),'&#8217;','’');
 insert into notices(id,org,source_id,title,created,status,proposal,demo)
 values(bulletin,board,identity_key,headline,stamp/1000000,'published','{}',0)
 on conflict do nothing;
 if not found then return; end if;
 insert into events(id,notice,slug,ts,content) values(bulletin,bulletin,page_slug,stamp,
   jsonb_build_object('name',left(headline,250),'slug',page_slug,'stage','Update',
      'facts','{}'::jsonb,'links',urls,'automatic',true)::text);
 insert into audit values(bulletin,bulletin,stamp/1000000,'auto_publish','monitor');
end $$;
revoke execute on function sarkaripulse.publish_bulletin(text,text,jsonb) from public,anon,authenticated,service_role;

create function sarkaripulse.on_listing() returns trigger
language plpgsql security invoker set search_path=pg_catalog,sarkaripulse as $$
begin
 perform sarkaripulse.publish_bulletin(new.org,new.id,new.payload::jsonb);
 return new;
end $$;
revoke execute on function sarkaripulse.on_listing() from public,anon,authenticated,service_role;
grant execute on function sarkaripulse.publish_bulletin(text,text,jsonb) to sarkaripulse_runtime;
create trigger auto_bulletin after insert on sarkaripulse.jobs
for each row execute function sarkaripulse.on_listing();

-- Include previously discovered listings, oldest first.
do $$
declare j record;
begin
 for j in select org,id,payload from sarkaripulse.jobs order by due desc,id loop
  perform sarkaripulse.publish_bulletin(j.org,j.id,j.payload::jsonb);
 end loop;
end $$;
