# Operating budget
No resources purchased. Local practice requires no recurring provider account. These are planning allowances in USD per month, not quotes.

| Component | Initial allowance |
|---|---|
| Frontend, API and single OCR worker on one Linux host | 10–20 combined |
| SQLite, private archive, bundled bandwidth | 0 extra within disk and transfer limits |
| Encrypted offsite backups | 1–5 |
| Domain | 1–2 monthly equivalent, check renewal |
| AI | 0 while disabled, reserve 1–5 only after approval |
| Tesseract and local bookmarks | 0 service fees |
| Managed database, email and notification services | excluded until selected |

Plan for roughly $12–27 without paid AI. A $6–10 trial might work for light usage with a small machine and existing domain, but benchmark memory with OCR first. Monitor disk growth, bandwidth and storage overages. The polling budget includes repeated checks for changed attachments. A request cap is not a financial cap.

Check [DigitalOcean pricing](https://www.digitalocean.com/pricing/droplets), [Supabase pricing](https://supabase.com/pricing) and [Vercel pricing](https://vercel.com/pricing) before purchase. Supabase Free lists a 500 MB database and inactivity pauses. Exclude Vercel Hobby from commercial plans.
