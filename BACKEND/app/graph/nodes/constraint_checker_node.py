
# graph/
# ├── state.py
# ├── graph.py
# └── nodes/
#     ├── requirement_parser_node.py       ✅
#     ├── requirement_validator_node.py    ✅ next
#     ├── ask_user_node.py                 ✅
#     ├── constraint_checker_node.py
#     ├── hybrid_retrieval_node.py
#     ├── reranker_node.py
#     └── answer_generation_node.py


# BACKEND/app/graph/nodes/constraint_checker_node.py

from BACKEND.app.graph.state import ManufacturingState
from BACKEND.app.schema.requirement_parser_shema import Requirements
from BACKEND.app.decision.constraint_checker import check_supplier_constraints


# ============================================================
# CONSTRAINT CHECKER NODE
# ============================================================

def constraint_checker_node(state: ManufacturingState) -> ManufacturingState:
    """
    LangGraph node responsible for checking every supplier
    against the user's mandatory sourcing requirements.

    The actual supplier constraint logic lives in:

        BACKEND.app.decision.constraint_checker

    This node only:

        1. Reads parsed requirements from graph state.
        2. Reconstructs the Requirements object.
        3. Calls check_supplier_constraints().
        4. Stores eligible and rejected suppliers in graph state.
        5. Stores the IDs of eligible suppliers for retrieval.

    Mandatory requirements must already have been validated
    before this node is executed.

    Expected flow:

        requirement_parser_node
                    |
                    v
        requirement_validator_node
                    |
                    v
        constraint_checker_node
                    |
             ┌──────┴──────┐
             ↓             ↓
         ELIGIBLE       REJECTED
         SUPPLIERS      SUPPLIERS

    This node does NOT:

        - call the LLM
        - parse requirements
        - validate mandatory requirements
        - rank suppliers
        - retrieve PDF evidence
        - perform BM25 search
        - perform Pinecone search
        - rerank documents
        - generate the final answer
    """

    # ========================================================
    # 1. SAFETY CHECK
    # ========================================================

    product = state.get("product")
    required_quantity = state.get("required_quantity")

    if product is None:
        raise ValueError(
            "Product is missing from graph state."
        )

    if required_quantity is None:
        raise ValueError(
            "Required quantity is missing from graph state."
        )

    # ========================================================
    # 2. RECONSTRUCT REQUIREMENTS OBJECT
    # ========================================================

    requirements = Requirements(
        product=product,
        required_quantity=required_quantity,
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

    # ========================================================
    # 3. CALL ACTUAL CONSTRAINT CHECKER
    # ========================================================

    constraint_result = check_supplier_constraints(
        db=state["db"],
        requirements=requirements,
    )

    # ========================================================
    # 4. EXTRACT RESULTS
    # ========================================================

    eligible_suppliers = constraint_result[
        "eligible"
    ]

    rejected_suppliers = constraint_result[
        "rejected"
    ]

    # ========================================================
    # 5. EXTRACT ELIGIBLE SUPPLIER IDS
    # ========================================================

    eligible_supplier_ids = [
        supplier["supplier_id"]
        for supplier in eligible_suppliers
    ]

    # ========================================================
    # 6. STORE RESULTS IN GRAPH STATE
    # ========================================================

    return {
        **state,

        "eligible_suppliers":
            eligible_suppliers,

        "rejected_suppliers":
            rejected_suppliers,

        "eligible_supplier_ids":
            eligible_supplier_ids,
    }

