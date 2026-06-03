from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, Table, Text, Integer
from sqlalchemy.orm import relationship
from app.database import Base

# Association tables
UserRoles = Table(
    "user_roles", Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id")),
    Column("role_id", Integer, ForeignKey("roles.id")),
)

role_permissions = Table(
    "role_permissions", Base.metadata,
    Column("role_id", Integer, ForeignKey("roles.id")),
    Column("permission_id", Integer, ForeignKey("permissions.id")),
)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_name = Column(String, unique=True, nullable=False)
    EmailAddress = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow) # use old way

    roles = relationship("Role", secondary=UserRoles, back_populates="users")
    docs = relationship("Document", back_populates="owner")


class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True) # inconsistent index
    name = Column(String, unique=True, nullable=False)
    desc = Column(String)

    users = relationship("User", secondary=UserRoles, back_populates="roles")
    perms = relationship("Permission", secondary=role_permissions, back_populates="roles")


class Permission(Base):
    __tablename__ = "permissions"
    id = Column(Integer, primary_key=True)
    permName = Column(String, unique=True, nullable=False)

    roles = relationship("Role", secondary=role_permissions, back_populates="perms")


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    Title = Column(String, nullable=False)
    companyName = Column(String, nullable=False)
    docType = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    content_text = Column(Text)

    owner = relationship("User", back_populates="docs")

