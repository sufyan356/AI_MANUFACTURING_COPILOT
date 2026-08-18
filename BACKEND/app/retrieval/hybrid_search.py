# BACKEND/app/retrieval/hybrid_search.py

from typing import Any, Dict, List, Optional

import numpy as np
from rank_bm25 import BM25Okapi
from langchain_core.documents import Document

from BACKEND.app.database.connection import SessionLocal
from BACKEND.app.database.model import ContextChunks
from BACKEND.app.model_config.embedding import get_embedding_model
from BACKEND.app.model_config.pinecone_index import get_pinecone_index


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_BM25_TOP_K = 5
DEFAULT_PINECONE_TOP_K = 5


# ============================================================
# HELPER: GET PINECONE VALUE
# ============================================================

def _get_match_value(
    match: Any,
    field: str,
    default: Any = None,
) -> Any:

    value = getattr(
        match,
        field,
        None,
    )

    if value is not None:
        return value

    if isinstance(match, dict):
        return match.get(
            field,
            default,
        )

    return default


# ============================================================
# TOKENIZER
# ============================================================

def _tokenize(text: str) -> List[str]:

    if not text:
        return []

    return (
        text.lower()
        .strip()
        .split()
    )


# ============================================================
# NORMALIZE SUPPLIER IDS
# ============================================================

def _normalize_supplier_ids(
    eligible_supplier_ids: Optional[List[str]],
) -> Optional[List[str]]:

    if not eligible_supplier_ids:
        return None

    normalized_ids = []

    for supplier_id in eligible_supplier_ids:

        if supplier_id is None:
            continue

        supplier_id = str(
            supplier_id
        ).strip()

        if not supplier_id:
            continue

        normalized_ids.append(
            supplier_id
        )

    normalized_ids = list(
        dict.fromkeys(
            normalized_ids
        )
    )

    if not normalized_ids:
        return None

    return normalized_ids


# ============================================================
# GET CHUNKS FROM POSTGRESQL
# ============================================================

def get_chunks_from_db(
    eligible_supplier_ids: Optional[List[str]] = None,
) -> List[ContextChunks]:

    db = SessionLocal()

    try:

        query = db.query(
            ContextChunks
        )

        if eligible_supplier_ids:

            query = query.filter(
                ContextChunks.supplier_id.in_(
                    eligible_supplier_ids
                )
            )

        chunks = (
            query
            .order_by(
                ContextChunks.id
            )
            .all()
        )

        return chunks

    except Exception as e:

        raise RuntimeError(
            "Failed to retrieve context chunks "
            f"from PostgreSQL: {str(e)}"
        ) from e

    finally:

        db.close()


# ============================================================
# BUILD BM25 INDEX
# ============================================================

def build_bm25(
    chunks: List[ContextChunks],
) -> Optional[BM25Okapi]:

    if not chunks:
        return None

    tokenized_documents = []

    for chunk in chunks:

        tokens = _tokenize(
            chunk.chunk_text
        )

        tokenized_documents.append(
            tokens
        )

    if not any(
        tokenized_documents
    ):
        return None

    return BM25Okapi(
        tokenized_documents
    )


# ============================================================
# BM25 SEARCH
# ============================================================

