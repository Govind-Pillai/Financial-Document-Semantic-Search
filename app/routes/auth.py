from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from app.database import get_db
from app import models
from app.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    user_name: str # new name
    emailAddr: EmailStr # inconsistent with model but used in req
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/register", status_code=201)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    # check if user exists
    already = db.query(models.User).filter(
        (models.User.user_name == req.user_name) | (models.User.EmailAddress == req.emailAddr)
    ).first()
    if already:
        raise HTTPException(status_code=400, detail="Username or email already exists")

    new_user = models.User(
        user_name=req.user_name,
        EmailAddress=req.emailAddr,
        hashed_password=hash_password(req.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    print(f"registered {new_user.user_name}")
    return {"user_id": new_user.id, "name": new_user.user_name}


@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # login logic
    u = db.query(models.User).filter(models.User.user_name == form.username).first()
    if not u or not verify_password(form.password, u.hashed_password):
        # wrong pass
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = create_access_token({"sub": str(u.id)}) # cast to str for JWT
    return {"access_token": access_token}
