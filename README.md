# SarkariPulse AI • 0.2.1
A local pilot for Indian exam notices. The Next.js site shows only reviewer-published events in live mode. Nothing here deploys an external service automatically. See TEST_REPORT.md and BUGS.md before use.

## First run on Windows
Install Python 3.12 and Node.js 24 with npm. Open PowerShell inside the extracted project folder.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe preview.py
```

On Linux or macOS use Python 3.12 and Node 24.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python preview.py
```

Open http://127.0.0.1:3000 and use the temporary token printed locally for /admin. Ctrl+C stops the preview. This mode uses data/practice, installs frontend dependencies on first use and builds the site. It skips monitoring and provider calls. The separate HTML preview runs without installation and covers the student UI only. Open it in a browser with JavaScript enabled.

## Try the review workflow
1. On the home page filter by SSC, save an exam and inspect the saved list. Open the graduate sample to see a deadline change.
2. Go to /admin and select the pending training record. Practice with slug bpsc-engineer-sample. Inspect page 1, use exact text for any added field, then check the review box and publish. Open /exam/bpsc-engineer-sample.
3. To correct it, select the published record and publish a new revision. Each entry is a full snapshot. Reusing a slug changes the current snapshot, including any omitted fields. Check the historical versions. Training links point only to commission homepages.
4. For a fresh preview use a new practice directory. Sample dates are relative to the first seed.

## Real sources
Follow DEPLOYMENT.md for private operation. In live mode initialize with python db.py and run python smoke.py to poll both sources and process the first queued PDF per source. A persistent python worker.py processes the rest. Review all OCR and structured claims against original PDFs. Do not republish original PDFs without permission. There are no packaged government documents, accounts or default login credentials.

## Code map
- worker.py, extract.py and evidence.py handle sources, document processing and evidence.
- api.py and migrations/001.sql implement the read API, editorial workflow and schema. Local OpenAPI docs at http://127.0.0.1:8000/docs.
- web/app contains the actual frontend including admin. web/public/gate.svg is original artwork.
- preview.py starts the local full-stack practice site. python offline.py builds the student HTML after npm ci in web.
- For changes resume this tree. See AGENTS.md, TODO.md and DECISIONS.md. The adjacent Git bundle preserves commit history if you prefer to clone the repository.

## Managing publications in 0.2
Search the review desk by board, headline or slug. Choose a status and press Find notices. Open a published record, enter a private reason and select Withdraw exam. Confirm only when the entire exam and all revisions should be hidden, including the RSS and sitemap entries on subsequent requests. The Withdrawn filter finds hidden records. Review the latest snapshot before restoring. Restore exam makes all previously published revisions accessible again. Corrections alone do not lift a hold. Use the latest version of this application with the updated database. Older releases ignore holds and must not serve public traffic.
