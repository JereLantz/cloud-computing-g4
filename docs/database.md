# Database (LXC 3, PostgreSQL)

> Status: **draft v0.1** written by the backend to unblock API work.
> To be reviewed and taken over by the database owner. Schema: [`database/schema.sql`](../database/schema.sql).

## Entity relationships

```
customers 1 ──── * laptops
    │  1                │ 0..1
    │                   │
    ├──── * support_tickets (device_id may be NULL)
    │
    └──── * agreements (PDF stored as bytea)

guides (guide_id, version)   – not linked to customers; versioned Markdown
```

| Table | Key | Source file | Notes |
|---|---|---|---|
| `customers` | `customer_id` | `data/customers.csv` | |
| `laptops` | `device_id` | `data/laptops.csv` | FK → customers. `serial_number` is unique. `status` ∈ active / in_repair / retired |
| `support_tickets` | `ticket_id` | `data/support-tickets.json` | FK → customers, nullable FK → laptops |
| `agreements` | `agreement_id` | `data/agreement-index.csv` + `agreements/*.pdf` | `valid_until` is **inclusive**. PDF bytes in `pdf_content`, extracted text in `pdf_text` |
| `guides` | (`guide_id`, `version`) | `guides/**/*.md` (front matter + body) | `status` ∈ draft / published / archived. `search_vector` is a generated full-text column with a GIN index |

## Rules the data must follow
- Every laptop, agreement and ticket belongs to a customer (FK `NOT NULL`).
- A ticket may have no laptop (account / password problems), so `device_id` is `NULL`.
- Guides: one row per version. The table is the **single place** that holds the current version of each guide.
  - In force on date D: `status IN (published, archived) AND effective_from <= D AND (effective_until IS NULL OR effective_until >= D)`.
  - Drafts are never in force. A draft cannot take effect without publication (demo scenario 3).

## Importing the sample data

```bash
cd backend
python -m scripts.import_sample_data            # applies schema.sql, then imports sample-data/
```
- Idempotent: running it again updates rows (`ON CONFLICT DO UPDATE`).
- One transaction: if any file fails, nothing is written.
- PDF text is extracted with `pypdf` and stored in `agreements.pdf_text` (used later for search/RAG).

## Not imported (yet)
`sample-data/optional/` (loan inventory snapshot, shift handover). Only needed for the RAG feature. See the backlog.

## Open questions for the database owner
1. Keep PDFs in the database (`bytea`, current choice) or on disk in LXC 3 with only the path in the DB? See [decisions.md](decisions.md), ADR-004.
2. Database users: one owner role for migrations and one restricted `companybrain_api` role with `SELECT` only (plus `INSERT/UPDATE` on guides if we build the wiki editor).
3. ~~Backup: nightly `pg_dump` to Proxmox storage?~~ → done: daily `pg_dump` from LXC 2, 14 days kept, restore tested (deployment.md, "Database backups").
4. Do we need a migration tool (e.g. plain numbered SQL files `database/migrations/001_*.sql`) once the schema changes after first deployment?
