"""Data access layer: every SQL statement of the backend lives in this file.

Routers (app/routers/*) call these functions and never write SQL themselves.
That keeps the HTTP layer and the database layer separate, and makes it easy
for the database owner to review every query in one place.
"""

from datetime import date

from psycopg import Connection

# Agreement state relative to a reference date. valid_until is inclusive.
_AGREEMENT_COLUMNS = """
    a.agreement_id, a.customer_id, a.title, a.support_plan,
    a.valid_from, a.valid_until,
    CASE
        WHEN %(on)s::date < a.valid_from  THEN 'upcoming'
        WHEN %(on)s::date > a.valid_until THEN 'expired'
        ELSE 'current'
    END AS state,
    '/api/agreements/' || a.agreement_id || '/pdf' AS pdf_url
"""

_DEVICE_COLUMNS = """
    l.device_id, l.customer_id, l.manufacturer, l.model, l.serial_number,
    l.operating_system, l.site, l.status
"""

_TICKET_COLUMNS = """
    t.ticket_id, t.customer_id, t.device_id, t.opened_at, t.title,
    t.description, t.status, t.resolution
"""

# A guide version is "in force" on a date when it was published (or later
# archived) and the date falls inside its effective period. Drafts never are.
_GUIDE_IN_FORCE = """
    g.status IN ('published', 'archived')
    AND g.effective_from IS NOT NULL
    AND g.effective_from <= %(on)s::date
    AND (g.effective_until IS NULL OR g.effective_until >= %(on)s::date)
"""

# Sort "1.0" < "2.0" < "10.0" numerically instead of alphabetically.
_VERSION_ORDER = "string_to_array(g.version, '.')::int[]"


def _like(text: str) -> str:
    """Build an ILIKE pattern that matches `text` anywhere, treating % and _ literally."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def ping(conn: Connection) -> None:
    conn.execute("SELECT 1")


# --- Customers -----------------------------------------------------------------
def search_customers(conn: Connection, q: str | None) -> list[dict]:
    sql = "SELECT customer_id, organisation_name, support_email, site FROM customers"
    params: dict = {}
    if q:
        sql += " WHERE customer_id ILIKE %(like)s OR organisation_name ILIKE %(like)s"
        params["like"] = _like(q)
    sql += " ORDER BY organisation_name"
    return conn.execute(sql, params).fetchall()


def get_customer(conn: Connection, customer_id: str) -> dict | None:
    return conn.execute(
        "SELECT customer_id, organisation_name, support_email, site "
        "FROM customers WHERE upper(customer_id) = upper(%(id)s)",
        {"id": customer_id},
    ).fetchone()


# --- Devices -------------------------------------------------------------------
def search_devices(conn: Connection, q: str | None, customer_id: str | None) -> list[dict]:
    sql = f"SELECT {_DEVICE_COLUMNS} FROM laptops l WHERE TRUE"
    params: dict = {}
    if q:
        sql += (
            " AND (l.device_id ILIKE %(like)s OR l.serial_number ILIKE %(like)s"
            " OR (l.manufacturer || ' ' || l.model) ILIKE %(like)s)"
        )
        params["like"] = _like(q)
    if customer_id:
        sql += " AND upper(l.customer_id) = upper(%(customer_id)s)"
        params["customer_id"] = customer_id
    sql += " ORDER BY l.device_id"
    return conn.execute(sql, params).fetchall()


def get_device(conn: Connection, device_id: str) -> dict | None:
    return conn.execute(
        f"SELECT {_DEVICE_COLUMNS} FROM laptops l WHERE upper(l.device_id) = upper(%(id)s)",
        {"id": device_id},
    ).fetchone()


def devices_of_customer(conn: Connection, customer_id: str) -> list[dict]:
    return conn.execute(
        f"SELECT {_DEVICE_COLUMNS} FROM laptops l WHERE l.customer_id = %(id)s ORDER BY l.device_id",
        {"id": customer_id},
    ).fetchall()


# --- Agreements ----------------------------------------------------------------
def agreements_of_customer(
    conn: Connection, customer_id: str, on: date, only_current: bool = False
) -> list[dict]:
    sql = f"SELECT {_AGREEMENT_COLUMNS} FROM agreements a WHERE a.customer_id = %(id)s"
    if only_current:
        sql += " AND %(on)s::date BETWEEN a.valid_from AND a.valid_until"
    sql += " ORDER BY a.valid_from DESC"
    return conn.execute(sql, {"id": customer_id, "on": on}).fetchall()


def get_agreement(conn: Connection, agreement_id: str, on: date) -> dict | None:
    return conn.execute(
        f"SELECT {_AGREEMENT_COLUMNS} FROM agreements a WHERE upper(a.agreement_id) = upper(%(id)s)",
        {"id": agreement_id, "on": on},
    ).fetchone()


def get_agreement_pdf(conn: Connection, agreement_id: str) -> dict | None:
    return conn.execute(
        "SELECT pdf_filename, pdf_content FROM agreements WHERE upper(agreement_id) = upper(%(id)s)",
        {"id": agreement_id},
    ).fetchone()


# --- Tickets -------------------------------------------------------------------
def search_tickets(
    conn: Connection, customer_id: str | None, device_id: str | None, status: str | None
) -> list[dict]:
    sql = f"SELECT {_TICKET_COLUMNS} FROM support_tickets t WHERE TRUE"
    params: dict = {}
    if customer_id:
        sql += " AND upper(t.customer_id) = upper(%(customer_id)s)"
        params["customer_id"] = customer_id
    if device_id:
        sql += " AND upper(t.device_id) = upper(%(device_id)s)"
        params["device_id"] = device_id
    if status:
        sql += " AND t.status = %(status)s"
        params["status"] = status
    sql += " ORDER BY t.opened_at DESC"
    return conn.execute(sql, params).fetchall()


def get_ticket(conn: Connection, ticket_id: str) -> dict | None:
    return conn.execute(
        f"SELECT {_TICKET_COLUMNS} FROM support_tickets t WHERE upper(t.ticket_id) = upper(%(id)s)",
        {"id": ticket_id},
    ).fetchone()


# --- Guides --------------------------------------------------------------------
_GUIDE_META = """
    g.guide_id, g.version, g.title, g.status,
    g.effective_from, g.effective_until, g.updated_on