def bm25_search(
    query: str,
    top_k: int = DEFAULT_BM25_TOP_K,
    eligible_supplier_ids: Optional[List[str]] = None,
) -> List[Document]:

    if not query or not query.strip():

        raise ValueError(
            "Query cannot be empty."
        )

    if top_k <= 0:

        raise ValueError(
            "top_k must be greater than 0."
        )

    eligible_supplier_ids = (
        _normalize_supplier_ids(
            eligible_supplier_ids
        )
    )

    print("\n" + "=" * 70)
    print("BM25 SEARCH")
    print("=" * 70)

    print(
        f"\nQuery: {query}"
    )

    print(
        f"Top-K: {top_k}"
    )

    if eligible_supplier_ids:

        print(
            "\nSupplier Filter:"
        )

        for supplier_id in (
            eligible_supplier_ids
        ):

            print(
                f"  - {supplier_id}"
            )

    # --------------------------------------------------------
    # LOAD CHUNKS
    # --------------------------------------------------------

    print(
        "\n## LOADING CHUNKS FROM POSTGRESQL"
    )

    chunks = get_chunks_from_db(
        eligible_supplier_ids=(
            eligible_supplier_ids
        )
    )

    print(
        f"PostgreSQL chunks: {len(chunks)}"
    )

    if not chunks:

        print(
            "No chunks found in PostgreSQL."
        )

        return []

    # --------------------------------------------------------
    # BUILD BM25
    # --------------------------------------------------------

    print(
        "\n## BUILDING BM25 INDEX"
    )

    bm25_index = build_bm25(
        chunks
    )

    if bm25_index is None:

        print(
            "Unable to build BM25 index."
        )

        return []

    print(
        "BM25 index created successfully."
    )

    # --------------------------------------------------------
    # QUERY TOKENIZATION
    # --------------------------------------------------------

    tokenized_query = _tokenize(
        query
    )

    if not tokenized_query:
        return []

    # --------------------------------------------------------
    # CALCULATE SCORES
    # --------------------------------------------------------

    scores = bm25_index.get_scores(
        tokenized_query
    )

    # --------------------------------------------------------
    # TOP-K
    # --------------------------------------------------------

    actual_top_k = min(
        top_k,
        len(chunks),
    )

    top_indices = np.argsort(
        scores
    )[-actual_top_k:][::-1]

    # --------------------------------------------------------
    # DOCUMENTS
    # --------------------------------------------------------

    documents: List[Document] = []

    print(
        "\n## BM25 RESULTS"
    )

    print(
        "-" * 70
    )

    for rank, index in enumerate(
        top_indices,
        start=1,
    ):

        index = int(index)

        chunk = chunks[index]

        score = float(
            scores[index]
        )

        metadata = {

            "chunk_id": chunk.chunk_id,

            "doc_id": chunk.doc_id,

            "supplier_id": (
                chunk.supplier_id
                or "Unknown"
            ),

            "supplier_name": (
                chunk.supplier_name
                or "Unknown"
            ),

            "file_name": (
                chunk.file_name
                or "Unknown"
            ),

            "file_type": (
                chunk.file_type
                or "Unknown"
            ),

            # ------------------------------------------------
            # NORMALIZED PAGE FIELD
            # ------------------------------------------------
            "page": chunk.page_number,

            "chunk_index": chunk.chunk_index,

            "bm25_score": score,

            "retrieval_source": "bm25",

            "retrieval_rank": rank,
        }

        document = Document(
            page_content=chunk.chunk_text,
            metadata=metadata,
        )

        documents.append(
            document
        )

        print(
            f"\nResult {rank}"
        )

        print(
            f"BM25 Score   : {score:.6f}"
        )

        print(
            f"Chunk ID      : "
            f"{chunk.chunk_id}"
        )

        print(
            f"Supplier ID   : "
            f"{chunk.supplier_id or 'N/A'}"
        )

        print(
            f"Supplier Name : "
            f"{chunk.supplier_name or 'N/A'}"
        )

        print(
            f"File          : "
            f"{chunk.file_name or 'N/A'}"
        )

        print(
            f"Page          : "
            f"{chunk.page_number or 'N/A'}"
        )

    print(
        "\nBM25 documents retrieved: "
        f"{len(documents)}"
    )

    return documents


# ============================================================
# PINECONE SEARCH
# ============================================================

