# Financial Document Management API

A FastAPI application for managing financial documents with AI-powered semantic search using RAG (Retrieval-Augmented Generation).

## Features

- **JWT Authentication** — Register and login with secure token-based auth
- **RBAC** — Role-based access control (Admin, Analyst, Auditor, Client)
- **Document Management** — Upload, list, retrieve, delete, and search financial documents
- **RAG Pipeline** — Index PDFs into ChromaDB with semantic chunking and cross-encoder reranking
- **Semantic Search** — Query documents by meaning, not just keywords

## Tech Stack

| Component | Library |
|-----------|---------|
| API Framework | FastAPI |
| Database | SQLite + SQLAlchemy |
| Vector Store | ChromaDB (persistent) |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) |
| Reranking | Cross-Encoder (`ms-marco-MiniLM-L-6-v2`) |
| Auth | JWT via `python-jose` + `passlib[bcrypt]` |
| PDF Parsing | `pypdf` |

## Setup

### 1. Install dependencies

```bash
pip install -e .
```

Or with uv:
```bash
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and set a strong SECRET_KEY
```

### 3. Run the server

```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

## Default Admin Account

On first startup, a default admin user is created:

| Field | Value |
|-------|-------|
| Username | `admin` |
| Password | `admin123` |

**Change this password in production.**

## API Reference

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Login and get JWT token |

### Documents

| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| POST | `/documents/upload` | Upload a document (PDF/text) | `documents:upload` |
| GET | `/documents` | List all documents | `documents:view` |
| GET | `/documents/{id}` | Get document details | `documents:view` |
| DELETE | `/documents/{id}` | Delete a document | `documents:delete` |
| GET | `/documents/search` | Search by metadata | `documents:view` |

**Upload form fields:** `title`, `company_name`, `document_type` (invoice/report/contract), `file`

**Search query params:** `title`, `company_name`, `document_type`

### RBAC

| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| POST | `/roles/create` | Create a role with permissions | `roles:manage` |
| POST | `/users/assign-role` | Assign role to user | `roles:manage` |
| GET | `/users/{id}/roles` | Get user's roles | authenticated |
| GET | `/users/{id}/permissions` | Get user's permissions | authenticated |

### RAG

| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| POST | `/rag/index-document/{id}` | Index document into ChromaDB | `documents:upload` |
| DELETE | `/rag/remove-document/{id}` | Remove document embeddings | `documents:delete` |
| POST | `/rag/search` | Semantic search | `documents:view` |
| GET | `/rag/context/{id}` | Get all chunks for a document | `documents:view` |

**Search request body:**
```json
{
  "query": "financial risk related to high debt ratio",
  "top_k": 5
}
```

## Role Permissions

| Role | Permissions |
|------|-------------|
| Admin | Full access (upload, view, delete, manage roles) |
| Analyst | Upload and view documents |
| Auditor | View documents |
| Client | View documents |

## RAG Pipeline

```
PDF Upload → Text Extraction (pypdf)
                    ↓
           Semantic Chunking (~500 words, 100-word overlap)
                    ↓
           Embeddings (all-MiniLM-L6-v2)
                    ↓
           ChromaDB (cosine similarity index)

Query → Embedding → Vector Search (top 20) → Cross-Encoder Rerank → Top 5 Results
```

## Project Structure

```
financedocument/
├── main.py              # App entry point, startup seeding
├── pyproject.toml
├── .env.example
├── app/
│   ├── config.py        # Settings (pydantic-settings)
│   ├── database.py      # SQLAlchemy engine + session
│   ├── models.py        # User, Role, Permission, Document
│   ├── auth.py          # JWT, password hashing, permission checker
│   ├── routes/
│   │   ├── auth.py      # /auth/register, /auth/login
│   │   ├── roles.py     # /roles/create, /users/assign-role, etc.
│   │   ├── documents.py # /documents CRUD + search
│   │   └── rag.py       # /rag/* endpoints
│   └── services/
│       └── rag.py       # ChromaDB + embeddings + reranking logic
├── uploads/             # Uploaded files (auto-created)
└── chroma_db/           # ChromaDB persistent storage (auto-created)
```
