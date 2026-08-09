from typing import List
import hashlib

from langchain_core.documents import Document

from BACKEND.app.model_config.pinecone_index import (
    get_pinecone_index,
)


# ============================================================
# CONFIGURATION
# ============================================================

PREVIEW_LENGTH = 250


# ============================================================
# HELPER: CREATE STABLE VECTOR ID
# ============================================================

def create_vector_id(document: Document) -> str:
    """
    Create a deterministic and stable Pinecone vector ID.

    The ID is based on:
        supplier_id
        file_name
        page_number
        chunk_index

    This prevents duplicate vectors when the ingestion pipeline
    is executed multiple times.
    """

    metadata = document.metadata or {}

    supplier_id = str(
        metadata.get("supplier_id", "unknown_supplier")
    )

    file_name = str(
        metadata.get("file_name", "unknown_file")
    )

    page_number = str(
        metadata.get("page_number", "unknown_page")
    )

    chunk_index = str(
        metadata.get("chunk_index", "0")
    )

    raw_id = (
        f"{supplier_id}|"
        f"{file_name}|"
        f"{page_number}|"
        f"{chunk_index}"
    )

    vector_id = hashlib.sha256(
        raw_id.encode("utf-8")
    ).hexdigest()

    return vector_id


# ============================================================
# HELPER: PREPARE PINECONE METADATA
# ============================================================

def prepare_vector_metadata(
    document: Document,
) -> dict:
    """
    Convert LangChain Document metadata into Pinecone-safe
    metadata.

    Important supplier information is explicitly preserved.
    """

    metadata = document.metadata or {}

    # --------------------------------------------------------
    # Required metadata
    # --------------------------------------------------------

    supplier_id = metadata.get(
        "supplier_id",
        "unknown",
    )

    supplier_name = metadata.get(
        "supplier_name",
        "unknown",
    )

    file_name = metadata.get(
        "file_name",
        "unknown",
    )

    page_number = metadata.get(
        "page_number",
        "unknown",
    )

    chunk_index = metadata.get(
        "chunk_index",
        "0",
    )

    document_type = metadata.get(
        "document_type",
        "unknown",
    )

    source_type = metadata.get(
        "source_type",
        "unknown",
    )

    file_type = metadata.get(
        "file_type",
        "unknown",
    )

    # --------------------------------------------------------
    # Pinecone metadata
    # --------------------------------------------------------

    vector_metadata = {
        "supplier_id": str(supplier_id),
        "supplier_name": str(supplier_name),
        "file_name": str(file_name),
        "file_type": str(file_type),
        "page_number": str(page_number),
        "chunk_index": str(chunk_index),
        "document_type": str(document_type),
        "source_type": str(source_type),

        # Actual chunk text used for evidence retrieval.
        "text": document.page_content,
    }

    return vector_metadata


# ============================================================
# VALIDATE DOCUMENT METADATA
# ============================================================

def validate_document_metadata(
    documents: List[Document],
) -> None:
    """
    Validate that every document contains the metadata required
    for reliable supplier evidence retrieval.
    """

    print("\n" + "-" * 70)
    print("VALIDATING DOCUMENT METADATA")
    print("-" * 70)

    required_fields = [
        "supplier_id",
        "supplier_name",
        "file_name",
        "page_number",
        "chunk_index",
        "document_type",
        "source_type",
    ]

    missing_metadata_count = 0

    for index, document in enumerate(documents):

        metadata = document.metadata or {}

        missing_fields = [
            field
            for field in required_fields
            if metadata.get(field) is None
        ]

        if missing_fields:

            missing_metadata_count += 1

            print(
                f"\n⚠️ Document {index} is missing metadata:"
            )

            print(
                f"File: "
                f"{metadata.get('file_name', 'unknown')}"
            )

            print(
                f"Missing fields: "
                f"{missing_fields}"
            )

    # --------------------------------------------------------
    # Validation result
    # --------------------------------------------------------

    if missing_metadata_count > 0:

        raise ValueError(
            "Metadata validation failed. "
            f"{missing_metadata_count} document(s) "
            "are missing required metadata."
        )

    print(
        f"\n✅ Metadata validation passed."
    )

    print(
        f"Documents validated: "
        f"{len(documents)}"
    )


