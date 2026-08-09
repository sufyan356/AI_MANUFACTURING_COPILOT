# BACKEND/app/retriever/reranker.py

from typing import List

from langchain_core.documents import Document
from sentence_transformers import CrossEncoder


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_TOP_K = 3

# Good general-purpose CrossEncoder for semantic reranking.
DEFAULT_RERANKER_MODEL = (
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)


# ============================================================
# LOAD RERANKER MODEL
# ============================================================

_reranker_model = None


def get_reranker_model() -> CrossEncoder:
    """
    Load and cache the CrossEncoder reranker model.

    The model is loaded only once during the application
    lifetime and reused for subsequent queries.
    """

    global _reranker_model

    if _reranker_model is None:

        print("\n" + "=" * 70)
        print("LOADING CROSS-ENCODER RERANKER")
        print("=" * 70)

        print(
            f"\nModel: "
            f"{DEFAULT_RERANKER_MODEL}"
        )

        _reranker_model = CrossEncoder(
            DEFAULT_RERANKER_MODEL
        )

        print(
            "CrossEncoder loaded successfully."
        )

    return _reranker_model


# ============================================================
# RERANK DOCUMENTS
# ============================================================

def rerank_documents(
    query: str,
    documents: List[Document],
    top_k: int = DEFAULT_TOP_K,
) -> List[Document]:
    """
    Rerank hybrid-retrieved documents using a CrossEncoder.

    Flow:

        User Query
             ↓
        Hybrid Search
             ↓
        BM25 + Pinecone
             ↓
        Candidate Documents
             ↓
        CrossEncoder
             ↓
        Re-ranked Documents
             ↓
        Top-K

    Args:
        query:
            User's natural-language query.

        documents:
            Documents returned by hybrid_search().

        top_k:
            Number of final documents to return.

    Returns:
        List[Document]
        Documents sorted by CrossEncoder relevance score.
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

    print("\n" + "=" * 70)
    print("CROSS-ENCODER RERANKING")
    print("=" * 70)

    print(
        f"\nQuery: {query}"
    )

    print(
        f"Candidate documents: "
        f"{len(documents)}"
    )

    print(
        f"Requested Top-K: "
        f"{top_k}"
    )

    # ========================================================
    # STEP 1: PREPARE QUERY-DOCUMENT PAIRS
    # ========================================================

    print(
        "\n## PREPARING QUERY-DOCUMENT PAIRS"
    )

    pairs = []

    valid_documents = []

    for document in documents:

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
    # STEP 2: LOAD CROSS-ENCODER
    # ========================================================

    print(
        "\n## LOADING CROSS-ENCODER"
    )

    reranker_model = (
        get_reranker_model()
    )

    # ========================================================
    # STEP 3: PREDICT RELEVANCE SCORES
    # ========================================================

    print(
        "\n## CALCULATING RELEVANCE SCORES"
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
    # STEP 4: COMBINE DOCUMENTS + SCORES
    # ========================================================

    scored_documents = []

    for document, score in zip(
        valid_documents,
        scores,
    ):

        score = float(score)

        # ----------------------------------------------------
        # Copy metadata so the original Document metadata
        # is not unexpectedly modified.
        # ----------------------------------------------------

        metadata = dict(
            document.metadata
        )

        metadata[
            "reranker_score"
        ] = score

        metadata[
            "reranker_model"
        ] = DEFAULT_RERANKER_MODEL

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
    # STEP 5: SORT BY SCORE
    # ========================================================

    print(
        "\n## SORTING DOCUMENTS"
    )

    scored_documents.sort(
        key=lambda item: item[1],
        reverse=True,
    )

    # ========================================================
    # STEP 6: SELECT TOP-K
    # ========================================================

    final_top_k = min(
        top_k,
        len(scored_documents),
    )

    final_documents = [
        document
        for document, score
        in scored_documents[
            :final_top_k
        ]
    ]

    # ========================================================
    # TERMINAL OUTPUT
    # ========================================================

    print(
        "\n" + "-" * 70
    )

    print(
        "## RERANKED RESULTS"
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

        file_name = document.metadata.get(
            "file_name",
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
            f"Chunk ID       : "
            f"{chunk_id}"
        )

        print(
            f"File Name      : "
            f"{file_name}"
        )

        text_preview = (
            document.page_content
            .replace("\n", " ")
            .strip()
        )

        if len(text_preview) > 250:

            text_preview = (
                text_preview[:250]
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
        f"Valid candidates       : "
        f"{len(valid_documents)}"
    )

    print(
        f"Final documents        : "
        f"{len(final_documents)}"
    )

    print(
        f"Reranker model         : "
        f"{DEFAULT_RERANKER_MODEL}"
    )

    print(
        "\n" + "=" * 70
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

    Returns only the text from the final reranked documents.
    """

    reranked_documents = rerank_documents(
        query=query,
        documents=documents,
        top_k=top_k,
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

    from BACKEND.app.retrieval.hybrid_search import (
        hybrid_search,
    )

    print("\n" + "=" * 70)

    print(
        "MANUFACTURING RERANKER TEST"
    )

    print("=" * 70)

    # --------------------------------------------------------
    # Test query
    # --------------------------------------------------------

    test_query = (
        "Which suppliers have ISO certification "
        "and low defect rates?"
    )

    # --------------------------------------------------------
    # STEP 1: Hybrid retrieval
    # --------------------------------------------------------

    print(
        "\n## STEP 1: HYBRID RETRIEVAL"
    )

    candidate_documents = hybrid_search(
        query=test_query,
        bm25_top_k=5,
        pinecone_top_k=5,
    )

    print(
        f"\nHybrid candidates: "
        f"{len(candidate_documents)}"
    )

    # --------------------------------------------------------
    # STEP 2: CrossEncoder reranking
    # --------------------------------------------------------

    print(
        "\n## STEP 2: CROSS-ENCODER RERANKING"
    )

    final_documents = rerank_documents(
        query=test_query,
        documents=candidate_documents,
        top_k=3,
    )

    # --------------------------------------------------------
    # FINAL RESULTS
    # --------------------------------------------------------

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
                f"Chunk ID: "
                f"{document.metadata.get('chunk_id', 'N/A')}"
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