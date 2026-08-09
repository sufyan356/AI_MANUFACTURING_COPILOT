# AI Manufacturing Decision Copilot

## 🚀 Overview

**AI Manufacturing Decision Copilot** is an AI-powered decision-support system designed to help manufacturing teams quickly find, understand, and act on information scattered across operational documents and structured business data.

Manufacturing organizations often have information distributed across:

* Supplier records
* Quality and defect reports
* Compliance documents
* ISO certifications
* Production records
* Procurement data
* Maintenance information
* CSV/database records
* Internal PDF documents

Finding the right information manually is slow, error-prone, and makes it difficult for decision-makers to connect information from different sources.

Our solution provides a **natural-language interface** where users can ask business questions such as:

> "Which suppliers have ISO certification and low defect rates?"

Instead of manually searching multiple files and databases, the Copilot retrieves the relevant evidence, combines information from structured and unstructured sources, and generates a **grounded answer with sources**.

---

# 🎯 Problem Statement

Manufacturing decision-making depends heavily on accurate operational data. However, this information is usually fragmented across different systems and formats.

### Traditional workflow

A procurement or quality manager may need to:

1. Search supplier records.
2. Check quality/defect data.
3. Open certification documents.
4. Verify ISO certification.
5. Compare multiple suppliers.
6. Manually combine the information.
7. Make a decision based on the collected evidence.

This creates several problems:

### 1. Information Fragmentation

Important information exists in both **structured and unstructured formats**.

For example:

* Supplier defect rates → CSV / PostgreSQL
* Supplier details → Database
* ISO certification → PDF documents
* Quality procedures → PDF documents

A single question may require information from multiple sources.

### 2. Slow Decision Making

Employees spend significant time searching documents and databases before they can make a decision.

### 3. Keyword Search Limitations

Traditional keyword search struggles when users ask questions using natural business language.

For example:

> "Which suppliers are reliable and compliant?"

The system needs to understand that:

* "compliant" may refer to ISO certification
* "reliable" may relate to defect rate or quality performance

### 4. Hallucination Risk

A normal LLM can generate convincing but incorrect information when it does not have the required evidence.

In manufacturing, this is dangerous because decisions can affect:

* Suppliers
* Quality
* Procurement
* Production
* Compliance
* Cost

### 5. Structured + Unstructured Data Challenge

Traditional RAG systems are primarily designed around documents.

But manufacturing data is not only documents.

A question may require:

**PDF + PostgreSQL + semantic search + metadata filtering**

Therefore, a more robust retrieval architecture is required.

---

# 💡 Our Solution

We built an **AI Manufacturing Decision Copilot** using a **Hybrid RAG architecture**.

The system allows users to ask natural-language manufacturing questions and automatically retrieves relevant information from multiple sources.

The Copilot then:

1. Understands the user's question.
2. Determines what information is required.
3. Searches structured and unstructured data.
4. Combines relevant evidence.
5. Generates a grounded response.
6. Provides sources/evidence behind the answer.

### Example

**User:**

> Which suppliers have ISO certification and low defect rates?

### Copilot workflow

```text
User Question
      ↓
Query Understanding
      ↓
Hybrid Retrieval
   ↙          ↘
PostgreSQL    Pinecone
Structured    Semantic
Data          Documents
   ↘          ↙
    Evidence
       ↓
   LLM Reasoning
       ↓
Grounded Answer
       ↓
Answer + Sources
```

The result is not simply an LLM-generated response.

The answer is generated from **retrieved evidence from our knowledge sources**.

---

# 🧠 Why Hybrid RAG?

We chose **Hybrid RAG** because manufacturing information has two fundamentally different characteristics:

### Structured information

Examples:

* Supplier name
* Defect rate
* Production quantity
* Supplier performance
* Quality metrics
* Dates
* Numeric values

This information is best handled using **PostgreSQL/database queries**.

### Unstructured information

Examples:

* ISO certificates
* Supplier documents
* Quality policies
* Manufacturing procedures
* Compliance documents
* PDF reports

This information is better handled using **semantic/vector search**.

