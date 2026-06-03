I need to see what programs you're referring to first. Let me check your workspace to understand what programs exist.

I can see this is a Financial Document Management API project. Let me check the assignment file to understand what specific programs you want interview questions for.

I'll read the key program files to create interview questions and answers for this Financial Document Management API project.



# Interview Questions & Answers - Financial Document Management API

## Architecture & Design

**Q1: Can you explain the overall architecture of this application?**

**A:** This is a FastAPI-based financial document management system with the following components:
- **API Layer**: FastAPI routers organized by domain (auth, documents, roles, rag)
- **Database Layer**: SQLite with SQLAlchemy ORM for relational data
- **Vector Store**: ChromaDB for semantic search with embeddings
- **Authentication**: JWT-based auth with bcrypt password hashing
- **Authorization**: RBAC with many-to-many relationships between users, roles, and permissions
- **RAG Pipeline**: Document text extraction → semantic chunking → embeddings → ChromaDB storage → cross-encoder reranking for search

**Q2: Why did you choose SQLAlchemy ORM over raw SQL?**

**A:** SQLAlchemy provides:
- Type safety with Python models
- Automatic schema creation via `Base.metadata.create_all()`
- Relationship management (many-to-many between users/roles/permissions)
- Session management with automatic cleanup
- Database agnostic design (easy to switch from SQLite to PostgreSQL)
- Built-in query building that prevents SQL injection

**Q3: What design patterns are used in this codebase?**

**A:** 
- **Dependency Injection**: FastAPI's `Depends()` for database sessions, auth
- **Singleton Pattern**: Lazy-loaded singletons in RAG service (`_chroma_client`, `_embedder`, `_reranker`)
- **Repository Pattern**: Implicit in route handlers with database queries
- **Decorator Pattern**: [require_permission()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/auth.py:49:0-59:18) wraps auth checks
- **Factory Pattern**: [get_db()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/database.py:12:0-17:18) generator function creates sessions

## Authentication & Authorization

**Q4: How does JWT authentication work in this application?**

**A:** 
1. User logs in with credentials via `/auth/login`
2. Server validates credentials using [verify_password()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/auth.py:18:0-19:58)
3. If valid, creates JWT token with user ID as subject (`sub`) using [create_access_token()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/auth.py:22:0-26:83)
4. Token includes expiration time (`exp` claim)
5. Client includes token in Authorization header: `Bearer <token>`
6. [get_current_user()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/auth.py:29:0-46:15) dependency decodes token, validates signature and expiration
7. Extracts user ID from `sub` claim and fetches user from database

**Q5: Explain the RBAC implementation. How are permissions checked?**

**A:** 
- **Models**: Many-to-many relationships: `user ↔ roles ↔ permissions`
- **Permission Check**: [require_permission()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/auth.py:49:0-59:18) decorator:
  - Gets current user via [get_current_user()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/auth.py:29:0-46:15)
  - Flattens all permissions from all user's roles into a set
  - Checks if required permission exists in the set
  - Raises 403 if permission is missing
- **Permission Format**: String format like `"documents:upload"`, `"roles:manage"`
- **Role Seeding**: [_seed_roles_and_admin()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/main.py:9:0-52:15) creates default roles with predefined permissions on startup

**Q6: Why use bcrypt for password hashing instead of other algorithms?**

**A:** 
- Built-in salt generation (no need to store separate salt)
- Adaptive work factor (can be made slower as hardware improves)
- Resistant to rainbow table attacks
- Industry standard for password hashing
- `bcrypt.gensalt()` generates unique salt per password

## Database Design

**Q7: Explain the many-to-many relationships in the models.**

**A:** 
- **user_roles**: Association table linking `users.id` to `roles.id`
- **role_permissions**: Association table linking `roles.id` to `permissions.id`
- SQLAlchemy relationships use `secondary=` parameter to specify these tables
- This allows: one user has many roles, one role has many users; one role has many permissions, one permission belongs to many roles
- Enables flexible permission composition through roles

