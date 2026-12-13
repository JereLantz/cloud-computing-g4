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


# --- Ask / RAG retrieval ------------------------------------------------------------
class AskRequest(BaseModel):
    question: str = Field(
        min_length=3, max_length=1000,
        examples=["Does LT-1042 qualify for a loan laptop on Friday evening?"],
    )
    on: date | None = Field(
        None, description="Date the question is about (which agreement/guide is in force). Default: today.",
        examples=["2026-11-20"],
    )


class Passage(BaseModel):
    ref: int = Field(description="Citation number: [1], [2], …")
    source_type: Literal["device", "ticket", "customer", "agreement", "guide"]
    source_id: str = Field(examples=["AGR-002-2026B"])
    title: str = Field(examples=["Premium IT support agreement (AGR-002-2026B)"])
    section: str | None = Field(examples=["Loan laptop coverage"])
    text: str
    url: str = Field(description="Where the client can open the source.", examples=["/api/agreements/AGR-002-2026B/pdf"])
    score: float = Field(description="Full-text relevance (1.0 for exact identifier lookups).")


class Identifiers(BaseModel):
    device: list[str]
    customer: list[str]
    ticket: list[str]


class RetrievalResult(BaseModel):
    question: str
    on: date
    identifiers: Identifiers = Field(description="IDs recognised in the question.")
    not_found: list[str] = Field(description="Recognised IDs that do not exist in the data.")
    passages: list[Passage]


class AnswerSentence(BaseModel):
    text: str = Field(examples=["One loan laptop is included for an eligible failed company laptop."])
    refs: list[int] = Field(description="Numbers of the sources this sentence comes from.", examples=[[2]])


class AskAnswer(BaseModel):
    question: str
    on: date
    mode: Literal["extractive"] = Field(
        description="extractive = the answer is built from database facts and sentences copied from "
                    "the sources, without a language model (nothing is generated)."
    )
    answer: str = Field(description="The whole answer as text, one sentence per line, citations like [1].")
    sentences: list[AnswerSentence] = Field(description="The same answer, sentence by sentence, for custom rendering.")
    sources: list[Passage] = Field(description="Only the cited sources, numbered 1..n in order of first use.")
    insufficient_evidence: bool = Field(description="true when the data contains nothing to answer the question.")
    not_found: list[str] = Field(description="IDs in the question that do not exist in the data.")


class Health(BaseModel):
    status: Literal["ok"]
    database: Literal["ok"]
    version: str