A traditional vector-only RAG system would not be ideal for our use case.

---

# 🔀 Hybrid Retrieval Architecture

Our retrieval system combines multiple retrieval strategies.

```text
                 User Query
                     │
                     ▼
              Query Processing
                     │
          ┌──────────┴──────────┐
          │                     │
          ▼                     ▼
   Structured Search       Semantic Search
     PostgreSQL               Pinecone
          │                     │
          │               PDF / Documents
          │                     │
          ▼                     ▼
     Database Results      Vector Results
          │                     │
          └──────────┬──────────┘
                     ▼
               Result Merging
                     │
                     ▼
               Deduplication
                     │
                     ▼
              Relevant Context
                     │
                     ▼
                LLM / Agent
                     │
                     ▼
            Grounded Response
                     │
                     ▼
             Answer + Sources
```

---

# 🔍 Why Not Use Only Vector Search?

Vector search is excellent for finding semantically similar documents, but it is not always ideal for precise structured questions.

For example:

> "Which supplier has a defect rate below 2%?"

A database is much better at performing:

```sql
WHERE defect_rate < 2
```

than relying on semantic similarity.

Similarly:

> "Which suppliers are ISO certified?"

Certification information may exist inside documents where semantic search is extremely useful.

Therefore, we combine both approaches.

---

# 🔍 Why Not Use Only Keyword Search?

Keyword search can find exact terms but often fails to understand meaning.

For example:

> "Find suppliers with strong quality performance."

The database may contain:

```text
defect_rate = 0.8%
```

The document may contain:

```text
ISO 9001 Certified
```

A keyword search may not understand that these pieces of information together represent a strong supplier.

Hybrid retrieval provides both:

**Precision + Semantic Understanding**

---

# 🧩 RAG Pipeline

Our RAG pipeline has two major phases:

## 1. Data Ingestion

Documents and structured datasets are processed before they become searchable.

```text
PDF / CSV
   ↓
Load Data
   ↓
Normalize
   ↓
Chunk Documents
   ↓
Generate Embeddings
   ↓
Store Vectors
   ↓
Pinecone
```

Structured records are stored in:

```text
PostgreSQL
```

Document chunks are stored and indexed for semantic retrieval using:

```text
Pinecone
```

---

# 📚 Document Processing Pipeline

Our document ingestion pipeline contains multiple stages.

### Loader

Loads documents and datasets from their respective sources.

### Normalizer

Cleans and standardizes the extracted information.

### Chunker

Large documents are divided into meaningful chunks.

This is important because sending entire documents to an LLM can:

* Increase token usage
* Reduce retrieval precision
* Introduce irrelevant information
* Exceed context limits

We therefore retrieve only the relevant portions.

### Embedding

Document chunks are converted into vector representations.

These embeddings allow the system to search based on **meaning**, not only exact keywords.

### Vector Storage

Embeddings are stored in **Pinecone** for efficient semantic retrieval.

---

# 🗄️ Structured Data Layer

Structured manufacturing data is stored in **PostgreSQL**.

Examples include:

```text
Supplier
Defect Rate
Quality Metrics
Certification Information
Performance Data
```

PostgreSQL provides reliable access to exact structured values.

This is particularly important for:

* Numeric comparisons
* Filtering
* Sorting
* Aggregation
* Supplier analysis

---

# 🔎 Hybrid Search

When a user asks a question, the system performs retrieval using multiple sources.

### Vector Retrieval

Pinecone searches for semantically relevant document chunks.

For example:

```text
Query:
"Which suppliers are ISO certified?"

       ↓

Semantic Search

       ↓

Relevant certification documents
```

### Structured Retrieval

PostgreSQL provides exact structured information.

For example:

```text
Supplier A → 0.8% defect rate
Supplier B → 1.4% defect rate
Supplier C → 3.2% defect rate
```

### Result Combination

The results are combined into a unified context.

This allows the LLM to reason over information from different sources.

---

# 🤖 Grounded Answers

One of the most important design principles of our Copilot is:

> **The model should answer using retrieved evidence rather than relying on unsupported knowledge.**

