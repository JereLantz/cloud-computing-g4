"""POST /api/ask: extractive answers (no language model) for the demo scenarios."""

from app.rag.answer import NO_EVIDENCE, split_sentences

DEMO_DAY = "2026-11-20"
LT_1042_QUESTION = (
    "Laptop LT-1042 will not start. Does the customer's agreement include a loan laptop, "
    "and who handles the request on Friday evening?"
)


def _ask(client, question, on=DEMO_DAY):
    r = client.post("/api/ask", json={"question": question, "on": on})
    assert r.status_code == 200
    return r.json()


def _check_citations(result):
    """Sources are numbered 1..n, every source is cited and every citation exists."""
    numbers = [s["ref"] for s in result["sources"]]
    assert numbers == list(range(1, len(numbers) + 1))
    cited = {ref for line in result["sentences"] for ref in line["refs"]}
    assert cited == set(numbers)


def _check_extractive(result):
    """Every sentence taken from an agreement or guide appears word for word in its source."""
    by_ref = {s["ref"]: s for s in result["sources"]}
    for line in result["sentences"]:
        for ref in line["refs"]:
            source = by_ref[ref]
            if source["source_type"] in ("agreement", "guide") and source["section"] != "Agreement details":
                assert line["text"] in source["text"]


def test_split_sentences():
    text = "Monday to Friday, 08:00-16:00. The Service Desk handles requests. Done!"
    assert split_sentences(text) == ["Monday to Friday, 08:00-16:00.", "The Service Desk handles requests.", "Done!"]


def test_lt_1042_scenario(client):
    result = _ask(client, LT_1042_QUESTION)
    answer = result["answer"]
    assert result["mode"] == "extractive"
    assert result["insufficient_evidence"] is False
    # facts: owner and the agreement in force (Premium, not the expired Business agreement)
    assert "West Quay Accounting (CUST-002)" in answer
    assert "AGR-002-2026B" in answer and "AGR-002-2026A" not in answer
    assert "HD-230" in answer
    # the agreement answers both questions: loan laptop and Friday evening
    assert "One loan laptop is included for an eligible failed company laptop." in answer
    assert "The duty technician handles urgent laptop failures reported outside staffed hours." in answer
    # never the unpublished draft
    assert "Office C" not in answer
    _check_citations(result)
    _check_extractive(result)


def test_historical_question(client):
    result = _ask(client, "Where is the loan laptop pickup point?", on="2026-11-12")
    assert "Office A" in result["answer"]
    assert "Office B" not in result["answer"]
    _check_citations(result)


def test_customer_without_loan_entitlement(client):
    result = _ask(client, "Can CUST-001 get a loan laptop?")
    assert "Standard support includes no loan entitlement." in result["answer"]
    assert "One loan laptop is included" not in result["answer"]  # that is the Premium agreement
    _check_citations(result)
    _check_extractive(result)


def test_ticket_without_device(client):
    result = _ask(client, "What happened in HD-210?")
    assert "Sign-in problem after a phone change" in result["answer"]
    assert "Harbour Room Events" in result["answer"]
    _check_citations(result)


def test_question_the_data_cannot_answer(client):
    result = _ask(client, "What is the weather like?")
    assert result["insufficient_evidence"] is True
    assert result["sources"] == []
    assert result["answer"] == NO_EVIDENCE


def test_unknown_identifier(client):
    result = _ask(client, "Status of LT-9999?")
    assert result["not_found"] == ["LT-9999"]
    assert result["insufficient_evidence"] is True
    assert "No record with the ID LT-9999 was found." in result["answer"]


def test_validation(client):
    assert client.post("/api/ask", json={"question": "x"}).status_code == 422
