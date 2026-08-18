# BACKEND/app/graph/nodes/answer_generation_node.py

"""
Answer Generation Node
======================

AI Manufacturing Decision Copilot

This LangGraph node connects ManufacturingState to the
answer-generation layer.

Responsibilities:

    1. Read the user query from ManufacturingState.
    2. Reconstruct the Requirements object from the state.
    3. Read deterministic eligible suppliers.
    4. Read deterministic rejected suppliers.
    5. Read final reranked PDF evidence.
    6. Generate the final grounded answer.
    7. Extract structured source metadata from reranked documents.
    8. Store final_answer and sources back into graph state.

This node DOES NOT:

    - parse requirements
    - validate requirements
    - check supplier constraints
    - query PostgreSQL
    - perform BM25 retrieval
    - perform Pinecone retrieval
    - perform hybrid search
    - rerank documents
    - make supplier qualification decisions
"""


from typing import Any, Dict, List

from langchain_core.documents import Document
from langchain_core.messages import AIMessage

from BACKEND.app.graph.state import ManufacturingState
from BACKEND.app.schema.requirement_parser_shema import Requirements

from BACKEND.app.generation.answer_generation import (
    generate_answer,
)


# ============================================================
# QUERY HELPER
# ============================================================

def _get_user_query(
    state: ManufacturingState,
) -> str:
    """
    Extract the user's query from ManufacturingState.

    Preferred source:
        state["query"]

    Fallback:
        state["messages"]
    """

    # --------------------------------------------------------
    # 1. Preferred source: state["query"]
    # --------------------------------------------------------

    query = state.get("query")

    if query:

        query = str(query).strip()

        if query:
            return query

    # --------------------------------------------------------
    # 2. Fallback: conversation messages
    # --------------------------------------------------------

    messages = state.get(
        "messages",
        [],
    )

    for message in reversed(messages):

        message_type = getattr(
            message,
            "type",
            None,
        )

        if message_type != "human":
            continue

        content = getattr(
            message,
            "content",
            None,
        )

        if content:

            content = str(
                content
            ).strip()

            if content:
                return content

    # --------------------------------------------------------
    # 3. Final fallback: latest message
    # --------------------------------------------------------

    if messages:

        content = getattr(
            messages[-1],
            "content",
            None,
        )

        if content:

            content = str(
                content
            ).strip()

            if content:
                return content

    return ""


# ============================================================
# REQUIREMENTS HELPER
# ============================================================

def _build_requirements(
    state: ManufacturingState,
) -> Requirements:
    """
    Reconstruct the Requirements object from the fields
    actually stored in ManufacturingState.

    ManufacturingState does NOT contain a separate
    'requirements' field.

    The actual fields are:

        product
        required_quantity
        max_lead_time_days
        iso_required
        max_defect_rate_pct

    This is consistent with the existing
    requirement_parser_node.py and
    requirement_validator_node.py.
    """

    return Requirements(

        product=state.get(
            "product"
        ),

        required_quantity=state.get(
            "required_quantity"
        ),

        max_lead_time_days=state.get(
            "max_lead_time_days"
        ),

        iso_required=state.get(
            "iso_required"
        ),

        max_defect_rate_pct=state.get(
            "max_defect_rate_pct"
        ),
    )


# ============================================================
# SOURCE EXTRACTION
# ============================================================

def _extract_sources(
    documents: List[Document],
) -> List[dict]:
    """
    Extract structured source metadata from the final
    reranked Document objects.

    The LLM does NOT generate this metadata.

    The metadata comes directly from the reranked
    LangChain Documents.

    Returned source structure:

        {
            "rank": 1,
            "supplier_id": "...",
            "supplier_name": "...",
            "file_name": "...",
            "page": ...,
            "chunk_id": "...",
            "retrieval_source": "...",
            "reranker_score": ...,
            "reranker_model": "...",
            "evidence": "..."
        }

    This information can later be consumed by Streamlit
    to display evidence and PDF/page references.
    """

    sources: List[dict] = []

    for rank, document in enumerate(
        documents,
        start=1,
    ):

        # ----------------------------------------------------
        # Safety check
        # ----------------------------------------------------

        if not isinstance(
            document,
            Document,
        ):
            continue

        metadata = dict(
            document.metadata or {}
        )

        evidence = (
            document.page_content
            if document.page_content
            else ""
        )

        source = {
            "rank": rank,

            "supplier_id": metadata.get(
                "supplier_id"
            ),

            "supplier_name": metadata.get(
                "supplier_name"
            ),

            "file_name": metadata.get(
                "file_name"
            ),

            "page": metadata.get(
                "page"
            ),

            "chunk_id": metadata.get(
                "chunk_id"
            ),

            "retrieval_source": metadata.get(
                "retrieval_source"
            ),

            "reranker_score": metadata.get(
                "reranker_score"
            ),

            "reranker_model": metadata.get(
                "reranker_model"
            ),

            "evidence": evidence,
        }

        sources.append(
            source
        )

    return sources