The LLM receives relevant retrieved context before generating the final response.

```text
User Question
      ↓
Retrieve Evidence
      ↓
Relevant Context
      ↓
LLM
      ↓
Grounded Answer
```

This significantly reduces hallucination risk.

### Example

Instead of allowing the model to invent:

> "Supplier A is ISO certified and has excellent quality."

The system retrieves the actual evidence:

```text
Supplier A
ISO 9001:2015 Certified
Defect Rate: 0.8%
```

Then generates:

> Supplier A is ISO 9001:2015 certified and has a defect rate of 0.8%, making it one of the strongest matches based on the available data.

The answer is therefore **evidence-driven**.

---

# 📑 Source-Aware Responses

The Copilot does not only provide an answer.

It also provides supporting sources/evidence.

This allows users to understand:

* Where the information came from
* Which document supports the answer
* Which data was used
* Why the system reached the conclusion

This makes the system more suitable for **business decision support** rather than simple conversational AI.

---

# 🧠 LangGraph Workflow

We use **LangGraph** to orchestrate the AI workflow.

Instead of creating one large LLM chain, the system is divided into logical processing nodes.

Conceptually:

```text
                 User Query
                     │
                     ▼
                  Router
                     │
          ┌──────────┼──────────┐
          ▼          ▼          ▼
         RAG        Web       Answer
          │
          ▼
    Hybrid Retrieval
          │
          ▼
    Context + Evidence
          │
          └──────────┐
                     ▼
                  Answer
                     │
                     ▼
               Final Response
```

This architecture makes the system:

* Modular
* Easier to debug
* Easier to extend
* More controllable
* Better suited for agentic workflows

---

# ⚙️ Technology Stack

## Backend

* **Python**
* **FastAPI**
* **Uvicorn**

FastAPI exposes the AI functionality through API endpoints and provides a clean separation between the backend intelligence and frontend interface.

## AI / LLM

* **LangChain**
* **LangGraph**
* **LLM provider**
* Embedding models

LangChain is used for AI/RAG components while LangGraph orchestrates the workflow.

## Retrieval

* **Hybrid RAG**
* **Pinecone**
* **PostgreSQL**
* Semantic/vector retrieval
* Structured retrieval

## Database

* **PostgreSQL**

Used for structured manufacturing information and application data.

## Vector Database

* **Pinecone**

Used for storing document embeddings and performing semantic similarity search.

## Frontend

* **Streamlit**

Provides a simple interactive interface for users to communicate with the Manufacturing Copilot.

## API Architecture

```text
Streamlit
    │
    │ HTTP Request
    ▼
FastAPI
    │
    ▼
LangGraph
    │
    ├── PostgreSQL
    │
    ├── Pinecone
    │
    └── LLM
    │
    ▼
Grounded Response
    │
    ▼
Streamlit
```

---

# 🔐 Why FastAPI + Streamlit?

We intentionally separated the frontend and backend.

### FastAPI

Responsible for:

* API endpoints
* AI workflow
* Retrieval
* Database interaction
* Authentication/business logic where applicable
* Returning structured responses

### Streamlit

Responsible for:

* User interface
* Chat interaction
* Displaying answers
* Displaying sources
* Sending queries to the backend

This separation makes the application easier to maintain and deploy.

---

# 🏭 Example Manufacturing Use Cases

The Copilot can support questions such as:

### Supplier Selection

> Which suppliers have ISO certification and low defect rates?

### Quality Analysis

> Which suppliers have the highest defect rates?

### Compliance

> Which suppliers have valid ISO certifications?

### Procurement

> Which suppliers meet our quality requirements?

### Document Intelligence

> What does the supplier's quality certification say?

### Decision Support

> Which supplier should we consider based on quality and certification data?

The system can be extended to additional manufacturing use cases as more operational data becomes available.

---

# 🌟 Key Features

* Natural-language manufacturing queries
* Hybrid RAG architecture
* Structured + unstructured data retrieval
* Semantic document search
* PostgreSQL structured data search
* Pinecone vector search
* LangGraph workflow orchestration
* Grounded LLM responses
* Source/evidence-aware answers
* Modular FastAPI backend
* Interactive Streamlit frontend
* Reduced hallucination through retrieval-grounded generation

