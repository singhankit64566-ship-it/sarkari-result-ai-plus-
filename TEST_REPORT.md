# Local verification • 13 December 2026 IST
Python 3.12, Node 24, Next 16.5.1. Install requirements-dev.txt for the optional tests.

| Check | Observed result |
|---|---|
| python -m pytest -q | 7 passed, two dependency deprecation warnings. Covers parsing, unsafe URLs, two attachments, native test PDF, duplicates and revisions, auth, invalid date rollback, publish, correction, rejection, source failure, job retry, numeric evidence, simulated model responses and request caps |
| python test_postgres.py | Passed on temporary PostgreSQL via local TCP. Migration, repeat initialization, RLS flag and sample queue and catalog checked. No managed project involved |
| npm ci, npm run build, npm test in web | Passed. Last command runs TypeScript checks |
| bash check_ui.sh | Passed against the production build and temporary SQLite data. Set CHROMIUM to your Chromium executable or install Playwright Chromium first. Tested 1366, 768, 390 and 320 px widths. Inspected screenshots. Fixed overlapping tabs, added tab-width assertions. Checked filters, search, empty state, deadline change, bookmarks, detail navigation, token login and fixture approval through the public URL |
| python offline.py | Generated HTML. Opened local file in Chromium, checked seven sample entries, saved view and deadline-change detail |
| python smoke.py | Live SSC returned 10 supported listings and BPSC 9. Downloaded one PDF per board. SSC had two native pages. BPSC had one scanned page processed with hin+eng. English alone produced poor text. Neither record was published |

The initial SSC query was rejected and the attribute list fixed it. Initial browser executable was unavailable, so a separate headless Chromium build ran these checks. Node required explicit loopback binding in this environment. Browser tests use training records and do not validate recruitment facts. No paid AI endpoint, Docker runtime, Windows machine, managed provider or production system tested.

## 0.2 retest • 13 December 2026 IST
Nine backend tests passed with two existing dependency warnings. The queue test retrieved 165 distinct matching records across seven pages. The visibility test hid two separate revisions and restored both. The disposable PostgreSQL test passed for migrations, scoped search, withdrawal and restoration. An ordinary role with table grants could neither see seeded rows nor insert a notice under RLS. This was local PostgreSQL only.

Production Next build, TypeScript and check_ui.sh passed. Chrome tested rejecting a test notice, approving another, locating it by slug, withdrawing it, checking the public page and restoring it. Reviewed queue screenshots at 390 and 1366 pixels. Demo feeds are intentionally empty. Live feeds and hosted services were not exercised in this retest.

## 0.2.1 managed database preparation
Ran nine backend tests and the disposable PostgreSQL suite. Applied the Supabase SQL to a fresh local PostgreSQL cluster with simulated service roles. Verified twelve RLS tables, restricted schema access, a separate runtime login, isolation from public tables, read and write operations, withdrawal and denial of event deletion and schema creation. Hosted Supabase permissions and remote connections require independent verification.

## Hosted schema check • 13 December 2026
Verified migration 20261213052201 on the designated project. Confirmed 12 tables with RLS and 12 policies, both board registrations and zero published events. The anon, authenticated and service_role roles had no schema usage. The runtime role can insert jobs and cannot delete events. Supabase security advisor returned no findings at check time. This verifies database configuration only. The application has yet to connect as a dedicated runtime login.

## 0.2.2
Ten backend tests and disposable PostgreSQL tests passed. The managed startup check rejected an owner login and accepted the limited test login. The Python launcher was exercised on Linux in both modes using a production Next build and Chromium sign-in. SSC returned 10 supported notices and one document reached the pending queue before shutdown. BPSC returned HTTP 503 during this run. No live publication or hosted database writes occurred. The Windows .cmd wrapper has not been executed on Windows.

## 0.3.0
14 Python tests passed with the two existing package warnings. Disposable PostgreSQL, Next production compilation, TypeScript and Chromium checks passed. Tested status persistence, filters, excluding applied items from deadlines, changed deadline acknowledgement, locating a source line, adding bilingual excerpts and publishing a practice record. Checked the saved page at 320, 390, 768 and 1366 pixels and the review view at 390 and 1366. Replayed two previously collected official PDFs locally. A three-line SSC subject was extracted. A garbled BPSC scan produced five date-related lines for manual review and no proposed facts. No new official notices were published.

## 0.4.0 verification
- 14 Python tests passed. PostgreSQL tests cover anonymous denial, two separate student identities, stale writes and cascading deletion. Hosted metadata checks confirmed RLS, restricted grants and the student migration. No hosted account was created.
- Next production build, TypeScript and eligibility assertions passed. Checks include birthday boundaries, invalid dates, Hindi degree labels, missing facts and conflicting age allowances.
- Run python browser_accounts.py after the web build with ports 3000 and 8000 free. Chromium used intercepted account requests and a synthetic local catalog. Checked signup instructions, sign-in, save, reload, concurrent change, refresh, deletion, sign-out and guest separation at 320 and 1366 px. Real email delivery and hosted session refresh remain untested.
- Practice browser suite passed including eligibility and clearing answers. Rebuilt the offline HTML and opened the sample eligibility form in Chromium.

## 0.5.0 verification • 14 December 2026
16 Python tests passed, including the NTA window, daily recheck and managed configuration. Temporary PostgreSQL exercised the monitor SQL with synthetic responses for each board and checked duplicate, failed and early polls. The Next production build, TypeScript, eligibility tests, practice suite, mocked account suite and offline build passed. Inspected the admin counters at 320 and 1366 px using an empty temporary database. Windows execution, the actual restricted hosted login and live model inference remain unverified.
A disposable restricted PostgreSQL login also processed three SQL-generated jobs through Python using a synthetic PDF. All three appeared in the pending review queue and the public catalog stayed empty.

## 0.6.0 • 14 December 2026
17 Python tests passed, including automatic publication, unauthorized removal denial, repeat detection, sticky withdrawal and restoration. Temporary PostgreSQL exercised the new trigger, NTA titles, multiline SSC text, restricted worker processing and visibility rules. Production build, TypeScript, eligibility, practice, account browser checks and offline generation passed. Run bash check_bulletins.sh with Chromium to verify removal and restoration across the index, detail route, sitemap and feed. Inspected the queue at 320 and 1366 px. No real notices were removed for tests.
