import pandas as pd
from pathlib import Path

from BACKEND.app.database.connection import SessionLocal
from BACKEND.app.database.model import (
    ProductRequirement,
    Supplier,
    Certification,
    QualityHistory,
    Quotation,
)


# ============================================================
# DATASET PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"


# ============================================================
# LOAD PRODUCT REQUIREMENTS
# ============================================================

def load_product_requirements(db):

    file_path = DATA_DIR / "product_requirements.csv"
    df = pd.read_csv(file_path)

    for _, row in df.iterrows():

        record = ProductRequirement(
            requirement_id=str(row["requirement_id"]).strip(),
            product=str(row["product"]).strip(),
            required_quantity=int(row["required_quantity"]),
            max_lead_time_days=int(row["max_lead_time_days"]),
            iso_required=(
                str(row["iso_required"]).strip().lower() == "yes"
            ),
            max_defect_rate_pct=float(row["max_defect_rate_pct"]),
            notes=str(row["notes"]).strip(),
        )

        db.add(record)

    print(f"Prepared {len(df)} product requirements.")


# ============================================================
# LOAD SUPPLIERS
# ============================================================

def load_suppliers(db):

    file_path = DATA_DIR / "suppliers.csv"
    df = pd.read_csv(file_path)

    if df["supplier_id"].duplicated().any():
        raise ValueError(
            "Duplicate supplier_id found in suppliers.csv"
        )

    for _, row in df.iterrows():

        record = Supplier(
            supplier_id=str(row["supplier_id"]).strip(),
            supplier_name=str(row["supplier_name"]).strip(),
            country=str(row["country"]).strip(),
            city=str(row["city"]).strip(),
            annual_capacity_units=int(row["annual_capacity_units"]),
            minimum_order_quantity=int(row["minimum_order_quantity"]),
            lead_time_days=int(row["lead_time_days"]),
            manufacturing_capability=str(
                row["manufacturing_capability"]
            ).strip(),
            quote_currency=str(row["quote_currency"]).strip(),
        )

        db.add(record)

    print(f"Prepared {len(df)} suppliers.")


# ============================================================
# LOAD CERTIFICATIONS
# ============================================================

def load_certifications(db):

    file_path = DATA_DIR / "certifications.csv"
    df = pd.read_csv(file_path)

    if df["certification_id"].duplicated().any():
        raise ValueError(
            "Duplicate certification_id found in certifications.csv"
        )

    for _, row in df.iterrows():

        record = Certification(
            certification_id=str(
                row["certification_id"]
            ).strip(),

            supplier_id=str(
                row["supplier_id"]
            ).strip(),

            supplier_name=str(
                row["supplier_name"]
            ).strip(),

            certification=str(
                row["certification"]
            ).strip(),

            status=str(
                row["status"]
            ).strip(),

            expiry_date=str(
                row["expiry_date"]
            ).strip(),

            scope=str(
                row["scope"]
            ).strip(),
        )

        db.add(record)

    print(f"Prepared {len(df)} certifications.")


# ============================================================
# LOAD QUALITY HISTORY
# ============================================================

def load_quality_history(db):

    file_path = DATA_DIR / "quality_history.csv"
    df = pd.read_csv(file_path)

    if df["quality_record_id"].duplicated().any():
        raise ValueError(
            "Duplicate quality_record_id found in "
            "quality_history.csv"
        )

    for _, row in df.iterrows():

        record = QualityHistory(
            quality_record_id=str(
                row["quality_record_id"]
            ).strip(),

            supplier_id=str(
                row["supplier_id"]
            ).strip(),

            supplier_name=str(
                row["supplier_name"]
            ).strip(),

            period=str(
                row["period"]
            ).strip(),

            orders_completed=int(
                row["orders_completed"]
            ),

            defect_rate_pct=float(
                row["defect_rate_pct"]
            ),

            on_time_rate_pct=float(
                row["on_time_rate_pct"]
            ),
        )

        db.add(record)

    print(f"Prepared {len(df)} quality history records.")


# ============================================================
# LOAD QUOTATIONS
# ============================================================

def load_quotations(db):

    file_path = DATA_DIR / "quotations.csv"
    df = pd.read_csv(file_path)

    if df["quotation_id"].duplicated().any():
        raise ValueError(
            "Duplicate quotation_id found in quotations.csv"
        )

    for _, row in df.iterrows():

        record = Quotation(
            quotation_id=str(
                row["quotation_id"]
            ).strip(),

            supplier_id=str(
                row["supplier_id"]
            ).strip(),

            supplier_name=str(
                row["supplier_name"]
            ).strip(),

            quote_date=str(
                row["quote_date"]
            ).strip(),

            quantity=int(
                row["quantity"]
            ),

            currency=str(
                row["currency"]
            ).strip(),

            unit_price=float(
                row["unit_price"]
            ),

            tooling_cost=float(
                row["tooling_cost"]
            ),

            freight_cost=float(
                row["freight_cost"]
            ),

            duty_pct=float(
                row["duty_pct"]
            ),

            payment_terms=str(
                row["payment_terms"]
            ).strip(),

            incoterm=str(
                row["incoterm"]
            ).strip(),
        )

        db.add(record)

    print(f"Prepared {len(df)} quotations.")


# ============================================================
# MAIN
# ============================================================

def main():

    db = SessionLocal()

    try:

        load_product_requirements(db)
        load_suppliers(db)
        load_certifications(db)
        load_quality_history(db)
        load_quotations(db)

        # ONE TRANSACTION
        db.commit()

        print("\n========================================")
        print("All CSV data inserted successfully.")
        print("========================================")

    except Exception as e:

        db.rollback()

        print("\n========================================")
        print("CSV loading failed.")
        print("Transaction rolled back.")
        print("========================================")

        raise

    finally:

        db.close()


if __name__ == "__main__":
    main()