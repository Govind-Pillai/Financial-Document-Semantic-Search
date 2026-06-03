from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app import models

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode["exp"] = expire
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.User:
    # getting user from token
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        data = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        uid = data.get("sub")
        if uid is None:
            raise exc
    except JWTError:
        raise exc

    # lookup in db
    the_user = db.query(models.User).filter(models.User.id == int(uid)).first()
    if the_user is None:
        raise exc
    return the_user


def require_permission(perm: str):
    # checking permissions
    def checker(u: models.User = Depends(get_current_user)):
        all_perms = []
        for r in u.roles:
            for p in r.perms:
                all_perms.append(p.permName)
        
        if perm not in all_perms:
            print(f"FORBIDDEN: {u.user_name} needs {perm}")
            raise HTTPException(status_code=403, detail=f"Permission '{perm}' required")
        return u
    return checker
