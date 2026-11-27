"""Response models (the JSON contract shared with the Android and web clients).

Changing a field here changes the API: update docs/api.md at the same time.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

AgreementState = Literal["current", "expired", "upcoming"]


# --- Customers ---------------------------------------------------------------
class CustomerSummary(BaseModel):
    customer_id: str = Field(examples=["CUST-002"])
    organisation_name: str = Field(examples=["West Quay Accounting"])
    support_email: str = Field(examples=["it@westquay.example"])
    site: str = Field(examples=["Central Office"])


# --- Devices -----------------------------------------------------------------
class DeviceSummary(BaseModel):
    device_id: str = Field(examples=["LT-1042"])
    customer_id: str
    manufacturer: str
    model: str
    serial_number: str
    operating_system: str
    site: str
    status: Literal["active", "in_repair", "retired"]


# --- Agreements --------------------------------------------------------------
class Agreement(BaseModel):
    agreement_id: str = Field(examples=["AGR-002-2026B"])
    customer_id: str
    title: str = Field(examples=["Premium IT support"])
    support_plan: str = Field(examples=["Premium"])
    valid_from: date
    valid_until: date = Field(description="Inclusive: the agreement is in force on this day.")
    state: AgreementState = Field(
        description="current / expired / upcoming, relative to the `on` date of the request."
    )
    pdf_url: str = Field(examples=["/api/agreements/AGR-002-2026B/pdf"])


# --- Tickets -----------------------------------------------------------------
class Ticket(BaseModel):
    ticket_id: str = Field(examples=["HD-218"])
    customer_id: str
    device_id: str | None = Field(description="null for tickets without a device (e.g. sign-in problems).")
    opened_at: datetime
    title: str
    description: str
    status: Literal["open", "in_progress", "resolved", "closed"]
    resolution: str | None


class TicketDetail(Ticket):
    customer: CustomerSummary
    device: DeviceSummary | None


# --- Composite records ---------------------------------------------------------
class CustomerDetail(CustomerSummary):
    devices: list[DeviceSummary]
    agreements: list[Agreement]
    tickets: list[Ticket]


class DeviceDetail(DeviceSummary):
    customer: CustomerSummary
    current_agreements: list[Agreement] = Field(
        description="Customer agreements in force on the `on` date (usually exactly one)."
    )
    tickets: list[Ticket]


# --- Guides ------------------------------------------------------------------
class GuideSearchResult(BaseModel):
    guide_id: str = Field(examples=["GUIDE-101"])
    version: str = Field(examples=["2.0"])
    title: str = Field(examples=["Loan device policy"])
    status: Literal["draft", "published", "archived"]
    effective_from: date | None
    effective_until: date | None
    snippet: str = Field(description="Matching text; search words are wrapped in <b>…</b>.")
    rank: float


class GuideVersion(BaseModel):
    guide_id: str
    version: str
    title: str
    status: Literal["draft", "published", "archived"]
    effective_from: date | None
    effective_until: date | None
    updated_on: date | None


class LinkedGuide(BaseModel):
    guide_id: str
    title: str
    href: str = Field(examples=["/guides/GUIDE-103"])


class GuideDetail(GuideVersion):
    content_markdown: str = Field(description="Markdown body; links to other guides are rewritten to /guides/{guide_id}.")
    content_html: str = Field(description="The same content rendered to HTML (raw HTML in the source is escaped).")
    linked_guides: list[LinkedGuide]


# --- Guide editing (request bodies) -------------------------------------------------
_TITLE = Field(min_length=1, max_length=200, examples=["Printer offline"])
_CONTENT = Field(
    min_length=1,
    max_length=100_000,
    description="Markdown. Link to another guide with [text](/guides/GUIDE-103).",
    examples=["# Printer offline\n\n## Check the basics\nIs the printer on and connected?"],
)


class GuideCreate(BaseModel):
    guide_id: str | None = Field(
        None,
        pattern=r"^GUIDE-\d{3,}$",
        description="Leave empty to get the next free id (e.g. GUIDE-107).",
    )
    title: str = _TITLE
    content_markdown: str = _CONTENT


class GuideVersionCreate(BaseModel):
    version: str | None = Field(
        None,
        pattern=r"^\d+(\.\d+)*$",
        description="Leave empty for the next major version (e.g. 4.0 after 3.0).",
    )
    title: str = _TITLE
    content_markdown: str = _CONTENT


class GuideDraftUpdate(BaseModel):
    title: str = _TITLE
    content_markdown: str = _CONTENT


class GuidePublish(BaseModel):
    effective_from: date | None = Field(
        None, description="First day the version is in force. Default: today (Europe/Helsinki)."
    )


class Health(BaseModel):
    status: Literal["ok"]
    database: Literal["ok"]
    version: str
