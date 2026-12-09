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


def get_guide_version_status(conn: Connection, guide_id: str, version: str) -> str | None:
    row = conn.execute(
        "SELECT status FROM guides WHERE upper(guide_id) = upper(%(id)s) AND version = %(version)s",
        {"id": guide_id, "version": version},
    ).fetchone()
    return row["status"] if row else None


def guide_versions(conn: Connection, guide_id: str) -> list[dict]:
    return conn.execute(
        f"SELECT {_GUIDE_META} FROM guides g WHERE upper(g.guide_id) = upper(%(id)s) "
        f"ORDER BY {_VERSION_ORDER} DESC",
        {"id": guide_id},
    ).fetchall()


def guides_in_force(conn: Connection, on: date) -> list[dict]:
    """Every guide version in force on `on` with its content (used by RAG retrieval)."""
    return conn.execute(
        f"""SELECT g.guide_id, g.version, g.title, g.status, g.content_md
            FROM guides g WHERE {_GUIDE_IN_FORCE} ORDER BY g.guide_id""",
        {"on": on},
    ).fetchall()


def agreement_texts_in_force(conn: Connection, customer_ids: list[str], on: date) -> list[dict]:
    """Agreements in force on `on` for these customers, with the extracted PDF text."""
    if not customer_ids:
        return []
    return conn.execute(
        """SELECT agreement_id, customer_id, title, support_plan, valid_from, valid_until, pdf_text
           FROM agreements
           WHERE customer_id = ANY(%(ids)s) AND %(on)s::date BETWEEN valid_from AND valid_until
           ORDER BY customer_id, valid_from DESC""",
        {"ids": customer_ids, "on": on},
    ).fetchall()


def rank_texts(conn: Connection, question: str, texts: list[str]) -> list[float]:
    """Relevance of each text to the question (0 = no common word), using PostgreSQL full-text search.

    The question is turned into an OR query of its stemmed words, so a passage does not
    need to contain *every* word of a long natural-language question ('loans' matches 'loan',
    stop words like 'the' are ignored).
    """
    if not texts:
        return []
    rows = conn.execute(
        """WITH q AS (
               SELECT nullif(replace(plainto_tsquery('english', %(q)s)::text, ' & ', ' | '), '') AS tsq_text
           )
           SELECT u.i,
                  CASE WHEN q.tsq_text IS NULL THEN 0.0
                       ELSE ts_rank(to_tsvector('english', u.t), q.tsq_text::tsquery) END AS rank
           FROM unnest(%(texts)s::text[]) WITH ORDINALITY AS u(t, i), q
           ORDER BY u.i""",
        {"q": question, "texts": texts},
    ).fetchall()
    return [float(r["rank"]) for r in rows]


def lexemes(conn: Connection, texts: list[str]) -> list[set[str]]:
    """The normalised words (PostgreSQL 'lexemes': stemmed, stop words removed) of each text.

    'Does the agreement include a loan laptop?' -> {'agreement', 'includ', 'loan', 'laptop'}
    Used to count how many words of a question a sentence contains.
    """
    if not texts:
        return []
    rows = conn.execute(
        """SELECT u.i, array(SELECT lexeme FROM unnest(to_tsvector('english', u.t))) AS words
           FROM unnest(%(texts)s::text[]) WITH ORDINALITY AS u(t, i)
           ORDER BY u.i""",
        {"texts": texts},
    ).fetchall()
    return [set(r["words"]) for r in rows]


def guide_link_index(conn: Connection, on: date) -> tuple[dict[str, str], dict[str, str]]:
    """Data for rewriting links between guides.

    Returns (paths, titles):
      paths  = original file path -> guide_id
      titles = guide_id -> title of the version in force on `on`
               (falls back to the newest version's title)
    """
    rows = conn.execute(
        f"""SELECT g.guide_id, g.title, g.source_path, ({_GUIDE_IN_FORCE}) AS in_force
            FROM guides g ORDER BY g.guide_id, {_VERSION_ORDER}""",
        {"on": on},
    ).fetchall()
    paths: dict[str, str] = {}
    titles: dict[str, str] = {}
    in_force_title: dict[str, str] = {}
    for r in rows:  # ordered oldest -> newest version, so the newest title wins
        if r["source_path"]:
            paths[r["source_path"]] = r["guide_id"]
        titles[r["guide_id"]] = r["title"]
        if r["in_force"]:
            in_force_title[r["guide_id"]] = r["title"]
    titles.update(in_force_title)
    return paths, titles