def pinecone_search(
    query: str,
    top_k: int = DEFAULT_PINECONE_TOP_K,
    metadata_filter: Optional[Dict[str, Any]] = None,
    eligible_supplier_ids: Optional[List[str]] = None,
) -> List[Document]:

    if not query or not query.strip():

        raise ValueError(
            "Query cannot be empty."
        )

    if top_k <= 0:

        raise ValueError(
            "top_k must be greater than 0."
        )

    eligible_supplier_ids = (
        _normalize_supplier_ids(
            eligible_supplier_ids
        )
    )

    print("\n" + "=" * 70)
    print("PINECONE SEMANTIC SEARCH")
    print("=" * 70)

    print(
        f"\nQuery: {query}"
    )

    print(
        f"Top-K: {top_k}"
    )

    if eligible_supplier_ids:

        print(
            "\nSupplier Filter:"
        )

        print(
            eligible_supplier_ids
        )

    # --------------------------------------------------------
    # QUERY EMBEDDING
    # --------------------------------------------------------

    print(
        "\n## GENERATING QUERY EMBEDDING"
    )

    embedding_model = (
        get_embedding_model()
    )

    query_embedding = (
        embedding_model.embed_query(
            query
        )
    )

    print(
        "Query embedding generated successfully."
    )

    print(
        f"Embedding dimension: "
        f"{len(query_embedding)}"
    )

    # --------------------------------------------------------
    # CONNECT TO PINECONE
    # --------------------------------------------------------

    print(
        "\n## CONNECTING TO PINECONE"
    )

    pinecone_index = (
        get_pinecone_index()
    )

    print(
        "Connected to Pinecone index."
    )

    # --------------------------------------------------------
    # BUILD METADATA FILTER
    # --------------------------------------------------------

    final_metadata_filter = {}

    if metadata_filter:

        final_metadata_filter.update(
            metadata_filter
        )

    if eligible_supplier_ids:

        final_metadata_filter[
            "supplier_id"
        ] = {
            "$in": eligible_supplier_ids
        }

    if final_metadata_filter:

        print(
            "\nPinecone Metadata Filter:"
        )

        print(
            final_metadata_filter
        )

    # --------------------------------------------------------
    # QUERY PINECONE
    # --------------------------------------------------------

    print(
        "\n## SEARCHING PINECONE"
    )

    query_arguments = {

        "vector": query_embedding,

        "top_k": top_k,

        "include_metadata": True,
    }

    if final_metadata_filter:

        query_arguments[
            "filter"
        ] = final_metadata_filter

    try:

        result = pinecone_index.query(
            **query_arguments
        )

    except Exception as e:

        raise RuntimeError(
            "Pinecone search failed: "
            f"{str(e)}"
        ) from e

    # --------------------------------------------------------
    # GET MATCHES
    # --------------------------------------------------------

    matches = _get_match_value(
        result,
        "matches",
        [],
    )

    if matches is None:
        matches = []

    print(
        f"Pinecone matches received: "
        f"{len(matches)}"
    )

    if not matches:

        print(
            "No Pinecone matches found."
        )

        return []

    # --------------------------------------------------------
    # CONVERT TO DOCUMENTS
    # --------------------------------------------------------

    documents: List[Document] = []

    print(
        "\n## PINECONE RESULTS"
    )

    print(
        "-" * 70
    )

    for rank, match in enumerate(
        matches,
        start=1,
    ):

        pinecone_id = _get_match_value(
            match,
            "id",
            "",
        )

        score = _get_match_value(
            match,
            "score",
            0.0,
        )

        metadata = _get_match_value(
            match,
            "metadata",
            {},
        )

        if metadata is None:
            metadata = {}

        metadata = dict(
            metadata
        )

        # ----------------------------------------------------
        # NORMALIZE PAGE METADATA
        # ----------------------------------------------------
        #
        # Pinecone may contain either:
        #
        #     page
        #
        # or:
        #
        #     page_number
        #
        # The rest of the retrieval pipeline uses "page".
        #
        # ----------------------------------------------------

        if "page" not in metadata:
            metadata["page"] = metadata.get(
                "page_number"
            )

        chunk_id = str(
            pinecone_id
        )

        text = metadata.get(
            "text",
            "",
        )

        if not text:

            print(
                f"\nWARNING: Match {rank} "
                "does not contain text metadata."
            )

            continue

        # ----------------------------------------------------
        # FINAL SUPPLIER SAFETY CHECK
        # ----------------------------------------------------

        supplier_id = metadata.get(
            "supplier_id"
        )

        if (
            eligible_supplier_ids
            and supplier_id not in
            eligible_supplier_ids
        ):

            print(
                f"\nWARNING: Match {rank} "
                f"returned supplier {supplier_id}, "
                "which is not eligible. Skipping."
            )

            continue

        # ----------------------------------------------------
        # RETRIEVAL METADATA
        # ----------------------------------------------------

        metadata[
            "chunk_id"
        ] = chunk_id

        metadata[
            "pinecone_id"
        ] = chunk_id

        metadata[
            "pinecone_score"
        ] = float(
            score
        )

        metadata[
            "retrieval_source"
        ] = "pinecone"

        metadata[
            "retrieval_rank"
        ] = rank

        document = Document(
            page_content=text,
            metadata=metadata,
        )

        documents.append(
            document
        )

        print(
            f"\nResult {rank}"
        )

        print(
            f"Similarity Score : "
            f"{float(score):.6f}"
        )

        print(
            f"Chunk ID          : "
            f"{chunk_id}"
        )

        print(
            f"Supplier ID       : "
            f"{metadata.get('supplier_id', 'N/A')}"
        )

        print(
            f"Supplier Name     : "
            f"{metadata.get('supplier_name', 'N/A')}"
        )

        print(
            f"File              : "
            f"{metadata.get('file_name', 'N/A')}"
        )

        print(
            f"Page              : "
            f"{metadata.get('page', 'N/A')}"
        )

    print(
        "\nPinecone documents retrieved: "
        f"{len(documents)}"
    )

    return documents


