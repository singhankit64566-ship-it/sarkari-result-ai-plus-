create schema pulse_http;
revoke all on schema pulse_http from public, anon, authenticated, service_role;
create extension http with schema pulse_http;
revoke execute on all functions in schema pulse_http from public,anon,authenticated,service_role;
create extension if not exists pg_cron;
