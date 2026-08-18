"""add product to suppliers

Revision ID: 0d0808b653ab
Revises: 6f67e4a68b8a
Create Date: 2026-08-14 23:43:24.273044

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0d0808b653ab"
down_revision: Union[str, Sequence[str], None] = "6f67e4a68b8a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ========================================================
    # 1. ADD PRODUCT COLUMN TEMPORARILY AS NULLABLE
    # ========================================================

    op.add_column(
        "suppliers",
        sa.Column(
            "product",
            sa.String(),
            nullable=True,
        ),
    )

    # ========================================================
    # 2. POPULATE EXISTING SUPPLIERS
    #
    # Values come directly from the updated suppliers.csv
    # ========================================================

    supplier_products = {
        "SUP001": (
            "Running Shoes; Safety Shoes; Sports Shoes; "
            "Sports Sneakers; Casual Shoes; School Shoes"
        ),
        "SUP002": (
            "Running Shoes; Safety Shoes; Sports Shoes; "
            "Sports Sneakers; Casual Shoes; School Shoes; "
            "Rubber Footwear"
        ),
        "SUP003": (
            "Running Shoes; Safety Shoes; Sports Shoes; "
            "Sports Sneakers; Casual Shoes; School Shoes"
        ),
        "SUP004": (
            "Socks; Sports Socks; Footwear Components"
        ),
        "SUP005": (
            "Cotton Fabric; Textile Materials; Footwear Materials"
        ),
        "SUP006": (
            "Cotton Fabric; Apparel Fabric; Men's Shirts; "
            "T-Shirts; Textile Products"
        ),
        "SUP007": (
            "Cotton Fabric; Apparel Fabric; Home Textiles; "
            "Textile Products"
        ),
        "SUP008": (
            "Cotton Fabric; Apparel Fabric; Textile Products"
        ),
        "SUP009": (
            "Cotton Fabric; Apparel Fabric; Home Textiles; "
            "Textile Products"
        ),
        "SUP010": (
            "Cotton Fabric; Apparel Fabric; Home Textiles; "
            "Textile Materials"
        ),
        "SUP011": (
            "Sports Shoes; Running Shoes; Safety Shoes; "
            "Casual Shoes; School Shoes; Men's Shirts; "
            "Sportswear; Apparel"
        ),
        "SUP012": (
            "Running Shoes; Safety Shoes; Sports Shoes; "
            "Sports Sneakers; Casual Shoes; School Shoes"
        ),
        "SUP013": (
            "Running Shoes; Safety Shoes; Sports Shoes; "
            "Sports Sneakers; Casual Shoes; School Shoes"
        ),
        "SUP014": (
            "Running Shoes; Safety Shoes; Sports Shoes; "
            "Sports Sneakers; Casual Shoes; School Shoes"
        ),
        "SUP015": (
            "Performance Fabrics; Sportswear Fabric; "
            "Technical Textiles"
        ),
        "SUP016": (
            "Men's Shirts; T-Shirts; Sportswear; Apparel; "
            "Cotton Fabric"
        ),
        "SUP017": (
            "Men's Shirts; T-Shirts; Sportswear; Apparel"
        ),
        "SUP018": (
            "Men's Shirts; T-Shirts; Sportswear; Apparel"
        ),
        "SUP019": (
            "Sports Shoes; Running Shoes; Casual Shoes; "
            "School Shoes; Men's Shirts; Sportswear; Apparel"
        ),
        "SUP020": (
            "Men's Shirts; T-Shirts; Cotton Fabric; Apparel; "
            "Textile Products"
        ),
    }

    # ========================================================
    # UPDATE EACH SUPPLIER
    # ========================================================

    connection = op.get_bind()

    for supplier_id, product in supplier_products.items():

        connection.execute(
            sa.text(
                """
                UPDATE suppliers
                SET product = :product
                WHERE supplier_id = :supplier_id
                """
            ),
            {
                "supplier_id": supplier_id,
                "product": product,
            },
        )

    # ========================================================
    # 3. MAKE PRODUCT NOT NULL
    # ========================================================

    op.alter_column(
        "suppliers",
        "product",
        existing_type=sa.String(),
        nullable=False,
    )

    # ========================================================
    # 4. CREATE INDEX
    # ========================================================

    op.create_index(
        op.f("ix_suppliers_product"),
        "suppliers",
        ["product"],
        unique=False,
    )


def downgrade() -> None:

    # ========================================================
    # REMOVE INDEX
    # ========================================================

    op.drop_index(
        op.f("ix_suppliers_product"),
        table_name="suppliers",
    )

    # ========================================================
    # REMOVE PRODUCT COLUMN
    # ========================================================

    op.drop_column(
        "suppliers",
        "product",
    )