"""RAG retrieval: section splitting (unit tests) and POST /api/ask/sources (against the sample data)."""

from app.rag.chunking import Section, split_agreement, split_guide
from app.rag.retrieval import extract_identifiers

DEMO_DAY = "2026-11-20"
LT_1042_QUESTION = (
    "Laptop LT-1042 will not start. Does the customer's agreement include a loan laptop, "
    "and who handles the request on Friday evening?"
)

AGREEMENT_TEXT = """Fictional training sample AGR-002-2026B  /  1
EMBER ISLAND IT SERVICES
Premium IT support
agreement
Agreement ID   AGR-002-2026B
Support plan   Premium
Valid until (inclusive)   2027-09-30
Loan laptop coverage
One loan laptop is included for an eligible failed company laptop. The technician
must confirm inventory.
After-hours handling
The duty technician handles urgent laptop failures."""


# --- Chunking -------------------------------------------------------------------------
def test_split_guide_by_heading_and_strip_markdown():
    md = "# Loan device policy\n\n## Pickup\nThe pickup point is **Office B**.\n\n## After hours\nFollow the [procedure](/guides/GUIDE-103).\n"
    assert split_guide(md, "Loan device policy") == [
        Section("Pickup", "The pickup point is Office B."),
        Section("After hours", "Follow the procedure."),
    ]


def test_split_guide_text_before_first_heading_uses_title():
    assert split_guide("# T\n\nIntro text.\n\n## A\nBody.", "T") == [Section("T", "Intro text."), Section("A", "Body.")]


def test_split_agreement_metadata_and_sections():
    sections = split_agreement(AGREEMENT_TEXT)
    assert [s.heading for s in sections] == ["Agreement details", "Loan laptop coverage", "After-hours handling"]
    assert "Support plan: Premium" in sections[0].text
    assert "Valid until (inclusive): 2027-09-30" in sections[0].text
    # hard-wrapped PDF lines are joined into one paragraph
    assert sections[1].text == (
        "One loan laptop is included for an eligible failed company laptop. "
        "The technician must confirm inventory."
    )


def test_extract_identifiers():
    ids = extract_identifiers("lt-1042 and LT-1042 of CUST-002, see HD-218")
    assert ids == {"device": ["LT-1042"], "customer": ["CUST-002"], "ticket": ["HD-218"]}


# --- Retrieval over the sample data ------------------------------------------------------
def _ask(client, question, on=DEMO_DAY):
    r = client.post("/api/ask/sources", json={"question": question, "on": on})
    assert r.status_code == 200
    return r.json()


def _sources(result):
    return {(p["source_type"], p["source_id"], p["section"]) for p in result["passages"]}


def test_lt_1042_scenario_finds_all_sources(client):
    result = _ask(client, LT_1042_QUESTION)
    sources = _sources(result)
    # exact lookups: the laptop, its customer and previous incident HD-218
    assert ("device", "LT-1042", None) in sources
    assert ("customer", "CUST-002", None) in sources
    assert ("ticket", "HD-218", None) in sources
    # the agreement IN FORCE (Premium B, not the expired Business A) and its loan + after-hours sections
    assert ("agreement", "AGR-002-2026B", "Loan laptop coverage") in sources
    assert ("agreement", "AGR-002-2026B", "After-hours handling") in sources
    assert not any(p["source_id"] == "AGR-002-2026A" for p in result["passages"])
    # the published loan guide (v2.0, Office B), never the draft v3.0 (Office C)
    guides = [p for p in result["passages"] if p["source_type"] == "guide"]
    assert any(p["source_id"] == "GUIDE-101" and "(v2.0)" in p["title"] for p in guides)
    assert not any("Office C" in p["text"] for p in result["passages"])
    # citation numbers 1..n and URLs the client can open
    assert [p["ref"] for p in result["passages"]] == list(range(1, len(result["passages"]) + 1))
    assert any(p["url"] == "/api/agreements/AGR-002-2026B/pdf" for p in result["passages"])


def test_historical_question_uses_version_in_force(client):
    result = _ask(client, "Where is the loan laptop pickup point?", on="2026-11-12")
    top = result["passages"][0]
    assert (top["source_id"], top["section"]) == ("GUIDE-101", "Pickup and return")
    assert "Office A" in top["text"]


def test_customer_agreement_without_loan_entitlement(client):
    result = _ask(client, "Can CUST-001 get a loan laptop?")
    loan = [p for p in result["passages"] if p["section"] == "Loan laptop coverage"]
    assert [p["source_id"] for p in loan] == ["AGR-001-2026"]
    assert "no loan entitlement" in loan[0]["text"]


def test_question_the_data_cannot_answer(client):
    result = _ask(client, "What is the weather like?")
    assert result["passages"] == []


def test_unknown_identifier_is_reported(client):
    result = _ask(client, "Status of LT-9999?")
    assert result["not_found"] == ["LT-9999"]
    assert not any(p["source_type"] == "device" for p in result["passages"])


def test_validation(client):
    assert client.post("/api/ask/sources", json={"question": "x"}).status_code == 422
