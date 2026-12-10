# Company Brain API

Version 0.3.0 · Backend owner: Dima

This document is the **contract** between the backend and the clients (Android app, web frontend).
If you need a new field or endpoint, open a GitHub issue first, so the backend and this file are changed together.

- Interactive docs (Swagger UI, try requests in the browser): `http://<server>/docs`
- Machine-readable spec: `http://<server>/openapi.json`, plus a copy in [openapi.json](openapi.json) in this folder (generated from the running server)

## General rules

| Topic | Rule |
|---|---|
| Base URL | Clients call **Nginx** (LXC 1): `https://<nginx-host>/api/...`. Nginx forwards `/api/` to the backend (LXC 2, port 8000). |
| Format | JSON, UTF-8. Dates are `YYYY-MM-DD`. Timestamps are ISO 8601 with a UTC offset (`2026-11-20T17:30:00+02:00`). |
| IDs | IDs from the sample data (`CUST-002`, `LT-1042`, `HD-218`, `AGR-002-2026B`, `GUIDE-101`). Lookups are case-insensitive: `lt-1042` also works. |
| `on` parameter | Many endpoints accept `?on=YYYY-MM-DD`, the reference date that decides which agreements and guides are *in force*. Defaults to **today in Europe/Helsinki**. The demo scenarios use `on=2026-11-20`. |
| Authentication | Header **`X-API-Key: <key>`** on every request except `/api/health`. Each client (Android, web) gets its own key from the backend owner. Never commit keys to Git. See [Authentication](#authentication). |
| Errors | Always JSON `{"detail": "..."}`. See [Errors](#errors). |
| Request ID | Every response has an `X-Request-ID` header (you may also send your own). Include it in bug reports so the backend log line can be found. |

## Endpoints overview

| Method | Path | Purpose | Requirement (spec 1.1) |
|---|---|---|---|
| GET | `/api/health` | Health check, including the database | (ops) |
| GET | `/api/customers?q=` | Find customers by name or ID | Find a customer |
| GET | `/api/customers/{customer_id}` | Customer record: laptops, agreements, tickets | Open a customer record |
| GET | `/api/devices?q=&customer_id=` | Find laptops by ID, serial or model | Find a laptop |
| GET | `/api/devices/{device_id}` | Laptop record: owner, agreements in force, tickets | Find a laptop / open laptop record |
| GET | `/api/tickets?customer_id=&device_id=&status=` | List tickets | Tickets |
| GET | `/api/tickets/{ticket_id}` | One ticket with its customer and device | Tickets |
| GET | `/api/agreements/{agreement_id}` | Agreement metadata | Agreements |
| GET | `/api/agreements/{agreement_id}/pdf` | **The PDF file** | Open the PDF from the customer record |
| GET | `/api/guides?q=&status=&on=` | Search guides | Search support guides |
| GET | `/api/guides/{guide_id}?version=&on=` | Open a guide (Markdown + HTML) | Open the current version |
| GET | `/api/guides/{guide_id}/versions` | Version history of a guide | (versioning) |
| POST | `/api/guides` | Create a new guide (draft) | Wiki editor (optional web feature) |
| POST | `/api/guides/{guide_id}/versions` | Start a new version (draft) | Wiki editor |
| PUT | `/api/guides/{guide_id}/versions/{version}` | Edit a draft | Wiki editor |
| DELETE | `/api/guides/{guide_id}/versions/{version}` | Delete a draft | Wiki editor |
| POST | `/api/guides/{guide_id}/versions/{version}/publish` | Publish a draft, archive the old version | Wiki editor |
| POST | `/api/ask/sources` | RAG retrieval: passages (with citations) that answer a question | Optional feature |
| POST | `/api/ask` | **Ask a question**: answer with citations (extractive, no language model) | Optional feature (Ask) |

---

## Authentication

```
GET /api/devices/LT-1042
X-API-Key: <your key>
```
- No key or a wrong key → `401 {"detail": "Missing or invalid API key (header X-API-Key)"}`.
- In Swagger UI (`/docs`), click **Authorize** and paste the key.
- **Android (OkHttp/Retrofit):** add the header in an interceptor. Keep the key in `local.properties` → `BuildConfig`, not in the source code.
- **Web:** send the header with `fetch`. A plain `<a href>` to the PDF cannot send headers, so open PDFs like this:
  ```js
  const r = await fetch(pdfUrl, { headers: { "X-API-Key": API_KEY } });
  window.open(URL.createObjectURL(await r.blob()));
  ```
- Local development: if `API_KEYS` is empty in `backend/.env`, authentication is switched off (the server logs a warning).

## Errors

| Status | When | Body example |
|---|---|---|
| 401 | Missing / wrong API key | `{"detail": "Missing or invalid API key (header X-API-Key)"}` |
| 404 | Record not found | `{"detail": "Customer 'CUST-999' not found"}` |
| 409 | Conflict in guide editing (version exists, not a draft, wrong publish date) | `{"detail": "Version 2.0 is published; only drafts can be edited"}` |
| 422 | Invalid parameter or body (bad date, empty title, …) | FastAPI's standard validation error: `{"detail": [{"loc": [...], "msg": "..."}]}` |
| 503 | Database unavailable (temporary). Show "try again" to the user | `{"detail": "Database unavailable"}` |
| 500 | Bug in the backend. Report it with the `X-Request-ID` | `{"detail": "Internal server error"}` |

---

## Health

### `GET /api/health`

No API key needed.
```json
{"status": "ok", "database": "ok", "version": "0.2.0"}
```
If the database is unreachable: `503 {"detail": "Database unavailable"}`.

## Customers

### `GET /api/customers`

| Query | Type | Description |
|---|---|---|
| `q` | string, optional | Part of the organisation name **or** the customer ID. Case-insensitive. Leave it out to get all customers. |

`GET /api/customers?q=west`
```json
[
  {
    "customer_id": "CUST-002",
    "organisation_name": "West Quay Accounting",
    "support_email": "it@westquay.example",
    "site": "Central Office"
  }
]
```

### `GET /api/customers/{customer_id}`

| Query | Type | Description |
|---|---|---|
| `on` | date, optional | Reference date for agreement `state` |

Returns the customer fields plus:
- `devices`: list of laptops (same shape as `GET /api/devices`)
- `agreements`: newest first. Each item has `state` = `current` / `expired` / `upcoming` and a `pdf_url`.
- `tickets`: newest first

`GET /api/customers/CUST-002?on=2026-11-20` (shortened)
```json
{
  "customer_id": "CUST-002",
  "organisation_name": "West Quay Accounting",
  "support_email": "it@westquay.example",
  "site": "Central Office",
  "devices": [
    {"device_id": "LT-1041", "customer_id": "CUST-002", "manufacturer": "Dell", "model": "Latitude 5450",
     "serial_number": "EI-SAMPLE-1041", "operating_system": "Windows 11 Pro", "site": "Central Office", "status": "active"}
  ],
  "agreements": [
    {"agreement_id": "AGR-002-2026B", "customer_id": "CUST-002", "title": "Premium IT support", "support_plan": "Premium",
     "valid_from": "2026-10-01", "valid_until": "2027-09-30", "state": "current", "pdf_url": "/api/agreements/AGR-002-2026B/pdf"},
    {"agreement_id": "AGR-002-2026A", "customer_id": "CUST-002", "title": "Business IT support", "support_plan": "Business",
     "valid_from": "2026-01-01", "valid_until": "2026-09-30", "state": "expired", "pdf_url": "/api/agreements/AGR-002-2026A/pdf"}
  ],
  "tickets": [
    {"ticket_id": "HD-230", "customer_id": "CUST-002", "device_id": "LT-1042", "opened_at": "2026-11-20T17:30:00+02:00",
     "title": "Laptop fails on Friday evening", "description": "…", "status": "open", "resolution": null}
  ]
}
```

## Devices (laptops)

### `GET /api/devices`

| Query | Type | Description |
|---|---|---|
| `q` | string, optional | Part of the device ID, serial number or "manufacturer model" |
| `customer_id` | string, optional | Only laptops of this customer |

`status` is one of `active`, `in_repair` or `retired`.

### `GET /api/devices/{device_id}`

This is the main endpoint for the core scenario: *"Laptop LT-1042 will not start."*

`GET /api/devices/LT-1042?on=2026-11-20`
```json
{
  "device_id": "LT-1042",
  "customer_id": "CUST-002",
  "manufacturer": "Dell",
  "model": "Latitude 5450",
  "serial_number": "EI-SAMPLE-1042",
  "operating_system": "Windows 11 Pro",
  "site": "Central Office",
  "status": "in_repair",
  "customer": {"customer_id": "CUST-002", "organisation_name": "West Quay Accounting",
               "support_email": "it@westquay.example", "site": "Central Office"},
  "current_agreements": [
    {"agreement_id": "AGR-002-2026B", "customer_id": "CUST-002", "title": "Premium IT support", "support_plan": "Premium",
     "valid_from": "2026-10-01", "valid_until": "2027-09-30", "state": "current", "pdf_url": "/api/agreements/AGR-002-2026B/pdf"}
  ],
  "tickets": [
    {"ticket_id": "HD-230", "device_id": "LT-1042", "opened_at": "2026-11-20T17:30:00+02:00",
     "title": "Laptop fails on Friday evening", "status": "open", "resolution": null, "…": "…"},
    {"ticket_id": "HD-218", "device_id": "LT-1042", "opened_at": "2026-11-13T14:05:00+02:00",
     "title": "Laptop will not start", "status": "resolved", "resolution": "Tested with an approved charger directly. …", "…": "…"}
  ]
}
```

## Tickets

### `GET /api/tickets`

| Query | Type | Description |
|---|---|---|
| `customer_id` | string, optional | |
| `device_id` | string, optional | |
| `status` | `open` \| `in_progress` \| `resolved` \| `closed`, optional | |

Results are sorted newest first.

### `GET /api/tickets/{ticket_id}`

Returns the ticket plus `customer` (object) and `device` (object, or **`null`** when the ticket has no laptop).

`GET /api/tickets/HD-210`
```json
{
  "ticket_id": "HD-210",
  "customer_id": "CUST-003",
  "device_id": null,
  "opened_at": "2026-11-03T10:10:00+02:00",
  "title": "Sign-in problem after a phone change",
  "description": "Employee could not use their previous authentication method.",
  "status": "resolved",
  "resolution": "Transferred the case to the account support team, which restored access after identity verification.",
  "customer": {"customer_id": "CUST-003", "organisation_name": "Harbour Room Events",
               "support_email": "it@harbourroom.example", "site": "Event Office"},
  "device": null
}
```

## Agreements

### `GET /api/agreements/{agreement_id}`
Agreement metadata (same object as in the customer record). Accepts `on`.

### `GET /api/agreements/{agreement_id}/pdf`
Returns the PDF itself: `Content-Type: application/pdf`, `Content-Disposition: inline; filename="agr-002-2026b.pdf"`.
- **Web:** open `pdf_url` in a new tab; the browser shows the PDF.
- **Android:** download it to the cache directory and open it with `Intent.ACTION_VIEW` (FileProvider), or render it with `android.graphics.pdf.PdfRenderer`.

## Support guides

Guides are versioned. One `guide_id` (e.g. `GUIDE-101`) can have several versions:

| Status | Meaning | In default search? |
|---|---|---|
| `published` | In force from `effective_from` | Yes, when in force on `on` |
| `archived` | Old version, in force between `effective_from` and `effective_until` (inclusive) | Only for a past `on` date that falls in its period |
| `draft` | Proposal, **never in force** | No (only with `status=draft` or an explicit `version`) |

### `GET /api/guides`

| Query | Type | Description |
|---|---|---|
| `q` | string, optional | Keywords. Uses PostgreSQL full-text search with English stemming (`loans` finds `loan`) plus a substring match. Without `q` the guides in scope are listed by title. |
| `on` | date, optional | Which versions are in force (default today) |
| `status` | `published` \| `draft` \| `archived` \| `all`, optional | Leave empty for the normal search. If set, versions with that status are listed regardless of date. |

`snippet` is plain text where matched words are wrapped in `<b>…</b>`. Results are sorted by `rank` (relevance).

`GET /api/guides?q=loan&on=2026-11-20`
```json
[
  {"guide_id": "GUIDE-101", "version": "2.0", "title": "Loan device policy", "status": "published",
   "effective_from": "2026-11-16", "effective_until": null,
   "snippet": "<b>Loan</b> device policy\n\n## Eligibility and stock\nCheck the current support", "rank": 0.71},
  {"guide_id": "GUIDE-102", "version": "1.0", "title": "Laptop will not start", "status": "published",
   "effective_from": "2026-10-19", "effective_until": null,
   "snippet": "…if a <b>loan</b> may be needed", "rank": 0.30}
]
```
The draft v3.0 (pickup at Office C) is **not** returned, because it has not been published.

### `GET /api/guides/{guide_id}`

| Query | Type | Description |
|---|---|---|
| `version` | string, optional | Exact version, e.g. `3.0`. Ignores dates. |
| `on` | date, optional | Without `version`: the version in force on this date (default today) |

The response contains the content twice, so each client can choose:
- `content_markdown`: render it yourself (e.g. Markwon on Android, `marked` on the web)
- `content_html`: ready-made HTML (raw HTML in the source is escaped, so it is safe to insert)

Links between guides are rewritten from file names to **`/guides/{guide_id}`**. When the user taps such a link, the client should open `GET /api/guides/{guide_id}`. `linked_guides` lists them.

`GET /api/guides/GUIDE-101?on=2026-11-20`
```json
{
  "guide_id": "GUIDE-101",
  "version": "2.0",
  "title": "Loan device policy",
  "status": "published",
  "effective_from": "2026-11-16",
  "effective_until": null,
  "updated_on": null,
  "content_markdown": "# Loan device policy\n\n## Eligibility and stock\n…\n\n## After hours\nFollow the [after-hours procedure](/guides/GUIDE-103).\n",
  "content_html": "<h1>Loan device policy</h1>\n<h2>Eligibility and stock</h2>\n<p>…</p>\n<h2>After hours</h2>\n<p>Follow the <a href=\"/guides/GUIDE-103\">after-hours procedure</a>.</p>",
  "linked_guides": [{"guide_id": "GUIDE-103", "title": "After-hours support", "href": "/guides/GUIDE-103"}]
}
```
- `GET /api/guides/GUIDE-101?on=2026-11-12` returns v1.0 (pickup at **Office A**), for historical questions.
- If the guide exists but no version is in force on that date: `404 {"detail": "Guide 'GUIDE-101' has no version in force on 2025-06-01"}`.

### `GET /api/guides/{guide_id}/versions`
All versions, newest first: `[{"guide_id": "GUIDE-101", "version": "3.0", "status": "draft", …}, …]`

## Editing guides (wiki)

Workflow: **create a draft → edit it (any number of times) → publish**.
Published and archived versions are never changed or deleted. A change always becomes a new version, so the history ("what applied on 12 November?") stays correct.
All editing endpoints return the same `GuideDetail` object as `GET /api/guides/{guide_id}`.
In new content, link to another guide with `[text](/guides/GUIDE-103)`.

### `POST /api/guides`: new guide
```json
{"title": "Printer offline", "content_markdown": "# Printer offline\n\n## Check\n…", "guide_id": null}
```
`guide_id` is optional (`GUIDE-` + at least 3 digits). If left out, the next free id is used (e.g. `GUIDE-107`).
→ `201` with version `1.0`, status `draft`. `409` if the id already exists.

### `POST /api/guides/{guide_id}/versions`: new version of an existing guide
```json
{"title": "After-hours support", "content_markdown": "…", "version": null}
```
`version` is optional. If left out, it is the next major version (`4.0` after `3.0`).
→ `201` draft. `409` if that version exists, `404` if the guide does not exist.
The currently published version stays in force until the draft is published.

### `PUT /api/guides/{guide_id}/versions/{version}`: edit a draft
Body: `{"title": "...", "content_markdown": "..."}` → `200`. `409` if the version is not a draft.

### `DELETE /api/guides/{guide_id}/versions/{version}`: delete a draft
→ `204` (no body). `409` if the version is not a draft.

### `POST /api/guides/{guide_id}/versions/{version}/publish`: publish
Body (optional): `{"effective_from": "2026-12-01"}`. The default is today.
- The draft becomes `published` from `effective_from`.
- The previously published version becomes `archived` with `effective_until` = the day before, so it stays in force until then.
- `409` if `effective_from` is not after the start date of the current published version.

Example: publishing the sample draft `GUIDE-101` v3.0 (pickup moves to Office C) with `effective_from: 2026-12-01`. Afterwards:
`?on=2026-11-30` → v2.0 (Office B), `?on=2026-12-01` → v3.0 (Office C), `?on=2026-11-12` → v1.0 (Office A).

---

## Ask (RAG, optional feature)

The Ask feature has two steps: **retrieval** (find the passages that can answer the question) and **answer building**.
Our containers (512 MB RAM, 1 CPU) cannot run a language model, so the answer is **extractive**: it is built from database facts and sentences copied word for word from the sources, nothing is generated (ADR-012). A language model could be added later on top of the same retrieval.

### `POST /api/ask/sources`: retrieval only

Request (`on` is optional, default today):
```json
{"question": "Laptop LT-1042 will not start. Does the customer's agreement include a loan laptop, and who handles the request on Friday evening?", "on": "2026-11-20"}
```

How the passages are chosen:
1. **Identifiers** in the question (`LT-1234`, `CUST-123`, `HD-123`) are looked up exactly: laptop facts, its 3 newest tickets, the customer.
2. **Agreements in force on `on`** for those customers are split into sections. `Agreement details` (plan, validity) is always included, other sections only when they match the question.
3. **Guide sections** of the versions in force on `on` (never drafts) are ranked with PostgreSQL full-text search, and the best 4 are included.

Response (shortened):
```json
{
  "question": "Laptop LT-1042 will not start. …",
  "on": "2026-11-20",
  "identifiers": {"device": ["LT-1042"], "customer": [], "ticket": []},
  "not_found": [],
  "passages": [
    {"ref": 1, "source_type": "device", "source_id": "LT-1042", "title": "Laptop LT-1042", "section": null,
     "text": "Laptop LT-1042: Dell Latitude 5450, … status in_repair, … Owned by West Quay Accounting (CUST-002).",
     "url": "/api/devices/LT-1042", "score": 1.0},
    {"ref": 3, "source_type": "ticket", "source_id": "HD-218", "title": "Ticket HD-218", "section": null,
     "text": "Ticket HD-218 opened 2026-11-13, status resolved: Laptop will not start. …", "url": "/api/tickets/HD-218", "score": 1.0},
    {"ref": 7, "source_type": "agreement", "source_id": "AGR-002-2026B", "title": "Premium IT support agreement (AGR-002-2026B)",
     "section": "Loan laptop coverage", "text": "One loan laptop is included for an eligible failed company laptop. …",
     "url": "/api/agreements/AGR-002-2026B/pdf", "score": 0.023},
    {"ref": 12, "source_type": "guide", "source_id": "GUIDE-101", "title": "Loan device policy (v2.0)",
     "section": "Pickup and return", "text": "The current pickup point is Office B. …", "url": "/guides/GUIDE-101", "score": 0.017}
  ]
}
```
- `source_type`: `device`, `ticket`, `customer`, `agreement` or `guide`. `url` opens the source (the PDF, or a guide link `/guides/{id}` as elsewhere).
- `score`: 1.0 for exact identifier lookups, otherwise the full-text relevance.
- `not_found`: identifiers in the question that do not exist (e.g. `LT-9999`). If `passages` is empty, the data cannot answer the question.

### `POST /api/ask`: answer with citations

Request: the same as `/api/ask/sources`.
```json
{"question": "Laptop LT-1042 will not start. Does the customer's agreement include a loan laptop, and who handles the request on Friday evening?", "on": "2026-11-20"}
```

How the answer is built:
1. **Facts** from the database, for every ID in the question: who owns the laptop, its status, the agreement **in force on `on`**, the newest ticket.
2. **Agreement sentences**: from each matching section of the agreement in force, the 2 sentences that share the most words with the question.
3. **Guide sentences**: at most 3 sentences from the published guides in force, and only if they share at least 2 words with the question (after stemming, without stop words).
4. Every sentence cites its sources. `sources` holds only the cited sources, numbered 1..n in order of use, as in the UI mockup.

Response (`answer` shown in full, `sources` shortened):
```json
{
  "question": "Laptop LT-1042 will not start. …",
  "on": "2026-11-20",
  "mode": "extractive",
  "answer": "LT-1042 (Dell Latitude 5450, status in_repair) belongs to West Quay Accounting (CUST-002). Agreement in force on 2026-11-20: Premium IT support (AGR-002-2026B, valid until 2027-09-30). [1][2][3]\nLatest ticket for LT-1042: HD-230 (open, 2026-11-20): Laptop fails on Friday evening. [4]\nMonday to Friday, 08:00-16:00. [5]\nThe Service Desk handles requests during those hours. [5]\nOne loan laptop is included for an eligible failed company laptop. [6]\nThe technician must confirm inventory and arrange pickup before giving the customer a pickup time. [6]\nThe duty technician handles urgent laptop failures reported outside staffed hours. [7]\nThe current customer agreement determines which requests qualify for duty technician handling. [8]\nCheck the customer agreement and follow the loan device policy if a loan may be needed. [9]\nCheck the current support agreement before offering a loan laptop. [10]",
  "sentences": [
    {"text": "One loan laptop is included for an eligible failed company laptop.", "refs": [6]},
    {"text": "The duty technician handles urgent laptop failures reported outside staffed hours.", "refs": [7]}
  ],
  "sources": [
    {"ref": 6, "source_type": "agreement", "source_id": "AGR-002-2026B", "title": "Premium IT support agreement (AGR-002-2026B)",
     "section": "Loan laptop coverage", "text": "One loan laptop is included …", "url": "/api/agreements/AGR-002-2026B/pdf", "score": 0.023},
    {"ref": 8, "source_type": "guide", "source_id": "GUIDE-103", "title": "After-hours support (v1.0)",
     "section": "Check the agreement", "text": "…", "url": "/guides/GUIDE-103", "score": 0.021}
  ],
  "insufficient_evidence": false,
  "not_found": []
}
```
- **Show it** like the mockup: `answer` (or `sentences`) as the answer, then `sources` as the list `[n] title, section`, each opening its `url`.
- Nothing is found → `"insufficient_evidence": true`, `"sources": []`, `"answer": "The available data does not answer this question."`
- An unknown ID (e.g. `LT-9999`) → listed in `not_found`, and the answer says `No record with the ID LT-9999 was found.`
- Sentences from agreements and guides are always copied word for word (a test checks this), so the answer cannot claim anything that is not in the data.
