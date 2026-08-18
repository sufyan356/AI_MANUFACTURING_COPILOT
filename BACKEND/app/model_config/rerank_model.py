from typing import Optional
from sentence_transformers import CrossEncoder
from ..config import RERANKER_MODEL



# ============================================================
# LOAD RERANKER MODEL
# ============================================================

_reranker_model: Optional[CrossEncoder] = None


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
            f"\nModel: {RERANKER_MODEL}"
        )

        _reranker_model = CrossEncoder(
            RERANKER_MODEL
        )

        print(
            "CrossEncoder loaded successfully."
        )

    return _reranker_model