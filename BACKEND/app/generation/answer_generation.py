# BACKEND/app/generation/answer_generation.py

"""
Answer Generation Layer
=======================

AI Manufacturing Decision Copilot

This module supports TWO execution modes.

------------------------------------------------------------
MODE 1: STANDALONE
------------------------------------------------------------

answer_query(
    query="Which suppliers have ISO certification?"
)

Pipeline:

    User Query
        |
        v
    Hybrid Search
    BM25 + Pinecone
        |
        v
    Cross-Encoder Reranking
        |
        v
    Groq LLM
        |
        v
    Grounded Answer


------------------------------------------------------------
MODE 2: ORCHESTRATOR
------------------------------------------------------------

answer_query(
    query=query,
    documents=reranked_documents,
)

Pipeline:

    User Query
        |
        v
    Orchestrator
        |
        v
    Hybrid Retrieval
        |
        v
    Cross-Encoder Reranking
        |
        v
    THIS MODULE
        |
        v
    Groq LLM
        |
        v
    Grounded Answer


IMPORTANT ARCHITECTURE RULE:

When `documents` are supplied, this module MUST NOT perform
retrieval or reranking again.

The decision orchestrator owns:

    1. Retrieval
    2. Reranking

This module owns:

    3. Evidence context construction
    4. Prompt construction
    5. Groq answer generation
    6. Source metadata construction

The deterministic supplier decision engine is completely
independent from this module.
"""

from typing import Any, Dict, List, Optional

from langchain_core.documents import Document


# ============================================================
# RETRIEVAL
#
# Used ONLY in standalone mode.
# The decision orchestrator does not use these imports through
# this module when documents are already supplied.
# ============================================================

from BACKEND.app.retrieval.hybrid_search import hybrid_search
from BACKEND.app.retrieval.reranker import rerank_documents


# ============================================================
# GROQ LLM
# ============================================================

from BACKEND.app.llm.llm_model import get_groq_llm


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_BM25_TOP_K = 5

DEFAULT_PINECONE_TOP_K = 5

DEFAULT_RERANK_TOP_K = 3


# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are an AI Manufacturing Decision Copilot.

Your job is to answer manufacturing, sourcing, procurement,
supplier, quality, certification, quotation, and supply-risk
questions using ONLY the evidence provided in the context.

STRICT RULES:

1. NEVER invent supplier information.

2. NEVER invent:
   - defect rates
   - certification status
   - prices
   - lead times
   - capacities
   - quantities
   - quality metrics
   - risk levels
   - supplier names
   - supplier IDs

3. If the requested information is NOT present in the evidence,
   explicitly say that the evidence does not provide that
   information.

4. If a supplier has missing certification evidence, clearly
   state that certification is missing or cannot be verified.

5. If a supplier has valid ISO certification according to the
   supplied synthetic evidence, report it as:

   "ISO 9001 valid in the supplied synthetic evidence."

6. The documents used in this project are synthetic hackathon
   prototype evidence.

   Do not present them as verified real-world company information.

7. Distinguish between:

   - confirmed evidence
   - missing evidence
   - conflicting evidence

8. When comparing suppliers, use only facts explicitly available
   in the supplied context.

9. If the user's question asks for multiple criteria, evaluate
   each criterion separately.

10. If one criterion cannot be evaluated because evidence is
    missing, say so.

11. Do not use outside knowledge.

12. Do not assume that:

    "good quality"

    "consistent quality"

    "reliable supplier"

    or similar wording

    means a specific numerical defect rate.

13. Keep the answer concise but useful.

14. Prefer a structured response.

15. Do NOT make supplier qualification decisions that are not
    explicitly supported by deterministic business rules.

16. If the evidence only establishes certification but does not
    establish defect rate, say that the defect-rate criterion
    cannot be evaluated.

17. If the evidence only establishes defect rate but does not
    establish certification, say that certification cannot be
    verified.

18. Never combine information from unrelated suppliers.

19. Always associate each piece of evidence with the correct
    supplier.

20. Never claim that a supplier satisfies multiple criteria unless
    the supplied evidence explicitly supports all of them.

For supplier questions, use this structure when appropriate:

### Supplier

