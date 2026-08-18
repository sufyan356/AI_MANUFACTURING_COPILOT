# BACKEND/app/retrieval/reranker.py

from typing import List, Optional, Set, Tuple
from langchain_core.documents import Document
from ..model_config.rerank_model import get_reranker_model
from ..config import RERANKER_MODEL

DEFAULT_TOP_K = 3

# ============================================================
# DOCUMENT IDENTITY
# ============================================================

def _get_document_identity(
    document: Document,
) -> str:
    """
    Return a stable identity for a retrieved document.

    Priority:

        1. chunk_id
        2. file_name + page
        3. supplier_id + file_name
        4. page_content hash

    This prevents BM25 and Pinecone from returning the
    exact same evidence twice.
    """

    metadata = document.metadata

    chunk_id = metadata.get(
        "chunk_id"
    )

    if chunk_id:
        return f"chunk::{chunk_id}"

    file_name = metadata.get(
        "file_name"
    )

    page = metadata.get(
        "page"
    )

    if file_name and page:
        return (
            f"file_page::{file_name}::{page}"
        )

    supplier_id = metadata.get(
        "supplier_id"
    )

    if supplier_id and file_name:
        return (
            f"supplier_file::{supplier_id}::{file_name}"
        )

    return (
        "content::"
        + str(hash(document.page_content))
    )


# ============================================================
# SUPPLIER IDENTITY
# ============================================================

def _get_supplier_identity(
    document: Document,
) -> str:
    """
    Return supplier identity.

    Used to prevent the final Top-K from containing
    multiple documents from the same supplier.
    """

    metadata = document.metadata

    supplier_id = metadata.get(
        "supplier_id"
    )

    if supplier_id:
        return str(supplier_id)

    supplier_name = metadata.get(
        "supplier_name"
    )

    if supplier_name:
        return str(supplier_name)

    return _get_document_identity(
        document
    )


# ============================================================
# DEDUPLICATE RETRIEVED DOCUMENTS
# ============================================================

def deduplicate_documents(
    documents: List[Document],
) -> List[Document]:
    """
    Remove duplicate evidence documents.

    BM25 and Pinecone can retrieve the same chunk.
    We keep the first occurrence while preserving
    all original metadata.
    """

    if not documents:
        return []

    unique_documents = []

    seen: Set[str] = set()

    for document in documents:

        identity = _get_document_identity(
            document
        )

        if identity in seen:
            continue

        seen.add(identity)

        unique_documents.append(
            document
        )

    return unique_documents


# ============================================================
# RERANK DOCUMENTS
# ============================================================

