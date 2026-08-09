D
AI Manufacturing Decision Copilot

From product requirements to an evidence-grounded sourcing decision.

Built for the Sofstica AI Hackathon — Track 1: Supplier Shortlisting.

Problem

Manufacturing sourcing decisions are spread across product specs, supplier profiles, certifications, quality history, and quotations. Teams spend significant time reconciling these sources before they can compare suppliers or defend a recommendation.

This project identifies suppliers that satisfy a product's mandatory requirements, ranks the eligible ones, and explains why each supplier passed or failed — with every claim traceable back to a source document.

Intended user: Sourcing / procurement teams evaluating manufacturing suppliers for a given product requirement.

Critical boundary: This is decision support only. It does not contact suppliers, request quotations, or place orders — every recommendation ends at a human-approval step.

Track 1 — Minimum evidence delivered
 Transparent eligibility screen before ranking (constraint checker runs before ranking)
 Source citation (file, page, chunk) for every material supplier claim
 Sensitivity analysis — how the ranking changes when priorities change
Architecture
User query
   │
   ▼
Requirement Parser Node ──► Validate Requirements Node ──► (loop) Ask User Node
   │ (complete)
   ▼
Supplier Retrieval Node (PostgreSQL)
   │
   ▼
Constraint Checker Node
   │
   ├── Eligible ──► Ranking Node ───────┐
   │                                     │
   └── Rejected ──► Rejection Reason Node┘
                                          │
                                          ▼
                              Hybrid Retrieval Node
                              (BM25 + Pinecone → RRF → Cross-Encoder Reranker)
                                          │
                                          ▼
                              Evidence Check Node
                              (verify claims, surface conflicts/missing data)
                                          │
                                          ▼
                              LLM Explanation Node (Groq / Llama 3.3 70B)
                                          │
                                          ▼
                              Recommendation Node
                                          │
                                          ▼
                              Human Approval (Approve / Reject / Review)
Tech stack
Layer	Choice
API	FastAPI
Orchestration	LangChain + LangGraph
Relational DB	PostgreSQL (structured facts: suppliers, certs, quality, quotes)
Vector DB	Pinecone (semantic search over supplier evidence PDFs)
Keyword search	BM25 (combined with Pinecone via Reciprocal Rank Fusion)
Reranking	Cross-encoder (cross-encoder/ms-marco-MiniLM-L-6-v2)
Embeddings	sentence-transformers/all-MiniLM-L6-v2
LLM	Groq — llama-3.3-70b-versatile
PDF parsing	pdfplumber
Migrations	Alembic
Package/env management	uv
Frontend	TBD
Project structure
SOFSTICA_HACKATHON/
├── ALEMBIC/                        # Alembic migration environment
├── BACKEND/
│   ├── app/
│   │   ├── config.py                # env-driven settings (Groq, Postgres, Pinecone, JWT)
│   │   ├── api.py                   # FastAPI app entrypoint          [WIP]
│   │   ├── routes.py                # API route definitions           [WIP]
│   │   ├── schema.py                # Pydantic request/response models[WIP]
│   │   ├── database/
│   │   │   ├── connection.py        # SQLAlchemy engine/session
│   │   │   └── model.py             # ORM models (Supplier, Certification, ...)
│   │   ├── ingestion/
│   │   │   ├── load_csv.py          # loads the 5 CSVs into Postgres
│   │   │   ├── pdf_loader.py        # extracts text from supplier PDFs
│   │   │   ├── normalizer.py        # cleans extracted text
│   │   │   ├── chunker.py           # section-aware chunking + provenance
│   │   │   └── pipeline.py          # end-to-end PDF -> Postgres ingestion
│   │   ├── retrieval/
│   │   │   ├── embeddings.py        # embedding model wrapper          [WIP]
│   │   │   ├── pinecone_retriever.py[WIP]
│   │   │   ├── bm25_retrieval.py    [WIP]
│   │   │   ├── hybrid_retriever.py  # RRF fusion                       [WIP]
│   │   │   └── reranker.py          # cross-encoder reranking          [WIP]
│   │   ├── llm/
│   │   │   ├── client.py            # Groq client wrapper              [WIP]
│   │   │   ├── prompt.py            # prompt templates                 [WIP]
│   │   │   └── parser.py            # structured output parsing        [WIP]
│   │   ├── services/
│   │   │   ├── requirement_service.py
│   │   │   ├── supplier_service.py
│   │   │   ├── constraint_service.py
│   │   │   ├── ranking_service.py
│   │   │   ├── evidence_service.py
│   │   │   └── recommendation_service.py   [all WIP]
│   │   └── graph/
│   │       ├── state.py             # LangGraph shared state           [WIP]
│   │       ├── nodes.py             # graph node implementations       [WIP]
│   │       ├── edges.py             # conditional routing              [WIP]
│   │       └── workflow.py          # graph assembly                   [WIP]
│   └── data/
│       ├── product_requirements.csv
│       ├── suppliers.csv
│       ├── certifications.csv
│       ├── quality_history.csv
│       ├── quotations.csv
│       └── documents/               # 20 supplier evidence PDFs (SUP001–SUP020)
├── FRONTEND/
├── .env
├── alembic.ini
├── main.py
├── pyproject.toml
└── README.md
Dataset

Synthetic Track 1 challenge pack: 5 CSVs (product requirements, suppliers, certifications, quality history, quotations) covering SUP001–SUP020, plus one evidence PDF per supplier. PDF content is generated to agree exactly with the CSVs — no deliberate conflicts or missing evidence in the main dataset. Evaluation cases (conflicting/missing evidence) are kept as separate fixtures, not mixed into the main corpus.

Setup
bash
# install dependencies
uv sync

# configure environment
cp .env.example .env   # fill in GROQ_API_KEY, DATABASE_URL, PINECONE_API_KEY, etc.

# run migrations
uv run alembic upgrade head

# load structured data (CSVs) into Postgres
uv run -m BACKEND.app.ingestion.load_csv

# ingest supplier PDFs (extract -> chunk -> store in Postgres + Pinecone)
uv run -m BACKEND.app.ingestion.pipeline

# run the API
uv run uvicorn BACKEND.app.api:app --reload
Environment variables
Variable	Purpose
GROQ_API_KEY, GROQ_MODEL	LLM access (default model: llama-3.3-70b-versatile)
DATABASE_URL	PostgreSQL connection string
PINECONE_API_KEY, PINECONE_INDEX_NAME	Vector DB access
EMBEDDING_MODEL	Sentence-transformers model for embeddings
RERANKER_MODEL	Cross-encoder model for reranking
SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES	JWT auth
Assumptions & limitations
All supplier and product data is synthetic prototype data, not verified real-world information.
No live supplier availability, pricing, or capacity is confirmed by this system.
Certifications, capacity, and compliance are never presented as verified facts — only as evidence retrieved from the supplied case pack, with source and confidence shown alongside.
The system does not contact suppliers, request quotations, or place orders under any circumstance.
Human-approval points
Final supplier recommendation requires explicit human approval before being treated as a decision.
Any conflicting or missing evidence surfaced by the Evidence Check node is shown to the user rather than silently resolved.
Status

Ingestion pipeline (CSV + PDF → Postgres) is functional. Retrieval, graph orchestration, services, and API layer are in progress.