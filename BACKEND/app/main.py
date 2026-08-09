# BACKEND/main.py

"""
AI Manufacturing Decision Copilot
==================================

FastAPI application entry point.

Architecture:

    User Query
        |
        v
    FastAPI
        |
        v
    answer_generation.py
        |
        +--> Hybrid Search
        |      |
        |      +--> BM25
        |      |
        |      +--> Pinecone
        |
        +--> Cross Encoder Reranker
        |
        +--> Groq LLM
        |
        v
    Grounded Answer + Sources

The Streamlit frontend will communicate with:

    POST /api/query

Example request:

    {
        "query": "Which suppliers have ISO certification?"
    }
"""

from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ============================================================
# ANSWER GENERATION
# ============================================================

from BACKEND.app.generation.answer_generation import (
    answer_query,
)


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="AI Manufacturing Decision Copilot",
    description=(
        "Evidence-grounded manufacturing supplier analysis "
        "using Hybrid Retrieval, Cross-Encoder Reranking, "
        "and Groq LLM."
    ),
    version="1.0.0",
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# REQUEST MODEL
# ============================================================

class QueryRequest(BaseModel):
    """
    Request body for the manufacturing query endpoint.
    """

    query: str = Field(
        ...,
        min_length=1,
        description=(
            "Natural language manufacturing or supplier query."
        ),
        examples=[
            "Which suppliers have ISO certification and low defect rates?"
        ],
    )


# ============================================================
# RESPONSE MODEL
# ============================================================

class SourceResponse(BaseModel):
    """
    Evidence source returned to the frontend.
    """

    rank: int

    supplier_id: str

    supplier_name: str

    file_name: str

    page: Any = None

    chunk_id: str

    reranker_score: Any = None

    reranker_model: Any = None


class QueryResponse(BaseModel):
    """
    Structured API response.
    """

    query: str

    answer: str

    sources: List[Dict[str, Any]]

    retrieved_documents: int

    reranked_documents: int


# ============================================================
# ROOT ENDPOINT
# ============================================================

@app.get("/")
def root() -> Dict[str, Any]:
    """
    API root endpoint.
    """

    return {
        "name": "AI Manufacturing Decision Copilot",
        "status": "running",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get(
    "/api/health",
)
def health_check() -> Dict[str, str]:
    """
    Health check endpoint.

    Used by Streamlit or deployment platforms to verify
    that the API is running.
    """

    return {
        "status": "healthy",
        "service": "AI Manufacturing Decision Copilot",
    }


# ============================================================
# QUERY ENDPOINT
# ============================================================

@app.post(
    "/api/query",
    response_model=QueryResponse,
)
def query_manufacturing(
    request: QueryRequest,
) -> Dict[str, Any]:
    """
    Execute the complete manufacturing RAG pipeline.

    Pipeline:

        User Query
            |
            v
        Hybrid Search
            |
            +--> BM25
            |
            +--> Pinecone
            |
            v
        Cross-Encoder Reranker
            |
            v
        Groq Answer Generation
            |
            v
        Structured Response

    Request:

        {
            "query": "Which suppliers have ISO certification?"
        }

    Response:

        {
            "query": "...",
            "answer": "...",
            "sources": [...],
            "retrieved_documents": 10,
            "reranked_documents": 5
        }
    """

    # ========================================================
    # VALIDATION
    # ========================================================

    query = request.query.strip()

    if not query:

        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty.",
        )

    # ========================================================
    # EXECUTE RAG PIPELINE
    # ========================================================

    try:

        result = answer_query(
            query=query,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        print(
            "\n" + "=" * 70
        )

        print(
            "API QUERY ERROR"
        )

        print(
            "=" * 70
        )

        print(
            f"\nQuery: {query}"
        )

        print(
            f"Error: {str(exc)}"
        )

        print(
            "=" * 70
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to generate the manufacturing "
                "answer. Please check the backend logs."
            ),
        ) from exc

    # ========================================================
    # RETURN RESULT
    # ========================================================

    return {
        "query": result.get(
            "query",
            query,
        ),

        "answer": result.get(
            "answer",
            "",
        ),

        "sources": result.get(
            "sources",
            [],
        ),

        "retrieved_documents": result.get(
            "retrieved_documents",
            0,
        ),

        "reranked_documents": result.get(
            "reranked_documents",
            0,
        ),
    }


# ============================================================
# API INFORMATION
# ============================================================

@app.get(
    "/api/info",
)
def api_info() -> Dict[str, Any]:
    """
    Return information about the current architecture.
    """

    return {
        "project": "AI Manufacturing Decision Copilot",

        "architecture": [
            "FastAPI",
            "Hybrid Retrieval",
            "BM25",
            "Pinecone",
            "Cross-Encoder Reranking",
            "Groq LLM",
        ],

        "pipeline": [
            "User Query",
            "BM25 Retrieval",
            "Pinecone Retrieval",
            "Hybrid Search",
            "Cross-Encoder Reranking",
            "Evidence Context",
            "Groq Answer Generation",
            "Grounded Answer",
        ],

        "endpoints": {
            "root": "/",
            "health": "/api/health",
            "query": "/api/query",
            "info": "/api/info",
            "docs": "/docs",
        },
    }


# ============================================================
# LOCAL DEVELOPMENT
# ============================================================

if __name__ == "__main__":

    import uvicorn

    print(
        "\n" + "=" * 70
    )

    print(
        "AI MANUFACTURING DECISION COPILOT API"
    )

    print(
        "=" * 70
    )

    print(
        "\nStarting FastAPI server..."
    )

    print(
        "API: http://127.0.0.1:8000"
    )

    print(
        "Swagger: http://127.0.0.1:8000/docs"
    )

    print(
        "Health: http://127.0.0.1:8000/api/health"
    )

    print(
        "=" * 70
    )

   