# from pathlib import Path
# from typing import List

# from PyPDF2 import PdfReader
# from langchain_core.documents import Document


# # ============================================================
# # DATASET PATH
# # ============================================================

# BASE_DIR = Path(__file__).resolve().parents[2]
# DATA_DIR = BASE_DIR / "data"


# # ============================================================
# # PDF DIRECTORY
# # ============================================================

# PDF_DIR = DATA_DIR / "documents"


# # ============================================================
# # LOAD SINGLE PDF
# # ============================================================

# def load_pdf(file_path: Path) -> List[Document]:
#     """
#     Load a single PDF page by page.

#     Each PDF page is converted into a LangChain Document.

#     PDF text:
#         -> Document.page_content

#     Technical document metadata:
#         -> Document.metadata
#     """

#     documents: List[Document] = []

#     reader = PdfReader(str(file_path))

#     for page_number, page in enumerate(
#         reader.pages,
#         start=1,
#     ):

#         # ----------------------------------------------------
#         # Extract text from PDF page
#         # ----------------------------------------------------

#         text = page.extract_text() or ""

#         # ----------------------------------------------------
#         # Skip completely empty pages
#         # ----------------------------------------------------

#         if not text.strip():
#             continue

#         # ----------------------------------------------------
#         # Create LangChain Document
#         # ----------------------------------------------------

#         document = Document(
#             page_content=text,
#             metadata={
#                 "file_name": file_path.name,
#                 "file_type": "pdf",
#                 "page_number": page_number,
#             },
#         )

#         documents.append(document)

#     return documents


# # ============================================================
# # LOAD ALL PDFs
# # ============================================================

# def load_all_pdfs() -> List[Document]:
#     """
#     Load all supplier PDFs from the documents directory.

#     Returns:
#         List of LangChain Document objects.
#     """

#     # --------------------------------------------------------
#     # Check PDF directory
#     # --------------------------------------------------------

#     if not PDF_DIR.exists():
#         raise FileNotFoundError(
#             f"PDF directory does not exist: {PDF_DIR}"
#         )

#     # --------------------------------------------------------
#     # Find PDF files
#     # --------------------------------------------------------

#     pdf_files = sorted(
#         PDF_DIR.glob("*.pdf")
#     )

#     if not pdf_files:
#         raise FileNotFoundError(
#             f"No PDF files found in: {PDF_DIR}"
#         )

#     # --------------------------------------------------------
#     # Load every PDF
#     # --------------------------------------------------------

#     all_documents: List[Document] = []

#     for pdf_file in pdf_files:

#         documents = load_pdf(pdf_file)

#         all_documents.extend(documents)

#     return all_documents


# # ============================================================
# # TEST
# # ============================================================

# if __name__ == "__main__":

#     documents = load_all_pdfs()

#     print("\n" + "=" * 70)
#     print("PDF LOADER TEST")
#     print("=" * 70)

#     print(
#         f"\nLoaded PDF pages: {len(documents)}"
#     )

#     # --------------------------------------------------------
#     # Display first 5 documents
#     # --------------------------------------------------------

#     for document in documents[:5]:

#         print("\n" + "-" * 70)

#         print(
#             f"Document type: "
#             f"{type(document).__name__}"
#         )

#         print(
#             f"File: "
#             f"{document.metadata.get('file_name')}"
#         )

#         print(
#             f"File type: "
#             f"{document.metadata.get('file_type')}"
#         )

#         print(
#             f"Page: "
#             f"{document.metadata.get('page_number')}"
#         )

#         print("\nPDF text preview:\n")

#         print(
#             document.page_content[:500]
#         )

#     print("\n" + "=" * 70)
#     print("PDF LOADER TEST COMPLETE")
#     print("=" * 70)









from pathlib import Path
from typing import List, Optional
import re

from PyPDF2 import PdfReader
from langchain_core.documents import Document


# ============================================================
# DATASET PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"

# ============================================================
# PDF DIRECTORY
# ============================================================

PDF_DIR = DATA_DIR / "documents"


# ============================================================
# EXTRACT SUPPLIER ID
# ============================================================

