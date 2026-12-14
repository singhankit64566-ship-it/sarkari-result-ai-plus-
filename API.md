# API
The API listens on loopback port 8000 in native mode. Next proxies /api. Use /docs or /openapi.json on the API for exact schemas. No cookie sessions. Send Authorization: Bearer <reviewer token> for all admin calls.

| Method | Route | Response or action |
|---|---|---|
| GET | /api/catalog | demo flag and published snapshot groups, newest first. ts is microseconds, source success is seconds |
| GET | /api/admin | source health, failed jobs, recent audit, queue and field names |
| GET | /api/admin/{id} | private page text, tables, file hashes and proposed entry |
| GET | /api/admin/file/{digest} | archived PDF attachment |
| POST | /api/admin/{id}/publish | commit reviewed entry |
| POST | /api/admin/{id}/correct | append corrected snapshot with unchanged slug |
| POST | /api/admin/{id}/reject | reject pending notice with no body |
| POST | /api/admin/retry/{job} | reset failed job |

Publication requires name, slug, stage and facts. Each fact has doc and page starting at 1, quote and value. Dates use YYYY-MM-DD. Slugs start with ssc- or bpsc-. The reviewer is responsible for all assertions, including stage and name. Codes include 401 for failed authentication, 409 for stale decision, 422 for invalid evidence and 429 for repeated bad credentials.

## 0.2
GET /api/admin accepts page (starting at 1), status (pending, published, rejected, withdrawn or empty) and search (up to 120 characters). It returns total, page and size with the matching notices. Withdrawal applies across all notices in the same exam slug and mode. A withdrawn row retains its publication status and includes a private reason.

POST /api/admin/visibility/{nid} accepts a JSON object with withdraw (boolean) and reason (5–500 characters). Set withdraw to false to restore. A repeated action returns 409. Every change records a private decision. Demo sessions cannot retry live jobs or read live source logs.

## 0.3.0
The authenticated inspection response includes candidates.fields grouped by field name, candidates.truncated and candidates.uncertain. Each suggestion references a one-based document and page with a verbatim quote, value and extraction method. Only explicitly incorporated facts are included in the reviewer's submission. Uncertain lines are for inspection only. Local application progress never enters the API.

Automatic notices include automatic=true, stage Update, an empty facts object and original PDF links. GET /api/admin?status=automatic filters active automatic listings. Both quick moderation actions use the authenticated visibility endpoint with a reason. They preserve history.
