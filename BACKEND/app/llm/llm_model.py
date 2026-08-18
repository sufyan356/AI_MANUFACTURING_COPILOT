from langchain_groq import ChatGroq

from BACKEND.app.config import (
    GROQ_API_KEY,
    GROQ_MODEL,
)


# ============================================================
# GROQ LLM FACTORY
# ============================================================

def get_groq_llm() -> ChatGroq:
    """
    Build the project's configured Groq LLM.

    The API key and model name come from BACKEND.app.config,
    which reads them from the environment (.env locally,
    Railway Variables in production). This is the single
    source of truth for which Groq model the app uses —
    nothing in this file should hardcode a model name.
    """

    if not GROQ_API_KEY:
        raise RuntimeError(
            "Missing GROQ_API_KEY. Set it in your .env file "
            "locally, or in Railway's Variables tab in "
            "production."
        )

    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=GROQ_MODEL,
        temperature=0.0,
    )