# --- Guide editing (wiki) ---------------------------------------------------------
# Workflow: create draft -> edit draft (any number of times) -> publish.
# Published and archived versions are never edited: a change is a new version.


def next_guide_id(conn: Connection) -> str:
    """Next free id GUIDE-NNN (one above the highest existing number)."""
    row = conn.execute(
        r"""SELECT coalesce(max(substring(guide_id from '^GUIDE-(\d+)$')::int), 100) + 1 AS n
            FROM guides"""
    ).fetchone()
    return f"GUIDE-{row['n']}"


def next_major_version(conn: Connection, guide_id: str) -> str:
    """'4.0' when the highest existing version is 3.x."""
    row = conn.execute(
        f"""SELECT coalesce(max(({_VERSION_ORDER})[1]), 0) + 1 AS n
            FROM guides g WHERE g.guide_id = %(id)s""",
        {"id": guide_id},
    ).fetchone()
    return f"{row['n']}.0"


def insert_guide_draft(
    conn: Connection, guide_id: str, version: str, title: str, content_md: str, on: date
) -> None:
    """Raises psycopg.errors.UniqueViolation if the version already exists."""
    conn.execute(
        """INSERT INTO guides (guide_id, version, title, status, updated_on, content_md)
           VALUES (%(id)s, %(version)s, %(title)s, 'draft', %(on)s, %(content)s)""",
        {"id": guide_id, "version": version, "title": title, "content": content_md, "on": on},
    )


def update_guide_draft(
    conn: Connection, guide_id: str, version: str, title: str, content_md: str, on: date
) -> bool:
    """Update a draft. Returns False if no draft with that id/version exists."""
    cur = conn.execute(
        """UPDATE guides SET title = %(title)s, content_md = %(content)s, updated_on = %(on)s
           WHERE guide_id = %(id)s AND version = %(version)s AND status = 'draft'""",
        {"id": guide_id, "version": version, "title": title, "content": content_md, "on": on},
    )
    return cur.rowcount == 1


def delete_guide_draft(conn: Connection, guide_id: str, version: str) -> bool:
    cur = conn.execute(
        "DELETE FROM guides WHERE guide_id = %(id)s AND version = %(version)s AND status = 'draft'",
        {"id": guide_id, "version": version},
    )
    return cur.rowcount == 1


def latest_published(conn: Connection, guide_id: str) -> dict | None:
    """The published version with the latest start date (the one a new version replaces)."""
    return conn.execute(
        """SELECT guide_id, version, effective_from FROM guides
           WHERE guide_id = %(id)s AND status = 'published'
           ORDER BY effective_from DESC LIMIT 1""",
        {"id": guide_id},
    ).fetchone()


def publish_guide_draft(
    conn: Connection, guide_id: str, version: str, effective_from: date, today: date
) -> None:
    """Publish a draft and archive the published version(s) it replaces.

    The replaced versions stay in force until the day before effective_from
    (effective_until is inclusive), so historical lookups keep working.
    Runs inside the request's transaction: both updates succeed or neither does.
    """
    conn.execute(
        """UPDATE guides
           SET status = 'archived', effective_until = %(from)s::date - 1
           WHERE guide_id = %(id)s AND status = 'published'""",
        {"id": guide_id, "from": effective_from},
    )
    conn.execute(
        """UPDATE guides
           SET status = 'published', effective_from = %(from)s, effective_until = NULL,
               updated_on = %(today)s
           WHERE guide_id = %(id)s AND version = %(version)s AND status = 'draft'""",
        {"id": guide_id, "version": version, "from": effective_from, "today": today},
    )
