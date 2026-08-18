# BACKEND/app/decision/test_constraint_checker.py

from BACKEND.app.database.connection import SessionLocal
from BACKEND.app.schema.requirement_parser_shema import Requirements

from BACKEND.app.decision.constraint_checker import (
    check_supplier_constraints,
)


def main():

    print("\n" + "=" * 70)
    print("CONSTRAINT CHECKER TEST")
    print("=" * 70)

    # ========================================================
    # TEST REQUIREMENTS
    # ========================================================

    requirements = Requirements(
        product="Sports Shoes",
        required_quantity=10000,
        max_lead_time_days=30,
        iso_required=True,
        max_defect_rate_pct=2.0,
    )

    print("\nTEST REQUIREMENTS")
    print("-" * 70)

    print(f"Product              : {requirements.product}")
    print(f"Required quantity    : {requirements.required_quantity}")
    print(f"Max lead time        : {requirements.max_lead_time_days}")
    print(f"ISO required         : {requirements.iso_required}")
    print(f"Max defect rate      : {requirements.max_defect_rate_pct}")

    # ========================================================
    # DATABASE SESSION
    # ========================================================

    db = SessionLocal()

    try:

        # ====================================================
        # RUN CONSTRAINT CHECKER
        # ====================================================

        print("\n" + "=" * 70)
        print("RUNNING CONSTRAINT CHECKER")
        print("=" * 70)

        result = check_supplier_constraints(
            db=db,
            requirements=requirements,
        )

        eligible_suppliers = result.get(
            "eligible",
            [],
        )

        rejected_suppliers = result.get(
            "rejected",
            [],
        )

        # ====================================================
        # SUMMARY
        # ====================================================

        print("\n" + "=" * 70)
        print("RESULT SUMMARY")
        print("=" * 70)

        print(
            f"\nEligible suppliers : "
            f"{len(eligible_suppliers)}"
        )

        print(
            f"Rejected suppliers : "
            f"{len(rejected_suppliers)}"
        )

        # ====================================================
        # ELIGIBLE SUPPLIERS
        # ====================================================

        print("\n" + "-" * 70)
        print("ELIGIBLE SUPPLIERS")
        print("-" * 70)

        if not eligible_suppliers:

            print("\nNo eligible suppliers.")

        else:

            for index, supplier in enumerate(
                eligible_suppliers,
                start=1,
            ):

                print(
                    f"\nSupplier {index}"
                )

                print(
                    f"Supplier ID          : "
                    f"{supplier.get('supplier_id')}"
                )

                print(
                    f"Supplier Name        : "
                    f"{supplier.get('supplier_name')}"
                )

                print(
                    f"Product              : "
                    f"{supplier.get('product')}"
                )

                print(
                    f"Capacity             : "
                    f"{supplier.get('capacity')}"
                )

                print(
                    f"MOQ                  : "
                    f"{supplier.get('minimum_order_quantity')}"
                )

                print(
                    f"Lead time            : "
                    f"{supplier.get('lead_time_days')}"
                )

                print(
                    f"Product match        : "
                    f"{supplier.get('product_match')}"
                )

                print(
                    f"Capacity passed      : "
                    f"{supplier.get('capacity_passed')}"
                )

                print(
                    f"MOQ passed           : "
                    f"{supplier.get('moq_passed')}"
                )

                print(
                    f"Lead time passed     : "
                    f"{supplier.get('lead_time_passed')}"
                )

                print(
                    f"ISO passed           : "
                    f"{supplier.get('iso_passed')}"
                )

                print(
                    f"ISO certification    : "
                    f"{supplier.get('iso_certification')}"
                )

                print(
                    f"ISO status           : "
                    f"{supplier.get('iso_status')}"
                )

                print(
                    f"Defect rate passed   : "
                    f"{supplier.get('defect_rate_passed')}"
                )

                print(
                    f"Defect rate          : "
                    f"{supplier.get('defect_rate_pct')}"
                )

                print(
                    f"Quality period       : "
                    f"{supplier.get('quality_period')}"
                )

        # ====================================================
        # REJECTED SUPPLIERS
        # ====================================================

        print("\n" + "-" * 70)
        print("REJECTED SUPPLIERS")
        print("-" * 70)

        if not rejected_suppliers:

            print("\nNo rejected suppliers.")

        else:

            for index, supplier in enumerate(
                rejected_suppliers,
                start=1,
            ):

                print(
                    f"\nSupplier {index}"
                )

                print(
                    f"Supplier ID          : "
                    f"{supplier.get('supplier_id')}"
                )

                print(
                    f"Supplier Name        : "
                    f"{supplier.get('supplier_name')}"
                )

                print(
                    f"Product              : "
                    f"{supplier.get('product')}"
                )

                print("Rejection reasons:")

                reasons = supplier.get(
                    "reasons",
                    [],
                )

                for reason in reasons:

                    print(
                        f"  - {reason}"
                    )

        # ====================================================
        # RAW RESULT
        # ====================================================

        print("\n" + "=" * 70)
        print("RAW CONSTRAINT RESULT")
        print("=" * 70)

        print(result)

        # ====================================================
        # COMPLETED
        # ====================================================

        print("\n" + "=" * 70)
        print("TEST COMPLETED")
        print("=" * 70)

    finally:

        db.close()


if __name__ == "__main__":

    main()

