# BACKEND/app/graph/nodes/hybrid_retrieval_node.py

from BACKEND.app.graph.state import ManufacturingState
from BACKEND.app.retrieval.hybrid_search import hybrid_search


# ============================================================
# HYBRID RETRIEVAL NODE
# ============================================================

def hybrid_retrieval_node(
    state: ManufacturingState,
) -> ManufacturingState:
    """
    LangGraph node responsible for retrieving relevant
    supplier evidence using hybrid retrieval.

    The actual retrieval logic lives in:

        BACKEND.app.retrieval.hybrid_search

    This node only:

        1. Reads the user query from graph state.
        2. Reads eligible supplier IDs from graph state.
        3. Calls hybrid_search().
        4. Stores retrieved documents in graph state.

    Retrieval pipeline:

        User Query
             |
             +------------------+
             |                  |
             v                  v
           BM25             Pinecone
             |                  |
             +--------+---------+
                      |
                      v
                 Deduplication
                      |
                      v
             Retrieved Documents
                      |
                      v
                 Reranker Node


    Important:

        Only suppliers that passed the hard business
        constraints should be used for evidence retrieval.

    Example:

        eligible_supplier_ids:

            [
                "SUP001",
                "SUP004",
                "SUP005"
            ]

        The retrieval layer should retrieve evidence
        only for these suppliers.

    This node does NOT:

        - call the LLM
        - parse requirements
        - validate requirements
        - check supplier constraints
        - rank suppliers
        - rerank documents
        - generate the final answer
    """

    # ========================================================
    # 1. GET USER QUERY FROM STATE
    # ========================================================

    query = state.get("query")

    if not query or not query.strip():
        raise ValueError(
            "User query is missing from graph state."
        )

    # ========================================================
    # 2. GET ELIGIBLE SUPPLIER IDS
    # ========================================================

    eligible_supplier_ids = state.get(
        "eligible_supplier_ids"
    )

    if eligible_supplier_ids is None:
        raise ValueError(
            "Eligible supplier IDs are missing "
            "from graph state."
        )

    # ========================================================
    # 3. SAFETY CHECK
    # ========================================================

    if not eligible_supplier_ids:
        return {
            **state,

            "retrieved_documents": [],
        }

    # ========================================================
    # 4. HYBRID RETRIEVAL
    # ========================================================

    retrieved_documents = hybrid_search(
        query=query,
        eligible_supplier_ids=eligible_supplier_ids,
    )

    # ========================================================
    # 5. STORE RETRIEVED DOCUMENTS IN STATE
    # ========================================================

    return {
        **state,

        "retrieved_documents":
            retrieved_documents,
    }