# ============================================================
# PINECONE UPSERT
# ============================================================

def upsert_documents_to_pinecone(
    documents: List[Document],
    embeddings: List[List[float]],
) -> None:
    """
    Upsert document chunk embeddings into Pinecone.

    Preserves:

        supplier_id
        supplier_name
        file_name
        page_number
        chunk_index
        document_type
        source_type
        text
    """

    print("\n" + "=" * 70)
    print("PINECONE UPSERT")
    print("=" * 70)

    # ========================================================
    # VALIDATE DOCUMENTS
    # ========================================================

    if not documents:

        raise ValueError(
            "No documents were provided."
        )

    print(
        f"\nDocuments received: "
        f"{len(documents)}"
    )

    # ========================================================
    # VALIDATE EMBEDDINGS
    # ========================================================

    if not embeddings:

        raise ValueError(
            "No embeddings were provided."
        )

    print(
        f"Embeddings received: "
        f"{len(embeddings)}"
    )

    # ========================================================
    # VALIDATE COUNTS
    # ========================================================

    if len(documents) != len(embeddings):

        raise ValueError(
            "Document and embedding counts do not match.\n"
            f"Documents: {len(documents)}\n"
            f"Embeddings: {len(embeddings)}"
        )

    print(
        "\n✅ Document count and embedding count match."
    )

    # ========================================================
    # VALIDATE EMBEDDING DIMENSION
    # ========================================================

    if not embeddings[0]:

        raise ValueError(
            "First embedding is empty."
        )

    embedding_dimension = len(
        embeddings[0]
    )

    print(
        f"Embedding dimension: "
        f"{embedding_dimension}"
    )

    for index, embedding in enumerate(
        embeddings
    ):

        if len(embedding) != embedding_dimension:

            raise ValueError(
                "Embedding dimension mismatch.\n"
                f"Embedding 0 dimension: "
                f"{embedding_dimension}\n"
                f"Embedding {index} dimension: "
                f"{len(embedding)}"
            )

    print(
        "✅ All embedding dimensions match."
    )

    # ========================================================
    # VALIDATE DOCUMENT METADATA
    # ========================================================

    validate_document_metadata(
        documents
    )

    # ========================================================
    # CONNECT TO PINECONE
    # ========================================================

    print("\n" + "-" * 70)
    print("CONNECTING TO PINECONE")
    print("-" * 70)

    print(
        "\nInitializing Pinecone connection..."
    )

    try:

        pinecone_index = (
            get_pinecone_index()
        )

    except Exception as e:

        print(
            "\n❌ Failed to connect to Pinecone."
        )

        raise RuntimeError(
            "Pinecone connection failed: "
            f"{str(e)}"
        ) from e

    print(
        "✅ Connected to Pinecone index."
    )

    # ========================================================
    # PREPARE VECTORS
    # ========================================================

    print("\n" + "-" * 70)
    print("PREPARING PINECONE VECTORS")
    print("-" * 70)

    vectors = []

    for index, (
        document,
        embedding,
    ) in enumerate(
        zip(
            documents,
            embeddings,
        )
    ):

        metadata = (
            document.metadata or {}
        )

        # ----------------------------------------------------
        # Stable ID
        # ----------------------------------------------------

        vector_id = create_vector_id(
            document
        )

        # ----------------------------------------------------
        # Pinecone metadata
        # ----------------------------------------------------

        vector_metadata = (
            prepare_vector_metadata(
                document
            )
        )

        # ----------------------------------------------------
        # Vector
        # ----------------------------------------------------

        vector = {
            "id": vector_id,
            "values": embedding,
            "metadata": vector_metadata,
        }

        vectors.append(
            vector
        )

        # ----------------------------------------------------
        # Display vector information
        # ----------------------------------------------------

        print(
            f"\nVector {index + 1}"
        )

        print(
            f"Vector ID     : "
            f"{vector_id}"
        )

        print(
            f"Supplier ID   : "
            f"{metadata.get('supplier_id')}"
        )

        print(
            f"Supplier Name : "
            f"{metadata.get('supplier_name')}"
        )

        print(
            f"File          : "
            f"{metadata.get('file_name')}"
        )

        print(
            f"Page          : "
            f"{metadata.get('page_number')}"
        )

        print(
            f"Chunk Index   : "
            f"{metadata.get('chunk_index')}"
        )

        print(
            f"Document Type : "
            f"{metadata.get('document_type')}"
        )

        print(
            f"Source Type   : "
            f"{metadata.get('source_type')}"
        )

        print(
            f"Vector Size   : "
            f"{len(embedding)}"
        )

        preview = (
            document.page_content
            .replace("\n", " ")
            .strip()
        )

        if len(preview) > PREVIEW_LENGTH:

            preview = (
                preview[:PREVIEW_LENGTH]
                + "..."
            )

        print(
            f"Text Preview  : "
            f"{preview}"
        )

    # ========================================================
    # VALIDATE VECTORS
    # ========================================================

    print("\n" + "-" * 70)
    print("VECTOR VALIDATION")
    print("-" * 70)

    if not vectors:

        raise ValueError(
            "No Pinecone vectors were prepared."
        )

    print(
        f"\nVectors prepared: "
        f"{len(vectors)}"
    )

    # --------------------------------------------------------
    # Check duplicate IDs
    # --------------------------------------------------------

    vector_ids = [
        vector["id"]
        for vector in vectors
    ]

    unique_vector_ids = set(
        vector_ids
    )

    if len(vector_ids) != len(
        unique_vector_ids
    ):

        raise ValueError(
            "Duplicate vector IDs detected."
        )

    print(
        "✅ All vector IDs are unique."
    )

    # ========================================================
    # UPSERT
    # ========================================================

    print("\n" + "-" * 70)
    print("UPLOADING VECTORS TO PINECONE")
    print("-" * 70)

    print(
        f"\nUploading "
        f"{len(vectors)} vectors..."
    )

    try:

        response = (
            pinecone_index.upsert(
                vectors=vectors
            )
        )

    except Exception as e:

        print(
            "\n❌ Pinecone upsert failed."
        )

        raise RuntimeError(
            "Failed to upsert vectors "
            "to Pinecone: "
            f"{str(e)}"
        ) from e

    # ========================================================
    # SUCCESS
    # ========================================================

    print(
        "\n✅ Pinecone upsert completed successfully."
    )

    print(
        f"Vectors sent     : "
        f"{len(vectors)}"
    )

    # Pinecone response normally contains
    # upserted_count.
    upserted_count = getattr(
        response,
        "upserted_count",
        None,
    )

    if upserted_count is not None:

        print(
            f"Vectors upserted  : "
            f"{upserted_count}"
        )

    print(
        f"Embedding dimension: "
        f"{embedding_dimension}"
    )

    # ========================================================
    # DISPLAY METADATA VERIFICATION
    # ========================================================

    print("\n" + "-" * 70)
    print("UPLOADED METADATA VERIFICATION")
    print("-" * 70)

    for index, vector in enumerate(
        vectors[:5]
    ):

        metadata = vector["metadata"]

        print(
            f"\nVector {index + 1}"
        )

        print(
            f"Supplier ID   : "
            f"{metadata['supplier_id']}"
        )

        print(
            f"Supplier Name : "
            f"{metadata['supplier_name']}"
        )

        print(
            f"File          : "
            f"{metadata['file_name']}"
        )

        print(
            f"Page          : "
            f"{metadata['page_number']}"
        )

        print(
            f"Chunk Index   : "
            f"{metadata['chunk_index']}"
        )

    print(
        "\n✅ Supplier metadata included in Pinecone."
    )

    print(
        "\n" + "=" * 70
    )


