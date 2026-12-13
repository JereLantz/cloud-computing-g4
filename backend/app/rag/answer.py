"""Build an answer for POST /api/ask WITHOUT a language model ("extractive answer").

The retrieval step (retrieval.py) already finds the right passages. Instead of
asking a language model to write a new text, we compose the answer from:

1. Facts from the records, written from structured database fields:
   who owns the laptop, which agreement is in force, the newest ticket.
2. The best matching sentences, copied word for word from the agreement and
   guide passages and ranked with PostgreSQL full-text search.

Every line cites its sources ([1], [2], ...). Because nothing is generated, the
answer can never contain a statement that is not in the company's own data.
If nothing relevant is found, the answer says so (insufficient_evidence).

Why not a language model: our containers have 512 MB RAM and 1 CPU, which is
not enough to run one (see docs/decisions.md, ADR-012). A model can be added
later on top of the same retrieval.
"""

import re
from datetime import date

from psycopg import Connection

from .. import repository as repo
from .retrieval import retrieve

MAX_EXTRACTED_SENTENCES = 3    # sentences from guides
MAX_SENTENCES_PER_PASSAGE = 2  # sentences from each agreement section
MIN_GUIDE_OVERLAP = 2          # a guide sentence must share this many words with the question
NO_EVIDENCE = "The available data does not answer this question."

# split after . ! ? when the next sentence starts with a capital letter or a digit
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_END.split(text) if s.strip()]


def _find_ref(passages: list[dict], source_type: str, source_id: str, section: str | None = None) -> int | None:
    for p in passages:
        if p["source_type"] == source_type and p["source_id"] == source_id and (section is None or p["section"] == section):
            return p["ref"]
    return None


def _fact_lines(conn: Connection, retrieved: dict, on: date) -> list[dict]:
    """Facts about the laptops, tickets and customers named in the question."""
    passages = retrieved["passages"]
    ids = retrieved["identifiers"]
    lines: list[dict] = []
    described_customers: set[str] = set()

    def describe_customer(customer: dict, prefix: str, refs: list[int | None]) -> None:
        """'<prefix> West Quay Accounting (CUST-002). Agreement in force: Premium IT support (...)'."""
        agreements = repo.agreements_of_customer(conn, customer["customer_id"], on, only_current=True)
        text = f"{prefix} {customer['organisation_name']} ({customer['customer_id']})."
        refs = list(refs) + [_find_ref(passages, "customer", customer["customer_id"])]
        if agreements:
            names = ", ".join(
                f"{a['title']} ({a['agreement_id']}, valid until {a['valid_until'].isoformat()})" for a in agreements
            )
            text += f" Agreement in force on {on.isoformat()}: {names}."
            refs += [_find_ref(passages, "agreement", a["agreement_id"], "Agreement details") for a in agreements]
        else:
            text += f" No agreement is in force on {on.isoformat()}."
        lines.append({"text": text, "refs": refs})
        described_customers.add(customer["customer_id"])

    for device_id in ids["device"]:
        device = repo.get_device(conn, device_id)
        if device is None:
            continue
        customer = repo.get_customer(conn, device["customer_id"])
        describe_customer(
            customer,
            f"{device['device_id']} ({device['manufacturer']} {device['model']}, status {device['status']}) belongs to",
            [_find_ref(passages, "device", device["device_id"])],
        )
        tickets = repo.search_tickets(conn, customer_id=None, device_id=device["device_id"], status=None)
        if tickets:
            t = tickets[0]  # newest first
            lines.append({
                "text": f"Latest ticket for {device['device_id']}: {t['ticket_id']} ({t['status']}, "
                        f"{t['opened_at'].date().isoformat()}): {t['title']}.",
                "refs": [_find_ref(passages, "ticket", t["ticket_id"])],
            })

    for ticket_id in ids["ticket"]:
        t = repo.get_ticket(conn, ticket_id)
        if t is None:
            continue
        resolution = f" Resolution: {t['resolution']}" if t["resolution"] else " Not resolved yet."
        lines.append({
            "text": f"Ticket {t['ticket_id']} ({t['status']}): {t['title']}.{resolution}",
            "refs": [_find_ref(passages, "ticket", t["ticket_id"])],
        })
        if t["customer_id"] not in described_customers:
            describe_customer(repo.get_customer(conn, t["customer_id"]), "The ticket belongs to", [])

    for customer_id in ids["customer"]:
        customer = repo.get_customer(conn, customer_id)
        if customer is not None and customer["customer_id"] not in described_customers:
            describe_customer(customer, "Customer", [])

    for missing in retrieved["not_found"]:
        lines.append({"text": f"No record with the ID {missing} was found.", "refs": []})
    return lines


