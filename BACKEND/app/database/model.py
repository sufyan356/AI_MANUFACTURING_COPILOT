from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    Text,
    Float,
    Boolean,
    DateTime,
)
from sqlalchemy.orm import relationship
from datetime import datetime

from ..database.connection import Base


# ============================================================
# USERS
# ============================================================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)

    timestamp = Column(DateTime, default=datetime.utcnow)

    chat_history = relationship(
        "ChatHistory",
        cascade="all, delete-orphan",
        back_populates="user",
    )

    context_chunks = relationship(
        "ContextChunks",
        cascade="all, delete-orphan",
        back_populates="user",
    )


# ============================================================
# CHAT HISTORY
# ============================================================

class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        index=True,
        nullable=False,
    )

    user_query = Column(Text, nullable=False)
    bot_response = Column(Text, nullable=False)

    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship(
        "User",
        back_populates="chat_history",
    )


# ============================================================
# CONTEXT CHUNKS
# PostgreSQL metadata/source of truth for PDF chunks
# ============================================================

class ContextChunks(Base):
    __tablename__ = "context_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)

    doc_id = Column(String, index=True)
    chunk_id = Column(String, unique=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        index=True,
        nullable=True,
    )
    supplier_id = Column(String, nullable=True)
    chunk_text = Column(Text, nullable=False)

    supplier_name = Column(String, index=True)
    file_name = Column(String)
    file_type = Column(String)
    page_number = Column(Integer)
    chunk_index = Column(Integer)

    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship(
        "User",
        back_populates="context_chunks",
    )


# ============================================================
# PRODUCT REQUIREMENTS
# ============================================================

class ProductRequirement(Base):
    __tablename__ = "product_requirements"

    id = Column(Integer, primary_key=True, autoincrement=True)

    requirement_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    product = Column(
        String,
        index=True,
        nullable=False,
    )

    required_quantity = Column(Integer, nullable=False)

    max_lead_time_days = Column(Integer)

    iso_required = Column(Boolean)

    max_defect_rate_pct = Column(Float)

    notes = Column(Text)

    timestamp = Column(DateTime, default=datetime.utcnow)


# ============================================================
# SUPPLIERS
# ============================================================

class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, autoincrement=True)

    supplier_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    supplier_name = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    country = Column(String)
    city = Column(String)

    product = Column(
        String,
        index=True,
        nullable=False,
    )

    annual_capacity_units = Column(Integer)
    minimum_order_quantity = Column(Integer)
    lead_time_days = Column(Integer)

    manufacturing_capability = Column(Text)

    quote_currency = Column(String)

    timestamp = Column(DateTime, default=datetime.utcnow)


# ============================================================
# CERTIFICATIONS
# ============================================================

class Certification(Base):
    __tablename__ = "certifications"

    id = Column(Integer, primary_key=True, autoincrement=True)

    certification_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    supplier_id = Column(
        String,
        index=True,
        nullable=False,
    )

    supplier_name = Column(
        String,
        index=True,
        nullable=False,
    )

    certification = Column(String)

    status = Column(String)

    expiry_date = Column(String)

    scope = Column(Text)

    timestamp = Column(DateTime, default=datetime.utcnow)


# ============================================================
# QUALITY HISTORY
# ============================================================

class QualityHistory(Base):
    __tablename__ = "quality_history"

    id = Column(Integer, primary_key=True, autoincrement=True)

    quality_record_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    supplier_id = Column(
        String,
        index=True,
        nullable=False,
    )

    supplier_name = Column(
        String,
        index=True,
        nullable=False,
    )

    period = Column(String)

    orders_completed = Column(Integer)

    defect_rate_pct = Column(Float)

    on_time_rate_pct = Column(Float)

    timestamp = Column(DateTime, default=datetime.utcnow)


# ============================================================
# QUOTATIONS
# ============================================================

class Quotation(Base):
    __tablename__ = "quotations"

    id = Column(Integer, primary_key=True, autoincrement=True)

    quotation_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    supplier_id = Column(
        String,
        index=True,
        nullable=False,
    )

    supplier_name = Column(
        String,
        index=True,
        nullable=False,
    )

    quote_date = Column(String)

    quantity = Column(Integer)

    currency = Column(String)

    unit_price = Column(Float)

    tooling_cost = Column(Float)

    freight_cost = Column(Float)

    duty_pct = Column(Float)

    payment_terms = Column(String)

    incoterm = Column(String)

    timestamp = Column(DateTime, default=datetime.utcnow)