# ============================================================
# VERIFY PINECONE INDEX
# ============================================================

def verify_pinecone_index() -> None:
    """
    Display Pinecone index statistics.
    """

    print("\n" + "=" * 70)
    print("PINECONE INDEX VERIFICATION")
    print("=" * 70)

    try:

        pinecone_index = (
            get_pinecone_index()
        )

        stats = (
            pinecone_index
            .describe_index_stats()
        )

    except Exception as e:

        raise RuntimeError(
            "Failed to verify Pinecone index: "
            f"{str(e)}"
        ) from e

    print(
        "\nPinecone index statistics:"
    )

    print(
        f"Dimension        : "
        f"{getattr(stats, 'dimension', 'N/A')}"
    )

    print(
        f"Metric           : "
        f"{getattr(stats, 'metric', 'N/A')}"
    )

    print(
        f"Total vectors    : "
        f"{getattr(stats, 'total_vector_count', 'N/A')}"
    )

    print(
        f"Namespaces       : "
        f"{getattr(stats, 'namespaces', 'N/A')}"
    )

    total_vectors = getattr(
        stats,
        "total_vector_count",
        0,
    )

    if total_vectors > 0:

        print(
            "\n✅ Pinecone contains vectors."
        )

    else:

        print(
            "\n⚠️ Pinecone index contains no vectors."
        )

    print(
        "\nPinecone verification completed."
    )

    print(
        "\n" + "=" * 70
    )


