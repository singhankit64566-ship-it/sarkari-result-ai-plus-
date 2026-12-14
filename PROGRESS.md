# 0.2.1 • 13 December 2026 IST
The local pilot has two official adapters, reviewer publication, searchable queues, reversible withdrawal, a calendar, local bookmarks and a separate training preview. Real PDFs were exercised locally. End-to-end publishing used isolated fixtures.

The source is tracked on GitHub. Supabase migration 20261213052201_private_pulse was applied to the designated hosted project. It contains only the SSC and BPSC source registrations as initial data. Check migration history before deploying to other environments. Do not replay the baseline against an existing schema.

Remaining work includes provisioning a restricted runtime login via a secure secret store, configuring the API and worker in managed mode and testing their live connection. No hosted polling process, paid AI provider or public website has been activated. Keep the release private until acceptance gates are met.

## 0.2.2
Added a Windows launcher with separate practice and live-local modes. Managed startup now checks database privileges. The hosted application still needs private hosting and runtime credentials. The Windows batch wrapper needs a test on Windows.

## 0.3.0
Reviewers can select candidate facts from local extracted text across all attachments. This supplements the optional model adapter. Saved exams now support application tracking and deadline alerts on the same device. Hosted runtime, authenticated sync and provider validation are still outstanding.

## 0.4.0
Applied student_progress to the selected Supabase project. Verified grants and RLS there. Tested student isolation on temporary PostgreSQL and sign-in against simulated account responses. Added a local eligibility form for Jobs. Next work includes private end-to-end email testing, account recovery and deletion, Hindi summaries and the hosted worker. No public launch or provider messaging.

## 0.5.0
The designated Supabase project has private_monitor_extensions, monitor_queue and private_schedule applied. Initial listing checks queued 30 SSC, 9 BPSC and 20 NTA jobs. All three schedules were active. See CLOUD.md for verification. The OCR and review worker still needs a restricted login and always-on hosting for continuous operation. No website was deployed.

## 0.6.0
Applied auto_bulletins and normalize_headlines and refreshed the NTA entries. The private catalog contains 59 auto-published pages. Website hosting and restricted worker setup are still separate. Open the review desk on the matching database to withdraw or restore listings. No paid deployment.
