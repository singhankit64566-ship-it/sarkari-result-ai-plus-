-- First deployment only. A pre-existing schema or role must stop this migration.
create schema sarkaripulse;
revoke all on schema sarkaripulse from public, anon, authenticated, service_role;
create role sarkaripulse_runtime nologin noinherit nobypassrls;
grant usage on schema sarkaripulse to sarkaripulse_runtime;
set local search_path = sarkaripulse;
CREATE TABLE IF NOT EXISTS sources(org TEXT PRIMARY KEY, due BIGINT DEFAULT 0, checked BIGINT, success BIGINT, failures INTEGER DEFAULT 0, error TEXT);
CREATE TABLE IF NOT EXISTS polls(id TEXT PRIMARY KEY,org TEXT REFERENCES sources,ts BIGINT,detail TEXT);
CREATE TABLE IF NOT EXISTS cache(url TEXT PRIMARY KEY,etag TEXT,modified TEXT,digest TEXT);
CREATE TABLE IF NOT EXISTS artifacts(digest TEXT PRIMARY KEY,pages TEXT,created BIGINT);
CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,org TEXT REFERENCES sources, payload TEXT, due BIGINT, attempts INTEGER DEFAULT 0,error TEXT);
CREATE INDEX IF NOT EXISTS next_job ON jobs(due);
CREATE TABLE IF NOT EXISTS notices(id TEXT PRIMARY KEY,org TEXT REFERENCES sources,source_id TEXT,title TEXT,created BIGINT,status TEXT DEFAULT 'pending',proposal TEXT, demo INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS queue ON notices(status,created);
CREATE TABLE IF NOT EXISTS attachments(notice TEXT REFERENCES notices,url TEXT,digest TEXT REFERENCES artifacts,PRIMARY KEY(notice,url));
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,notice TEXT REFERENCES notices,slug TEXT,ts BIGINT,content TEXT);
CREATE INDEX IF NOT EXISTS history ON events(slug,ts);
CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY,notice TEXT REFERENCES notices,ts BIGINT,action TEXT,actor TEXT);
CREATE TABLE IF NOT EXISTS inference(digest TEXT PRIMARY KEY REFERENCES artifacts,ts BIGINT,result TEXT,tokens INTEGER);
CREATE TABLE IF NOT EXISTS holds(
 demo INTEGER NOT NULL, slug TEXT NOT NULL, notice TEXT NOT NULL REFERENCES notices,
 reason TEXT NOT NULL, ts BIGINT NOT NULL, PRIMARY KEY(demo,slug)
);
CREATE TABLE IF NOT EXISTS decision_notes(
 decision TEXT PRIMARY KEY REFERENCES audit, reason TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS event_notice ON events(notice,ts);
CREATE INDEX IF NOT EXISTS review_list ON notices(demo,status,created,id);

insert into sources(org) values ('SSC'), ('BPSC');
revoke all on all tables in schema sarkaripulse from public, anon, authenticated, service_role;
grant select on all tables in schema sarkaripulse to sarkaripulse_runtime;
grant insert on polls, cache, artifacts, jobs, notices, attachments, events, audit, inference, holds, decision_notes to sarkaripulse_runtime;
grant update on sources, cache, jobs, notices, inference to sarkaripulse_runtime;
grant delete on jobs, holds to sarkaripulse_runtime;
alter table sources enable row level security;
create policy runtime_access on sources for all to sarkaripulse_runtime using (true) with check (true);
alter table polls enable row level security;
create policy runtime_access on polls for all to sarkaripulse_runtime using (true) with check (true);
alter table cache enable row level security;
create policy runtime_access on cache for all to sarkaripulse_runtime using (true) with check (true);
alter table artifacts enable row level security;
create policy runtime_access on artifacts for all to sarkaripulse_runtime using (true) with check (true);
alter table jobs enable row level security;
create policy runtime_access on jobs for all to sarkaripulse_runtime using (true) with check (true);
alter table notices enable row level security;
create policy runtime_access on notices for all to sarkaripulse_runtime using (true) with check (true);
alter table attachments enable row level security;
create policy runtime_access on attachments for all to sarkaripulse_runtime using (true) with check (true);
alter table events enable row level security;
create policy runtime_access on events for all to sarkaripulse_runtime using (true) with check (true);
alter table audit enable row level security;
create policy runtime_access on audit for all to sarkaripulse_runtime using (true) with check (true);
alter table inference enable row level security;
create policy runtime_access on inference for all to sarkaripulse_runtime using (true) with check (true);
alter table holds enable row level security;
create policy runtime_access on holds for all to sarkaripulse_runtime using (true) with check (true);
alter table decision_notes enable row level security;
create policy runtime_access on decision_notes for all to sarkaripulse_runtime using (true) with check (true);
set local search_path to default;
