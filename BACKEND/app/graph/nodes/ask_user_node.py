# BACKEND/app/graph/nodes/ask_user_node.py
from BACKEND.app.graph.state import ManufacturingState

# ============================================================
# ASK USER NODE
# ============================================================

def ask_user_node(state: ManufacturingState) -> ManufacturingState:
    """
    LangGraph node responsible for asking the user to provide
    missing mandatory sourcing requirements.

    This node is reached when:

        requirement_validator_node
                    |
                    v
        requirements_complete = False
                    |
                    v
              ask_user_node

    The actual validation logic is already handled by:

        BACKEND.app.decision.requirement_validator

    This node only:

        1. Reads missing requirements from graph state.
        2. Builds a clarification message.
        3. Stores that message as the final/current response.

    This node does NOT:

        - call the LLM
        - parse requirements
        - validate requirements
        - query PostgreSQL
        - check suppliers
        - determine supplier eligibility
        - retrieve PDF evidence
        - perform hybrid search
        - rerank documents
        - select suppliers
    """

    # ========================================================
    # 1. GET MISSING REQUIREMENTS
    # ========================================================

    missing_requirements = state.get(
        "missing_requirements",
        [],
    )

    # ========================================================
    # 2. SAFETY CHECK
    # ========================================================

    if not missing_requirements:
        return {
            **state,
            "error": (
                "Requirements are incomplete, but no "
                "missing requirements were provided."
            ),
        }

    # ========================================================
    # 3. BUILD CLARIFICATION MESSAGE
    # ========================================================

    messages = []

    for requirement in missing_requirements:

        field = requirement.get("field")
        message = requirement.get("message")

        if message:
            messages.append(message)

    # ========================================================
    # 4. CREATE USER-FACING RESPONSE
    # ========================================================

    clarification_message = " ".join(messages)

    # ========================================================
    # 5. STORE RESPONSE IN STATE
    # ========================================================

    return {
        **state,
        "final_answer": clarification_message,
    }