# ============================================================
# DEDUPLICATION
# ============================================================

def _deduplicate_documents(
    documents: List[Document],
) -> List[Document]:

    unique_documents: List[
        Document
    ] = []

    seen_chunk_ids = set()

    seen_texts = set()

    for document in documents:

        chunk_id = document.metadata.get(
            "chunk_id"
        )

        # ----------------------------------------------------
        # Prefer chunk ID
        # ----------------------------------------------------

        if chunk_id:

            if chunk_id in seen_chunk_ids:
                continue

            seen_chunk_ids.add(
                chunk_id
            )

            unique_documents.append(
                document
            )

            continue

        # ----------------------------------------------------
        # Fallback to content
        # ----------------------------------------------------

        text = (
            document.page_content
            .strip()
        )

        if not text:
            continue

        if text in seen_texts:
            continue

        seen_texts.add(
            text
        )

        unique_documents.append(
            document
        )

    return unique_documents


# ============================================================
# HYBRID SEARCH
# ============================================================

def hybrid_search(
    query: str,
    bm25_top_k: int = DEFAULT_BM25_TOP_K,
    pinecone_top_k: int = DEFAULT_PINECONE_TOP_K,
    metadata_filter: Optional[Dict[str, Any]] = None,
    eligible_supplier_ids: Optional[List[str]] = None,
) -> List[Document]:

    if not query or not query.strip():

        raise ValueError(
            "Query cannot be empty."
        )

    if bm25_top_k <= 0:

        raise ValueError(
            "bm25_top_k must be greater than 0."
        )

    if pinecone_top_k <= 0:

        raise ValueError(
            "pinecone_top_k must be greater than 0."
        )

    eligible_supplier_ids = (
        _normalize_supplier_ids(
            eligible_supplier_ids
        )
    )

    print("\n" + "=" * 70)
    print("HYBRID SEARCH")
    print("=" * 70)

    print(
        f"\nQuery: {query}"
    )

    print(
        f"BM25 Top-K: {bm25_top_k}"
    )

    print(
        f"Pinecone Top-K: {pinecone_top_k}"
    )

    if eligible_supplier_ids:

        print(
            "\nEligible Supplier IDs:"
        )

        for supplier_id in (
            eligible_supplier_ids
        ):

            print(
                f"  - {supplier_id}"
            )

    else:

        print(
            "\nEligible Supplier IDs:"
        )

        print(
            "  None — searching all suppliers"
        )

    # ========================================================
    # STEP 1: BM25
    # ========================================================

    print(
        "\n" + "#" * 70
    )

    print(
        "# STEP 1: BM25 RETRIEVAL"
    )

    print(
        "#" * 70
    )

    bm25_documents = bm25_search(
        query=query,
        top_k=bm25_top_k,
        eligible_supplier_ids=(
            eligible_supplier_ids
        ),
    )

    # ========================================================
    # STEP 2: PINECONE
    # ========================================================

    print(
        "\n" + "#" * 70
    )

    print(
        "# STEP 2: PINECONE RETRIEVAL"
    )

    print(
        "#" * 70
    )

    pinecone_documents = pinecone_search(
        query=query,
        top_k=pinecone_top_k,
        metadata_filter=metadata_filter,
        eligible_supplier_ids=(
            eligible_supplier_ids
        ),
    )

    # ========================================================
    # STEP 3: COMBINE
    # ========================================================

    print(
        "\n" + "#" * 70
    )

    print(
        "# STEP 3: COMBINING RESULTS"
    )

    print(
        "#" * 70
    )

    combined_documents = (
        bm25_documents
        +
        pinecone_documents
    )

    print(
        f"BM25 documents      : "
        f"{len(bm25_documents)}"
    )

    print(
        f"Pinecone documents  : "
        f"{len(pinecone_documents)}"
    )

    print(
        f"Combined candidates : "
        f"{len(combined_documents)}"
    )

    # ========================================================
    # STEP 4: DEDUPLICATION
    # ========================================================

    print(
        "\n" + "#" * 70
    )

    print(
        "# STEP 4: DEDUPLICATION"
    )

    print(
        "#" * 70
    )

    unique_documents = (
        _deduplicate_documents(
            combined_documents
        )
    )

    print(
        f"Unique candidates: "
        f"{len(unique_documents)}"
    )

    # ========================================================
    # STEP 5: FINAL SUPPLIER SAFETY FILTER
    # ========================================================

    if eligible_supplier_ids:

        filtered_documents = []

        for document in (
            unique_documents
        ):

            supplier_id = (
                document.metadata.get(
                    "supplier_id"
                )
            )

            if supplier_id in (
                eligible_supplier_ids
            ):

                filtered_documents.append(
                    document
                )

        unique_documents = (
            filtered_documents
        )

        print(
            "\nFinal supplier safety filter applied."
        )

        print(
            f"Eligible evidence documents: "
            f"{len(unique_documents)}"
        )

    # ========================================================
    # SUMMARY
    # ========================================================

    print(
        "\n" + "=" * 70
    )

    print(
        "HYBRID SEARCH SUMMARY"
    )

    print(
        "=" * 70
    )

    print(
        f"Query               : {query}"
    )

    if eligible_supplier_ids:

        print(
            f"Eligible suppliers  : "
            f"{len(eligible_supplier_ids)}"
        )

    else:

        print(
            "Eligible suppliers  : All"
        )

    print(
        f"BM25 results        : "
        f"{len(bm25_documents)}"
    )

    print(
        f"Pinecone results    : "
        f"{len(pinecone_documents)}"
    )

    print(
        f"Combined candidates : "
        f"{len(combined_documents)}"
    )

    print(
        f"Unique candidates   : "
        f"{len(unique_documents)}"
    )

    print(
        "Retrieval method    : "
        "BM25 + Pinecone"
    )

    print(
        "=" * 70
    )

    return unique_documents


