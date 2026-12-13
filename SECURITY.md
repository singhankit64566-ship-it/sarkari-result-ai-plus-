# Private pilot safeguards
Review tokens must be random, at least 32 characters and server-configured. Never email them or add them to Git. The private UI holds the token in memory. Rotate by restarting the API with a new value. Use an isolated database. Direct PostgreSQL row access is blocked for ordinary roles by default. Table owners bypass RLS. Check inherited grants in managed environments.

The worker restricts HTTPS hosts and paths, refuses redirects and bounds input bytes. PDFs remain untrusted. Extraction runs in a timed subprocess with a reduced environment and Linux resource limits, not a complete sandbox. Do not open untrusted files on privileged machines. Use a separate restricted worker host for staging. No credentials belong in document prompts. Treat quotes and AI suggestions as untrusted, compare the archived PDF with the current official source and inspect OCR manually. Only publish excerpts allowed by source terms.

No hosted student accounts or identity documents. Avoid retaining raw documents with personal information beyond a justified retention period. Before public access complete TODO.md.
