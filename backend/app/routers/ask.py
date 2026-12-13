from fastapi import APIRouter, Depends
from psycopg import Connection

from ..config import today
from ..db import get_conn
from ..rag.answer import answer_question
from ..rag.retrieval import retrieve
from ..schemas import AskAnswer, AskRequest, RetrievalResult

router = APIRouter(prefix="/api/ask", tags=["Ask (RAG)"])


@router.post("", response_model=AskAnswer, summary="Ask a question, get an answer with sources")
def ask(body: AskRequest, conn: Connection = Depends(get_conn)):
    """Answers a technician's question from the company's own data, with citations.

    **Extractive mode (no language model):** the answer is built from
    1. facts from the database (owner of the laptop, agreement in force, newest ticket), and
    2. the best matching sentences copied word for word from the agreements and published guides.

    Every sentence cites its sources (`[1]`, `[2]`, …). `sources` lists only the cited
    sources, numbered in order of use. Nothing is generated, so the answer cannot contain
    statements that are not in the data. When nothing relevant is found,
    `insufficient_evidence` is true and the answer says so.
    """
    return answer_question(conn, body.question, body.on or today())


@router.post("/sources", response_model=RetrievalResult, summary="Find the sources for a question")
def ask_sources(body: AskRequest, conn: Connection = Depends(get_conn)):
    """The **retrieval** step of the Ask feature on its own.

    Returns every passage that was considered: facts about the laptops, tickets and
    customers named in the question, the matching sections of the agreements in force,
    and the best matching sections of the published guides in force.
    Useful to check "which passages were retrieved" when an answer looks wrong.
    """
    return retrieve(conn, body.question, body.on or today())
