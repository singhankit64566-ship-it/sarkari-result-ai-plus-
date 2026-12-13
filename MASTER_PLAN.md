# Architecture
```mermaid
flowchart TD
  A[SSC JSON] --> C[Single polling worker]
  B[BPSC notice links] --> C
  C --> D[(Durable jobs)]
  D --> E[Hashed PDF archive]
  E --> F[Native text, tables and OCR]
  F --> G[Optional AI extraction]
  F --> H[Review queue]
  G --> I[Validate citations]
  I --> H
  H --> J[Token protected review]
  J --> K[(Published event history)]
  K --> L[FastAPI catalog]
  L --> M[Next.js pages, feeds and sitemap]
```
Source rows schedule polls with validators and failure delays. A job holds one source identifier, headline, attachment URLs and optional source timestamp. PDFs have immutable SHA-256 keys, with a many-to-many join to notice revisions. The worker checks PDFs even when a listing is unchanged. One notice version is keyed by organization, normalized listing payload and ordered file hashes. Exact repeats collapse. Publication and audit writes share one transaction. An organization-prefixed slug groups snapshots manually. The newest approval controls the current page. Application dates use India time. No stale-page invalidation queue is necessary while public reads bypass caching.

## Scaling path
Start with a single private worker. Measure queue age, feed gaps, OCR errors, publication delays and slow requests. Add pagination and full-text indexing before increasing coverage. Introduce leased jobs before parallel processing. Move the immutable archive to private object storage with retention review. Add named reviewer sessions, scoped roles and verified student auth before personal data. Later introduce a transactional notification outbox keyed by user, event and channel. Avoid a vector store until retrieval quality can be measured.
