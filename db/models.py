from __future__ import annotations
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    String, Integer, Text, TIMESTAMP, UniqueConstraint, Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from api.settings import settings

class Base(DeclarativeBase):
    pass

class NotificationStatus:
    QUEUED = "queued"
    SENT = "sent"
    FAILED = "failed"
    RETRYING = "retrying"
    DLQ = "dlq"
    
class Notification(Base):
    
    __tablename__ = "notifications"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    
    user_id: Mapped[str] = mapped_column(
        String(48),
        index=True
    )
    
    channel: Mapped[str] = mapped_column(
        String(16)
    )
    
    to: Mapped[str] = mapped_column(
        String(255)
    )
    
    subject: Mapped[str] = mapped_column(
        String(255),
        nullable=True
    )
    
    body: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    
    status: Mapped[str] = mapped_column(
        String(16),
        index=True,
        default=NotificationStatus.QUEUED
    )
    
    idempotency_key: Mapped[str] = mapped_column(
        String(128),
        unique=True
    )
    
    attempts: Mapped[int] = mapped_column(
        Integer,
        default=0
    )
    
    last_error: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
    
engine = create_async_engine(settings.PG_DSN, echo=False, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    
async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)