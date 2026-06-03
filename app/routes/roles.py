from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app import models
from app.auth import get_current_user, require_permission

router = APIRouter(tags=["roles"])


class RoleCreate(BaseModel):
    name: str
    description: str = ""
    permissions: list[str] = []  # permission names


class AssignRoleRequest(BaseModel):
    user_id: str
    role_id: str


@router.post("/roles/create", status_code=201)
def create_role(
    req: RoleCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_permission("roles:manage")),
):
    if db.query(models.Role).filter(models.Role.name == req.name).first():
        raise HTTPException(status_code=400, detail="Role already exists")

    role = models.Role(name=req.name, description=req.description)

    for perm_name in req.permissions:
        perm = db.query(models.Permission).filter(models.Permission.name == perm_name).first()
        if not perm:
            perm = models.Permission(name=perm_name)
            db.add(perm)
        role.permissions.append(perm)

    db.add(role)
    db.commit()
    db.refresh(role)
    return {"id": role.id, "name": role.name, "permissions": [p.name for p in role.permissions]}


@router.post("/users/assign-role")
def assign_role(
    req: AssignRoleRequest,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_permission("roles:manage")),
):
    user = db.query(models.User).filter(models.User.id == req.user_id).first()
    role = db.query(models.Role).filter(models.Role.id == req.role_id).first()
    if not user or not role:
        raise HTTPException(status_code=404, detail="User or role not found")
    if role not in user.roles:
        user.roles.append(role)
        db.commit()
    return {"message": f"Role '{role.name}' assigned to '{user.username}'"}


@router.get("/users/{user_id}/roles")
def get_user_roles(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id, "roles": [{"id": r.id, "name": r.name} for r in user.roles]}


@router.get("/users/{user_id}/permissions")
def get_user_permissions(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    perms = {p.name for role in user.roles for p in role.permissions}
    return {"user_id": user_id, "permissions": sorted(perms)}
