# SarkariPulse AI • 0.6.0
A local pilot for Indian exam notices. Official headlines and PDF links appear automatically on the connected site. Extracted claims require manual verification. Nothing here deploys an external service automatically. See TEST_REPORT.md and BUGS.md before use.

## Remove a notice

Open /admin on the site connected to the database you want to moderate. Enter the temporary reviewer token from the launcher. Search for the notice, choose **Remove from website** and confirm. This hides the page and all its versions on subsequent requests. For a custom reason, open the item and choose Withdraw exam. To undo either action, choose **withdrawn** in Decision status, click **Find notices**, then **Restore notice**. Only admins can change visibility.

The automatic status filter finds listings without an editorial correction. Auto-published notices are shown under All with the Update stage. Every listing keeps a stable page for the board and source ID. A withdrawal also blocks automatic listings that reuse the hidden PDF URL. A replacement issued under both a different ID and a different URL may require separate removal. A browser tab that is already open may need a refresh. Previous downloads cannot be recalled.

## Cloud monitoring

See [CLOUD.md](CLOUD.md) for the schedule, status SQL, optional local AI and restricted worker setup. Option **3** processes the private cloud queue. It requires a separate runtime login. Option **2** remains independent and uses SQLite. The scheduler publishes valid headline links and queues the PDF separately. PDF extraction and admin review require the app.

## First run on Windows
Install Python 3.12 with the Python Launcher and Node.js 24 with npm. Download the ZIP from GitHub, extract all files and open the folder containing this README. Double-click **Start-Windows.cmd**. First startup requires internet and can take a few minutes. Keep the terminal open.

1. Press **1** for a practice website. Try searching and saving an exam. Open the review desk and use the temporary reviewer token from the terminal.
2. Press **2** for local monitoring. This opens the review desk. Refresh the queue after the first poll. Refresh the homepage after a successful scan to see automatic listings. The worker checks SSC every 15 minutes and BPSC and NTA every 30 minutes after a successful poll. OCR of scans requires Poppler and Tesseract on PATH. For bilingual OCR install Hindi and English data and set OCR_LANG=hin+eng.
3. Stop the app using Ctrl+C. The temporary token changes each time. Modes 1 and 2 use local SQLite in separate directories. Student sync is optional in mode 2. The launcher keeps AI disabled by default. Local processes stop when the launcher closes or the laptop sleeps.

If running manually instead, open PowerShell in the extracted folder. Add --live to the last command for monitoring.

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

Open http://127.0.0.1:3000 and use the temporary token printed locally for /admin. Ctrl+C stops the preview. Default practice mode uses data/practice, installs frontend dependencies on first use and builds the site. It skips monitoring and provider calls. The separate HTML preview runs without installation and covers the student UI only. Open it in a browser with JavaScript enabled.

## Student features

From VS Code PowerShell, run `.\Start-Windows.cmd` in the project root. Choose 1, open Graduate Level Examination and expand **Check my eligibility**. Fresh practice records include an age range, cutoff and sample concessions. Older saved practice records may lack these facts. Stop the app and rename data/practice to an unused backup name for a fresh set. Keep data/monitor separate.

Age uses completed years at the published cutoff. The checker recognizes simple education levels and explicit category allowances such as "SC: 5 years". Ambiguous or missing rules may require manual review. Always check the full official notice. The app keeps answers in the open form and never writes them to student records.

For optional sync in mode 2, first check the student migration in DEPLOYMENT.md. Create `web/.env.local` with the project's **public** browser settings. Replace both placeholders.

```dotenv
STUDENT_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
STUDENT_PUBLISHABLE_KEY=sb_publishable_REPLACE_ME
```

Restart the launcher, choose 2 and visit http://127.0.0.1:3000/saved. Enable email sign-in in Supabase and check the confirmation Site URL before registering. If asked, confirm the email and return to Saved to sign in. Auto-published links are labeled separately from reviewed entries. Choose **Refresh saved** to load edits from another device. If an update conflicts, refresh and review the newer status before retrying. Signing out restores the separate guest list. Practice and offline previews always use guest storage.

## Try the review workflow
1. On the home page filter by SSC, save an exam and inspect the saved list. Open the graduate sample to see a deadline change.
2. Go to /admin and select the pending training record. Practice with slug bpsc-engineer-sample. Inspect page 1, use exact text for any added field, then check the review box and publish. Open /exam/bpsc-engineer-sample.
3. To correct it, select the published record and publish a new revision. Each entry is a full snapshot. Reusing a slug changes the current snapshot, including any omitted fields. Check the historical versions. Training links point only to commission homepages.
4. For a fresh preview use a new practice directory. Sample dates are relative to the first seed.

## Real sources
Follow DEPLOYMENT.md for private operation. In live mode initialize with python db.py and run python smoke.py to poll all three sources and process the first queued PDF per source. A persistent python worker.py processes the rest. Review all OCR and structured claims against original PDFs. Do not republish original PDFs without permission. There are no packaged government documents, accounts or default login credentials.

## Code map
- worker.py, extract.py and evidence.py handle sources, document processing and evidence.
- api.py and migrations/001.sql implement the read API, editorial workflow and schema. Local OpenAPI docs at http://127.0.0.1:8000/docs.
- web/app contains the actual frontend including admin. web/public/gate.svg is original artwork.
- preview.py starts the local full-stack practice site. python offline.py builds the student HTML after npm ci in web.
- For changes resume this tree. See AGENTS.md, TODO.md and DECISIONS.md. The adjacent Git bundle preserves commit history if you prefer to clone the repository.

## Managing publications in 0.2
Search the review desk by board, headline or slug. Choose a status and press Find notices. Open a published record, enter a private reason and select Withdraw exam. Confirm only when the entire exam and all revisions should be hidden, including the RSS and sitemap entries on subsequent requests. The Withdrawn filter finds hidden records. Review the latest snapshot before restoring. Restore exam makes all previously published revisions accessible again. Corrections alone do not lift a hold. Use the latest version of this application with the updated database. Older releases ignore holds and must not serve public traffic.

## Try the 0.3 features
Save an exam and open **Saved**. Choose Interested, Preparing, Applied or Not applying. The status and last reviewed closing date stay in the current browser for that mode. A changed date appears until you select **Mark reviewed**. Applied and skipped records are excluded from the action list. Marking an exam Applied does not send an application. Removing the bookmark also removes its progress. Use the same browser and local URL on each visit.

Open **Admin** and inspect a notice. **Suggested facts** scans extracted page text locally, without an AI key. Use **Locate text** to highlight the original excerpt, check the linked PDF, then **Add** or **Replace**. Alternative values remain visible. Check warnings on OCR pages. No selection publishes automatically. A fresh practice database includes an Assistant Engineer sample with English and Hindi labels. Existing practice databases keep their original fixtures and decisions.
