# BACKEND/app/generation/answer_generation.py

from typing import List, Dict, Any

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage

from BACKEND.app.graph.state import ManufacturingState
from BACKEND.app.prompt.answer_generation_prompt import SYSTEM_PROMPT
from BACKEND.app.llm.llm_model import get_groq_llm


# ============================================================
# CONTEXT BUILDING
# ============================================================

def build_llm_context(
    state: ManufacturingState,
) -> str:
    """
    Build the complete grounded context passed to the LLM.

    The context contains ONLY information already produced
    by previous graph stages:

        1. User query
        2. Parsed requirements
        3. Eligible suppliers
        4. Rejected suppliers
        5. Reranked evidence

    No database queries, retrieval, reranking, or business
    decisions are performed here.
    """

    query = state.get("query", "")

    product = state.get("product")
    required_quantity = state.get("required_quantity")
    max_lead_time_days = state.get("max_lead_time_days")
    iso_required = state.get("iso_required")
    max_defect_rate_pct = state.get(
        "max_defect_rate_pct"
    )

    eligible_suppliers = state.get(
        "eligible_suppliers",
        [],
    )

    rejected_suppliers = state.get(
        "rejected_suppliers",
        [],
    )

    reranked_documents = state.get(
        "reranked_documents",
        [],
    )

    # ========================================================
    # REQUIREMENTS
    # ========================================================

    requirements_context = f"""
PRODUCT:
{product if product is not None else "Not specified"}

REQUIRED QUANTITY:
{required_quantity if required_quantity is not None else "Not specified"}

MAXIMUM LEAD TIME:
{
    f"{max_lead_time_days} days"
    if max_lead_time_days is not None
    else "Not specified"
}

ISO CERTIFICATION REQUIRED:
{
    iso_required
    if iso_required is not None
    else "Not specified"
}

MAXIMUM DEFECT RATE:
{
    f"{max_defect_rate_pct}%"
    if max_defect_rate_pct is not None
    else "Not specified"
}
""".strip()

    # ========================================================
    # ELIGIBLE SUPPLIERS
    # ========================================================

    eligible_context_parts = []

    if eligible_suppliers:

        for supplier in eligible_suppliers:

            supplier_id = supplier.get(
                "supplier_id",
                "N/A",
            )

            supplier_name = supplier.get(
                "supplier_name",
                "N/A",
            )

            product_value = supplier.get(
                "product",
                "N/A",
            )

            capacity = supplier.get(
                "capacity",
                "N/A",
            )

            minimum_order_quantity = supplier.get(
                "minimum_order_quantity",
                "N/A",
            )

            lead_time_days = supplier.get(
                "lead_time_days",
                "N/A",
            )

            eligible_context_parts.append(
                f"""
Supplier ID: {supplier_id}
Supplier Name: {supplier_name}
Product: {product_value}
Capacity: {capacity}
Minimum Order Quantity: {minimum_order_quantity}
Lead Time: {lead_time_days}
""".strip()
            )

    else:

        eligible_context_parts.append(
            "No eligible suppliers."
        )

    eligible_context = "\n\n".join(
        eligible_context_parts
    )

    # ========================================================
    # REJECTED SUPPLIERS
    # ========================================================

    rejected_context_parts = []

    if rejected_suppliers:

        for supplier in rejected_suppliers:

            supplier_id = supplier.get(
                "supplier_id",
                "N/A",
            )

            supplier_name = supplier.get(
                "supplier_name",
                "N/A",
            )

            product_value = supplier.get(
                "product",
                "N/A",
            )

            reasons = supplier.get(
                "reasons",
                [],
            )

            if reasons:

                reasons_text = "\n".join(
                    f"- {reason}"
                    for reason in reasons
                )

            else:

                reasons_text = (
                    "- No rejection reason provided."
                )

            rejected_context_parts.append(
                f"""
Supplier ID: {supplier_id}
Supplier Name: {supplier_name}
Product: {product_value}
Rejection Reasons:
{reasons_text}
""".strip()
            )

    else:

        rejected_context_parts.append(
            "No rejected suppliers."
        )

    rejected_context = "\n\n".join(
        rejected_context_parts
    )

    # ========================================================
    # RERANKED EVIDENCE
    # ========================================================

    evidence_context_parts = []

    if reranked_documents:

        for rank, document in enumerate(
            reranked_documents,
            start=1,
        ):

            metadata = dict(
                document.metadata
            )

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
                "N/A",
            )

            page = metadata.get(
                "page",
                "N/A",
            )

            chunk_id = metadata.get(
                "chunk_id",
                "N/A",
            )

            retrieval_source = metadata.get(
                "retrieval_source",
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

            evidence_text = (
                document.page_content
                if document.page_content
                else ""
            )

            evidence_context_parts.append(
                f"""
RERANKED EVIDENCE {rank}

Supplier ID: {supplier_id}
Supplier Name: {supplier_name}
File: {file_name}
Page: {page}
Chunk ID: {chunk_id}
Retrieval Source: {retrieval_source}
Reranker Score: {reranker_score}
Reranker Model: {reranker_model}

Evidence:
{evidence_text}
""".strip()
            )

    else:

        evidence_context_parts.append(
            "No reranked evidence documents available."
        )

    evidence_context = "\n\n".join(
        evidence_context_parts
    )

    # ========================================================
    # FINAL CONTEXT
    # ========================================================

    context = f"""
============================================================
USER QUERY
============================================================

{query}


============================================================
PARSED REQUIREMENTS
============================================================

{requirements_context}


============================================================
DETERMINISTIC ELIGIBLE SUPPLIERS
============================================================

{eligible_context}


============================================================
DETERMINISTIC REJECTED SUPPLIERS
============================================================

{rejected_context}


============================================================
TOP RERANKED EVIDENCE
============================================================

{evidence_context}
""".strip()

    return context


# ============================================================
# PROMPT BUILDING
# ============================================================

def build_llm_prompt(
    state: ManufacturingState,
) -> str:
    """
    Build the final prompt sent to the Groq LLM.

    SYSTEM_PROMPT contains the permanent grounding rules.

    The dynamically generated context contains the actual
    supplier decision and evidence from the graph.
    """

    context = build_llm_context(
        state
    )

    prompt = f"""
{SYSTEM_PROMPT}

============================================================
GROUNDING CONTEXT
============================================================

{context}

============================================================
TASK
============================================================

Generate the final supplier sourcing decision answer.

Follow every rule in the system instructions.

Use only the supplied context.

Do not perform a new supplier qualification decision.

Do not invent missing information.

If evidence is unavailable, explicitly state that it
is unavailable.

Return ONLY the final answer for the user.
""".strip()

    return prompt


# ============================================================
# GROQ LLM
# ============================================================

def load_groq_llm():
    """
    Load the project's configured Groq LLM.

    The actual model configuration remains inside the
    project's existing LLM model factory.
    """

    return get_groq_llm()


# ============================================================
# GENERATE ANSWER
# ============================================================

def generate_answer(
    state: ManufacturingState,
) -> str:
    """
    Generate a grounded final answer from ManufacturingState.

    Pipeline:

        ManufacturingState
              ↓
        build_llm_context()
              ↓
        build_llm_prompt()
              ↓
        Groq LLM
              ↓
        final_answer
    """

    prompt = build_llm_prompt(
        state
    )

    llm = load_groq_llm()

    response = llm.invoke(
        [
            HumanMessage(
                content=prompt
            )
        ]
    )

    # ========================================================
    # EXTRACT RESPONSE TEXT
    # ========================================================

    if hasattr(response, "content"):

        answer = response.content

    else:

        answer = str(response)

    if not answer:

        raise RuntimeError(
            "LLM returned an empty answer."
        )

    answer = str(answer).strip()

    if not answer:

        raise RuntimeError(
            "LLM returned an empty answer."
        )

    return answer


# ============================================================
# ANSWER GENERATION NODE
# ============================================================

def answer_generation(
    state: ManufacturingState,
) -> Dict[str, Any]:
    """
    Generate the final answer and return a state update.

    This function is intentionally compatible with
    ManufacturingState.

    It does NOT modify the state directly.

    Returns:

        {
            "final_answer": "...",
            "error": None,
        }
    """

    try:

        answer = generate_answer(
            state
        )

        return {
            "final_answer": answer,
            "error": None,
        }

    except Exception as exc:

        error_message = (
            f"Answer generation failed: {str(exc)}"
        )

        print(
            f"\nERROR: {error_message}"
        )

        return {
            "final_answer": None,
            "error": error_message,
        }


# # ============================================================
# # DEBUG / TEST HELPERS
# # ============================================================

# def print_answer_generation_summary(
#     state: ManufacturingState,
#     answer: str,
# ) -> None:
#     """
#     Print a compact summary useful during development.
#     """

#     eligible_suppliers = state.get(
#         "eligible_suppliers",
#         [],
#     )

#     rejected_suppliers = state.get(
#         "rejected_suppliers",
#         [],
#     )

#     reranked_documents = state.get(
#         "reranked_documents",
#         [],
#     )

#     print("\n" + "=" * 70)
#     print("ANSWER GENERATION SUMMARY")
#     print("=" * 70)

#     print(
#         f"Query: "
#         f"{state.get('query', 'N/A')}"
#     )

#     print(
#         f"Eligible suppliers: "
#         f"{len(eligible_suppliers)}"
#     )

#     print(
#         f"Rejected suppliers: "
#         f"{len(rejected_suppliers)}"
#     )

#     print(
#         f"Reranked documents: "
#         f"{len(reranked_documents)}"
#     )

#     print(
#         f"Answer length: "
#         f"{len(answer)} characters"
#     )

#     print("=" * 70)


# # ============================================================
# # INTEGRATION TEST
# # ============================================================

# if __name__ == "__main__":

#     print("\n" + "=" * 70)
#     print("ANSWER GENERATION MODULE TEST")
#     print("=" * 70)

#     print(
#         "\nThis module expects an already populated "
#         "ManufacturingState."
#     )

#     print(
#         "\nThe actual LangGraph integration should pass:"
#     )

#     print(
#         "  - query"
#     )

#     print(
#         "  - parsed requirements"
#     )

#     print(
#         "  - eligible_suppliers"
#     )

#     print(
#         "  - rejected_suppliers"
#     )

#     print(
#         "  - reranked_documents"
#     )

#     print(
#         "\nNo retrieval or constraint checking is performed "
#         "inside answer_generation.py."
#     )

#     print(
#         "\nANSWER GENERATION MODULE READY"
#     )

#     print("=" * 70)