**Q8: Why use UUID for primary keys instead of auto-increment integers?**

**A:** 
- **Security**: Non-guessable IDs prevent enumeration attacks
- **Distributed Systems**: Can generate IDs without coordination
- **Privacy**: Doesn't reveal information about record count
- **Merge Safety**: Easier to merge data from different sources
- Trade-off: Slightly larger storage and slower indexing than integers

**Q9: What is the purpose of the `content_text` column in Document model?**

**A:** 
- Caches extracted text from PDF files
- Avoids re-parsing PDFs on every RAG operation
- Allows text search without file system access
- Enables indexing into ChromaDB without re-reading files
- Trade-off: Increased database storage for faster retrieval

## RAG Implementation

**Q10: Explain the RAG pipeline flow in this application.**

**A:** 
**Indexing:**
1. User uploads PDF via `/documents/upload`
2. `pypdf` extracts text and stores in `content_text`
3. User calls `/rag/index-document/{id}`
4. Text is split into semantic chunks (~500 words, 100-word overlap)
5. Each chunk is embedded using `all-MiniLM-L6-v2`
6. Chunks with embeddings and metadata stored in ChromaDB

**Retrieval:**
1. User submits query via `/rag/search`
2. Query is embedded using same model
3. Vector search retrieves top 20 chunks from ChromaDB
4. Cross-encoder reranks chunks by query relevance
5. Top 5 most relevant chunks returned

**Q11: Why use a cross-encoder for reranking instead of just vector search?**

**A:** 
- **Bi-encoder** (embedding model): Computes embeddings independently, fast but less accurate for relevance
- **Cross-encoder**: Processes query-document pairs together, more accurate but slower
- **Hybrid approach**: Use fast bi-encoder for initial retrieval (top 20), then accurate cross-encoder for reranking (top 5)
- Balances speed and accuracy
- Cross-encoder (`ms-marco-MiniLM-L-6-v2`) is specifically trained for relevance ranking

**Q12: Explain the semantic chunking strategy.**

**A:** 
- Splits text on sentence boundaries using regex `(?<<=[.!?])\s+`
- Builds chunks up to 500 words with 100-word overlap
- Overlap preserves context across chunk boundaries
- Prevents cutting sentences in the middle
- Ensures chunks are semantically coherent
- Overlap helps retrieval find relevant information that might span chunk boundaries

**Q13: Why use lazy-loaded singletons for ChromaDB client and models?**

**A:** 
- **Performance**: Models are large (hundreds of MB), load only when needed
- **Memory**: Avoid loading at startup if RAG features not used
- **Startup Time**: Faster application startup
- **Resource Management**: Models stay loaded after first use for subsequent requests
- Thread-safe for read operations after initialization

## API Design

**Q14: How does the upload endpoint handle file storage?**

**A:** 
- Uses `UploadFile` from FastAPI for streaming upload
- Saves file with pattern `{user_id}_{filename}` to prevent conflicts
- Uses `shutil.copyfileobj()` for efficient streaming copy
- Creates upload directory if it doesn't exist
- Extracts PDF text immediately using `pypdf` and caches in database
- Returns document metadata without file content

**Q15: Why use `Form()` for metadata fields instead of JSON in upload endpoint?**

**A:** 
- Compatible with `multipart/form-data` required for file uploads
- Standard approach for file + metadata uploads
- Works with HTML forms and API clients
- FastAPI automatically parses form fields
- Alternative would be separate metadata JSON + file, but this is simpler

**Q16: Explain the search implementation in documents endpoint.**

**A:** 
- Uses SQLAlchemy query building with dynamic filters
- `ilike()` for case-insensitive partial matching on title and company_name
- Exact match on document_type
- Filters are optional (only applied if query param provided)
- Returns list of documents matching all provided criteria
- Uses [_doc_response()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/routes/documents.py:14:0-22:5) helper for consistent response format

## Error Handling

**Q17: How does the application handle authentication failures?**

