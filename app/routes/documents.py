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
    # returning doc details
    return {
        "docID": doc.id,
        "title": doc.Title,
        "companyName": doc.companyName,
        "type": doc.docType,
        "owner_id": doc.user_id,
        "date": doc.created_at.isoformat(),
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
    print("User " + str(current_user.user_name) + " is uploading " + file.filename)
    if document_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"document_type must be one of {ALLOWED_TYPES}")

    if not os.path.exists(settings.UPLOAD_DIR):
        os.makedirs(settings.UPLOAD_DIR)
        
    fpath = os.path.join(settings.UPLOAD_DIR, f"{current_user.id}_{file.filename}")

    with open(fpath, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Extract text from PDF
    txt = None
    if file.filename.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
            reader = PdfReader(fpath)
            txt = "\n".join(page.extract_text() or "" for page in reader.pages)
        except:
            print("ERROR IN PDF")
            pass

    newDoc = models.Document(
        Title=title,
        companyName=company_name,
        docType=document_type,
        file_path=fpath,
        user_id=current_user.id,
        content_text=txt,
    )
    db.add(newDoc)
    db.commit()
    db.refresh(newDoc)
    return _doc_response(newDoc)


@router.get("")
def list_documents(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:view")),
):
    # just get all docs
    all_docs = db.query(models.Document).all()
    return [_doc_response(d) for d in all_docs]


@router.get("/search")
def search_documents(
    title: str = Query(None),
    company_name: str = Query(None),
    document_type: str = Query(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:view")),
):
    # searching here
    query = db.query(models.Document)
    if title:
        query = query.filter(models.Document.Title.ilike(f"%{title}%"))
    if company_name:
        query = query.filter(models.Document.companyName.ilike(f"%{company_name}%"))
    if document_type:
        query = query.filter(models.Document.docType == document_type)
    
    res = query.all()
    return [_doc_response(d) for d in res]


@router.get("/{document_id}")
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:view")),
):
    # find one doc
    d = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Document not found")
    return _doc_response(d)


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_permission("documents:delete")),
):
    # delete it
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if doc:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        db.delete(doc)
        db.commit()
    else:
        raise HTTPException(status_code=404, detail="Document not found")
