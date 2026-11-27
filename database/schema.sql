-- Company Brain database schema (PostgreSQL 15+)
-- Runs in LXC 3 (Data service). Applied by backend/scripts/import_sample_data.py
-- or manually:  psql -d companybrain -f database/schema.sql
--
-- Draft v0.1 — to be reviewed together with the database owner.
-- The script is idempotent: it can be run again on an existing database.

-- ---------------------------------------------------------------------------
-- Customers: organisations that buy IT support from Ember Island
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    customer_id       text PRIMARY KEY,                 -- e.g. CUST-002
    organisation_name text NOT NULL,
    support_email     text NOT NULL,
    site              text NOT NULL                     -- office or site
);

-- ---------------------------------------------------------------------------
-- Laptops: every device belongs to exactly one customer
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS laptops (
    device_id        text PRIMARY KEY,                  -- e.g. LT-1042
    customer_id      text NOT NULL REFERENCES customers (customer_id),
    manufacturer     text NOT NULL,
    model            text NOT NULL,
    serial_number    text NOT NULL UNIQUE,
    operating_system text NOT NULL,
    site             text NOT NULL,
    status           text NOT NULL
        CHECK (status IN ('active', 'in_repair', 'retired'))
);
CREATE INDEX IF NOT EXISTS laptops_customer_idx ON laptops (customer_id);

-- ---------------------------------------------------------------------------
-- Support tickets: always linked to a customer, optionally to a laptop
-- (account / password problems have no device -> device_id IS NULL)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id   text PRIMARY KEY,                       -- e.g. HD-218
    customer_id text NOT NULL REFERENCES customers (customer_id),
    device_id   text NULL REFERENCES laptops (device_id),
    opened_at   timestamptz NOT NULL,
    title       text NOT NULL,
    description text NOT NULL,
    status      text NOT NULL
        CHECK (status IN ('open', 'in_progress', 'resolved', 'closed')),
    resolution  text NULL                               -- required once resolved
);
CREATE INDEX IF NOT EXISTS tickets_customer_idx ON support_tickets (customer_id);
CREATE INDEX IF NOT EXISTS tickets_device_idx   ON support_tickets (device_id);

-- ---------------------------------------------------------------------------
-- Support agreements: metadata + the PDF itself.
-- The PDF bytes are stored in the database (bytea) so that all data lives in
-- one place (LXC 3) and one pg_dump backs up everything. pdf_text holds the
-- extracted text for search and the optional RAG feature.
-- valid_until is INCLUSIVE (agreement is in force on that day).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS agreements (
    agreement_id text PRIMARY KEY,                      -- e.g. AGR-002-2026B
    customer_id  text NOT NULL REFERENCES customers (customer_id),
    title        text NOT NULL,
    support_plan text NOT NULL,                         -- Standard / Business / Premium
    valid_from   date NOT NULL,
    valid_until  date NOT NULL,
    pdf_filename text NOT NULL,
    pdf_content  bytea NOT NULL,
    pdf_text     text NULL,
    CHECK (valid_until >= valid_from)
);
CREATE INDEX IF NOT EXISTS agreements_customer_idx ON agreements (customer_id);

-- ---------------------------------------------------------------------------
-- Support guides: Markdown content, versioned.
-- One guide_id (e.g. GUIDE-101) can have several versions; each version is a
-- separate row. Only one place holds the current version: this table.
--   status = draft      -> never shown in normal search, never "in force"
--   status = published  -> in force from effective_from (until effective_until)
--   status = archived   -> historical version, used for "what applied on date X"
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS guides (
    guide_id        text NOT NULL,                      -- e.g. GUIDE-101
    version         text NOT NULL,                      -- e.g. 2.0
    title           text NOT NULL,
    status          text NOT NULL
        CHECK (status IN ('draft', 'published', 'archived')),
    effective_from  date NULL,
    effective_until date NULL,                          -- inclusive
    updated_on      date NULL,
    source_path     text NULL,                          -- original file, used to resolve links
    content_md      text NOT NULL,                      -- Markdown body without front matter
    search_vector   tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(content_md, '')), 'B')
    ) STORED,
    PRIMARY KEY (guide_id, version)
);
CREATE INDEX IF NOT EXISTS guides_search_idx ON guides USING gin (search_vector);
