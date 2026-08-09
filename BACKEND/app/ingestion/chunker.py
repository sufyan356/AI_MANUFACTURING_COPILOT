from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from BACKEND.app.ingestion.loader import load_all_pdfs
from BACKEND.app.ingestion.normalizer import normalize_documents


# ============================================================
# CHUNKING CONFIGURATION
# ============================================================

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


# ============================================================
# TEXT SPLITTER
# ============================================================

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=[
        "\n\n",
        "\n",
        ". ",
        ", ",
        " ",
        "",
    ],
)


# ============================================================
# CHUNK DOCUMENTS
# ============================================================

def chunk_documents(
    documents: List[Document],
) -> List[Document]:
    """
    Split normalized LangChain Documents into chunks.

    Metadata from the original Document is preserved.

    Important metadata:

        supplier_id
        supplier_name
        file_name
        file_type
        page_number
        document_type
        source_type
        source_file

    A chunk_index is added separately for each source PDF.
    """

    if not documents:
        return []

    # --------------------------------------------------------
    # Split documents
    # --------------------------------------------------------

    chunks = text_splitter.split_documents(
        documents
    )

    # --------------------------------------------------------
    # Add chunk index
    # --------------------------------------------------------
    #
    # Chunk numbering starts from 0 for every PDF.
    #
    # supplier_sup001.pdf
    #     chunk 0
    #     chunk 1
    #     chunk 2
    #
    # supplier_sup002.pdf
    #     chunk 0
    #     chunk 1
    #
    # --------------------------------------------------------

    chunk_counters = {}

    for chunk in chunks:

        file_name = chunk.metadata.get(
            "file_name",
            "unknown",
        )

        if file_name not in chunk_counters:
            chunk_counters[file_name] = 0

        chunk.metadata["chunk_index"] = (
            chunk_counters[file_name]
        )

        chunk_counters[file_name] += 1

    return chunks


# ============================================================
# CHUNKING STATISTICS
# ============================================================

def print_chunk_statistics(
    documents: List[Document],
    chunks: List[Document],
) -> None:
    """
    Print useful chunking statistics.
    """

    print("\n" + "=" * 70)
    print("CHUNKING STATISTICS")
    print("=" * 70)

    print(
        f"\nOriginal documents/pages : "
        f"{len(documents)}"
    )

    print(
        f"Total chunks             : "
        f"{len(chunks)}"
    )

    if not chunks:
        print(
            "\nNo chunks were generated."
        )
        return

    # --------------------------------------------------------
    # Character statistics
    # --------------------------------------------------------

    chunk_lengths = [
        len(chunk.page_content)
        for chunk in chunks
    ]

    total_characters = sum(
        chunk_lengths
    )

    average_length = (
        total_characters
        / len(chunk_lengths)
    )

    print(
        f"Total characters         : "
        f"{total_characters}"
    )

    print(
        f"Average chunk size       : "
        f"{average_length:.2f} characters"
    )

    print(
        f"Smallest chunk           : "
        f"{min(chunk_lengths)} characters"
    )

    print(
        f"Largest chunk            : "
        f"{max(chunk_lengths)} characters"
    )

    # --------------------------------------------------------
    # Chunk count per PDF
    # --------------------------------------------------------

    chunks_per_file = {}

    for chunk in chunks:

        file_name = chunk.metadata.get(
            "file_name",
            "unknown",
        )

        chunks_per_file[file_name] = (
            chunks_per_file.get(
                file_name,
                0,
            )
            + 1
        )

    print("\nChunks per PDF:")

    for file_name, count in (
        chunks_per_file.items()
    ):

        print(
            f"  {file_name}: "
            f"{count} chunk(s)"
        )

    # --------------------------------------------------------
    # Metadata verification
    # --------------------------------------------------------

    metadata_complete = 0

    required_metadata = [
        "file_name",
        "page_number",
        "supplier_id",
        "supplier_name",
        "document_type",
        "source_type",
    ]

    for chunk in chunks:

        if all(
            chunk.metadata.get(field)
            is not None
            for field in required_metadata
        ):
            metadata_complete += 1

    print(
        "\nMetadata verification:"
    )

    print(
        f"  Chunks with complete metadata: "
        f"{metadata_complete}/{len(chunks)}"
    )

    if metadata_complete == len(chunks):

        print(
            "  Status: PASS"
        )

    else:

        print(
            "  Status: WARNING"
        )


# ============================================================
# DEBUG / TEST
# ============================================================

if __name__ == "__main__":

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
    # STEP 4: STATISTICS
    # --------------------------------------------------------

    print_chunk_statistics(
        normalized_documents,
        chunks,
    )

    # --------------------------------------------------------
    # STEP 5: DISPLAY SAMPLE CHUNKS
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("SAMPLE CHUNKS")
    print("=" * 70)

    for index, chunk in enumerate(
        chunks[:5]
    ):

        print("\n" + "-" * 70)

        print(
            f"Sample Chunk: "
            f"{index + 1}"
        )

        print(
            f"Supplier ID: "
            f"{chunk.metadata.get('supplier_id')}"
        )

        print(
            f"Supplier Name: "
            f"{chunk.metadata.get('supplier_name')}"
        )

        print(
            f"File Name: "
            f"{chunk.metadata.get('file_name')}"
        )

        print(
            f"File Type: "
            f"{chunk.metadata.get('file_type')}"
        )

        print(
            f"Page Number: "
            f"{chunk.metadata.get('page_number')}"
        )

        print(
            f"Chunk Index: "
            f"{chunk.metadata.get('chunk_index')}"
        )

        print(
            f"Document Type: "
            f"{chunk.metadata.get('document_type')}"
        )

        print(
            f"Source Type: "
            f"{chunk.metadata.get('source_type')}"
        )

        print(
            f"Chunk Characters: "
            f"{len(chunk.page_content)}"
        )

        print("\nChunk Text:")

        print(
            chunk.page_content
        )

    # --------------------------------------------------------
    # COMPLETE
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("CHUNKING COMPLETE")
    print("=" * 70)