def extract_supplier_id(text: str) -> Optional[str]:
    """
    Extract supplier ID from PDF text.

    Expected format:

        Supplier ID:
        SUP001

    Returns:
        Supplier ID such as SUP001, or None if not found.
    """

    if not text:
        return None

    pattern = r"Supplier\s*ID\s*:\s*([A-Za-z0-9_-]+)"

    match = re.search(
        pattern,
        text,
        flags=re.IGNORECASE,
    )

    if match:
        return match.group(1).strip()

    return None


# ============================================================
# EXTRACT SUPPLIER NAME
# ============================================================

def extract_supplier_name(text: str) -> Optional[str]:
    """
    Extract supplier name from PDF text.

    Expected format:

        Supplier:
        Forward Sports

    Returns:
        Supplier name, or None if not found.
    """

    if not text:
        return None

    pattern = (
        r"Supplier\s*:\s*"
        r"([^\n]+)"
    )

    match = re.search(
        pattern,
        text,
        flags=re.IGNORECASE,
    )

    if match:
        supplier_name = match.group(1).strip()

        # Avoid accidentally returning "Supplier ID"
        if supplier_name.lower().startswith("supplier id"):
            return None

        return supplier_name

    return None


# ============================================================
# EXTRACT SUPPLIER METADATA
# ============================================================

def extract_supplier_metadata(
    text: str,
) -> dict:
    """
    Extract supplier-related metadata from PDF text.

    Returns:

        {
            "supplier_id": "SUP001",
            "supplier_name": "Forward Sports"
        }
    """

    supplier_id = extract_supplier_id(
        text
    )

    supplier_name = extract_supplier_name(
        text
    )

    return {
        "supplier_id": supplier_id,
        "supplier_name": supplier_name,
    }


# ============================================================
# LOAD SINGLE PDF
# ============================================================

def load_pdf(
    file_path: Path,
) -> List[Document]:
    """
    Load a single PDF page by page.

    Each PDF page becomes one LangChain Document.

    The Document contains:

        page_content:
            Extracted PDF text.

        metadata:
            file information
            page number
            supplier information
            document information
    """

    documents: List[Document] = []

    print(
        f"\nLoading PDF: {file_path.name}"
    )

    reader = PdfReader(
        str(file_path)
    )

    print(
        f"Pages found: {len(reader.pages)}"
    )

    # --------------------------------------------------------
    # Extract supplier information
    # --------------------------------------------------------
    #
    # Supplier information normally appears near the beginning
    # of the PDF. We inspect the first few pages to identify it.
    #
    # --------------------------------------------------------

    supplier_id = None
    supplier_name = None

    for page in reader.pages[:3]:

        page_text = (
            page.extract_text()
            or ""
        )

        if not page_text.strip():
            continue

        supplier_metadata = (
            extract_supplier_metadata(
                page_text
            )
        )

        if not supplier_id:
            supplier_id = (
                supplier_metadata.get(
                    "supplier_id"
                )
            )

        if not supplier_name:
            supplier_name = (
                supplier_metadata.get(
                    "supplier_name"
                )
            )

        if supplier_id and supplier_name:
            break

    # --------------------------------------------------------
    # Determine document type
    # --------------------------------------------------------

    document_type = (
        "supplier_evidence"
    )

    source_type = "pdf"

    # --------------------------------------------------------
    # Load pages
    # --------------------------------------------------------

    for page_number, page in enumerate(
        reader.pages,
        start=1,
    ):

        # ----------------------------------------------------
        # Extract text
        # ----------------------------------------------------

        text = (
            page.extract_text()
            or ""
        )

        # ----------------------------------------------------
        # Skip empty pages
        # ----------------------------------------------------

        if not text.strip():
            continue

        # ----------------------------------------------------
        # Create LangChain Document
        # ----------------------------------------------------

        document = Document(
            page_content=text,

            metadata={
                # --------------------------------------------
                # File information
                # --------------------------------------------

                "file_name": file_path.name,
                "file_type": "pdf",

                # --------------------------------------------
                # Page information
                # --------------------------------------------

                "page_number": page_number,

                # --------------------------------------------
                # Supplier information
                # --------------------------------------------

                "supplier_id": supplier_id,
                "supplier_name": supplier_name,

                # --------------------------------------------
                # Manufacturing evidence information
                # --------------------------------------------

                "document_type": document_type,
                "source_type": source_type,
                "source_file": file_path.name,
            },
        )

        documents.append(
            document
        )

    print(
        f"Pages loaded successfully: "
        f"{len(documents)}"
    )

    print(
        f"Supplier ID: "
        f"{supplier_id or 'NOT FOUND'}"
    )

    print(
        f"Supplier Name: "
        f"{supplier_name or 'NOT FOUND'}"
    )

    return documents