"""


def search_guides(conn: Connection, q: str | None, on: date, status: str | None) -> list[dict]:
    """Keyword search over guides.

    status=None  -> only versions in force on `on` (the normal technician search)
    status=X     -> every version with that status, regardless of date
    status='all' -> every version (drafts included)
    """
    params: dict = {"on": on}
    if status is None:
        scope = _GUIDE_IN_FORCE
    elif status == "all":
        scope = "TRUE"
    else:
        scope = "g.status = %(status)s"
        params["status"] = status

    if q and q.strip():
        params["q"] = q.strip()
        params["like"] = _like(q.strip())
        sql = f"""
            WITH query AS (SELECT websearch_to_tsquery('english', %(q)s) AS tsq)
            SELECT g.guide_id, g.version, g.title, g.status,
                   g.effective_from, g.effective_until,
                   ts_headline('english', g.content_md, query.tsq,
                               'StartSel=<b>, StopSel=</b>, MaxWords=30, MinWords=10') AS snippet,
                   ts_rank(g.search_vector, query.tsq) AS rank
            FROM guides g, query
            WHERE ({scope})
              AND (g.search_vector @@ query.tsq
                   OR g.title ILIKE %(like)s
                   OR g.content_md ILIKE %(like)s)
            ORDER BY rank DESC, g.title, {_VERSION_ORDER} DESC
        """
    else:
        sql = f"""
            SELECT g.guide_id, g.version, g.title, g.status,
                   g.effective_from, g.effective_until,
                   left(g.content_md, 200) AS snippet, 0.0::real AS rank
            FROM guides g
            WHERE {scope}
            ORDER BY g.title, {_VERSION_ORDER} DESC
        """
    return conn.execute(sql, params).fetchall()


def get_guide(conn: Connection, guide_id: str, version: str | None, on: date) -> dict | None:
    """One guide version: the exact `version` if given, otherwise the one in force on `on`."""
    columns = f"{_GUIDE_META}, g.source_path, g.content_md"
    if version:
        return conn.execute(
            f"SELECT {columns} FROM guides g "
            "WHERE upper(g.guide_id) = upper(%(id)s) AND g.version = %(version)s",
            {"id": guide_id, "version": version},
        ).fetchone()
    return conn.execute(
        f"SELECT {columns} FROM guides g "
        f"WHERE upper(g.guide_id) = upper(%(id)s) AND {_GUIDE_IN_FORCE} "
        "ORDER BY g.effective_from DESC LIMIT 1",
        {"id": guide_id, "on": on},
    ).fetchone()


def guide_versions(conn: Connection, guide_id: str) -> list[dict]:
    return conn.execute(
        f"SELECT {_GUIDE_META} FROM guides g WHERE upper(g.guide_id) = upper(%(id)s) "
        f"ORDER BY {_VERSION_ORDER} DESC",
        {"id": guide_id},
    ).fetchall()


def guide_link_targets(conn: Connection) -> dict[str, dict]:
    """Map of original file path -> guide id/title, used to rewrite links between guides."""
    rows = conn.execute(
        "SELECT source_path, guide_id, title FROM guides WHERE source_path IS NOT NULL"
    ).fetchall()
    return {r["source_path"]: {"guide_id": r["guide_id"], "title": r["title"]} for r in rows}
