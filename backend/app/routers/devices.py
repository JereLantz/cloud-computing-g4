from datetime import date

from fastapi import APIRouter, Depends, Query
from psycopg import Connection

from .. import repository as repo
from ..db import get_conn
from ..schemas import DeviceDetail, DeviceSummary
from .common import not_found, reference_date

router = APIRouter(prefix="/api/devices", tags=["Devices"])


@router.get("", response_model=list[DeviceSummary], summary="Find laptops")
def search_devices(
    q: str | None = Query(None, description="Part of the device ID, serial number or model.", examples=["1042"]),
    customer_id: str | None = Query(None, description="Only laptops of this customer.", examples=["CUST-002"]),
    conn: Connection = Depends(get_conn),
):
    return repo.search_devices(conn, q, customer_id)


@router.get("/{device_id}", response_model=DeviceDetail, summary="Laptop record")
def get_device(
    device_id: str,
    on: date = Depends(reference_date),
    conn: Connection = Depends(get_conn),
):
    """Laptop record: which customer owns it, the customer's agreement(s) in force and
    the tickets linked to this laptop. This answers the core scenario
    "laptop LT-1042 will not start — whose is it and what does the agreement cover?"."""
    device = repo.get_device(conn, device_id)
    if device is None:
        raise not_found("Device", device_id)
    return {
        **device,
        "customer": repo.get_customer(conn, device["customer_id"]),
        "current_agreements": repo.agreements_of_customer(conn, device["customer_id"], on, only_current=True),
        "tickets": repo.search_tickets(conn, customer_id=None, device_id=device["device_id"], status=None),
    }