def rerank_documents(
    query: str,
    documents: List[Document],
    top_k: int = DEFAULT_TOP_K,
    unique_suppliers: bool = True,
) -> List[Document]:
    """
    Rerank hybrid-retrieved documents using a CrossEncoder.

    Pipeline:

        User Query
             |
             v
        Hybrid Search
             |
             +------ BM25
             |
             +------ Pinecone
             |
             v
        Deduplication
             |
             v
        CrossEncoder
             |
             v
        Relevance Scores
             |
             v
        Supplier Diversity Filter
             |
             v
        Final Top-K Evidence


    Args:
        query:
            User's natural-language query.

        documents:
            Documents returned by hybrid_search().

        top_k:
            Number of final documents.

        unique_suppliers:
            If True, only one document per supplier is
            returned in the final Top-K.

    Returns:
        List[Document]
        Re-ranked and deduplicated documents.
    """

    # ========================================================
    # VALIDATION
    # ========================================================

    if not query or not query.strip():

        raise ValueError(
            "Query cannot be empty."
        )

    if top_k <= 0:

        raise ValueError(
            "top_k must be greater than 0."
        )

    if not documents:

        print(
            "\nNo documents received for reranking."
        )

        return []

    # ========================================================
    # HEADER
    # ========================================================

    print("\n" + "=" * 70)
    print("CROSS-ENCODER RERANKING")
    print("=" * 70)

    print(
        f"\nQuery: {query}"
    )

    print(
        f"Input candidate documents: "
        f"{len(documents)}"
    )

    print(
        f"Requested Top-K: "
        f"{top_k}"
    )

    print(
        f"Unique suppliers required: "
        f"{unique_suppliers}"
    )

    # ========================================================
    # STEP 1: DEDUPLICATE HYBRID RESULTS
    # ========================================================

    print(
        "\n## STEP 1: DEDUPLICATING HYBRID RESULTS"
    )

    unique_documents = deduplicate_documents(
        documents
    )

    print(
        f"Original candidates : "
        f"{len(documents)}"
    )

    print(
        f"Unique evidence     : "
        f"{len(unique_documents)}"
    )

    removed_duplicates = (
        len(documents)
        - len(unique_documents)
    )

    print(
        f"Duplicates removed  : "
        f"{removed_duplicates}"
    )

    if not unique_documents:

        print(
            "\nNo unique documents available."
        )

        return []

    # ========================================================
    # STEP 2: PREPARE QUERY-DOCUMENT PAIRS
    # ========================================================

    print(
        "\n## STEP 2: PREPARING QUERY-DOCUMENT PAIRS"
    )

    pairs = []

    valid_documents = []

    for document in unique_documents:

        text = (
            document.page_content
            if document.page_content
            else ""
        )

        text = text.strip()

        if not text:
            continue

        pairs.append(
            [
                query,
                text,
            ]
        )

        valid_documents.append(
            document
        )

    if not pairs:

        print(
            "No valid document text available."
        )

        return []

    print(
        f"Valid documents: "
        f"{len(valid_documents)}"
    )

    # ========================================================
    # STEP 3: LOAD CROSS-ENCODER
    # ========================================================

    print(
        "\n## STEP 3: LOADING CROSS-ENCODER"
    )

    reranker_model = get_reranker_model()

    # ========================================================
    # STEP 4: CALCULATE RELEVANCE SCORES
    # ========================================================

    print(
        "\n## STEP 4: CALCULATING RELEVANCE SCORES"
    )

    try:

        scores = reranker_model.predict(
            pairs
        )

    except Exception as e:

        raise RuntimeError(
            "CrossEncoder reranking failed: "
            f"{str(e)}"
        ) from e

    print(
        "Relevance scores calculated successfully."
    )

    # ========================================================
    # STEP 5: ATTACH RERANKER SCORES
    # ========================================================

    print(
        "\n## STEP 5: ATTACHING RERANKER SCORES"
    )

    scored_documents: List[
        Tuple[Document, float]
    ] = []

    for document, score in zip(
        valid_documents,
        scores,
    ):

        score = float(score)

        metadata = dict(
            document.metadata
        )

        # ----------------------------------------------------
        # Preserve existing retrieval information
        # ----------------------------------------------------

        metadata[
            "reranker_score"
        ] = score

        metadata[
            "reranker_model"
        ] = RERANKER_MODEL

        # ----------------------------------------------------
        # Create a new Document
        # ----------------------------------------------------

        reranked_document = Document(
            page_content=document.page_content,
            metadata=metadata,
        )

        scored_documents.append(
            (
                reranked_document,
                score,
            )
        )

    # ========================================================
    # STEP 6: SORT BY CROSS-ENCODER SCORE
    # ========================================================

    print(
        "\n## STEP 6: SORTING BY RELEVANCE"
    )

    scored_documents.sort(
        key=lambda item: item[1],
        reverse=True,
    )

    # ========================================================
    # STEP 7: SHOW ALL RERANKED CANDIDATES
    # ========================================================

    print(
        "\n" + "-" * 70
    )

    print(
        "## ALL RERANKED CANDIDATES"
    )

    print(
        "-" * 70
    )

    for rank, (
        document,
        score,
    ) in enumerate(
        scored_documents,
        start=1,
    ):

        supplier_id = document.metadata.get(
            "supplier_id",
            "N/A",
        )

        supplier_name = document.metadata.get(
            "supplier_name",
            "N/A",
        )

        retrieval_source = document.metadata.get(
            "retrieval_source",
            "N/A",
        )

        print(
            f"\nCandidate {rank}"
        )

        print(
            f"Reranker Score : "
            f"{score:.6f}"
        )

        print(
            f"Supplier ID    : "
            f"{supplier_id}"
        )

        print(
            f"Supplier Name  : "
            f"{supplier_name}"
        )

        print(
            f"Retrieval Source: "
            f"{retrieval_source}"
        )

    # ========================================================
    # STEP 8: SUPPLIER DIVERSITY FILTER
    # ========================================================

    print(
        "\n## STEP 7: APPLYING FINAL EVIDENCE FILTER"
    )

    final_documents: List[Document] = []

    seen_suppliers: Set[str] = set()

    skipped_supplier_duplicates = 0

    for document, score in scored_documents:

        if len(final_documents) >= top_k:
            break

        supplier_identity = (
            _get_supplier_identity(
                document
            )
        )

        # ----------------------------------------------------
        # One evidence document per supplier
        # ----------------------------------------------------

        if (
            unique_suppliers
            and supplier_identity in seen_suppliers
        ):

            skipped_supplier_duplicates += 1

            continue

        seen_suppliers.add(
            supplier_identity
        )

        final_documents.append(
            document
        )

    print(
        f"Final evidence documents: "
        f"{len(final_documents)}"
    )

    print(
        f"Supplier duplicates skipped: "
        f"{skipped_supplier_duplicates}"
    )

    # ========================================================
    # STEP 9: FINAL RESULTS
    # ========================================================

    print(
        "\n" + "-" * 70
    )

    print(
        "## FINAL RERANKED RESULTS"
    )

    print(
        "-" * 70
    )

    for rank, document in enumerate(
        final_documents,
        start=1,
    ):

        score = document.metadata.get(
            "reranker_score",
            0.0,
        )

        supplier_id = document.metadata.get(
            "supplier_id",
            "N/A",
        )

        supplier_name = document.metadata.get(
            "supplier_name",
            "N/A",
        )

        retrieval_source = document.metadata.get(
            "retrieval_source",
            "N/A",
        )

        file_name = document.metadata.get(
            "file_name",
            "N/A",
        )

        page = document.metadata.get(
            "page",
            "N/A",
        )

        chunk_id = document.metadata.get(
            "chunk_id",
            "N/A",
        )

        print(
            f"\nResult {rank}"
        )

        print(
            f"Reranker Score : "
            f"{float(score):.6f}"
        )

        print(
            f"Supplier ID    : "
            f"{supplier_id}"
        )

        print(
            f"Supplier Name  : "
            f"{supplier_name}"
        )

        print(
            f"Retrieval Source: "
            f"{retrieval_source}"
        )

        print(
            f"File Name      : "
            f"{file_name}"
        )

        print(
            f"Page           : "
            f"{page}"
        )

        print(
            f"Chunk ID       : "
            f"{chunk_id}"
        )

        text_preview = (
            document.page_content
            .replace("\n", " ")
            .strip()
        )

        if len(text_preview) > 300:

            text_preview = (
                text_preview[:300]
                + "..."
            )

        print(
            f"Text Preview   : "
            f"{text_preview}"
        )

    # ========================================================
    # FINAL SUMMARY
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "RERANKING SUMMARY"
    )

    print(
        "=" * 70
    )

    print(
        f"Query                  : "
        f"{query}"
    )

    print(
        f"Input candidates       : "
        f"{len(documents)}"
    )

    print(
        f"Unique evidence        : "
        f"{len(unique_documents)}"
    )

    print(
        f"Valid candidates       : "
        f"{len(valid_documents)}"
    )

    print(
        f"Final documents        : "
        f"{len(final_documents)}"
    )

    print(
        f"Unique suppliers       : "
        f"{len(seen_suppliers)}"
    )

    print(
        f"Reranker model         : "
        f"{RERANKER_MODEL}"
    )

    print(
        f"Supplier diversity     : "
        f"{unique_suppliers}"
    )

    print(
        "\n" + "=" * 70
    )

    return final_documents


