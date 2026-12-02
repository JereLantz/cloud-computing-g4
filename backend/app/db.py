"""Database access: one connection pool for the whole application.

Every request borrows a connection from the pool (FastAPI dependency
`get_conn`) and returns it when the request is finished. Rows are returned
as dictionaries so they map directly onto the response models.
"""

from collections.abc import Iterator

from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import settings

pool = ConnectionPool(
    conninfo=settings.database_url,
    min_size=1,
    max_size=10,
    kwargs={"row_factory": dict_row, "connect_timeout": 5},
    timeout=5,  # seconds to wait for a free connection before PoolTimeout (-> 503)
    open=False,  # opened in the application lifespan (app/main.py)
)


def get_conn() -> Iterator[Connection]:
    with pool.connection() as conn:
        yield conn
