# BACKEND/app/decision/requirement_parser.py
from langchain_core.messages import SystemMessage, HumanMessage
from BACKEND.app.llm.llm_model import get_groq_llm
from BACKEND.app.prompt.requirement_parser_prompt import SYSTEM_MESSAGE
from BACKEND.app.schema.requirement_parser_shema import Requirements
# ============================================================
# REQUIREMENT PARSER
# ============================================================
def parse_requirements(query: str) -> Requirements:
    """
    Convert a natural-language user query into a
    structured Requirements object.

    Pipeline responsibility:

        Natural-language query
                    |
                    v
          Requirement Parser
                    |
                    v
          Requirements object

    The LLM performs:
        - requirement extraction
        - limited product normalization

    Product normalization is limited to:
        - obvious spelling corrections
        - capitalization
        - singular/plural
        - simple spacing
        - simple grammatical variations

    This function does NOT:
        - validate mandatory requirements
        - query PostgreSQL
        - check supplier records
        - check certifications
        - check quality history
        - check lead time against suppliers
        - rank suppliers
        - retrieve PDF evidence
        - perform supplier/product matching
        - determine supplier eligibility

    A separate requirement validator should handle
    mandatory business rules such as:

        product is required
        required_quantity is required
    """

    # --------------------------------------------------------
    # GET LLM
    # --------------------------------------------------------

    llm = get_groq_llm()

    structured_llm = llm.with_structured_output(
        Requirements,
        method="json_schema",
    )

    # --------------------------------------------------------
    # LANGCHAIN MESSAGES
    # --------------------------------------------------------

    messages = [
        SystemMessage(
            content=SYSTEM_MESSAGE
        ),
        HumanMessage(
            content=query.strip()
        ),
    ]

    # --------------------------------------------------------
    # CALL LLM
    # --------------------------------------------------------

    requirements = structured_llm.invoke(
        messages
    )

    # --------------------------------------------------------
    # RETURN STRUCTURED REQUIREMENTS
    # --------------------------------------------------------

    return requirements


# ============================================================
# TEST
# ============================================================

# if __name__ == "__main__":

#     query = (
#         "I want 10000 schol shoes within 30 days, "
#         "from an ISO certified supplier, with a defect "
#         "rate below 2%."
#     )

#     requirements = parse_requirements(query)

#     print()
#     print("========================================")
#     print("REQUIREMENT PARSER TEST")
#     print("========================================")

#     print(
#         f"User Query          : {query}"
#     )

#     print("----------------------------------------")

#     print(
#         f"Product             : "
#         f"{requirements.product}"
#     )

#     print(
#         f"Required Quantity   : "
#         f"{requirements.required_quantity}"
#     )

#     print(
#         f"Max Lead Time       : "
#         f"{requirements.max_lead_time_days} days"
#     )

#     print(
#         f"ISO Required        : "
#         f"{requirements.iso_required}"
#     )

#     print(
#         f"Max Defect Rate     : "
#         f"{requirements.max_defect_rate_pct}%"
#     )

#     print("========================================")