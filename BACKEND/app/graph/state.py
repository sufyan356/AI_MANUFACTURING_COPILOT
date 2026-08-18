# BACKEND/app/graph/state.py

from typing import Annotated, List, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from sqlalchemy.orm import Session

# ============================================================
# MANUFACTURING COPILOT GRAPH STATE
# ============================================================

class ManufacturingState(TypedDict, total=False):
    

    # ========================================================
    # CONVERSATION
    # ========================================================

    # Stores the complete conversation history.
    #
    # Example:
    #
    # Human:
    # "Which supplier is best? I want 10,000 Sports Shoes."
    #
    # AI:
    # "What is your maximum acceptable lead time?"
    #
    # Human:
    # "30 days."
    #
    # LangGraph's add_messages reducer automatically appends
    # new messages instead of replacing the existing history.
    messages: Annotated[List[BaseMessage],add_messages]


    # ========================================================
    # ORIGINAL USER QUERY
    # ========================================================

    # Example:
    #
    # "Which supplier is best?
    #  I want 10,000 Sports Shoes."
    #
    # This keeps the original/current user request available
    # to retrieval and answer-generation nodes.
    query: str


    # ========================================================
    # PARSED REQUIREMENTS
    # ========================================================

    # Example:
    #
    # User query:
    # "Which supplier is best?
    #  I want 10,000 Sports Shoes."
    #
    # Parsed result:
    #
    # product = "Sports Shoes"
    #
    # This value comes from the Requirement Parser node.
    product: Optional[str]


    # Example:
    #
    # "I want 10,000 Sports Shoes."
    #
    # required_quantity = 10000
    required_quantity: Optional[int]


    # Example:
    #
    # "Maximum lead time should be 30 days."
    #
    # max_lead_time_days = 30
    #
    # None means the user did not provide this requirement.
    max_lead_time_days: Optional[int]


    # Example:
    #
    # "ISO certification is required."
    #
    # iso_required = True
    #
    # None means the user did not specify whether ISO
    # certification is required.
    iso_required: Optional[bool]


    # Example:
    #
    # "Defect rate must be below 2%."
    #
    # max_defect_rate_pct = 2.0
    #
    # None means the user did not specify a maximum defect rate.
    max_defect_rate_pct: Optional[float]


    # ========================================================
    # REQUIREMENT VALIDATION
    # ========================================================

    # Indicates whether all mandatory requirements needed
    # for supplier constraint checking are available.
    #
    # Example:
    #
    # product = "Sports Shoes"
    # quantity = 10000
    #
    # requirements_complete = True
    #
    # If quantity is missing:
    #
    # requirements_complete = False
    requirements_complete: bool


    # Contains the requirements that are still missing.
    #
    # Example:
    #
    # ["max_lead_time_days"]
    #
    # This can be used by the Ask User / clarification node.
    missing_requirements: List[dict]


    # ========================================================
    # SUPPLIER CONSTRAINT CHECKING
    # ========================================================

    # Suppliers that passed ALL hard business constraints.
    #
    # Example:
    #
    # [
    #     {
    #         "supplier_id": "SUP001",
    #         "supplier_name": "Forward Sports",
    #         ...
    #     }
    # ]
    #
    # These suppliers are allowed to continue into retrieval
    # and evidence ranking.
    eligible_suppliers: List[dict]


    # Suppliers rejected by the constraint checker.
    #
    # Example:
    #
    # [
    #     {
    #         "supplier_id": "SUP003",
    #         "supplier_name": "Bata Pakistan",
    #         "reasons": [
    #             "No valid ISO certification found"
    #         ]
    #     }
    # ]
    #
    # These suppliers must NOT be treated as eligible suppliers.
    rejected_suppliers: List[dict]


    # Only the supplier IDs that passed hard constraints.
    #
    # Example:
    #
    # ["SUP001", "SUP004", "SUP005"]
    #
    # This list is particularly important because it is passed
    # into hybrid retrieval so BM25 and Pinecone only retrieve
    # evidence for eligible suppliers.
    eligible_supplier_ids: List[str]


    # ========================================================
    # RETRIEVAL
    # ========================================================

    # Documents returned by the hybrid retrieval stage.
    #
    # Example:
    #
    # BM25 + Pinecone
    #      ↓
    # 5 candidate documents
    #
    # These documents are later passed to the CrossEncoder.
    retrieved_documents: List


    # ========================================================
    # RERANKING
    # ========================================================

    # Final documents selected by the CrossEncoder reranker.
    #
    # Example:
    #
    # Hybrid candidates:
    #     5 documents
    #
    # CrossEncoder:
    #     ↓
    # Final Top-K:
    #     3 documents
    #
    # These documents provide the PDF evidence used by the
    # answer-generation node.
    reranked_documents: List


    # ========================================================
    # FINAL ANSWER
    # ========================================================

    # Final natural-language answer generated for the user.
    #
    # Example:
    #
    # "Based on the available evidence, Interloop Limited is
    # the strongest eligible supplier because..."
    #
    # This is produced by the Answer Generation node.
    final_answer: Optional[str]


    # ========================================================
    # ERROR / STATUS
    # ========================================================

    # Used when the graph needs to communicate a problem.
    #
    # Examples:
    #
    # "Required quantity is missing."
    #
    # "No eligible suppliers found."
    #
    # "No supporting evidence was retrieved."
    error: Optional[str]
    db:Session
    sources: List[dict]