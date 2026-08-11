import hashlib
from typing import List

from langchain_core.documents import Document

from BACKEND.app.database.connection import SessionLocal
from BACKEND.app.database.model import ContextChunks

from BACKEND.app.ingestion.loader import load_all_pdfs
from BACKEND.app.ingestion.normalizer import normalize_documents
from BACKEND.app.ingestion.chunker import chunk_documents


# ============================================================
# CREATE STABLE DOCUMENT ID
# ============================================================

def create_doc_id(document: Document) -> str:
    """
    Create a stable document ID from the source file.

    The same PDF will always generate the same doc_id.
    """

    file_name = document.metadata.get(
        "file_name",
        "unknown",
    )

    return hashlib.sha256(
        file_name.encode("utf-8")
    ).hexdigest()


# ============================================================
# CREATE STABLE CHUNK ID
# ============================================================

def create_chunk_id(
    document: Document,
) -> str:
    """
    Create a stable unique ID for a document chunk.

    The ID is based on:
        file name
        page number
        chunk index
    """

    file_name = document.metadata.get(
        "file_name",
        "unknown",
    )

    page_number = document.metadata.get(
        "page_number",
        0,
    )

    chunk_index = document.metadata.get(
        "chunk_index",
        0,
    )

    raw_id = (
        f"{file_name}:"
        f"{page_number}:"
        f"{chunk_index}"
    )

    return hashlib.sha256(
        raw_id.encode("utf-8")
    ).hexdigest()


# ============================================================
# CONVERT DOCUMENT TO CONTEXT CHUNK
# ============================================================

def document_to_context_chunk(
    document: Document,
) -> ContextChunks:
    """
    Convert one LangChain Document into a PostgreSQL
    ContextChunks SQLAlchemy object.
    """
    print("================================================")
    print("DOCUMENT METADATA --->", document.metadata)
    print("================================================")
    
    metadata = document.metadata

    file_name = metadata.get("file_name")
    file_type = metadata.get("file_type")
    page_number = metadata.get("page_number")
    chunk_index = metadata.get("chunk_index")
    supplier_name=metadata.get("supplier_name",""),
    supplier_id = metadata.get("supplier_id","")    
    doc_id = create_doc_id(document)
    chunk_id = create_chunk_id(document)

    context_chunk = ContextChunks(
        doc_id=doc_id,
        chunk_id=chunk_id,

        # Dataset is shared hackathon evidence.
        # No application user owns these chunks.
        user_id=None,

        # Actual normalized PDF content.
        chunk_text=document.page_content,

        # We intentionally do not infer supplier information.
        supplier_name=supplier_name,
        supplier_id=supplier_id,
        file_name=file_name,
        file_type=file_type,
        page_number=page_number,
        chunk_index=chunk_index,
    )

    return context_chunk


# ============================================================
# INSERT CHUNKS INTO POSTGRESQL
# ============================================================

def save_chunks(
    documents: List[Document],
) -> int:
    """
    Save LangChain Document chunks into PostgreSQL.

    Returns:
        Number of newly inserted chunks.
    """

    if not documents:
        return 0

    db = SessionLocal()

    inserted_count = 0

    try:

        for document in documents:

            chunk_id = create_chunk_id(
                document
            )

            # ------------------------------------------------
            # Prevent duplicate chunks
            # ------------------------------------------------

            existing_chunk = (
                db.query(ContextChunks)
                .filter(
                    ContextChunks.chunk_id
                    == chunk_id
                )
                .first()
            )

            if existing_chunk:
                continue

            # ------------------------------------------------
            # Convert Document -> ContextChunks
            # ------------------------------------------------

            context_chunk = (
                document_to_context_chunk(
                    document
                )
            )

            db.add(context_chunk)

            inserted_count += 1

        # ----------------------------------------------------
        # Commit all new chunks
        # ----------------------------------------------------

        db.commit()

        return inserted_count

    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


# ============================================================
# COMPLETE INGESTION PIPELINE
# ============================================================

def run_ingestion() -> int:
    """
    Complete PDF ingestion pipeline.

    Flow:

        PDF
        ↓
        Loader
        ↓
        Normalizer
        ↓
        Chunker
        ↓
        ContextChunks
        ↓
        PostgreSQL
    """

    # --------------------------------------------------------
    # STEP 1: LOAD
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("STEP 1: LOADING PDFs")
    print("=" * 70)

    documents = load_all_pdfs()

    print(
        f"Loaded PDF pages: "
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
        f"Normalized documents: "
        f"{len(normalized_documents)}"
    )
    for document in normalized_documents:
        print(
            f"Supplier ID: {document.metadata.get('supplier_id')} | "
            f"Supplier Name: {document.metadata.get('supplier_name')}"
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
        f"Total chunks created: "
        f"{len(chunks)}"
    )

    # --------------------------------------------------------
    # STEP 4: SAVE TO POSTGRESQL
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("STEP 4: SAVING TO POSTGRESQL")
    print("=" * 70)

    inserted_count = save_chunks(
        chunks
    )

    print(
        f"New chunks inserted: "
        f"{inserted_count}"
    )

    print("\n" + "=" * 70)
    print("INGESTION COMPLETE")
    print("=" * 70)

    return inserted_count


# ============================================================
# TEST / RUN
# ============================================================

if __name__ == "__main__":

    run_ingestion()