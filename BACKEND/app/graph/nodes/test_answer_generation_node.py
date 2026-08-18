from langchain_core.documents import Document

from BACKEND.app.graph.nodes.answer_generation_node import (
    answer_generation_node,
)


test_state = {
    "query": "I need 10,000 Sports Shoes. Give me the best supplier.",

    "product": "Sports Shoes",
    "required_quantity": 10000,
    "max_lead_time_days": 30,
    "iso_required": True,
    "max_defect_rate_pct": 2.0,

    "requirements_complete": True,
    "missing_requirements": [],

    "eligible_suppliers": [
        {
            "supplier_id": "SUP001",
            "supplier_name": "Test Supplier 1",
            "product": "Sports Shoes",
            "capacity": 50000,
            "minimum_order_quantity": 5000,
            "lead_time_days": 20,
        }
    ],

    "rejected_suppliers": [
        {
            "supplier_id": "SUP002",
            "supplier_name": "Test Supplier 2",
            "product": "Sports Shoes",
            "reasons": [
                "Lead time 45 days exceeds maximum allowed 30 days"
            ],
        }
    ],

    "eligible_supplier_ids": [
        "SUP001"
    ],

    "reranked_documents": [
        Document(
            page_content=(
                "Supplier SUP001 provides Sports Shoes. "
                "The supplier has ISO certification and "
                "a lead time of 20 days."
            ),
            metadata={
                "supplier_id": "SUP001",
                "supplier_name": "Test Supplier 1",
                "file_name": "supplier_SUP001.pdf",
                "page": 3,
                "chunk_id": "SUP001_chunk_003",
                "retrieval_source": "pinecone",
                "reranker_score": 0.91,
                "reranker_model": "test-reranker",
            },
        )
    ],
}


if __name__ == "__main__":

    print("\n" + "=" * 70)
    print("TESTING ANSWER GENERATION NODE")
    print("=" * 70)

    result = answer_generation_node(
        test_state
    )

    print("\n" + "=" * 70)
    print("NODE RESULT")
    print("=" * 70)

    print("\nFINAL ANSWER:")
    print(result.get("final_answer"))

    print("\nSOURCES:")

    for source in result.get("sources", []):
        print(source)

    print("\nERROR:")
    print(result.get("error"))

    print("\n" + "=" * 70)
    print("TEST COMPLETED")
    print("=" * 70)