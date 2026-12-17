import uuid
from datetime import datetime

from enum import StrEnum
from typing import Any

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, BigInteger, func, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from docuflow.core.db import Base


class DocumentStatus(StrEnum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    DONE = "done"

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    #index=True creates an index on the email column for faster lookups
    # and build B-tree index for the email column

    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    memberships: Mapped[list["Membership"]] = relationship(back_populates="user")
    #one to many relationship with Memberships
    #back_populates="user" allows us to access the user from a membership object
    # returns a list of Memberships objects associated with the user

class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )#created_at column is automatically set to the current timestamp when a new organization is created
    memberships: Mapped[list["Membership"]] = relationship(back_populates="organization")

class Membership(Base):
    #--- Table to many to many relationship between users and organizations ---

    __tablename__ = "memberships"
    __table_args__ = (# --- Add unique constraint to prevent duplicate organizations for the same user
        UniqueConstraint("user_id", "organization_id")
        ,)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
        , index=True)
    #ondelete="CASCADE" ensures that when a user is deleted, all their memberships are also deleted

    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE")
        , index=True)
    role: Mapped[str] = mapped_column(String(20), default="admin")
    #admin role for development purposes, can be changed to user or other roles as needed

    user: Mapped["User"] = relationship(back_populates="memberships")
    organization: Mapped["Organization"] = relationship(back_populates="memberships")

class Document(Base):
    __tablename__ = "documents"

    id : Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id : Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True
    )
    upload_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    filename : Mapped[str] = mapped_column(String(255))
    content_type : Mapped[str] = mapped_column(String(100))
    size_bytes : Mapped[int] = mapped_column(BigInteger)
    storage_key : Mapped[str] = mapped_column(String(512), unique=True)
    status : Mapped[str] = mapped_column(String(20), default=DocumentStatus.UPLOADED.value)
    error: Mapped[str | None] = mapped_column(Text)
    created_at : Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    page_count: Mapped[int | None] = mapped_column()
    extracted_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    anomalies: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)


class DocumentPage(Base):
    __tablename__ = "document_pages"
    __table_args__ = (
        UniqueConstraint("document_id", "page_number"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    page_number: Mapped[int] = mapped_column()
    text: Mapped[str] = mapped_column(Text)


