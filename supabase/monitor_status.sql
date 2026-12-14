-- Run in the Supabase SQL Editor as the project administrator.
-- Timer success alone does not prove a feed was fetched. Check the success time too.
select s.org,
       to_timestamp(s.success) at time zone 'Asia/Kolkata' as last_success_ist,
       to_timestamp(s.due) at time zone 'Asia/Kolkata' as next_due_ist,
       s.error, j.active, r.status as last_timer_status,
       (select count(*) from sarkaripulse.jobs q where q.org=s.org and q.attempts<5) as queued,
       (select count(*) from sarkaripulse.jobs q where q.org=s.org and q.attempts>=5) as failed,
       (select count(*) from sarkaripulse.notices n where n.org=s.org and n.status='pending' and n.demo=0) as awaiting_review
from sarkaripulse.sources s
left join cron.job j on j.jobname='pulse-'||lower(s.org)
left join lateral (select status from cron.job_run_details d where d.jobid=j.jobid order by start_time desc limit 1) r on true
order by s.org;