# ============================================================
# RETRIEVE + RERANK PIPELINE
# ============================================================

def retrieve_and_rerank(
    query: str,
    eligible_supplier_ids: Optional[List[str]] = None,
    bm25_top_k: int = 5,
    pinecone_top_k: int = 5,
    rerank_top_k: int = DEFAULT_TOP_K,
) -> List[Document]:
    """
    Complete retrieval pipeline.

        Query
          |
          v
        Hybrid Search
          |
          +---- BM25
          |
          +---- Pinecone
          |
          v
        Supplier Filter
          |
          v
        Deduplication
          |
          v
        CrossEncoder
          |
          v
        Final Evidence

    eligible_supplier_ids:
        Optional list of suppliers that have already passed
        hard business/database constraints.

    Example:

        [
            "SUP001",
            "SUP003",
            "SUP004",
            "SUP005",
            "SUP006",
        ]
    """

    # Import here to avoid circular import problems
    # when this module is imported by hybrid_search.py.
    from BACKEND.app.retrieval.hybrid_search import (
        hybrid_search,
    )

    if not query or not query.strip():

        raise ValueError(
            "Query cannot be empty."
        )

    print("\n" + "=" * 70)
    print("RETRIEVE + RERANK PIPELINE")
    print("=" * 70)

    print(
        f"\nQuery: {query}"
    )

    if eligible_supplier_ids:

        print(
            "\nEligible suppliers:"
        )

        for supplier_id in eligible_supplier_ids:

            print(
                f"  - {supplier_id}"
            )

    else:

        print(
            "\nEligible suppliers:"
        )

        print(
            "  - None supplied"
        )

    # ========================================================
    # STEP 1: HYBRID SEARCH
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 1: HYBRID RETRIEVAL")
    print("#" * 70)

    candidate_documents = hybrid_search(
        query=query,
        bm25_top_k=bm25_top_k,
        pinecone_top_k=pinecone_top_k,
        eligible_supplier_ids=eligible_supplier_ids,
    )

    print(
        f"\nHybrid candidates: "
        f"{len(candidate_documents)}"
    )

    # ========================================================
    # STEP 2: RERANK
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 2: CROSS-ENCODER RERANKING")
    print("#" * 70)

    final_documents = rerank_documents(
        query=query,
        documents=candidate_documents,
        top_k=rerank_top_k,
        unique_suppliers=True,
    )

    # ========================================================
    # PIPELINE SUMMARY
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "RETRIEVE + RERANK SUMMARY"
    )

    print(
        "=" * 70
    )

    print(
        f"Query               : "
        f"{query}"
    )

    print(
        f"Eligible suppliers  : "
        f"{len(eligible_supplier_ids or [])}"
    )

    print(
        f"Hybrid candidates   : "
        f"{len(candidate_documents)}"
    )

    print(
        f"Final evidence      : "
        f"{len(final_documents)}"
    )

    print(
        "Pipeline            : "
        "BM25 + Pinecone + CrossEncoder"
    )

    print(
        "=" * 70
    )

    return final_documents


