# Private monitoring • 0.6.0

## What runs independently

The designated Supabase database runs private jobs for SSC, BPSC and NTA. The jobs check the due time every five minutes at staggered offsets. After a successful listing check SSC waits at least 15 minutes and the others wait at least 30 minutes. Allow up to another five minutes for the next scheduler tick. Failures back off with jitter up to about six hours. A paused project or inaccessible source stops fresh results.

Each poll reads the official listing, validates links and inserts jobs into the private queue. The feeds are bounded to 30 SSC rows and 20 distinct matching PDF links per HTML board. The first scan includes older listings. Generic titles and untrusted links do not qualify for automatic publication. A fresh listing can be missed outside these windows. Completed listings are eligible for another PDF check after a day while still listed. Unchanged, pending or exhausted jobs are not duplicated.

Run supabase/monitor_status.sql in the Supabase SQL Editor. Compare last_success_ist with next_due_ist and look for errors. A successful timer can mean the board was not due. Inspect queued headlines with this read-only query.

```sql
select org, payload::jsonb->>'title' as title, payload::jsonb->'links' as links
from sarkaripulse.jobs order by due desc limit 60;
```

Only the Python worker downloads and extracts PDFs, optionally calls a model and creates drafts. It needs a persistent private archive. The scheduler publishes official headlines and source links automatically, without waiting for the worker. Only reviewed entries include structured details. The app must be connected to the same database to display these listings. No email or Telegram messages are sent.

## Windows setup

Run Start-Windows.cmd from the extracted folder. Option 1 uses synthetic records. Option 2 independently polls the boards into local SQLite. It does not read the cloud queue. Avoid running duplicate local polling alongside managed mode. Option 3 processes cloud jobs on the current machine and starts a local review desk. Use exactly one managed worker, with the same archive across restarts. Check DEPLOYMENT.md before moving that archive.

For option 3 a database administrator needs to provision the restricted role once. Use a private database administration session, check that the role name is unused and run the following after applying the migrations. Use the interactive password prompt in psql to avoid storing a password in SQL history.

```sql
create role pulse_worker login inherit nosuperuser nocreatedb nocreaterole noreplication nobypassrls;
grant sarkaripulse_runtime to pulse_worker;
```

```text
\password pulse_worker
```

Copy the session pooler address from the project's Connect dialog. Use port 5432, replace the username with pulse_worker.PROJECT_REF, and use the new role's URL-encoded password. A template for the hidden prompt follows.

```text
postgresql://pulse_worker.PROJECT_REF:ENCODED_PASSWORD@POOLER_HOST:5432/postgres?sslmode=verify-full&sslrootcert=system
```

Use the trusted CA file path instead of system if required by your client. A direct db.PROJECT_REF.supabase.co address uses username pulse_worker. Never paste credentials in chat, store them in Git or use a database owner login for the app. If provisioning is incomplete, the cloud scheduler can still collect links. View them in SQL Editor.

## Optional local model

After the launcher installs dependencies, stop it before running another copy. With a local OpenAI-compatible model already running on loopback port 11434 use the installed model name in PowerShell.

```powershell
.\.venv\Scripts\python.exe preview.py --managed --open --local-model YOUR_MODEL_NAME
```

For local-only monitoring replace --managed with --live. The model receives public notice text, and the worker verifies quotations and dates before proposing fields. Review every proposal against the source. Limits are 40 requests per rolling day and 500 per 30 days. Model failures can leave empty cached proposals. No model comes bundled.

## Operations

Use the Supabase Cron dashboard to pause or resume pulse-ssc, pulse-bpsc and pulse-nta. Pausing preserves existing jobs. Check storage, execution history, failure counts and project usage regularly. Plan retention for polls, scheduler history, archived PDFs and processed IDs. Before enabling new projects, review the private_schedule migration, which activates polling on application. Check official source terms and database permissions first. Do not reapply migrations to the configured project.

For continuous PDF processing use the private Docker Compose monitor profile on an always-on host with managed mode, restricted credentials, OCR and persistent archive storage. Keep API and worker on the same archive. The local Windows worker stops with the laptop. Never run a second managed worker concurrently.