# ============================================================
# ANSWER GENERATION NODE
# ============================================================

def answer_generation_node(
    state: ManufacturingState,
) -> ManufacturingState:
    """
    Generate the final grounded supplier decision.

    Graph flow:

        Requirements
             ↓
        Constraint Checker
             ↓
        Eligible / Rejected Suppliers
             ↓
        Hybrid Retrieval
             ↓
        CrossEncoder Reranker
             ↓
        THIS NODE
             ↓
        Groq LLM
             ↓
        final_answer + sources

    The node returns a partial ManufacturingState update.
    """

    print(
        "\n" + "=" * 70
    )

    print(
        "ANSWER GENERATION NODE"
    )

    print(
        "=" * 70
    )

    # ========================================================
    # STEP 1
    # GET USER QUERY
    # ========================================================

    query = _get_user_query(
        state
    )

    if not query:

        raise ValueError(
            "Answer generation node could not find "
            "the user query in ManufacturingState."
        )

    print(
        f"\nQuery:\n{query}"
    )

    # ========================================================
    # STEP 2
    # RECONSTRUCT REQUIREMENTS
    # ========================================================

    requirements = _build_requirements(
        state
    )

    print(
        "\nRequirements reconstructed from ManufacturingState."
    )

    print(
        f"Product              : "
        f"{requirements.product}"
    )

    print(
        f"Required quantity    : "
        f"{requirements.required_quantity}"
    )

    print(
        f"Max lead time        : "
        f"{requirements.max_lead_time_days}"
    )

    print(
        f"ISO required         : "
        f"{requirements.iso_required}"
    )

    print(
        f"Max defect rate      : "
        f"{requirements.max_defect_rate_pct}"
    )

    # ========================================================
    # STEP 3
    # GET DETERMINISTIC SUPPLIER RESULTS
    # ========================================================

    eligible_suppliers = state.get(
        "eligible_suppliers",
        [],
    )

    rejected_suppliers = state.get(
        "rejected_suppliers",
        [],
    )

    print(
        f"\nEligible suppliers  : "
        f"{len(eligible_suppliers)}"
    )

    print(
        f"Rejected suppliers  : "
        f"{len(rejected_suppliers)}"
    )

    # ========================================================
    # STEP 4
    # GET RERANKED DOCUMENTS
    # ========================================================

    reranked_documents = state.get(
        "reranked_documents",
        [],
    )

    if reranked_documents is None:

        reranked_documents = []

    print(
        f"Reranked documents  : "
        f"{len(reranked_documents)}"
    )

    # ========================================================
    # STEP 5
    # DISPLAY RERANKED EVIDENCE
    # ========================================================

    print(
        "\n" + "-" * 70
    )

    print(
        "TOP RERANKED EVIDENCE"
    )

    print(
        "-" * 70
    )

    for rank, document in enumerate(
        reranked_documents,
        start=1,
    ):

        if not isinstance(
            document,
            Document,
        ):

            print(
                f"\nDocument {rank}: "
                f"Unexpected type "
                f"{type(document).__name__}"
            )

            continue

        metadata = (
            document.metadata or {}
        )

        print(
            f"\nDocument {rank}"
        )

        print(
            f"Supplier ID    : "
            f"{metadata.get('supplier_id', 'N/A')}"
        )

        print(
            f"Supplier Name  : "
            f"{metadata.get('supplier_name', 'N/A')}"
        )

        print(
            f"File           : "
            f"{metadata.get('file_name', 'N/A')}"
        )

        print(
            f"Page           : "
            f"{metadata.get('page', 'N/A')}"
        )

        print(
            f"Chunk ID        : "
            f"{metadata.get('chunk_id', 'N/A')}"
        )

        print(
            f"Reranker Score : "
            f"{metadata.get('reranker_score', 'N/A')}"
        )

        print(
            f"Retrieval      : "
            f"{metadata.get('retrieval_source', 'N/A')}"
        )

    # ========================================================
    # STEP 6
    # GENERATE FINAL ANSWER
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "GENERATING FINAL GROUNDED ANSWER"
    )

    print(
        "=" * 70
    )

    try:

        # ----------------------------------------------------
        # IMPORTANT
        #
        # generate_answer() accepts the complete
        # ManufacturingState.
        #
        # It internally builds:
        #
        #   query
        #   requirements
        #   eligible suppliers
        #   rejected suppliers
        #   reranked evidence
        #
        # and sends the grounded prompt to Groq.
        # ----------------------------------------------------

        answer = generate_answer(
            state
        )

    except Exception as exc:

        error_message = (
            "Answer generation failed: "
            f"{str(exc)}"
        )

        print(
            f"\nERROR: {error_message}"
        )

        return {
            "final_answer": None,
            "sources": [],
            "error": error_message,
        }

    # ========================================================
    # STEP 7
    # VALIDATE ANSWER
    # ========================================================

    if not answer:

        error_message = (
            "Answer generation returned an empty answer."
        )

        print(
            f"\nERROR: {error_message}"
        )

        return {
            "final_answer": None,
            "sources": [],
            "error": error_message,
        }

    answer = str(
        answer
    ).strip()

    if not answer:

        error_message = (
            "Answer generation returned an empty answer."
        )

        print(
            f"\nERROR: {error_message}"
        )

        return {
            "final_answer": None,
            "sources": [],
            "error": error_message,
        }

    # ========================================================
    # STEP 8
    # EXTRACT STRUCTURED SOURCES
    # ========================================================

    sources = _extract_sources(
        reranked_documents
    )

    # ========================================================
    # STEP 9
    # FINAL OUTPUT
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "FINAL ANSWER"
    )

    print(
        "=" * 70
    )

    print(
        f"\n{answer}"
    )

    print(
        "\n" + "-" * 70
    )

    print(
        "SOURCE SUMMARY"
    )

    print(
        "-" * 70
    )

    print(
        f"Eligible suppliers : "
        f"{len(eligible_suppliers)}"
    )

    print(
        f"Rejected suppliers : "
        f"{len(rejected_suppliers)}"
    )

    print(
        f"Reranked documents : "
        f"{len(reranked_documents)}"
    )

    print(
        f"Sources extracted  : "
        f"{len(sources)}"
    )

    for source in sources:

        print(
            f"\nSource {source['rank']}"
        )

        print(
            f"Supplier ID    : "
            f"{source.get('supplier_id', 'N/A')}"
        )

        print(
            f"Supplier Name  : "
            f"{source.get('supplier_name', 'N/A')}"
        )

        print(
            f"File           : "
            f"{source.get('file_name', 'N/A')}"
        )

        print(
            f"Page           : "
            f"{source.get('page', 'N/A')}"
        )

        print(
            f"Chunk ID        : "
            f"{source.get('chunk_id', 'N/A')}"
        )

        print(
            f"Reranker Score : "
            f"{source.get('reranker_score', 'N/A')}"
        )

    # ========================================================
    # STEP 10
    # RETURN MANUFACTURING STATE UPDATE
    # ========================================================

    return {
        "final_answer": answer,

        "sources": sources,

        "error": None,

        "messages": [
            AIMessage(
                content=answer
            )
        ],
    }


# # ============================================================
# # TEST
# # ============================================================

# if __name__ == "__main__":

#     print(
#         "\n" + "=" * 70
#     )

#     print(
#         "ANSWER GENERATION NODE TEST"
#     )

#     print(
#         "=" * 70
#     )

#     print(
#         """
# This node expects an already populated ManufacturingState.

# Expected state fields:

#     query
#     product
#     required_quantity
#     max_lead_time_days
#     iso_required
#     max_defect_rate_pct

#     requirements_complete
#     missing_requirements

#     eligible_suppliers
#     rejected_suppliers
#     eligible_supplier_ids

#     reranked_documents

# The node does not perform:

#     - requirement parsing
#     - requirement validation
#     - supplier constraint checking
#     - retrieval
#     - reranking

# Those operations must be completed by previous
# LangGraph nodes.
# """
#     )

#     print(
#         "\n" + "=" * 70
#     )