# ============================================================
# LOAD ALL PDFs
# ============================================================

def load_all_pdfs() -> List[Document]:
    """
    Load all supplier PDFs from the documents directory.

    Returns:
        List of LangChain Document objects.
    """

    print("\n" + "=" * 70)
    print("PDF LOADING PIPELINE")
    print("=" * 70)

    # --------------------------------------------------------
    # Check directory
    # --------------------------------------------------------

    if not PDF_DIR.exists():

        raise FileNotFoundError(
            f"PDF directory does not exist: "
            f"{PDF_DIR}"
        )

    # --------------------------------------------------------
    # Find PDF files
    # --------------------------------------------------------

    pdf_files = sorted(
        PDF_DIR.glob("*.pdf")
    )

    if not pdf_files:

        raise FileNotFoundError(
            f"No PDF files found in: "
            f"{PDF_DIR}"
        )

    print(
        f"\nPDF directory: {PDF_DIR}"
    )

    print(
        f"PDF files found: "
        f"{len(pdf_files)}"
    )

    # --------------------------------------------------------
    # Load PDFs
    # --------------------------------------------------------

    all_documents: List[Document] = []

    for pdf_file in pdf_files:

        documents = load_pdf(
            pdf_file
        )

        all_documents.extend(
            documents
        )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print("\n" + "-" * 70)
    print("LOADING SUMMARY")
    print("-" * 70)

    print(
        f"PDF files processed : "
        f"{len(pdf_files)}"
    )

    print(
        f"Pages loaded        : "
        f"{len(all_documents)}"
    )

    # --------------------------------------------------------
    # Metadata verification
    # --------------------------------------------------------

    suppliers_with_metadata = 0

    for document in all_documents:

        if (
            document.metadata.get(
                "supplier_id"
            )
            and
            document.metadata.get(
                "supplier_name"
            )
        ):
            suppliers_with_metadata += 1

    print(
        f"Pages with supplier metadata : "
        f"{suppliers_with_metadata}"
    )

    print("\n" + "=" * 70)
    print("PDF LOADING COMPLETE")
    print("=" * 70)

    return all_documents


# ============================================================
# DEBUG / TEST
# ============================================================

if __name__ == "__main__":

    documents = load_all_pdfs()

    print("\n" + "=" * 70)
    print("LOADER TEST")
    print("=" * 70)

    print(
        f"\nTotal documents/pages: "
        f"{len(documents)}"
    )

    # --------------------------------------------------------
    # Display first 5 documents
    # --------------------------------------------------------

    for index, document in enumerate(
        documents[:5]
    ):

        print("\n" + "-" * 70)

        print(
            f"Document #{index + 1}"
        )

        print(
            f"Document type : "
            f"{type(document).__name__}"
        )

        print(
            f"File          : "
            f"{document.metadata.get('file_name')}"
        )

        print(
            f"File type     : "
            f"{document.metadata.get('file_type')}"
        )

        print(
            f"Page          : "
            f"{document.metadata.get('page_number')}"
        )

        print(
            f"Supplier ID   : "
            f"{document.metadata.get('supplier_id')}"
        )

        print(
            f"Supplier Name : "
            f"{document.metadata.get('supplier_name')}"
        )

        print(
            f"Document Type : "
            f"{document.metadata.get('document_type')}"
        )

        print(
            f"Source Type   : "
            f"{document.metadata.get('source_type')}"
        )

        print("\nPDF Text Preview:")
        print(
            document.page_content[:500]
        )

    print("\n" + "=" * 70)
    print("LOADER TEST COMPLETE")
    print("=" * 70)