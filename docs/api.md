# Company Brain API

Version 0.1.0 · Backend owner: Dima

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
| Errors | `404 {"detail": "Customer 'CUST-999' not found"}`, `422` for invalid parameters (e.g. a bad date), with FastAPI's standard error body. |
| Authentication | None yet (see the backlog: *API authentication*). |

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
| POST | `/api/ask` | *Planned:* RAG question answering | Optional feature |

---

## Health

### `GET /api/health`

```json
{"status": "ok", "database": "ok", "version": "0.1.0"}
```
If the database is unreachable, the request fails with HTTP 500.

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

---

## Planned: `POST /api/ask` (optional RAG feature)

Draft contract, not implemented yet:

Request
```json
{"question": "Does LT-1042 qualify for a loan laptop on Friday evening?", "on": "2026-11-20"}
```
Response
```json
{
  "answer": "The Premium agreement includes a loan laptop. [1] Route the request to the duty technician. [2] …",
  "sources": [
    {"ref": 1, "type": "agreement", "id": "AGR-002-2026B", "title": "Premium IT support agreement", "url": "/api/agreements/AGR-002-2026B/pdf"},
    {"ref": 2, "type": "guide", "id": "GUIDE-103", "title": "After-hours support", "url": "/guides/GUIDE-103"}
  ],
  "insufficient_evidence": false
}
```
