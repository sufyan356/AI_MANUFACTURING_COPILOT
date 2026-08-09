from typing import List

from langchain_huggingface import HuggingFaceEmbeddings


# ============================================================
# EMBEDDING CONFIGURATION
# ============================================================

EMBEDDING_MODEL_NAME = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

EMBEDDING_DEVICE = "cpu"


# ============================================================
# LOAD EMBEDDING MODEL
# ============================================================

_embeddings = None


def get_embedding_model() -> HuggingFaceEmbeddings:
    """
    Load and return the embedding model.

    The model is loaded only once and then reused.

    This prevents repeatedly loading the Sentence Transformer
    model during the application lifetime.
    """

    global _embeddings

    if _embeddings is None:

        print(
            f"Loading embedding model: "
            f"{EMBEDDING_MODEL_NAME}"
        )

        _embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL_NAME,
            model_kwargs={
                "device": EMBEDDING_DEVICE,
            },
            encode_kwargs={
                "normalize_embeddings": True,
            },
        )

        print("Embedding model loaded successfully.")

    return _embeddings