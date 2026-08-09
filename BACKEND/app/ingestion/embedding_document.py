from typing import List

from langchain_core.documents import Document

from BACKEND.app.model_config.embedding import (
    get_embedding_model,
)


# ============================================================
# EMBED DOCUMENT CHUNKS
# ============================================================

def embed_documents(
    documents: List[Document],
) -> List[List[float]]:
    """
    Generate embeddings for LangChain Documents.

    Args:
        documents:
            List of chunked LangChain Documents.

    Returns:
        List of embedding vectors.
    """

    if not documents:
        return []

    embedding_model = get_embedding_model()

    texts = [
        document.page_content
        for document in documents
    ]

    vectors = embedding_model.embed_documents(
        texts
    )

    return vectors


# ============================================================
# EMBEDDING VERIFICATION
# ============================================================

def verify_embeddings(
    documents: List[Document],
    embeddings: List[List[float]],
) -> None:
    """
    Verify that every document chunk has an embedding.
    """

    print("\n" + "=" * 70)
    print("EMBEDDING VERIFICATION")
    print("=" * 70)

    # --------------------------------------------------------
    # Document count
    # --------------------------------------------------------

    print(
        f"\nDocuments received: "
        f"{len(documents)}"
    )

    # --------------------------------------------------------
    # Embedding count
    # --------------------------------------------------------

    print(
        f"Embeddings generated: "
        f"{len(embeddings)}"
    )

    # --------------------------------------------------------
    # Empty check
    # --------------------------------------------------------

    if not embeddings:

        print(
            "\nStatus: FAILED"
        )

        print(
            "No embeddings were generated."
        )

        return

    # --------------------------------------------------------
    # Document / embedding count
    # --------------------------------------------------------

    if len(documents) != len(embeddings):

        print(
            "\nStatus: FAILED"
        )

        print(
            "Document count and embedding count "
            "do not match."
        )

        return

    print(
        "\nStatus: PASS"
    )

    print(
        "Every document chunk has an embedding."
    )

    # --------------------------------------------------------
    # Embedding dimension
    # --------------------------------------------------------

    embedding_dimension = len(
        embeddings[0]
    )

    print(
        f"\nEmbedding dimension: "
        f"{embedding_dimension}"
    )

    # --------------------------------------------------------
    # Display chunk -> embedding relationship
    # --------------------------------------------------------

    print(
        "\n" + "-" * 70
    )

    print(
        "DOCUMENT CHUNK → EMBEDDING"
    )

    print(
        "-" * 70
    )

    for index, (
        document,
        embedding,
    ) in enumerate(
        zip(
            documents,
            embeddings,
        )
    ):

        file_name = document.metadata.get(
            "file_name",
            "unknown",
        )

        page_number = document.metadata.get(
            "page_number",
            "unknown",
        )

        chunk_index = document.metadata.get(
            "chunk_index",
            "unknown",
        )

        print(
            f"\nChunk {index}"
        )

        print(
            f"  File: {file_name}"
        )

        print(
            f"  Page: {page_number}"
        )

        print(
            f"  Chunk Index: {chunk_index}"
        )

        print(
            f"  Embedding Dimensions: "
            f"{len(embedding)}"
        )

        print(
            f"  First 5 Values: "
            f"{embedding[:5]}"
        )

    print(
        "\n" + "=" * 70
    )


# ============================================================
# TEST / COMPLETE EMBEDDING FLOW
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

    # --------------------------------------------------------
    # STEP 1: LOAD PDFs
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("STEP 1: LOADING PDFs")
    print("=" * 70)

    documents = load_all_pdfs()

    print(
        f"\nRaw PDF documents/pages loaded: "
        f"{len(documents)}"
    )

    # --------------------------------------------------------
    # STEP 2: NORMALIZE
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("STEP 2: NORMALIZING PDFs")
    print("=" * 70)

    normalized_documents = (
        normalize_documents(
            documents
        )
    )

    print(
        f"\nNormalized documents: "
        f"{len(normalized_documents)}"
    )

    # --------------------------------------------------------
    # STEP 3: CHUNK
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("STEP 3: CHUNKING DOCUMENTS")
    print("=" * 70)

    chunks = chunk_documents(
        normalized_documents
    )

    print(
        f"\nTotal chunks created: "
        f"{len(chunks)}"
    )

    # --------------------------------------------------------
    # STEP 4: GENERATE EMBEDDINGS
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("STEP 4: GENERATING EMBEDDINGS")
    print("=" * 70)

    print(
        "\nGenerating embeddings for "
        f"{len(chunks)} document chunks..."
    )

    document_embeddings = (
        embed_documents(
            chunks
        )
    )

    print(
        "\nDocument embeddings generated."
    )

    # --------------------------------------------------------
    # STEP 5: VERIFY EMBEDDINGS
    # --------------------------------------------------------

    verify_embeddings(
        chunks,
        document_embeddings,
    )

    print(
        "\nEmbedding generation completed."
    )