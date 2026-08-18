# BACKEND/app/graph/nodes/requirement_parser_node.py

from typing import List

from langchain_core.messages import BaseMessage

from BACKEND.app.graph.state import ManufacturingState
from BACKEND.app.decision.requirement_parser import parse_requirements


# ============================================================
# CONVERSATION CONTEXT HELPER
# ============================================================

def _build_conversation_context(
    state: ManufacturingState,
) -> str:
    """
    Combine every human turn in the conversation into one
    block of text, so requirement extraction can see
    information the user provided across multiple messages.

    Example:

        Turn 1 (human): "Which supplier is best?"
        Turn 2 (human): "10,000 Sports Shoes"

        Combined text passed to the parser:

            "Which supplier is best?
             10,000 Sports Shoes"

    Without this, only the latest message would be parsed,
    and a query split across the ask_user clarification loop
    would lose everything the user said in earlier turns.

    Falls back to state["query"] alone if no message history
    is present (e.g. a single-turn request with no history).
    """

    messages: List[BaseMessage] = state.get(
        "messages",
        [],
    )

    human_turns = []

    for message in messages:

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

            content = str(content).strip()

            if content:
                human_turns.append(content)

    if human_turns:
        return "\n".join(human_turns)

    # --------------------------------------------------------
    # FALLBACK: no message history available
    # --------------------------------------------------------

    query = state.get("query")

    return str(query).strip() if query else ""


# ============================================================
# REQUIREMENT PARSER NODE
# ============================================================

def requirement_parser_node(state: ManufacturingState) -> ManufacturingState:
    """
    LangGraph node responsible for parsing the user's
    natural-language query into structured requirements.

    The actual requirement extraction logic lives in:

        BACKEND.app.decision.requirement_parser

    This node:

        1. Combines all human turns in state["messages"] into
           one block of conversation context (see
           _build_conversation_context above).
        2. Calls parse_requirements() on that combined context.
        3. Stores the extracted requirements back into state.

    Example (multi-turn):

        Turn 1:
            "Which supplier is best?"
            → requirements_complete = False
            → ask_user asks for product + quantity

        Turn 2:
            "10,000 Sports Shoes"
            → this node now sees BOTH turns combined
            → product = "Sports Shoes"
            → required_quantity = 10000

    This node does NOT:

        - validate mandatory requirements
        - check suppliers
        - query PostgreSQL
        - check certifications
        - check quality history
        - determine supplier eligibility
        - retrieve PDF evidence
        - perform hybrid search
        - rerank documents
        - generate the final answer
    """

    # ========================================================
    # 1. BUILD COMBINED CONVERSATION CONTEXT
    # ========================================================

    conversation_context = _build_conversation_context(
        state
    )

    if not conversation_context:
        raise ValueError(
            "User query is missing from graph state."
        )

    # ========================================================
    # 2. CALL ACTUAL REQUIREMENT PARSER
    # ========================================================

    requirements = parse_requirements(
        conversation_context
    )

    # ========================================================
    # 3. STORE PARSED REQUIREMENTS IN STATE
    # ========================================================

    return {
        **state,
        "product": requirements.product,
        "required_quantity": requirements.required_quantity,
        "max_lead_time_days": requirements.max_lead_time_days,
        "iso_required": requirements.iso_required,
        "max_defect_rate_pct": requirements.max_defect_rate_pct,
    }
