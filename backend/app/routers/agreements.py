from datetime import date

from fastapi import APIRouter, Depends, Response
from psycopg import Connection

from .. import repository as repo
from ..db import get_conn
from ..schemas import Agreement
from .common import not_found, reference_date

router = APIRouter(prefix="/api/agreements", tags=["Agreements"])


@router.get("/{agreement_id}", response_model=Agreement, summary="Agreement metadata")
def get_agreement(
    agreement_id: str,
    on: date = Depends(reference_date),
    conn: Connection = Depends(get_conn),
):
    agreement = repo.get_agreement(conn, agreement_id, on)
    if agreement is None:
        raise not_found("Agreement", agreement_id)
    return agreement


@router.get(
    "/{agreement_id}/pdf",
    summary="Open the agreement PDF",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}, "description": "The PDF file."}},
)
def get_agreement_pdf(agreement_id: str, conn: Connection = Depends(get_conn)):
    """Returns the original PDF (`Content-Type: application/pdf`, shown inline in a browser)."""
    pdf = repo.get_agreement_pdf(conn, agreement_id)
    if pdf is None:
        raise not_found("Agreement", agreement_id)
    return Response(
        content=bytes(pdf["pdf_content"]),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{pdf["pdf_filename"]}"'},
    )