def _extracted_lines(conn: Connection, question: str, passages: list[dict]) -> list[dict]:
    """Sentences copied word for word from the agreement and guide passages.

    Score of a sentence = how many different words of the question it contains
    (after stemming, without stop words). Simple and easy to explain:
    - Agreement in force: it decides what the customer is entitled to, so from every
      agreement section the retrieval found, the best MAX_SENTENCES_PER_PASSAGE sentences
      that share at least one word with the question are used.
    - Guides: only sentences that share at least MIN_GUIDE_OVERLAP words with the question
      (so one common word like "status" is not enough), best first, at most
      MAX_EXTRACTED_SENTENCES in total.
    """
    candidates: list[tuple[str, dict]] = []
    for p in passages:
        if p["source_type"] in ("agreement", "guide") and p["section"] != "Agreement details":
            for sentence in split_sentences(p["text"]):
                candidates.append((sentence, p))
    if not candidates:
        return []

    question_words, *sentence_words = repo.lexemes(conn, [question] + [s for s, _ in candidates])
    min_guide_overlap = min(MIN_GUIDE_OVERLAP, len(question_words))
    scored = [
        (len(question_words & words), order, sentence, p)
        for order, ((sentence, p), words) in enumerate(zip(candidates, sentence_words))
    ]

    def best_first(items):
        return sorted(items, key=lambda item: (-item[0], item[1]))  # most shared words, then retrieval order

    lines, seen = [], set()

    # 1. agreement sections, in retrieval order, best sentences of each section
    for p in [p for p in passages if p["source_type"] == "agreement" and p["section"] != "Agreement details"]:
        picked = best_first(item for item in scored if item[3] is p and item[0] >= 1)[:MAX_SENTENCES_PER_PASSAGE]
        for _, _, sentence, _ in sorted(picked, key=lambda item: item[1]):  # keep the agreement's own order
            if sentence not in seen:
                seen.add(sentence)
                lines.append({"text": sentence, "refs": [p["ref"]]})

    # 2. guide sentences that clearly match the question
    guide_lines = 0
    for overlap, _, sentence, p in best_first(item for item in scored if item[3]["source_type"] == "guide"):
        if overlap < min_guide_overlap or guide_lines == MAX_EXTRACTED_SENTENCES:
            break
        if sentence not in seen:
            seen.add(sentence)
            lines.append({"text": sentence, "refs": [p["ref"]]})
            guide_lines += 1
    return lines


def answer_question(conn: Connection, question: str, on: date) -> dict:
    retrieved = retrieve(conn, question, on)
    passages = retrieved["passages"]
    lines = _fact_lines(conn, retrieved, on) + _extracted_lines(conn, question, passages)

    # Keep only the sources that are actually cited and renumber them 1..n in order of use,
    # so the client can show "[1] Premium IT support agreement" like in the UI mockup.
    by_ref = {p["ref"]: p for p in passages}
    new_number: dict[int, int] = {}
    sources: list[dict] = []
    for line in lines:
        refs = []
        for old in line["refs"]:
            if old is None or old not in by_ref:
                continue
            if old not in new_number:
                new_number[old] = len(sources) + 1
                sources.append({**by_ref[old], "ref": new_number[old]})
            if new_number[old] not in refs:
                refs.append(new_number[old])
        line["refs"] = refs

    insufficient = not sources
    if insufficient:
        lines.append({"text": NO_EVIDENCE, "refs": []})

    def render(line: dict) -> str:
        cites = "".join(f"[{r}]" for r in line["refs"])
        return f"{line['text']} {cites}".rstrip()

    return {
        "question": question,
        "on": on,
        "mode": "extractive",
        "answer": "\n".join(render(line) for line in lines),
        "sentences": lines,
        "sources": sources,
        "insufficient_evidence": insufficient,
        "not_found": retrieved["not_found"],
    }