- Supplier ID
- ISO certification status
- Defect-rate evidence
- Other relevant evidence
- Evidence-based assessment

At the end, include:

### Evidence limitation

when important information is missing.

Remember:

The retrieved evidence is synthetic hackathon evidence and must
not be represented as verified real-world supplier information.
"""


# ============================================================
# DOCUMENT CLEANING
# ============================================================

def _clean_document_text(
    document: Document,
) -> str:
    """
    Extract and clean document text.
    """

    if document is None:
        return ""

    text = document.page_content or ""

    return text.strip()


# ============================================================
# FORMAT DOCUMENT FOR LLM
# ============================================================

def _format_document_for_context(
    document: Document,
    index: int,
) -> str:
    """
    Convert a LangChain Document into structured evidence text.
    """

    metadata = document.metadata or {}

    supplier_id = metadata.get(
        "supplier_id",
        "N/A",
    )

    supplier_name = metadata.get(
        "supplier_name",
        "N/A",
    )

    file_name = metadata.get(
        "file_name",
        metadata.get(
            "source",
            "N/A",
        ),
    )

    page = metadata.get(
        "page",
        metadata.get(
            "page_number",
            "N/A",
        ),
    )

    chunk_id = metadata.get(
        "chunk_id",
        "N/A",
    )

    reranker_score = metadata.get(
        "reranker_score",
        "N/A",
    )

    reranker_model = metadata.get(
        "reranker_model",
        "N/A",
    )

    text = _clean_document_text(
        document
    )

    return f"""
============================================================
EVIDENCE {index}
============================================================

Supplier ID:
{supplier_id}

Supplier Name:
{supplier_name}

File:
{file_name}

Page:
{page}

Chunk ID:
{chunk_id}

Reranker Score:
{reranker_score}

Reranker Model:
{reranker_model}

Evidence Text:
{text}

============================================================
END EVIDENCE {index}
============================================================
""".strip()


# ============================================================
# BUILD CONTEXT
# ============================================================

def _build_context(
    documents: List[Document],
) -> str:
    """
    Build the complete evidence context for the LLM.
    """

    if not documents:

        return (
            "NO RETRIEVED EVIDENCE WAS FOUND."
        )

    context_parts: List[str] = []

    for index, document in enumerate(
        documents,
        start=1,
    ):

        formatted_document = (
            _format_document_for_context(
                document=document,
                index=index,
            )
        )

        context_parts.append(
            formatted_document
        )

    return "\n\n".join(
        context_parts
    )


# ============================================================
# BUILD USER PROMPT
# ============================================================

def _build_user_prompt(
    query: str,
    context: str,
) -> str:
    """
    Build the final prompt sent to Groq.
    """

    return f"""
USER QUERY
============================================================

{query}


RETRIEVED EVIDENCE
============================================================

{context}


TASK
============================================================

Answer the user's query using ONLY the retrieved evidence.

IMPORTANT:

- Do not use outside knowledge.
- Do not invent missing values.
- Do not invent supplier names or IDs.
- Do not invent certification status.
- Do not invent defect rates.
- Do not infer a numerical defect rate from qualitative wording.
- Clearly identify missing evidence.
- Clearly identify conflicting evidence.
- Clearly distinguish synthetic evidence from verified
  real-world information.
- Never combine facts belonging to different suppliers.
- Evaluate every requested criterion separately.
- If the evidence is insufficient to answer completely,
  explain exactly what is missing.

If the user asks for suppliers satisfying multiple criteria,
only identify a supplier as satisfying the criteria when the
retrieved evidence explicitly supports all requested criteria.

