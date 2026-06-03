# Financial Document Semantic Search API

Welcome! This is a FastAPI-powered backend designed to help you manage, index, and search through financial documents (like contracts, invoices, and reports) using AI. Instead of just searching for exact keywords, this API understands the meaning and context of your queries.

We built this using a RAG (Retrieval-Augmented Generation) pipeline that chunks documents, embeds them using sentence-transformers, stores them in a local vector database (ChromaDB), and reranks search results with a Cross-Encoder to give you the most relevant answers first.

---

## Key Features

*   **Secure Access**: Register and log in with JWT token authentication.
*   **Role-Based Permissions (RBAC)**: Fine-grained access control with roles like Admin, Analyst, Auditor, and Client.
*   **Document Management**: Upload PDF or text documents, organize them by metadata (company, document type), and manage them easily.
*   **Semantic Search**: Query your documents in natural language (e.g., *"What are our risks related to high debt?"*) and get back the most relevant passages.
*   **Smart Reranking**: We use a two-step retrieval system (vector search followed by cross-encoder reranking) to make sure the best matches bubble up to the top.

---

## The Tech Stack

Here’s what’s under the hood:

*   **Web Framework**: [FastAPI](https://fastapi.tiangolo.com/) (fast, modern, and auto-generates interactive API docs)
*   **Database**: SQLite with SQLAlchemy ORM (simple, serverless relational database)
*   **Vector Database**: [ChromaDB](https://www.trychroma.com/) (saves document chunks and embeddings locally)
*   **Embeddings Model**: `sentence-transformers/all-MiniLM-L6-v2` (fast, lightweight semantic representations)
*   **Reranker**: `cross-encoder/ms-marco-MiniLM-L-6-v2` (helps re-order search results for higher precision)
*   **Security**: `python-jose` for JWTs and `passlib[bcrypt]` for secure password hashing
*   **PDF Parsing**: `pypdf` (extracts text cleanly from uploaded documents)

---

## Getting Started

Let's get this up and running on your local machine.

### 1. Grab Dependencies
First, install the Python package and its dependencies. You can do this with standard pip:

    pip install -e .

Or, if you use [uv](https://github.com/astral-sh/uv) (which we highly recommend for speed):

    uv sync


### 2. Spin Up the Server
Start the development server with Uvicorn:

    uvicorn main:app --reload

Once running, you can access:
*   **The API**: http://localhost:8000
*   **Interactive Swagger Docs**: http://localhost:8000/docs (you can test all endpoints directly from here!)

---

## Default Admin Credentials
When you run the application for the first time, it automatically creates an administrator account so you can log in right away:

*   **Username**: admin
*   **Password**: admin123

> [!WARNING]
> Please change this default password as soon as possible if you deploy this anywhere beyond your local machine!

---

## Project Structure
Here's a quick tour of how the codebase is organized so you can find what you need:

    financedocument/
    ├── main.py              # Application entry point and database seeding on startup
    ├── pyproject.toml       # Dependencies and package configuration
    ├── .env.example         # Example configuration settings
    ├── app/
    │   ├── config.py        # Environment variable validation via Pydantic
    │   ├── database.py      # SQLite database connection setup
    │   ├── models.py        # Database models (Users, Roles, Permissions, Documents)
    │   ├── auth.py          # Security, JWT tokens, and role checking logic
    │   ├── routes/
    │   │   ├── auth.py      # User registration and login endpoints
    │   │   ├── roles.py     # Role creation and assignment endpoints
    │   │   ├── documents.py # CRUD endpoints for metadata and document files
    │   │   └── rag.py       # Semantic search, indexing, and retrieval endpoints
    │   └── services/
    │       └── rag.py       # Core logic for ChromaDB, chunking, embeddings, and reranking
    ├── uploads/             # Where uploaded files are saved (created automatically)
    └── chroma_db/           # Persistent vector database storage (created automatically)

---

## How the RAG Pipeline Works
If you're curious about how the semantic search magic happens under the hood, here's the journey of a document:

    [ Upload PDF ] ──> Extract text with pypdf
                            │
                            ▼
                 Split text into semantic chunks (~500 words, 100-word overlap)
                            │
                            ▼
                 Generate embedding vectors (all-MiniLM-L6-v2)
                            │
                            ▼
                 Store chunks and vectors in ChromaDB

And here's what happens when you ask a question:

    [ User Query ] ──> Embed query ──> Search ChromaDB (gets top 20 chunks)
                                              │
                                              ▼
                                     Cross-Encoder Rerank (evaluates relevance)
                                              │
                                              ▼
                                     Return top 5 most relevant results

---

## API Reference Quick Look

### Authentication
*   `POST /auth/register` — Create a new user account.
*   `POST /auth/login` — Exchange credentials for a JWT token.

### Documents (Metadata & File CRUD)
*   `POST /documents/upload` — Upload a new PDF or text file. (Requires documents:upload permission)
*   `GET /documents` — List all metadata for uploaded documents. (Requires documents:view permission)
*   `GET /documents/{id}` — Get details/metadata for a specific document. (Requires documents:view permission)
*   `DELETE /documents/{id}` — Delete a document and its file. (Requires documents:delete permission)
*   `GET /documents/search` — Search documents by basic metadata filters (title, company, type). (Requires documents:view permission)

### Access Control (RBAC)
*   `POST /roles/create` — Create a new role with specific permissions. (Requires roles:manage permission)
*   `POST /users/assign-role` — Assign a role to a user. (Requires roles:manage permission)
*   `GET /users/{id}/roles` — Get all roles assigned to a user. (Requires authentication)
*   `GET /users/{id}/permissions` — Get all permissions resolved for a user. (Requires authentication)

### AI Semantic Search & RAG
*   `POST /rag/index-document/{id}` — Extract text and index a document into ChromaDB. (Requires documents:upload permission)
*   `DELETE /rag/remove-document/{id}` — Remove document's indexed chunks/embeddings from ChromaDB. (Requires documents:delete permission)
*   `POST /rag/search` — Perform a semantic query against indexed documents. (Requires documents:view permission)
    *   *Example Body*: `{"query": "risks of high leverage", "top_k": 5}`
*   `GET /rag/context/{id}` — View all extracted and indexable text chunks for a document. (Requires documents:view permission)

---

## Role Permissions Matrix

*   **Admin**: Full system access (can upload/view/delete documents and manage roles/permissions).
*   **Analyst**: Can upload documents, index them, and view/search all documents.
*   **Auditor**: Can view and search documents (read-only access).
*   **Client**: Can view and search documents (read-only access).
