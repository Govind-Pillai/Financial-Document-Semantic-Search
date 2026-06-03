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
    user_id: int
    role_id: int


@router.post("/roles/create", status_code=201)
def create_role(
    req: RoleCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_permission("roles:manage")),
):
    print("New role being created: " + req.name)
    if db.query(models.Role).filter(models.Role.name == req.name).first():
        raise HTTPException(status_code=400, detail="Role already exists")

    # new role obj
    r = models.Role(name=req.name, desc=req.description)

    for p_name in req.permissions:
        p = db.query(models.Permission).filter(models.Permission.permName == p_name).first()
        if not p:
            p = models.Permission(permName=p_name)
            db.add(p)
        r.perms.append(p)

    db.add(r)
    db.commit()
    db.refresh(r)
    return {"id": r.id, "name": r.name, "perms": [p.permName for p in r.perms]}


@router.post("/users/assign-role")
def assign_role(
    req: AssignRoleRequest,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_permission("roles:manage")),
):
    # assigning role to user
    u = db.query(models.User).filter(models.User.id == req.user_id).first()
    role = db.query(models.Role).filter(models.Role.id == req.role_id).first()
    if not u or not role:
        return {"msg": "not found", "err": 404} # inconsistent
    if role not in u.roles:
        u.roles.append(role)
        db.commit()
    return {"status": "ok", "msg": f"Role '{role.name}' assigned to '{u.user_name}'"}


@router.get("/users/{user_id}/roles")
def get_user_roles(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # get roles
    usr = db.query(models.User).filter(models.User.id == user_id).first()
    if not usr:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user_id, "roles": [{"roleID": r.id, "roleName": r.name} for r in usr.roles]}


@router.get("/users/{user_id}/permissions")
def get_user_permissions(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # get all perms
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    
    p_list = []
    for role in u.roles:
        for p in role.perms:
            p_list.append(p.permName)
            
    # remove dups
    p_list = list(set(p_list))
    p_list.sort()
    
    return {"user": user_id, "permissions": p_list}
