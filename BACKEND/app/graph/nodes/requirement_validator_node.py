# BACKEND/app/graph/nodes/requirement_validator_node.py

from BACKEND.app.graph.state import ManufacturingState
from BACKEND.app.schema.requirement_parser_shema import Requirements
from BACKEND.app.decision.requirement_validator import validate_requirements


# ============================================================
# REQUIREMENT VALIDATOR NODE
# ============================================================

def requirement_validator_node(state: ManufacturingState) -> ManufacturingState:
    """
    LangGraph node responsible for validating whether the
    parsed requirements contain the mandatory information
    required for supplier selection.

    The actual validation logic lives in:

        BACKEND.app.decision.requirement_validator

    This node only:

        1. Reads parsed requirements from graph state.
        2. Reconstructs the Requirements object.
        3. Calls validate_requirements().
        4. Stores the validation result in graph state.

    Mandatory requirements:

        - product
        - required_quantity

    Optional requirements:

        - max_lead_time_days
        - iso_required
        - max_defect_rate_pct

    This node does NOT:

        - call the LLM
        - query PostgreSQL
        - check suppliers
        - check certifications
        - check quality history
        - check lead time against suppliers
        - determine supplier eligibility
        - retrieve PDF evidence
        - perform hybrid search
        - rerank documents
        - generate the final answer
    """

    # ========================================================
    # 1. READ PARSED REQUIREMENTS FROM STATE
    # ========================================================

    requirements = Requirements(
        product=state.get("product"),
        required_quantity=state.get("required_quantity"),
        max_lead_time_days=state.get("max_lead_time_days"),
        iso_required=state.get("iso_required"),
        max_defect_rate_pct=state.get("max_defect_rate_pct"),
    )

    # ========================================================
    # 2. CALL ACTUAL REQUIREMENT VALIDATOR
    # ========================================================

    validation_result = validate_requirements(
        requirements
    )

    # ========================================================
    # 3. EXTRACT VALIDATION RESULTS
    # ========================================================

    requirements_complete = validation_result[
        "is_complete"
    ]

    missing_requirements = validation_result[
        "missing_requirements"
    ]

    # ========================================================
    # 4. STORE VALIDATION RESULTS IN STATE
    # ========================================================

    return {
        **state,

        "requirements_complete":
            requirements_complete,

        "missing_requirements":
            missing_requirements,
    }

