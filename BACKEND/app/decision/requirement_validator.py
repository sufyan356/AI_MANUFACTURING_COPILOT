from BACKEND.app.schema.requirement_parser_shema import Requirements
# ============================================================
# REQUIREMENT VALIDATOR
# ============================================================

def validate_requirements(requirements: Requirements) -> dict:
    """
    Validate the minimum information required
    for supplier selection.

    Mandatory:
        - product
        - required_quantity

    Optional:
        - max_lead_time_days
        - iso_required
        - max_defect_rate_pct

    This function does NOT:
        - query PostgreSQL
        - check suppliers
        - rank suppliers
        - retrieve PDFs
        - call the LLM
    """

    missing_requirements = []

    # --------------------------------------------------------
    # PRODUCT
    # --------------------------------------------------------

    if requirements.product is None or not requirements.product.strip():
        missing_requirements.append({
            "field": "product",
            "message": "Please specify the product.",
        })

    # --------------------------------------------------------
    # REQUIRED QUANTITY
    # --------------------------------------------------------

    if requirements.required_quantity is None:
        missing_requirements.append({
            "field": "required_quantity",
            "message": "Please specify the required quantity.",
        })

    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    return {
        "is_complete": len(missing_requirements) == 0,
        "missing_requirements": missing_requirements,
    }


# ============================================================
# TEST CASES
# ============================================================

# if __name__ == "__main__":

#     print()
#     print("============================================================")
#     print("REQUIREMENT VALIDATOR TEST")
#     print("============================================================")

#     # ========================================================
#     # CASE 01 — MISSING QUANTITY
#     # ========================================================

#     print()
#     print("CASE 01: MISSING QUANTITY")
#     print("------------------------------------------------------------")

#     requirements = Requirements(
#         product="Sports Shoes",
#         required_quantity=None,
#         max_lead_time_days=30,
#         iso_required=True,
#         max_defect_rate_pct=None,
#     )

#     result = validate_requirements(requirements)

#     print("Requirements:")
#     print(requirements)

#     print()
#     print("Validation Result:")
#     print(result)

#     assert result["is_complete"] is False

#     assert result["missing_requirements"] == [
#         {
#             "field": "required_quantity",
#             "message": "Please specify the required quantity.",
#         }
#     ]

#     print("STATUS: PASS")

#     # ========================================================
#     # CASE 02 — COMPLETE REQUIREMENTS
#     # ========================================================

#     print()
#     print("CASE 02: COMPLETE REQUIREMENTS")
#     print("------------------------------------------------------------")

#     requirements = Requirements(
#         product="Running Shoes",
#         required_quantity=10000,
#         max_lead_time_days=20,
#         iso_required=True,
#         max_defect_rate_pct=2.0,
#     )

#     result = validate_requirements(requirements)

#     print("Requirements:")
#     print(requirements)

#     print()
#     print("Validation Result:")
#     print(result)

#     assert result["is_complete"] is True
#     assert result["missing_requirements"] == []

#     print("STATUS: PASS")

#     # ========================================================
#     # FINAL RESULT
#     # ========================================================

#     print()
#     print("============================================================")
#     print("ALL TEST CASES PASSED")
#     print("============================================================")