"""Small helpers shared by the routers."""

from datetime import date

from fastapi import HTTPException, Query

from ..config import today


def reference_date(
    on: date | None = Query(
        None,
        description=(
            "Reference date (YYYY-MM-DD) for deciding which agreements and guides are in force. "
            "Defaults to today in Europe/Helsinki. Useful for demos and historical questions."
        ),
        examples=["2026-11-20"],
    ),
) -> date:
    return on or today()


def not_found(kind: str, identifier: str) -> HTTPException:
    return HTTPException(status_code=404, detail=f"{kind} '{identifier}' not found")