**A:** 
- [get_current_user()](cci:1://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/app/auth.py:29:0-46:15) catches `JWTError` and raises 401 with standard WWW-Authenticate header
- Login endpoint returns 401 if username not found or password invalid
- Consistent error format across auth endpoints
- Uses HTTP status codes appropriately (401 for auth, 403 for permissions, 404 for not found)

**Q18: What happens if a document has no extracted text for RAG indexing?**

**A:** 
- `/rag/index-document/{id}` checks if `doc.content_text` is None
- Raises 400 error: "Document has no extracted text. Only PDFs are supported for RAG."
- Prevents attempting to index non-PDF files
- Graceful degradation - document can still be managed via CRUD, just not searchable

## Security

**Q19: What security measures are implemented in this application?**

**A:** 
- **Password Security**: bcrypt hashing with salt
- **JWT**: Signed tokens with expiration
- **RBAC**: Permission-based access control
- **SQL Injection**: Prevented by SQLAlchemy parameterized queries
- **File Upload**: User ID prefix prevents filename conflicts, type validation
- **CORS**: Not shown but should be configured for production
- **Secret Key**: Configurable via environment variable
- **Input Validation**: Pydantic models validate request data

**Q20: How would you secure the SECRET_KEY in production?**

**A:** 
- Use environment variable (already supported via [.env](cci:7://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/.env:0:0-0:0))
- Never commit [.env](cci:7://file:///c:/Users/Admin/Python%20Techpaathshala/financedocument/.env:0:0-0:0) file to version control
- Use strong random string (32+ characters)
- Rotate keys periodically
- Use secrets management service (AWS Secrets Manager, HashiCorp Vault) in cloud deployments
- Different keys per environment (dev/staging/prod)

## Performance & Scalability

**Q21: How would you scale this application for high traffic?**

**A:** 
- **Database**: Switch from SQLite to PostgreSQL with connection pooling
- **Caching**: Redis for session storage, frequently accessed documents
- **Load Balancing**: Multiple FastAPI instances behind nginx
- **Async**: Convert blocking operations (PDF parsing, embedding) to async
- **Queue**: Background tasks for RAG indexing (Celery/RQ)
- **Vector DB**: Use managed ChromaDB or switch to Qdrant/Pinecone for horizontal scaling
- **CDN**: Serve uploaded files via CDN

**Q22: What are the performance bottlenecks in the current implementation?**

**A:** 
- **PDF Parsing**: Synchronous, blocks request thread
- **Embedding Generation**: CPU-intensive, done synchronously
- **SQLite**: Single-writer database, not suitable for concurrent writes
- **ChromaDB**: In-process, not distributed
- **No Caching**: Repeated queries hit database every time
- **No Pagination**: `/documents` returns all documents

## Testing

**Q23: How would you test this application?**

**A:** 
- **Unit Tests**: Test individual functions (hash_password, verify_password, semantic_chunk)
- **Integration Tests**: Test API endpoints with test database (pytest + FastAPI TestClient)
- **Auth Tests**: Test login flow, permission checks, token validation
- **RAG Tests**: Mock ChromaDB and embedding models for deterministic tests
- **Database Tests**: Use pytest fixtures with in-memory SQLite
- **E2E Tests**: Test complete workflows (upload → index → search)

**Q24: What would you add to improve the codebase?**

**A:** 
- **Pagination**: Add pagination to list endpoints
- **Logging**: Structured logging for debugging and monitoring
- **Validation**: Stricter document type validation (magic number checking)
- **Rate Limiting**: Prevent API abuse
- **Background Tasks**: Async PDF parsing and embedding
- **API Versioning**: Support multiple API versions
- **Swagger Documentation**: Enhance with examples and descriptions
- **Health Checks**: Database and ChromaDB connectivity checks
- **Tests**: Comprehensive test coverage

This covers the key aspects of the Financial Document Management API implementation. The questions progress from architecture to specific implementation details, security, and scalability considerations.