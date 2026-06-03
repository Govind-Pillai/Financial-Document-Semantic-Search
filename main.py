import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.database import engine, SessionLocal
from app import models
from app.auth import hash_password
from app.routes import auth, documents, roles, rag


def _seed_roles_and_admin(db):
    role_permissions_map = {
        "Admin": [
            "documents:upload", "documents:view", "documents:delete",
            "roles:manage",
        ],
        "Analyst": ["documents:upload", "documents:view"],
        "Auditor": ["documents:view"],
        "Client": ["documents:view"],
    }

    perm_cache = {}
    for role_name, perm_names in role_permissions_map.items():
        role = db.query(models.Role).filter(models.Role.name == role_name).first()
        if not role:
            role = models.Role(name=role_name)
            db.add(role)

        for pname in perm_names:
            if pname not in perm_cache:
                perm = db.query(models.Permission).filter(models.Permission.name == pname).first()
                if not perm:
                    perm = models.Permission(name=pname)
                    db.add(perm)
                perm_cache[pname] = perm
            if perm_cache[pname] not in role.permissions:
                role.permissions.append(perm_cache[pname])

    db.flush()

    if not db.query(models.User).filter(models.User.username == "admin").first():
        admin = models.User(
            username="admin",
            email="admin@example.com",
            hashed_password=hash_password("admin123"),
        )
        admin_role = db.query(models.Role).filter(models.Role.name == "Admin").first()
        if admin_role:
            admin.roles.append(admin_role)
        db.add(admin)

    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    models.Base.metadata.create_all(bind=engine)
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("chroma_db", exist_ok=True)

    db = SessionLocal()
    try:
        _seed_roles_and_admin(db)
    finally:
        db.close()

    yield


app = FastAPI(
    title="Financial Document Management API",
    description="Manage financial documents with semantic search powered by RAG.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(roles.router)
app.include_router(documents.router)
app.include_router(rag.router)


@app.get("/", tags=["health"])
def health():
    return {"status": "ok", "message": "Financial Document Management API"}
