"""Import the Ember Island sample data (CSV, JSON, PDF, Markdown) into PostgreSQL.

Usage (from the backend/ folder, with DATABASE_URL set or backend/.env present):

    python -m scripts.import_sample_data                       # schema + data
    python -m scripts.import_sample_data --data-dir ../sample-data --no-schema

The import is idempotent: running it again updates existing rows
(INSERT ... ON CONFLICT DO UPDATE) instead of creating duplicates.
Everything runs in one transaction, so a failing file leaves the database unchanged.
"""

import argparse
import csv
import json
from pathlib import Path

import psycopg
import yaml
from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = REPO_ROOT / "sample-data"
DEFAULT_SCHEMA = REPO_ROOT / "database" / "schema.sql"


def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _split_front_matter(text: str) -> tuple[dict, str]:
    """Split '---\\nyaml\\n---\\nbody' into (metadata, body)."""
    if not text.startswith("---"):
        return {}, text
    _, meta, body = text.split("---", 2)
    return yaml.safe_load(meta) or {}, body.lstrip("\n")


def _pdf_text(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()


def import_customers(cur, data_dir: Path) -> int:
    rows = _read_csv(data_dir / "data" / "customers.csv")
    cur.executemany(
        """INSERT INTO customers (customer_id, organisation_name, support_email, site)
           VALUES (%(customer_id)s, %(organisation_name)s, %(support_email)s, %(site)s)
           ON CONFLICT (customer_id) DO UPDATE SET
             organisation_name = EXCLUDED.organisation_name,
             support_email = EXCLUDED.support_email,
             site = EXCLUDED.site""",
        rows,
    )
    return len(rows)


def import_laptops(cur, data_dir: Path) -> int:
    rows = _read_csv(data_dir / "data" / "laptops.csv")
    cur.executemany(
        """INSERT INTO laptops (device_id, customer_id, manufacturer, model, serial_number,
                                operating_system, site, status)
           VALUES (%(device_id)s, %(customer_id)s, %(manufacturer)s, %(model)s, %(serial_number)s,
                   %(operating_system)s, %(site)s, %(status)s)
           ON CONFLICT (device_id) DO UPDATE SET
             customer_id = EXCLUDED.customer_id, manufacturer = EXCLUDED.manufacturer,
             model = EXCLUDED.model, serial_number = EXCLUDED.serial_number,
             operating_system = EXCLUDED.operating_system, site = EXCLUDED.site,
             status = EXCLUDED.status""",
        rows,
    )
    return len(rows)


def import_tickets(cur, data_dir: Path) -> int:
    rows = json.loads((data_dir / "data" / "support-tickets.json").read_text(encoding="utf-8"))
    cur.executemany(
        """INSERT INTO support_tickets (ticket_id, customer_id, device_id, opened_at, title,
                                        description, status, resolution)
           VALUES (%(ticket_id)s, %(customer_id)s, %(device_id)s, %(opened_at)s, %(title)s,
                   %(description)s, %(status)s, %(resolution)s)
           ON CONFLICT (ticket_id) DO UPDATE SET
             customer_id = EXCLUDED.customer_id, device_id = EXCLUDED.device_id,
             opened_at = EXCLUDED.opened_at, title = EXCLUDED.title,
             description = EXCLUDED.description, status = EXCLUDED.status,
             resolution = EXCLUDED.resolution""",
        rows,
    )
    return len(rows)


def import_agreements(cur, data_dir: Path) -> int:
    rows = _read_csv(data_dir / "data" / "agreement-index.csv")
    for row in rows:
        pdf_path = data_dir / row["pdf_path"]  # pdf_path is relative to the data folder
        row["pdf_filename"] = pdf_path.name
        row["pdf_content"] = pdf_path.read_bytes()
        row["pdf_text"] = _pdf_text(pdf_path)
    cur.executemany(
        """INSERT INTO agreements (agreement_id, customer_id, title, support_plan, valid_from,
                                   valid_until, pdf_filename, pdf_content, pdf_text)
           VALUES (%(agreement_id)s, %(customer_id)s, %(title)s, %(support_plan)s, %(valid_from)s,
                   %(valid_until)s, %(pdf_filename)s, %(pdf_content)s, %(pdf_text)s)
           ON CONFLICT (agreement_id) DO UPDATE SET
             customer_id = EXCLUDED.customer_id, title = EXCLUDED.title,
             support_plan = EXCLUDED.support_plan, valid_from = EXCLUDED.valid_from,
             valid_until = EXCLUDED.valid_until, pdf_filename = EXCLUDED.pdf_filename,
             pdf_content = EXCLUDED.pdf_content, pdf_text = EXCLUDED.pdf_text""",
        rows,
    )
    return len(rows)


def import_guides(cur, data_dir: Path) -> int:
    count = 0
    for path in sorted((data_dir / "guides").rglob("*.md")):
        meta, body = _split_front_matter(path.read_text(encoding="utf-8"))
        cur.execute(
            """INSERT INTO guides (guide_id, version, title, status, effective_from,
                                   effective_until, updated_on, source_path, content_md)
               VALUES (%(id)s, %(version)s, %(title)s, %(status)s, %(effective_from)s,
                       %(effective_until)s, %(updated)s, %(source_path)s, %(body)s)
               ON CONFLICT (guide_id, version) DO UPDATE SET
                 title = EXCLUDED.title, status = EXCLUDED.status,
                 effective_from = EXCLUDED.effective_from,
                 effective_until = EXCLUDED.effective_until,
                 updated_on = EXCLUDED.updated_on, source_path = EXCLUDED.source_path,
                 content_md = EXCLUDED.content_md""",
            {
                "id": meta["id"],
                "version": str(meta["version"]),
                "title": meta["title"],
                "status": meta["status"],
                "effective_from": meta.get("effective_from"),
                "effective_until": meta.get("effective_until"),
                "updated": meta.get("updated"),
                "source_path": path.relative_to(data_dir).as_posix(),
                "body": body,
            },
        )
        count += 1
    return count


def import_all(conn: psycopg.Connection, data_dir: Path, schema_path: Path | None) -> dict[str, int]:
    """Apply the schema (optional) and import every file. Caller commits."""
    with conn.cursor() as cur:
        if schema_path is not None:
            cur.execute(schema_path.read_text(encoding="utf-8"))
        # Order matters: parents (customers, laptops) before children (tickets, agreements).
        return {
            "customers": import_customers(cur, data_dir),
            "laptops": import_laptops(cur, data_dir),
            "tickets": import_tickets(cur, data_dir),
            "agreements": import_agreements(cur, data_dir),
            "guides": import_guides(cur, data_dir),
        }


def main() -> None:
    from app.config import settings

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    parser.add_argument("--no-schema", action="store_true", help="Do not run schema.sql first.")
    args = parser.parse_args()

    with psycopg.connect(settings.database_url) as conn:  # commits on success, rolls back on error
        counts = import_all(conn, args.data_dir, None if args.no_schema else args.schema)
    for table, n in counts.items():
        print(f"{table:<11} {n:>3} rows")


if __name__ == "__main__":
    main()
