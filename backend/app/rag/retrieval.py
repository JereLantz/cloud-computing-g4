"""Retrieve the passages that answer a technician's question.

Steps (following the assignment's "How could your team implement it?"):
1. Exact lookups for identifiers in the question (LT-1042, CUST-002, HD-218, ...).
   They give hard facts: whose laptop it is, its status, its tickets.
2. The agreement(s) *in force on the date* for the customers found in step 1,
   split into sections and ranked against the question.
3. Sections of the support guides *in force on the date* (drafts never), ranked
   with PostgreSQL full-text search.

Every passage gets a reference number [1], [2], ... and a URL, so a later answer
can cite its sources and the technician can open them.
"""

import re
from datetime import date

from psycopg import Connection

from .. import repository as repo
from .chunking import split_agreement, split_guide

IDENTIFIER_PATTERNS = {
    "device": re.compile(r"\bLT-\d{4}\b", re.IGNORECASE),
    "customer": re.compile(r"\bCUST-\d{3}\b", re.IGNORECASE),
    "ticket": re.compile(r"\bHD-\d{3}\b", re.IGNORECASE),
}

MAX_GUIDE_SECTIONS = 4
MAX_TICKETS_PER_DEVICE = 3


def extract_identifiers(question: str) -> dict[str, list[str]]:
    """{'device': ['LT-1042'], 'customer': [], 'ticket': []}, upper-cased, without duplicates."""
    return {
        kind: list(dict.fromkeys(m.upper() for m in pattern.findall(question)))
        for kind, pattern in IDENTIFIER_PATTERNS.items()
    }


def _ticket_text(t: dict) -> str:
    resolution = t["resolution"] or "not resolved yet"
    return (
        f"Ticket {t['ticket_id']} opened {t['opened_at'].date().isoformat()}, status {t['status']}: "
        f"{t['title']}. {t['description']} Resolution: {resolution}"
    )


def retrieve(conn: Connection, question: str, on: date) -> dict:
    ids = extract_identifiers(question)
    passages: list[dict] = []
    not_found: list[str] = []
    customer_ids: list[str] = []

    def add(source_type: str, source_id: str, title: str, section: str | None, text: str, url: str, score: float):
        passages.append({
            "ref": len(passages) + 1,
            "source_type": source_type,
            "source_id": source_id,
            "title": title,
            "section": section,
            "text": text,
            "url": url,
            "score": round(score, 4),
        })

    def remember_customer(customer_id: str) -> None:
        if customer_id not in customer_ids:
            customer_ids.append(customer_id)

    # 1. Exact lookups -------------------------------------------------------------
    for device_id in ids["device"]:
        device = repo.get_device(conn, device_id)
        if device is None:
            not_found.append(device_id)
            continue
        customer = repo.get_customer(conn, device["customer_id"])
        remember_customer(customer["customer_id"])
        add("device", device["device_id"], f"Laptop {device['device_id']}", None,
            f"Laptop {device['device_id']}: {device['manufacturer']} {device['model']}, "
            f"serial {device['serial_number']}, {device['operating_system']}, status {device['status']}, "
            f"site {device['site']}. Owned by {customer['organisation_name']} ({customer['customer_id']}).",
            f"/api/devices/{device['device_id']}", 1.0)
        tickets = repo.search_tickets(conn, customer_id=None, device_id=device["device_id"], status=None)
        for t in tickets[:MAX_TICKETS_PER_DEVICE]:
            if t["ticket_id"] not in ids["ticket"]:  # explicitly asked tickets are added below
                add("ticket", t["ticket_id"], f"Ticket {t['ticket_id']}", None, _ticket_text(t),
                    f"/api/tickets/{t['ticket_id']}", 1.0)

    for ticket_id in ids["ticket"]:
        ticket = repo.get_ticket(conn, ticket_id)
        if ticket is None:
            not_found.append(ticket_id)
            continue
        remember_customer(ticket["customer_id"])
        add("ticket", ticket["ticket_id"], f"Ticket {ticket['ticket_id']}", None, _ticket_text(ticket),
            f"/api/tickets/{ticket['ticket_id']}", 1.0)

    for customer_id in ids["customer"]:
        if repo.get_customer(conn, customer_id) is None:
            not_found.append(customer_id)
        else:
            remember_customer(customer_id.upper())

    for customer_id in customer_ids:
        c = repo.get_customer(conn, customer_id)
        add("customer", c["customer_id"], c["organisation_name"], None,
            f"Customer {c['customer_id']}: {c['organisation_name']}, site {c['site']}, "
            f"support contact {c['support_email']}.",
            f"/api/customers/{c['customer_id']}", 1.0)

    # 2. Agreements in force on the date ---------------------------------------------
    for agreement in repo.agreement_texts_in_force(conn, customer_ids, on):
        sections = split_agreement(agreement["pdf_text"] or "")
        ranks = repo.rank_texts(conn, question, [f"{s.heading}. {s.text}" for s in sections])
        title = f"{agreement['title']} agreement ({agreement['agreement_id']})"
        for section, rank in zip(sections, ranks):
            # validity/plan is always relevant; other sections only if they match the question
            if section.heading == "Agreement details" or rank > 0:
                add("agreement", agreement["agreement_id"], title, section.heading, section.text,
                    f"/api/agreements/{agreement['agreement_id']}/pdf", rank)

    # 3. Guide sections in force on the date ---------------------------------------------
    candidates = []
    for guide in repo.guides_in_force(conn, on):
        for section in split_guide(guide["content_md"], guide["title"]):
            candidates.append((guide, section))
    ranks = repo.rank_texts(conn, question, [f"{g['title']}. {s.heading}. {s.text}" for g, s in candidates])
    best = sorted(
        ((rank, g, s) for (g, s), rank in zip(candidates, ranks) if rank > 0),
        key=lambda item: item[0],
        reverse=True,
    )[:MAX_GUIDE_SECTIONS]
    for rank, guide, section in best:
        add("guide", guide["guide_id"], f"{guide['title']} (v{guide['version']})", section.heading,
            section.text, f"/guides/{guide['guide_id']}", rank)

    return {
        "question": question,
        "on": on,
        "identifiers": ids,
        "not_found": not_found,
        "passages": passages,
    }