# ============================================================
# FULL INGESTION TEST
# ============================================================

if __name__ == "__main__":

    from BACKEND.app.ingestion.loader import (
        load_all_pdfs,
    )

    from BACKEND.app.ingestion.normalizer import (
        normalize_documents,
    )

    from BACKEND.app.ingestion.chunker import (
        chunk_documents,
    )

    from BACKEND.app.ingestion.embedding_document import (
        embed_documents,
        verify_embeddings,
    )

    # ========================================================
    # STEP 1: LOAD
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 1: LOADING DOCUMENTS")
    print("#" * 70)

    documents = load_all_pdfs()

    print(
        f"\nDocuments loaded: "
        f"{len(documents)}"
    )

    # ========================================================
    # STEP 2: NORMALIZE
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 2: NORMALIZING DOCUMENTS")
    print("#" * 70)

    normalized_documents = (
        normalize_documents(
            documents
        )
    )

    print(
        f"\nDocuments normalized: "
        f"{len(normalized_documents)}"
    )

    # ========================================================
    # STEP 3: CHUNK
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 3: CHUNKING DOCUMENTS")
    print("#" * 70)

    chunks = chunk_documents(
        normalized_documents
    )

    print(
        f"\nTotal chunks: "
        f"{len(chunks)}"
    )

    # ========================================================
    # STEP 4: EMBEDDINGS
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 4: GENERATING EMBEDDINGS")
    print("#" * 70)

    embeddings = embed_documents(
        chunks
    )

    print(
        f"\nEmbeddings generated: "
        f"{len(embeddings)}"
    )

    # ========================================================
    # STEP 5: VERIFY EMBEDDINGS
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 5: VERIFYING EMBEDDINGS")
    print("#" * 70)

    verify_embeddings(
        chunks,
        embeddings,
    )

    # ========================================================
    # STEP 6: UPSERT
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 6: UPSERTING TO PINECONE")
    print("#" * 70)

    upsert_documents_to_pinecone(
        documents=chunks,
        embeddings=embeddings,
    )

    # ========================================================
    # STEP 7: VERIFY PINECONE
    # ========================================================

    print("\n" + "#" * 70)
    print("# STEP 7: VERIFYING PINECONE")
    print("#" * 70)

    verify_pinecone_index()

    # ========================================================
    # COMPLETE
    # ========================================================

    print("\n" + "#" * 70)
    print("# PINECONE INGESTION PIPELINE COMPLETED")
    print("#" * 70)

    print(
        "\n✅ Documents loaded"
    )

    print(
        "✅ Documents normalized"
    )

    print(
        "✅ Documents chunked"
    )

    print(
        "✅ Embeddings generated"
    )

    print(
        "✅ Supplier metadata preserved"
    )

    print(
        "✅ Vectors upserted to Pinecone"
    )

    print(
        "✅ Pinecone index verified"
    )

    print(
        "\nReady for the retrieval stage."
    )

    print(
        "#" * 70
    )

