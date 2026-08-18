from typing import Optional
from pydantic import BaseModel, Field

# ============================================================
# STRUCTURED REQUIREMENTS
# ============================================================

class Requirements(BaseModel):
    """
    Structured sourcing requirements extracted from
    the user's natural-language query.

    This model represents EXTRACTION, not validation.

    product and required_quantity may be None here because
    the user may omit them from the natural-language query.

    A separate requirement validator should later enforce
    mandatory business requirements such as:
        - product must be provided
        - required_quantity must be provided
    """

    # --------------------------------------------------------
    # PRODUCT
    # --------------------------------------------------------

    product: Optional[str] = None

    # --------------------------------------------------------
    # REQUIRED QUANTITY
    # --------------------------------------------------------

    required_quantity: Optional[int] = Field(
        default=None,
        gt=0,
    )

    # --------------------------------------------------------
    # MAXIMUM LEAD TIME
    # --------------------------------------------------------

    max_lead_time_days: Optional[int] = Field(
        default=None,
        gt=0,
    )

    # --------------------------------------------------------
    # ISO CERTIFICATION
    # --------------------------------------------------------

    iso_required: Optional[bool] = None

    # --------------------------------------------------------
    # MAXIMUM DEFECT RATE
    # --------------------------------------------------------

    max_defect_rate_pct: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
    )