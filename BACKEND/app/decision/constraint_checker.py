# BACKEND/app/decision/constraint_checker.py

from sqlalchemy.orm import Session

from BACKEND.app.database.model import (
    Supplier,
    Certification,
    QualityHistory,
)

from BACKEND.app.schema.requirement_parser_shema import Requirements


# ============================================================
# PRODUCT MATCHING HELPER
# ============================================================

def supplier_has_product(
    supplier_product: str | None,
    required_product: str | None,
) -> bool:
    """
    Check whether a supplier provides the requested product.

    Supplier.product may contain multiple products separated
    by semicolons.

    Example:

        Supplier.product:
            "Running Shoes; Safety Shoes; Sports Shoes"

        Required product:
            "Sports Shoes"

        Result:
            True

    Matching is:
        - exact after splitting
        - case-insensitive
        - whitespace-normalized

    No semantic matching is performed.
    """

    if not supplier_product or not required_product:
        return False

    required = required_product.strip().casefold()

    supplier_products = [
        product.strip().casefold()
        for product in supplier_product.split(";")
        if product.strip()
    ]

    return required in supplier_products


# ============================================================
# CONSTRAINT CHECKER
# ============================================================

def check_supplier_constraints(
    db: Session,
    requirements: Requirements,
) -> dict:
    """
    Check every supplier against the user's requirements.

    Mandatory requirements:
        1. Product
        2. Required quantity

    Supplier constraints:
        1. Requested product must be supplied
        2. Annual capacity >= required quantity
        3. MOQ <= required quantity

    Optional constraints:
        4. Lead time <= maximum allowed lead time
        5. At least one valid ISO certification
        6. Latest defect rate <= maximum allowed defect rate

    Returns:

        {
            "eligible": [...],
            "rejected": [...]
        }

    Important:
        The returned supplier dictionaries preserve the
        deterministic database facts used during qualification.

    This function does NOT:
        - call the LLM
        - retrieve PDF documents
        - perform vector search
        - perform BM25 search
        - rank suppliers
        - generate explanations
        - perform semantic product matching
    """

    # ========================================================
    # SAFETY CHECK
    # ========================================================

    if requirements.product is None:
        raise ValueError(
            "Product is required before checking supplier constraints."
        )

    if requirements.required_quantity is None:
        raise ValueError(
            "Required quantity is required before checking supplier constraints."
        )

    # ========================================================
    # GET ALL SUPPLIERS
    # ========================================================

    suppliers = (
        db.query(Supplier)
        .order_by(Supplier.supplier_id)
        .all()
    )

    eligible_suppliers = []
    rejected_suppliers = []

    # ========================================================
    # CHECK EVERY SUPPLIER
    # ========================================================

    for supplier in suppliers:

        rejection_reasons = []

        # ----------------------------------------------------
        # DETERMINISTIC FACTS
        # ----------------------------------------------------
        #
        # These variables preserve the exact database values
        # used during qualification.
        #

        valid_iso_certification = None
        latest_quality_record = None

        # ====================================================
        # 1. PRODUCT CHECK
        # ====================================================

        product_match = supplier_has_product(
            supplier.product,
            requirements.product,
        )

        if not product_match:

            rejection_reasons.append(
                f"Supplier does not provide requested product "
                f"'{requirements.product}'"
            )

        # ====================================================
        # 2. CAPACITY CHECK
        # ====================================================

        capacity_passed = (
            supplier.annual_capacity_units is not None
            and supplier.annual_capacity_units
            >= requirements.required_quantity
        )

        if not capacity_passed:

            rejection_reasons.append(
                f"Capacity "
                f"{supplier.annual_capacity_units} units "
                f"is below required quantity "
                f"{requirements.required_quantity} units"
            )

        # ====================================================
        # 3. MOQ CHECK
        # ====================================================

        moq_passed = (
            supplier.minimum_order_quantity is not None
            and supplier.minimum_order_quantity
            <= requirements.required_quantity
        )

        if not moq_passed:

            rejection_reasons.append(
                f"MOQ "
                f"{supplier.minimum_order_quantity} units "
                f"exceeds required quantity "
                f"{requirements.required_quantity} units"
            )

        # ====================================================
        # 4. LEAD TIME CHECK
        # ====================================================

        lead_time_passed = None

        if requirements.max_lead_time_days is not None:

            if supplier.lead_time_days is None:

                lead_time_passed = False

                rejection_reasons.append(
                    "Lead time information is unavailable"
                )

            else:

                lead_time_passed = (
                    supplier.lead_time_days
                    <= requirements.max_lead_time_days
                )

                if not lead_time_passed:

                    rejection_reasons.append(
                        f"Lead time "
                        f"{supplier.lead_time_days} days "
                        f"exceeds maximum allowed "
                        f"{requirements.max_lead_time_days} days"
                    )

        # ====================================================
        # 5. ISO CERTIFICATION CHECK
        # ====================================================

        iso_passed = None

        if requirements.iso_required is True:

            valid_iso_certification = (
                db.query(Certification)
                .filter(
                    Certification.supplier_id
                    == supplier.supplier_id,

                    Certification.certification.ilike(
                        "ISO%"
                    ),

                    Certification.status.ilike(
                        "valid"
                    ),
                )
                .first()
            )

            iso_passed = (
                valid_iso_certification is not None
            )

            if not iso_passed:

                rejection_reasons.append(
                    "No valid ISO certification found"
                )

        # ====================================================
        # 6. DEFECT RATE CHECK
        # ====================================================

        defect_rate_passed = None

        if requirements.max_defect_rate_pct is not None:

            latest_quality_record = (
                db.query(QualityHistory)
                .filter(
                    QualityHistory.supplier_id
                    == supplier.supplier_id
                )
                .order_by(
                    QualityHistory.period.desc()
                )
                .first()
            )

            if latest_quality_record is None:

                defect_rate_passed = False

                rejection_reasons.append(
                    "No quality history available"
                )

            else:

                defect_rate_passed = (
                    latest_quality_record.defect_rate_pct
                    <= requirements.max_defect_rate_pct
                )

                if not defect_rate_passed:

                    rejection_reasons.append(
                        f"Defect rate "
                        f"{latest_quality_record.defect_rate_pct}% "
                        f"exceeds maximum allowed "
                        f"{requirements.max_defect_rate_pct}%"
                    )

        # ====================================================
        # FINAL SUPPLIER DECISION
        # ====================================================

        if len(rejection_reasons) == 0:

            # ------------------------------------------------
            # ISO INFORMATION
            # ------------------------------------------------

            iso_certification = None
            iso_status = None

            if valid_iso_certification is not None:

                iso_certification = (
                    valid_iso_certification.certification
                )

                iso_status = (
                    valid_iso_certification.status
                )

            # ------------------------------------------------
            # QUALITY INFORMATION
            # ------------------------------------------------

            latest_defect_rate_pct = None
            quality_period = None

            if latest_quality_record is not None:

                latest_defect_rate_pct = (
                    latest_quality_record.defect_rate_pct
                )

                quality_period = (
                    latest_quality_record.period
                )

            # ------------------------------------------------
            # ELIGIBLE SUPPLIER
            # ------------------------------------------------

            eligible_suppliers.append(
                {
                    # Basic supplier information
                    "supplier_id": supplier.supplier_id,
                    "supplier_name": supplier.supplier_name,
                    "product": supplier.product,

                    # Capacity / ordering
                    "capacity":
                        supplier.annual_capacity_units,

                    "minimum_order_quantity":
                        supplier.minimum_order_quantity,

                    # Lead time
                    "lead_time_days":
                        supplier.lead_time_days,

                    # Deterministic qualification results
                    "product_match":
                        product_match,

                    "capacity_passed":
                        capacity_passed,

                    "moq_passed":
                        moq_passed,

                    "lead_time_passed":
                        lead_time_passed,

                    "iso_passed":
                        iso_passed,

                    "defect_rate_passed":
                        defect_rate_passed,

                    # ISO database evidence
                    "iso_certification":
                        iso_certification,

                    "iso_status":
                        iso_status,

                    # Quality database evidence
                    "defect_rate_pct":
                        latest_defect_rate_pct,

                    "quality_period":
                        quality_period,
                }
            )

        else:

            # ------------------------------------------------
            # REJECTED SUPPLIER
            # ------------------------------------------------

            rejected_suppliers.append(
                {
                    "supplier_id":
                        supplier.supplier_id,

                    "supplier_name":
                        supplier.supplier_name,

                    "product":
                        supplier.product,

                    # Deterministic rejection reasons
                    "reasons":
                        rejection_reasons,
                }
            )

    # ========================================================
    # RETURN RESULTS
    # ========================================================

    return {
        "eligible": eligible_suppliers,
        "rejected": rejected_suppliers,
    }