Provide a concise, evidence-grounded answer.
""".strip()


# ============================================================
# EXTRACT LLM TEXT
# ============================================================

def _extract_llm_text(
    response: Any,
) -> str:
    """
    Extract text from a LangChain LLM response.
    """

    if response is None:
        return ""

    # --------------------------------------------------------
    # Standard LangChain AIMessage
    # --------------------------------------------------------

    if hasattr(
        response,
        "content",
    ):

        content = response.content

        if isinstance(
            content,
            str,
        ):

            return content.strip()

        if isinstance(
            content,
            list,
        ):

            text_parts: List[str] = []

            for item in content:

                if isinstance(
                    item,
                    str,
                ):

                    text_parts.append(
                        item
                    )

                elif isinstance(
                    item,
                    dict,
                ):

                    text = item.get(
                        "text"
                    )

                    if text:

                        text_parts.append(
                            str(text)
                        )

            return "\n".join(
                text_parts
            ).strip()

    # --------------------------------------------------------
    # Fallback
    # --------------------------------------------------------

    return str(
        response
    ).strip()


# ============================================================
# BUILD SOURCE INFORMATION
# ============================================================

def _build_sources(
    documents: List[Document],
) -> List[Dict[str, Any]]:
    """
    Build structured source information for the API/frontend.

    Sources are created ONLY from the documents actually used
    to generate the answer.
    """

    sources: List[Dict[str, Any]] = []

    for index, document in enumerate(
        documents,
        start=1,
    ):

        metadata = (
            document.metadata or {}
        )

        source = {
            "rank": index,

            "supplier_id": metadata.get(
                "supplier_id",
                "N/A",
            ),

            "supplier_name": metadata.get(
                "supplier_name",
                "N/A",
            ),

            "file_name": metadata.get(
                "file_name",
                metadata.get(
                    "source",
                    "N/A",
                ),
            ),

            "page": metadata.get(
                "page",
                metadata.get(
                    "page_number",
                    "N/A",
                ),
            ),

            "chunk_id": metadata.get(
                "chunk_id",
                "N/A",
            ),

            "reranker_score": metadata.get(
                "reranker_score",
                None,
            ),

            "reranker_model": metadata.get(
                "reranker_model",
                None,
            ),
        }

        sources.append(
            source
        )

    return sources


# ============================================================
# ANSWER QUERY
# ============================================================

def answer_query(
    query: str,
    documents: Optional[
        List[Document]
    ] = None,
    bm25_top_k: int = DEFAULT_BM25_TOP_K,
    pinecone_top_k: int = DEFAULT_PINECONE_TOP_K,
    rerank_top_k: int = DEFAULT_RERANK_TOP_K,
) -> Dict[str, Any]:
    """
    Generate an evidence-grounded answer.

    There are two modes.

    --------------------------------------------------------
    MODE 1: ORCHESTRATOR MODE
    --------------------------------------------------------

    If `documents` is provided:

        answer_query(
            query=query,
            documents=reranked_documents,
        )

    Then:

        Retrieval = SKIPPED
        Reranking = SKIPPED

    The supplied documents are treated as the final evidence.

    --------------------------------------------------------
    MODE 2: STANDALONE MODE
    --------------------------------------------------------

    If `documents` is None:

        answer_query(
            query=query
        )

    Then this function performs:

        Hybrid Retrieval
            |
            v
        Cross-Encoder Reranking
            |
            v
        Evidence Context
            |
            v
        Groq
            |
            v
        Final Answer

    Returns:

        {
            "query": str,
            "answer": str,
            "sources": list,
            "retrieved_documents": int,
            "reranked_documents": int,
            "generation_mode": str
        }
    """

    # ========================================================
    # VALIDATION
    # ========================================================

    if not query or not query.strip():

        raise ValueError(
            "Query cannot be empty."
        )

    if bm25_top_k <= 0:

        raise ValueError(
            "bm25_top_k must be greater than 0."
        )

    if pinecone_top_k <= 0:

        raise ValueError(
            "pinecone_top_k must be greater than 0."
        )

    if rerank_top_k <= 0:

        raise ValueError(
            "rerank_top_k must be greater than 0."
        )

    query = query.strip()

    # ========================================================
    # DETERMINE EXECUTION MODE
    # ========================================================

    orchestrator_mode = (
        documents is not None
    )

    # ========================================================
    # HEADER
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "MANUFACTURING DECISION COPILOT"
    )

    print(
        "=" * 70
    )

    print(
        f"\nQuery: {query}"
    )

    # ========================================================
    # MODE 1
    # ORCHESTRATOR MODE
    # ========================================================

    if orchestrator_mode:

        print(
            "\nExecution Mode: ORCHESTRATOR"
        )

        print(
            "Retrieval: SKIPPED"
        )

        print(
            "Reranking: SKIPPED"
        )

        print(
            "Using documents supplied by "
            "decision_orchestrator.py."
        )

        reranked_documents = (
            documents or []
        )

        candidate_documents = (
            reranked_documents
        )

    # ========================================================
    # MODE 2
    # STANDALONE MODE
    # ========================================================

    else:

        print(
            "\nExecution Mode: STANDALONE"
        )

        print(
            "Retrieval and reranking will "
            "be performed by this module."
        )

        print(
            f"BM25 Top-K: {bm25_top_k}"
        )

        print(
            f"Pinecone Top-K: "
            f"{pinecone_top_k}"
        )

        print(
            f"Rerank Top-K: "
            f"{rerank_top_k}"
        )

        # ====================================================
        # STEP 1
        # HYBRID RETRIEVAL
        # ====================================================

        print(
            "\n" + "=" * 70
        )

        print(
            "## STEP 1: HYBRID RETRIEVAL"
        )

        print(
            "=" * 70
        )

        try:

            candidate_documents = hybrid_search(
                query=query,

                bm25_top_k=bm25_top_k,

                pinecone_top_k=pinecone_top_k,
            )

        except Exception as e:

            raise RuntimeError(
                "Hybrid retrieval failed: "
                f"{str(e)}"
            ) from e

        if candidate_documents is None:

            candidate_documents = []

        print(
            f"\nHybrid candidates: "
            f"{len(candidate_documents)}"
        )

        # ====================================================
        # STEP 2
        # CROSS ENCODER RERANKING
        # ====================================================

        print(
            "\n" + "=" * 70
        )

        print(
            "## STEP 2: CROSS-ENCODER RERANKING"
        )

        print(
            "=" * 70
        )

        if candidate_documents:

            try:

                reranked_documents = (
                    rerank_documents(
                        query=query,

                        documents=candidate_documents,

                        top_k=rerank_top_k,
                    )
                )

            except Exception as e:

                raise RuntimeError(
                    "Document reranking failed: "
                    f"{str(e)}"
                ) from e

        else:

            reranked_documents = []

            print(
                "\nNo candidate documents "
                "available for reranking."
            )

        if reranked_documents is None:

            reranked_documents = []

        print(
            f"\nReranked documents: "
            f"{len(reranked_documents)}"
        )

    # ========================================================
    # STEP 3
    # BUILD EVIDENCE CONTEXT
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "## STEP 3: BUILDING EVIDENCE CONTEXT"
    )

    print(
        "=" * 70
    )

    context = _build_context(
        documents=reranked_documents
    )

    print(
        f"\nEvidence documents: "
        f"{len(reranked_documents)}"
    )

    # ========================================================
    # STEP 4
    # LOAD GROQ LLM
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "## STEP 4: LOADING GROQ LLM"
    )

    print(
        "=" * 70
    )

    try:

        llm = get_groq_llm()

    except Exception as e:

        raise RuntimeError(
            "Failed to initialize Groq LLM: "
            f"{str(e)}"
        ) from e

    print(
        "\nGroq LLM loaded successfully."
    )

    # ========================================================
    # STEP 5
    # BUILD PROMPT
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "## STEP 5: BUILDING LLM PROMPT"
    )

    print(
        "=" * 70
    )

    user_prompt = _build_user_prompt(
        query=query,

        context=context,
    )

    print(
        "\nPrompt prepared successfully."
    )

    # ========================================================
    # STEP 6
    # GENERATE ANSWER
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "## STEP 6: GENERATING ANSWER"
    )

    print(
        "=" * 70
    )

    try:

        response = llm.invoke(
            [
                (
                    "system",
                    SYSTEM_PROMPT,
                ),
                (
                    "human",
                    user_prompt,
                ),
            ]
        )

    except Exception as e:

        raise RuntimeError(
            "Groq answer generation failed: "
            f"{str(e)}"
        ) from e

    answer = _extract_llm_text(
        response
    )

    if not answer:

        raise RuntimeError(
            "Groq returned an empty answer."
        )

    print(
        "\nAnswer generated successfully."
    )

    # ========================================================
    # STEP 7
    # BUILD SOURCES
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "## STEP 7: BUILDING SOURCE METADATA"
    )

    print(
        "=" * 70
    )

    sources = _build_sources(
        documents=reranked_documents
    )

    print(
        f"\nSources prepared: "
        f"{len(sources)}"
    )

    # ========================================================
    # FINAL RESULT
    # ========================================================

    result = {
        "query": query,

        "answer": answer,

        "sources": sources,

        "retrieved_documents": len(
            candidate_documents
        ),

        "reranked_documents": len(
            reranked_documents
        ),

        "generation_mode": (
            "orchestrator"
            if orchestrator_mode
            else "standalone"
        ),
    }

    # ========================================================
    # TERMINAL OUTPUT
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "FINAL GROUNDED ANSWER"
    )

    print(
        "=" * 70
    )

    print(
        f"\n{answer}"
    )

    print(
        "\n" + "=" * 70
    )

    print(
        "ANSWER GENERATION SUMMARY"
    )

    print(
        "=" * 70
    )

    print(
        f"\nQuery: {query}"
    )

    print(
        f"Execution mode: "
        f"{result['generation_mode']}"
    )

    print(
        f"Candidate documents: "
        f"{len(candidate_documents)}"
    )

    print(
        f"Reranked documents: "
        f"{len(reranked_documents)}"
    )

    print(
        f"Sources: "
        f"{len(sources)}"
    )

    print(
        "\n" + "=" * 70
    )

    return result


# ============================================================
# CONVENIENCE FUNCTION
# ============================================================

def generate_answer(
    query: str,
    bm25_top_k: int = DEFAULT_BM25_TOP_K,
    pinecone_top_k: int = DEFAULT_PINECONE_TOP_K,
    rerank_top_k: int = DEFAULT_RERANK_TOP_K,
) -> str:
    """
    Convenience function.

    This function uses standalone mode.
    """

    result = answer_query(
        query=query,

        bm25_top_k=bm25_top_k,

        pinecone_top_k=pinecone_top_k,

        rerank_top_k=rerank_top_k,
    )

    return result["answer"]


# ============================================================
# DEBUG / TEST
# ============================================================

if __name__ == "__main__":

    print(
        "\n" + "=" * 70
    )

    print(
        "MANUFACTURING ANSWER GENERATION TEST"
    )

    print(
        "=" * 70
    )

    # --------------------------------------------------------
    # Test query
    # --------------------------------------------------------

    test_query = (
        "Which suppliers have ISO certification "
        "and low defect rates?"
    )

    # --------------------------------------------------------
    # Execute standalone pipeline
    # --------------------------------------------------------

    result = answer_query(
        query=test_query,

        bm25_top_k=5,

        pinecone_top_k=5,

        rerank_top_k=3,
    )

    # --------------------------------------------------------
    # Print final structured result
    # --------------------------------------------------------

    print(
        "\n" + "=" * 70
    )

    print(
        "STRUCTURED RESULT"
    )

    print(
        "=" * 70
    )

    print(
        f"\nQuery:\n"
        f"{result['query']}"
    )

    print(
        f"\nExecution Mode:\n"
        f"{result['generation_mode']}"
    )

    print(
        f"\nAnswer:\n"
        f"{result['answer']}"
    )

    # --------------------------------------------------------
    # Sources
    # --------------------------------------------------------

    print(
        "\nSources:"
    )

    if not result["sources"]:

        print(
            "No sources available."
        )

    else:

        for source in result["sources"]:

            print(
                "\n"
                f"Rank: "
                f"{source['rank']}\n"

                f"Supplier ID: "
                f"{source['supplier_id']}\n"

                f"Supplier Name: "
                f"{source['supplier_name']}\n"

                f"File: "
                f"{source['file_name']}\n"

                f"Page: "
                f"{source['page']}\n"

                f"Chunk ID: "
                f"{source['chunk_id']}\n"

                f"Reranker Score: "
                f"{source['reranker_score']}\n"

                f"Reranker Model: "
                f"{source['reranker_model']}"
            )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print(
        "\n" + "=" * 70
    )

    print(
        "ANSWER GENERATION TEST COMPLETED"
    )

    print(
        "=" * 70
    )