# BACKEND/app/graph/nodes/reranker_node.py

from BACKEND.app.graph.state import ManufacturingState
from BACKEND.app.retrieval.reranker import rerank_documents


# ============================================================
# CONFIGURATION
# ============================================================

FINAL_TOP_K = 3


# ============================================================
# RERANKER NODE
# ============================================================

def reranker_node(
    state: ManufacturingState,
) -> ManufacturingState:
    """
    LangGraph node responsible for reranking the documents
    retrieved by the hybrid retrieval stage.

    This node delegates to the shared reranking implementation
    in BACKEND.app.retrieval.reranker (rerank_documents), which:

        1. Deduplicates candidates by chunk identity.
        2. Scores every (query, document) pair with the
           CrossEncoder.
        3. Attaches BOTH "reranker_score" and "reranker_model"
           to each document's metadata.
        4. Enforces supplier diversity in the final Top-K, so
           one supplier's chunks can't crowd out other
           eligible suppliers' evidence.

    Note:

        This node is only reached when
        constraint_checker_node found at least one eligible
        supplier (see route_after_constraint_checker in
        graph/_graph.py). Zero-eligible-supplier queries are
        routed directly to answer_generation and never reach
        this node, so the empty-retrieved-documents case below
        should not occur in normal operation. It is kept as a
        defensive guard.
    """

    query = state.get("query")

    if not query or not query.strip():
        raise ValueError(
            "User query is missing from graph state."
        )

    retrieved_documents = state.get(
        "retrieved_documents",
        [],
    )

    if not retrieved_documents:
        raise ValueError(
            "No retrieved documents available for reranking."
        )

    reranked_documents = rerank_documents(
        query=query,
        documents=retrieved_documents,
        top_k=FINAL_TOP_K,
        unique_suppliers=True,
    )

    return {
        **state,

        "reranked_documents":
            reranked_documents,
    }