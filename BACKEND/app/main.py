# BACKEND/main.py

"""
AI Manufacturing Decision Copilot
==================================

FastAPI application entry point.

Architecture:

    User Query (+ prior conversation turns)
        |
        v
    FastAPI (/api/query)
        |
        v
    manufacturing_graph (LangGraph)
        |
        +--> requirement_parser   (reads full conversation)
        +--> requirement_validator --> ask_user (if incomplete)
        +--> constraint_checker      (PostgreSQL, deterministic)
        +--> hybrid_retrieval        (BM25 + Pinecone)
        +--> reranker                (CrossEncoder)
        +--> answer_generation       (Groq LLM)
        |
        v
    Grounded Answer + Sources
"""

from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from BACKEND.app.database.connection import SessionLocal
from BACKEND.app.graph._graph import manufacturing_graph


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="AI Manufacturing Decision Copilot",
    description=(
        "Evidence-grounded manufacturing supplier analysis using "
        "a LangGraph pipeline: requirement parsing, deterministic "
        "constraint checking, Hybrid Retrieval (BM25 + Pinecone), "
        "Cross-Encoder Reranking, and Groq LLM generation."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# REQUEST / RESPONSE MODELS
# ============================================================

class ConversationTurn(BaseModel):
    """
    One prior turn in the conversation.

    role:
        "user"      -> the person asking questions
        "assistant" -> the Copilot's previous reply
                        (e.g. a clarification question from
                        ask_user_node)
    """

    role: str
    content: str


class QueryRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        description="Natural language manufacturing or supplier query.",
        examples=["Which suppliers have ISO certification and low defect rates?"],
    )

    conversation_history: List[ConversationTurn] = Field(
        default_factory=list,
        description=(
            "Prior turns in this conversation, oldest first. "
            "Needed so the requirement parser can combine "
            "information the user gave across multiple messages "
            "(e.g. after an ask_user clarification). Omit or "
            "leave empty for a fresh, single-turn query."
        ),
    )


class QueryResponse(BaseModel):
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    retrieved_documents: int
    reranked_documents: int
    requirements_complete: bool
    missing_requirements: List[dict] = []


# ============================================================
# CORE ORCHESTRATION
# ============================================================

def run_manufacturing_graph(
    query: str,
    conversation_history: List[ConversationTurn],
) -> Dict[str, Any]:
    """
    Build the initial ManufacturingState from the current
    query plus any prior conversation turns, run the compiled
    LangGraph, and shape the result for the API response.

    This is the ONLY place that opens/closes the DB session
    used by constraint_checker_node.
    """

    db = SessionLocal()

    try:
        # ----------------------------------------------------
        # BUILD MESSAGE HISTORY
        # ----------------------------------------------------
        #
        # requirement_parser_node reads every "human" message
        # in this list to combine information the user gave
        # across multiple turns (see graph/nodes/
        # requirement_parser_node.py). Assistant turns are
        # included too so the full exchange is preserved in
        # state["messages"], even though only human turns are
        # currently used for requirement extraction.
        #

        messages: List[BaseMessage] = []

        for turn in conversation_history:

            if turn.role == "user":
                messages.append(
                    HumanMessage(content=turn.content)
                )

            elif turn.role == "assistant":
                messages.append(
                    AIMessage(content=turn.content)
                )

        messages.append(
            HumanMessage(content=query)
        )

        initial_state = {
            "query": query,
            "messages": messages,
            "db": db,
        }

        final_state = manufacturing_graph.invoke(initial_state)

        answer = final_state.get("final_answer") or ""
        sources = final_state.get("sources", []) or []
        retrieved_documents = final_state.get("retrieved_documents", []) or []
        reranked_documents = final_state.get("reranked_documents", []) or []

        error = final_state.get("error")
        if error and not answer:
            raise RuntimeError(error)

        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "retrieved_documents": len(retrieved_documents),
            "reranked_documents": len(reranked_documents),
            "requirements_complete": final_state.get("requirements_complete", False),
            "missing_requirements": final_state.get("missing_requirements", []),
        }

    finally:
        db.close()


# ============================================================
# ROOT / HEALTH
# ============================================================

@app.get("/")
def root() -> Dict[str, Any]:
    return {
        "name": "AI Manufacturing Decision Copilot",
        "status": "running",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
def health_check() -> Dict[str, str]:
    return {
        "status": "healthy",
        "service": "AI Manufacturing Decision Copilot",
    }


# ============================================================
# QUERY ENDPOINT
# ============================================================

@app.post("/api/query", response_model=QueryResponse)
def query_manufacturing(request: QueryRequest) -> Dict[str, Any]:
    query = request.query.strip()

    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    try:
        result = run_manufacturing_graph(
            query,
            request.conversation_history,
        )

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    except Exception as exc:
        print("\n" + "=" * 70)
        print("API QUERY ERROR")
        print("=" * 70)
        print(f"\nQuery: {query}")
        print(f"Error: {str(exc)}")
        print("=" * 70)

        raise HTTPException(
            status_code=500,
            detail="Failed to generate the manufacturing answer. Please check the backend logs.",
        ) from exc

    return result


# ============================================================
# API INFORMATION
# ============================================================

@app.get("/api/info")
def api_info() -> Dict[str, Any]:
    return {
        "project": "AI Manufacturing Decision Copilot",
        "architecture": [
            "FastAPI",
            "LangGraph",
            "PostgreSQL (deterministic constraints)",
            "Hybrid Retrieval (BM25 + Pinecone)",
            "Cross-Encoder Reranking",
            "Groq LLM",
        ],
        "pipeline": [
            "requirement_parser (multi-turn aware)",
            "requirement_validator",
            "ask_user (if incomplete) / constraint_checker",
            "hybrid_retrieval",
            "reranker",
            "answer_generation",
        ],
        "endpoints": {
            "root": "/",
            "health": "/api/health",
            "query": "/api/query",
            "info": "/api/info",
            "docs": "/docs",
        },
    }