# ============================================================
# CONVENIENCE FUNCTION
# ============================================================

def rerank_text(
    query: str,
    documents: List[Document],
    top_k: int = DEFAULT_TOP_K,
) -> List[str]:
    """
    Convenience helper.

    Returns only the text from final reranked documents.
    """

    reranked_documents = rerank_documents(
        query=query,
        documents=documents,
        top_k=top_k,
        unique_suppliers=True,
    )

    return [
        document.page_content
        for document
        in reranked_documents
    ]


# ============================================================
# DEBUG / TEST
# ============================================================

if __name__ == "__main__":

    print("\n" + "=" * 70)
    print("MANUFACTURING RERANKER TEST")
    print("=" * 70)

    # --------------------------------------------------------
    # Test query
    # --------------------------------------------------------

    test_query = (
        "Which suppliers have ISO certification "
        "and low defect rates?"
    )

    # --------------------------------------------------------
    # These IDs represent suppliers that have already
    # passed the structured/hard business constraints.
    #
    # In your actual LangGraph pipeline these should come
    # from your structured PostgreSQL filtering node.
    # --------------------------------------------------------

    eligible_supplier_ids = [
        "SUP001",
        "SUP003",
        "SUP004",
        "SUP005",
        "SUP006",
    ]

    print(
        "\nEligible suppliers:"
    )

    for supplier_id in eligible_supplier_ids:

        print(
            f"  - {supplier_id}"
        )

    # --------------------------------------------------------
    # COMPLETE RETRIEVE + RERANK PIPELINE
    # --------------------------------------------------------

    final_documents = retrieve_and_rerank(
        query=test_query,
        eligible_supplier_ids=eligible_supplier_ids,
        bm25_top_k=5,
        pinecone_top_k=5,
        rerank_top_k=3,
    )

    # ========================================================
    # FINAL DOCUMENTS
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "FINAL RERANKED DOCUMENTS"
    )

    print(
        "=" * 70
    )

    if not final_documents:

        print(
            "\nNo documents returned."
        )

    else:

        for index, document in enumerate(
            final_documents,
            start=1,
        ):

            print(
                f"\n{'-' * 70}"
            )

            print(
                f"Document {index}"
            )

            print(
                f"Reranker Score: "
                f"{document.metadata.get('reranker_score', 0.0):.6f}"
            )

            print(
                f"Supplier ID: "
                f"{document.metadata.get('supplier_id', 'N/A')}"
            )

            print(
                f"Supplier Name: "
                f"{document.metadata.get('supplier_name', 'N/A')}"
            )

            print(
                f"File: "
                f"{document.metadata.get('file_name', 'N/A')}"
            )

            print(
                f"Page: "
                f"{document.metadata.get('page', 'N/A')}"
            )

            print(
                f"Chunk ID: "
                f"{document.metadata.get('chunk_id', 'N/A')}"
            )

            print(
                f"Retrieval Source: "
                f"{document.metadata.get('retrieval_source', 'N/A')}"
            )

            print(
                "\nContent:"
            )

            print(
                document.page_content
            )

    print(
        "\n" + "=" * 70
    )

    print(
        "RERANKER TEST COMPLETED"
    )

    print("=" * 70)