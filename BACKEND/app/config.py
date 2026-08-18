import os
from dotenv import load_dotenv

# Load variables from root .env
load_dotenv()


# ============================================================
# GROQ / LLM
# ============================================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# GROQ_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
GROQ_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")


# ============================================================
# POSTGRESQL
# ============================================================

DATABASE_URL = os.getenv("DATABASE_URL")


# ============================================================
# PINECONE
# ============================================================

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv(
    "PINECONE_INDEX_NAME",
    "ai-manufacturing-copilot"
)


# ============================================================
# EMBEDDING MODEL
# ============================================================

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2"
)


# ============================================================
# CROSS-ENCODER RERANKER
# ============================================================

RERANKER_MODEL = os.getenv(
    "RERANKER_MODEL",
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)


# ============================================================
# JWT AUTHENTICATION
# ============================================================

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)


# ============================================================
# APPLICATION
# ============================================================

APP_NAME = os.getenv(
    "APP_NAME",
    "AI Manufacturing Decision Copilot"
)

DEBUG = os.getenv("DEBUG", "True").lower() == "true"