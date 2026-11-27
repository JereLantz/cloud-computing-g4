"""API tests built around the demo scenarios in sample-data/README.md.

The scenario date is Friday 20 November 2026, so most requests pass on=2026-11-20.
"""

DEMO_DAY = "2026-11-20"


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["database"] == "ok"


# --- 1.1 Find a customer by organisation name or customer ID ---------------------
def test_find_customer_by_name(client):
    r = client.get("/api/customers", params={"q": "west quay"})
    assert [c["customer_id"] for c in r.json()] == ["CUST-002"]


def test_find_customer_by_id_case_insensitive(client):
    r = client.get("/api/customers", params={"q": "cust-003"})
    assert [c["organisation_name"] for c in r.json()] == ["Harbour Room Events"]


def test_list_all_customers(client):
    assert len(client.get("/api/customers").json()) == 3


# --- 1.1 Customer record: laptops, agreements, tickets ----------------------------
def test_customer_record(client):
    r = client.get("/api/customers/CUST-002", params={"on": DEMO_DAY})
    assert r.status_code == 200
    body = r.json()
    assert body["organisation_name"] == "West Quay Accounting"
    assert {d["device_id"] for d in body["devices"]} == {"LT-1041", "LT-1042", "LT-1043", "LT-1044"}
    states = {a["agreement_id"]: a["state"] for a in body["agreements"]}
    assert states == {"AGR-002-2026B": "current", "AGR-002-2026A": "expired"}
    assert {t["ticket_id"] for t in body["tickets"]} == {"HD-214", "HD-218", "HD-230"}


def test_agreement_end_date_is_inclusive(client):
    body = client.get("/api/customers/CUST-002", params={"on": "2026-09-30"}).json()
    states = {a["agreement_id"]: a["state"] for a in body["agreements"]}
    assert states == {"AGR-002-2026A": "current", "AGR-002-2026B": "upcoming"}


def test_unknown_customer_404(client):
    r = client.get("/api/customers/CUST-999")
    assert r.status_code == 404
    assert "CUST-999" in r.json()["detail"]


# --- 1.1 Laptop by device ID -> owner, agreement, tickets (scenario LT-1042) -------
def test_device_record_lt_1042(client):
    r = client.get("/api/devices/LT-1042", params={"on": DEMO_DAY})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "in_repair"
    assert body["customer"]["customer_id"] == "CUST-002"
    assert [a["agreement_id"] for a in body["current_agreements"]] == ["AGR-002-2026B"]
    assert [t["ticket_id"] for t in body["tickets"]] == ["HD-230", "HD-218"]  # newest first


def test_device_search(client):
    r = client.get("/api/devices", params={"q": "1042"})
    assert [d["device_id"] for d in r.json()] == ["LT-1042"]
    r = client.get("/api/devices", params={"customer_id": "CUST-003"})
    assert len(r.json()) == 4


# --- Tickets ---------------------------------------------------------------------
def test_ticket_without_device(client):
    body = client.get("/api/tickets/HD-210").json()
    assert body["device_id"] is None
    assert body["device"] is None
    assert body["customer"]["customer_id"] == "CUST-003"


def test_ticket_filters(client):
    r = client.get("/api/tickets", params={"status": "open"})
    assert {t["ticket_id"] for t in r.json()} == {"HD-223", "HD-230"}


# --- Agreements PDF ----------------------------------------------------------------
def test_agreement_pdf(client):
    r = client.get("/api/agreements/AGR-002-2026B/pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")


def test_agreement_metadata(client):
    body = client.get("/api/agreements/AGR-002-2026B", params={"on": DEMO_DAY}).json()
    assert body["support_plan"] == "Premium"
    assert body["state"] == "current"
    assert body["pdf_url"] == "/api/agreements/AGR-002-2026B/pdf"


# --- 1.1 Guide search: only the version in force, never drafts ----------------------
def test_guide_search_returns_current_version_only(client):
    results = client.get("/api/guides", params={"q": "loan", "on": DEMO_DAY}).json()
    loan = [g for g in results if g["guide_id"] == "GUIDE-101"]
    assert [(g["version"], g["status"]) for g in loan] == [("2.0", "published")]
    assert all(g["status"] != "draft" for g in results)


def test_guide_search_stemming(client):
    results = client.get("/api/guides", params={"q": "loans", "on": DEMO_DAY}).json()
    assert "GUIDE-101" in {g["guide_id"] for g in results}


def test_guide_search_historical(client):
    # Demo scenario 3: pickup location in force on 12 November 2026 -> v1.0 (Office A)
    results = client.get("/api/guides", params={"q": "pickup", "on": "2026-11-12"}).json()
    loan = [g for g in results if g["guide_id"] == "GUIDE-101"]
    assert [g["version"] for g in loan] == ["1.0"]


def test_guide_drafts_listed_only_on_request(client):
    results = client.get("/api/guides", params={"status": "draft"}).json()
    assert [(g["guide_id"], g["version"]) for g in results] == [("GUIDE-101", "3.0")]


def test_open_current_guide_with_rendered_content(client):
    body = client.get("/api/guides/GUIDE-101", params={"on": DEMO_DAY}).json()
    assert body["version"] == "2.0"
    assert "Office B" in body["content_markdown"]
    assert "<h2>Pickup and return</h2>" in body["content_html"]
    # link to after-hours-support.md is rewritten to the guide ID
    assert "(/guides/GUIDE-103)" in body["content_markdown"]
    assert body["linked_guides"] == [
        {"guide_id": "GUIDE-103", "title": "After-hours support", "href": "/guides/GUIDE-103"}
    ]


def test_open_guide_on_past_date(client):
    body = client.get("/api/guides/GUIDE-101", params={"on": "2026-11-12"}).json()
    assert body["version"] == "1.0"
    assert "Office A" in body["content_markdown"]


def test_open_draft_by_explicit_version(client):
    body = client.get("/api/guides/GUIDE-101", params={"version": "3.0"}).json()
    assert body["status"] == "draft"
    assert "Office C" in body["content_markdown"]


def test_guide_versions(client):
    versions = client.get("/api/guides/GUIDE-101/versions").json()
    assert [v["version"] for v in versions] == ["3.0", "2.0", "1.0"]


def test_guide_not_in_force_before_publication(client):
    r = client.get("/api/guides/GUIDE-101", params={"on": "2025-06-01"})
    assert r.status_code == 404
    assert "no version in force" in r.json()["detail"]


def test_unknown_guide_404(client):
    assert client.get("/api/guides/GUIDE-999").status_code == 404