---

# 🏗️ High-Level System Architecture

```text
                         ┌─────────────────────┐
                         │       User          │
                         │  Natural Language   │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │     Streamlit       │
                         │      Frontend       │
                         └──────────┬──────────┘
                                    │
                              HTTP Request
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │      FastAPI        │
                         │       Backend       │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │      LangGraph      │
                         │   Agent Workflow    │
                         └──────────┬──────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
          ┌─────────────────┐             ┌─────────────────┐
          │   PostgreSQL    │             │    Pinecone     │
          │ Structured Data │             │ Vector Database │
          └────────┬────────┘             └────────┬────────┘
                   │                               │
                   │                               │
                   └───────────────┬───────────────┘
                                   ▼
                         ┌─────────────────────┐
                         │  Retrieved Context  │
                         │     + Evidence      │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │        LLM          │
                         │ Grounded Generation │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │ Answer + Sources    │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │     Streamlit       │
                         │    Final Answer     │
                         └─────────────────────┘
```

---

# 🔄 End-to-End Workflow

```text
1. User asks a manufacturing question
                ↓
2. FastAPI receives the query
                ↓
3. LangGraph processes the query
                ↓
4. Relevant retrieval strategy is selected
                ↓
5. PostgreSQL searches structured data
                ↓
6. Pinecone searches document embeddings
                ↓
7. Results are combined
                ↓
8. Relevant evidence is provided to the LLM
                ↓
9. LLM generates a grounded response
                ↓
10. Sources/evidence are attached
                ↓
11. FastAPI returns the response
                ↓
12. Streamlit displays the final answer
```

---

# 🎯 What Problem Does Hybrid RAG Solve?

The key problem we solve is:

> **Manufacturing decisions often require connecting structured operational data with information hidden inside unstructured documents.**

A single retrieval technique is not sufficient.

Our Hybrid RAG architecture bridges this gap.

```text
Structured Data
      +
Unstructured Documents
      +
Semantic Search
      +
Exact Database Retrieval
      +
LLM Reasoning
      ↓
Manufacturing Decision Intelligence
```

Instead of forcing users to manually connect these information sources, our Copilot performs the retrieval and synthesis automatically.

---

# 🚀 Future Improvements

The architecture can be extended with:

* Real-time manufacturing data
* ERP/MES integration
* Advanced supplier scoring
* Automated alerts
* Predictive quality analysis
* Demand forecasting
* Production optimization
* Agentic workflow automation
* Role-based access control
* RAG evaluation using RAGAS
* Advanced reranking
* Observability and tracing
* Docker-based deployment
* Cloud deployment
* Automated recommendation generation

---

# 🏆 Why This Approach?

Our goal is not to build another generic AI chatbot.

We designed the system specifically around a manufacturing decision problem.

The core idea is:

```text
              Manufacturing Data
                     │
        ┌────────────┴────────────┐
        │                         │
 Structured Data           Unstructured Data
        │                         │
 PostgreSQL                  Documents
        │                         │
        └────────────┬────────────┘
                     │
                Hybrid RAG
                     │
                LangGraph
                     │
              Grounded LLM
                     │
                     ▼
        Manufacturing Decision
              Copilot
```

The result is an AI assistant that can **retrieve, connect, explain, and support decisions using the organization's own data and documents** rather than relying only on the model's general knowledge.

---

# 📌 Project Summary

**AI Manufacturing Decision Copilot** combines:

**FastAPI + Streamlit + LangChain + LangGraph + PostgreSQL + Pinecone + Hybrid RAG + LLMs**

to create a grounded AI decision-support system for manufacturing.

The system addresses the limitations of traditional search and document-based RAG by combining **structured database retrieval with semantic document retrieval**, enabling the Copilot to answer complex manufacturing questions using evidence from multiple sources.

> **Ask the manufacturing question.
> Let the Copilot find the evidence.
> Get a grounded answer for better decisions.**





