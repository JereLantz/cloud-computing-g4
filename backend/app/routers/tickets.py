from typing import Literal

from fastapi import APIRouter, Depends, Query
from psycopg import Connection

from .. import repository as repo
from ..db import get_conn
from ..schemas import Ticket, TicketDetail
from .common import not_found

router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


@router.get("", response_model=list[Ticket], summary="List tickets")
def search_tickets(
    customer_id: str | None = Query(None, examples=["CUST-002"]),
    device_id: str | None = Query(None, examples=["LT-1042"]),
    status: Literal["open", "in_progress", "resolved", "closed"] | None = Query(None),
    conn: Connection = Depends(get_conn),
):
    """Tickets, newest first, optionally filtered by customer, laptop and status."""
    return repo.search_tickets(conn, customer_id, device_id, status)


@router.get("/{ticket_id}", response_model=TicketDetail, summary="Ticket record")
def get_ticket(ticket_id: str, conn: Connection = Depends(get_conn)):
    """One ticket with its customer and (if any) laptop. `device` is null for tickets
    without a laptop, e.g. HD-210 (sign-in problem)."""
    ticket = repo.get_ticket(conn, ticket_id)
    if ticket is None:
        raise not_found("Ticket", ticket_id)
    return {
        **ticket,
        "customer": repo.get_customer(conn, ticket["customer_id"]),
        "device": repo.get_device(conn, ticket["device_id"]) if ticket["device_id"] else None,
    }
