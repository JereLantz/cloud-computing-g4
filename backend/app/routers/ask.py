from fastapi import APIRouter, Depends
from psycopg import Connection

from ..config import today
from ..db import get_conn
from ..rag.retrieval import retrieve
from ..schemas import AskRequest, RetrievalResult

router = APIRouter(prefix="/api/ask", tags=["Ask (RAG)"])


@router.post("/sources", response_model=RetrievalResult, summary="Find the sources for a question")
def ask_sources(body: AskRequest, conn: Connection = Depends(get_conn)):
    """The **retrieval** step of the Ask feature, without a language model.

    Returns the passages an answer must be based on: facts about the laptops, tickets and
    customers named in the question, the matching sections of the agreements in force,
    and the best matching sections of the published guides in force. Each passage has a
    citation number and a URL.

    `POST /api/ask` (planned) will send exactly these passages to a language model.
    This endpoint lets us test and show the retrieval on its own, and check
    "which passages were retrieved" when an answer is wrong.
    """
    return retrieve(conn, body.question, body.on or today())