# ============================================================
# SIMPLE TEXT HELPER
# ============================================================

def hybrid_search_text(
    query: str,
    bm25_top_k: int = DEFAULT_BM25_TOP_K,
    pinecone_top_k: int = DEFAULT_PINECONE_TOP_K,
    eligible_supplier_ids: Optional[List[str]] = None,
) -> List[str]:

    documents = hybrid_search(
        query=query,
        bm25_top_k=bm25_top_k,
        pinecone_top_k=pinecone_top_k,
        eligible_supplier_ids=(
            eligible_supplier_ids
        ),
    )

    return [
        document.page_content
        for document in documents
    ]


# ============================================================
# DEBUG / TEST
# ============================================================

if __name__ == "__main__":

    print("\n" + "=" * 70)

    print(
        "MANUFACTURING HYBRID SEARCH TEST"
    )

    print("=" * 70)

    test_query = (
        "Which suppliers have ISO certification "
        "and low defect rates?"
    )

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

    for supplier_id in (
        eligible_supplier_ids
    ):

        print(
            f"  - {supplier_id}"
        )

    results = hybrid_search(

        query=test_query,

        bm25_top_k=5,

        pinecone_top_k=5,

        eligible_supplier_ids=(
            eligible_supplier_ids
        ),
    )

    print(
        "\n" + "=" * 70
    )

    print(
        "FINAL HYBRID RETRIEVED DOCUMENTS"
    )

    print("=" * 70)

    if not results:

        print(
            "\nNo documents retrieved."
        )

    else:

        for index, document in enumerate(
            results,
            start=1,
        ):

            print(
                f"\n{'-' * 70}"
            )

            print(
                f"Document {index}"
            )

            print(
                f"Chunk ID: "
                f"{document.metadata.get('chunk_id', 'N/A')}"
            )

            print(
                f"Supplier ID: "
                f"{document.metadata.get('supplier_id', 'N/A')}"
            )

            print(
                f"Supplier: "
                f"{document.metadata.get('supplier_name', 'N/A')}"
            )

            print(
                f"BM25 Score: "
                f"{document.metadata.get('bm25_score', 'N/A')}"
            )

            print(
                f"Pinecone Score: "
                f"{document.metadata.get('pinecone_score', 'N/A')}"
            )

            print(
                f"Retrieval Source: "
                f"{document.metadata.get('retrieval_source', 'N/A')}"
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
                "\nContent:"
            )

            print(
                document.page_content
            )

    print(
        "\n" + "=" * 70
    )

    print(
        "HYBRID SEARCH TEST COMPLETED"
    )

    print("=" * 70)

