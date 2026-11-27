from datetime import date

from fastapi import APIRouter, Depends, Query
from psycopg import Connection

from .. import repository as repo
from ..db import get_conn
from ..schemas import CustomerDetail, CustomerSummary
from .common import not_found, reference_date

router = APIRouter(prefix="/api/customers", tags=["Customers"])


@router.get("", response_model=list[CustomerSummary], summary="Find customers")
def search_customers(
    q: str | None = Query(None, description="Part of the organisation name or customer ID.", examples=["west"]),
    conn: Connection = Depends(get_conn),
):
    """Find a customer by organisation name or customer ID (case-insensitive, partial match).
    Without `q` all customers are returned."""
    return repo.search_customers(conn, q)


@router.get("/{customer_id}", response_model=CustomerDetail, summary="Customer record")
def get_customer(
    customer_id: str,
    on: date = Depends(reference_date),
    conn: Connection = Depends(get_conn),
):
    """Customer record with its laptops, support agreements (with current/expired state) and tickets."""
    customer = repo.get_customer(conn, customer_id)
    if customer is None:
        raise not_found("Customer", customer_id)
    cid = customer["customer_id"]
    return {
        **customer,
        "devices": repo.devices_of_customer(conn, cid),
        "agreements": repo.agreements_of_customer(conn, cid, on),
        "tickets": repo.search_tickets(conn, customer_id=cid, device_id=None, status=None),
    }
