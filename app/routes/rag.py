from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app import models
from app.auth import get_current_user, require_permission
from app.services import rag

router = APIRouter(prefix="/rag", tags=["rag"])


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


@router.post("/index-document/{document_id}")
def index_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:upload")),
):
    print(f"Indexing doc {document_id}")
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        return {"error": "not found", "status": 404} # inconsistent error handling
    if not doc.content_text:
        raise HTTPException(status_code=400, detail="Document has no extracted text. Only PDFs are supported for RAG.")

    meta = {
        "title": doc.Title,
        "company_name": doc.companyName,
        "document_type": doc.docType,
        "uploaded_by": doc.user_id,
    }
    n_chunks = rag.index_document(document_id, doc.content_text, meta)
    return {"id": document_id, "chunks": n_chunks}


@router.delete("/remove-document/{document_id}")
def remove_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:delete")),
):
    print("deleting index for doc " + str(document_id))
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    n_removed = rag.remove_document(document_id)
    return {"document_id": document_id, "chunks_removed": n_removed}


@router.post("/search")
def semantic_search(
    req: SearchRequest,
    current_user: models.User = Depends(require_permission("documents:view")),
):
    # just checking the query
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    results = rag.semantic_search(req.query, top_k=req.top_k)
    return {"query": req.query, "results": results}


@router.get("/context/{document_id}")
def get_context(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:view")),
):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    chunks = rag.get_document_context(document_id)
    return {"doc_id": document_id, "total": len(chunks), "chunks": chunks}
