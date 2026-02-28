from __future__ import annotations

from datetime import datetime
from sqlalchemy import String, BigInteger, Integer, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    keys: Mapped[list["Key"]] = relationship(back_populates="user", cascade="all, delete-orphan")

class Key(Base):
    __tablename__ = "keys"
    __table_args__ = (
        UniqueConstraint("user_id", "key_id", name="uq_user_keyid"),
        UniqueConstraint("sub_id", name="uq_sub_id"),
        UniqueConstraint("client_uuid", name="uq_client_uuid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    key_id: Mapped[int] = mapped_column(Integer, nullable=False)  # номер ключа у юзера (1..N)

    inbound_id: Mapped[int] = mapped_column(Integer, nullable=False)

    client_uuid: Mapped[str] = mapped_column(String(64), nullable=False)
    sub_id: Mapped[str] = mapped_column(String(64), nullable=False)

    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user: Mapped["User"] = relationship(back_populates="keys")
