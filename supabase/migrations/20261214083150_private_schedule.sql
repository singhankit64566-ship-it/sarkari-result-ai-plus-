-- The due time in sources enforces 15/30 minute minimums and failure backoff.
select cron.schedule('pulse-ssc','*/5 * * * *',$job$select sarkaripulse.check_board('SSC')$job$);
select cron.schedule('pulse-bpsc','1-59/5 * * * *',$job$select sarkaripulse.check_board('BPSC')$job$);
select cron.schedule('pulse-nta','2-59/5 * * * *',$job$select sarkaripulse.check_board('NTA')$job$);
