import re
from typing import List

from langchain_core.documents import Document


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(text: str) -> str:
    """
    Clean formatting from extracted PDF text.

    This function must NOT change the factual content.

    It only:
        - normalizes line endings
        - removes unnecessary whitespace
        - removes unnecessary blank lines
        - keeps meaningful text intact
    """

    if not text:
        return ""

    # --------------------------------------------------------
    # 1. Normalize line endings
    # --------------------------------------------------------

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # --------------------------------------------------------
    # 2. Remove leading/trailing whitespace from each line
    # --------------------------------------------------------

    lines = []

    for line in text.split("\n"):

        cleaned_line = line.strip()

        if cleaned_line:
            lines.append(cleaned_line)

    # --------------------------------------------------------
    # 3. Join cleaned lines
    # --------------------------------------------------------

    text = "\n".join(lines)

    # --------------------------------------------------------
    # 4. Normalize repeated spaces/tabs
    # --------------------------------------------------------

    text = re.sub(
        r"[ \t]+",
        " ",
        text,
    )

    # --------------------------------------------------------
    # 5. Remove excessive blank lines
    # --------------------------------------------------------

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    # --------------------------------------------------------
    # 6. Final whitespace cleanup
    # --------------------------------------------------------

    text = text.strip()

    return text


# ============================================================
# NORMALIZE SINGLE DOCUMENT
# ============================================================

def normalize_document(
    document: Document,
) -> Document:
    """
    Normalize a single LangChain Document.

    The original metadata is preserved.
    """

    normalized_text = normalize_text(
        document.page_content
    )

    return Document(
        page_content=normalized_text,
        metadata=document.metadata.copy(),
    )


# ============================================================
# NORMALIZE ALL DOCUMENTS
# ============================================================

def normalize_documents(
    documents: List[Document],
) -> List[Document]:
    """
    Normalize all LangChain Documents.

    Empty documents are skipped.

    Returns:
        List of normalized LangChain Documents.
    """

    normalized_documents: List[Document] = []

    for document in documents:

        normalized_document = normalize_document(
            document
        )

        if normalized_document.page_content.strip():
            normalized_documents.append(
                normalized_document
            )

    return normalized_documents


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    from BACKEND.app.ingestion.loader import (
        load_all_pdfs,
    )

    # --------------------------------------------------------
    # STEP 1: LOAD PDFs
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("STEP 1: LOADING PDFs")
    print("=" * 70)

    documents = load_all_pdfs()

    print(
        f"\nLoaded PDF pages: "
        f"{len(documents)}"
    )

    # --------------------------------------------------------
    # STEP 2: NORMALIZE
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("STEP 2: NORMALIZING PDFs")
    print("=" * 70)

    normalized_documents = normalize_documents(
        documents
    )

    print(
        f"\nNormalized documents: "
        f"{len(normalized_documents)}"
    )

    # --------------------------------------------------------
    # STEP 3: DISPLAY SAMPLE
    # --------------------------------------------------------

    for document in normalized_documents[:5]:

        print("\n" + "-" * 70)

        print(
            f"Document type: "
            f"{type(document).__name__}"
        )

        print(
            f"File: "
            f"{document.metadata.get('file_name')}"
        )

        print(
            f"File type: "
            f"{document.metadata.get('file_type')}"
        )

        print(
            f"Page: "
            f"{document.metadata.get('page_number')}"
        )

        print("\nNormalized PDF text:\n")

        print(
            document.page_content[:1000]
        )

    print("\n" + "=" * 70)
    print("NORMALIZATION COMPLETE")
    print("=" * 70)