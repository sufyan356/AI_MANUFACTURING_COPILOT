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
            requirement_id=row["requirement_id"],
            product=row["product"],
            required_quantity=row["required_quantity"],
            max_lead_time_days=row["max_lead_time_days"],
            iso_required=str(row["iso_required"]).strip().lower() == "yes",
            max_defect_rate_pct=row["max_defect_rate_pct"],
            notes=row["notes"],
    )

        db.add(record)

    db.commit()

    print("Product requirements loaded.")


# ============================================================
# LOAD SUPPLIERS
# ============================================================

def load_suppliers(db):
    file_path = DATA_DIR / "suppliers.csv"

    df = pd.read_csv(file_path)

    for _, row in df.iterrows():
        record = Supplier(
            supplier_id=row["supplier_id"],
            supplier_name=row["supplier_name"],
            country=row["country"],
            city=row["city"],
            annual_capacity_units=row["annual_capacity_units"],
            minimum_order_quantity=row["minimum_order_quantity"],
            lead_time_days=row["lead_time_days"],
            manufacturing_capability=row["manufacturing_capability"],
            quote_currency=row["quote_currency"],
        )

        db.add(record)

    db.commit()

    print("Suppliers loaded.")


# ============================================================
# LOAD CERTIFICATIONS
# ============================================================

def load_certifications(db):
    file_path = DATA_DIR / "certifications.csv"

    df = pd.read_csv(file_path)

    for _, row in df.iterrows():
        record = Certification(
            certification_id=row["certification_id"],
            supplier_id=row["supplier_id"],
            supplier_name=row["supplier_name"],
            certification=row["certification"],
            status=row["status"],
            expiry_date=row["expiry_date"],
            scope=row["scope"],
        )

        db.add(record)

    db.commit()

    print("Certifications loaded.")


# ============================================================
# LOAD QUALITY HISTORY
# ============================================================

def load_quality_history(db):
    file_path = DATA_DIR / "quality_history.csv"

    df = pd.read_csv(file_path)

    for _, row in df.iterrows():
        record = QualityHistory(
            quality_record_id=row["quality_record_id"],
            supplier_id=row["supplier_id"],
            supplier_name=row["supplier_name"],
            period=row["period"],
            orders_completed=row["orders_completed"],
            defect_rate_pct=row["defect_rate_pct"],
            on_time_rate_pct=row["on_time_rate_pct"],
        )

        db.add(record)

    db.commit()

    print("Quality history loaded.")


# ============================================================
# LOAD QUOTATIONS
# ============================================================

def load_quotations(db):
    file_path = DATA_DIR / "quotations.csv"

    df = pd.read_csv(file_path)

    for _, row in df.iterrows():
        record = Quotation(
            quotation_id=row["quotation_id"],
            supplier_id=row["supplier_id"],
            supplier_name=row["supplier_name"],
            quote_date=row["quote_date"],
            quantity=row["quantity"],
            currency=row["currency"],
            unit_price=row["unit_price"],
            tooling_cost=row["tooling_cost"],
            freight_cost=row["freight_cost"],
            duty_pct=row["duty_pct"],
            payment_terms=row["payment_terms"],
            incoterm=row["incoterm"],
        )

        db.add(record)

    db.commit()

    print("Quotations loaded.")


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

        print("\nAll CSV data loaded successfully.")

    except Exception as e:
        db.rollback()
        print(f"\nError while loading dataset: {e}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()