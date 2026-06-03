import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app import models
from app.auth import get_current_user, require_permission
from app.config import settings

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_TYPES = {"invoice", "report", "contract"}


def _doc_response(doc: models.Document):
    return {
        "document_id": doc.id,
        "title": doc.title,
        "company_name": doc.company_name,
        "document_type": doc.document_type,
        "uploaded_by": doc.uploaded_by,
        "created_at": doc.created_at.isoformat(),
    }


@router.post("/upload", status_code=201)
async def upload_document(
    title: str = Form(...),
    company_name: str = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:upload")),
):
    if document_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"document_type must be one of {ALLOWED_TYPES}")

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_path = os.path.join(settings.UPLOAD_DIR, f"{current_user.id}_{file.filename}")

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Extract text from PDF
    content_text = None
    if file.filename.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            content_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            pass

    doc = models.Document(
        title=title,
        company_name=company_name,
        document_type=document_type,
        file_path=file_path,
        uploaded_by=current_user.id,
        content_text=content_text,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return _doc_response(doc)


@router.get("")
def list_documents(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:view")),
):
    docs = db.query(models.Document).all()
    return [_doc_response(d) for d in docs]


@router.get("/search")
def search_documents(
    title: str = Query(None),
    company_name: str = Query(None),
    document_type: str = Query(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:view")),
):
    q = db.query(models.Document)
    if title:
        q = q.filter(models.Document.title.ilike(f"%{title}%"))
    if company_name:
        q = q.filter(models.Document.company_name.ilike(f"%{company_name}%"))
    if document_type:
        q = q.filter(models.Document.document_type == document_type)
    return [_doc_response(d) for d in q.all()]


@router.get("/{document_id}")
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:view")),
):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return _doc_response(doc)


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:delete")),
):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)
    db.delete(doc)
    db.commit()
