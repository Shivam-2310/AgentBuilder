"""Branding configuration model."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class BrandingConfig(Base):
    __tablename__ = "branding_configs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    agent_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agents.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    agent_name: Mapped[str] = mapped_column(String(255), nullable=False)
    brand_name: Mapped[str] = mapped_column(String(255), nullable=False)
    logo_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    avatar_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    primary_color: Mapped[str] = mapped_column(String(7), nullable=False, default="#6366f1")
    secondary_color: Mapped[str] = mapped_column(String(7), nullable=False, default="#818cf8")
    background_color: Mapped[str] = mapped_column(String(7), nullable=False, default="#f8fafc")
    font_family: Mapped[str] = mapped_column(String(50), nullable=False, default="inter")
    welcome_message: Mapped[str] = mapped_column(Text, nullable=False, default="Hello! How can I help you today?")
    placeholder_text: Mapped[str] = mapped_column(String(500), nullable=False, default="Type your message...")
    bubble_style: Mapped[str] = mapped_column(String(20), nullable=False, default="rounded")
    dark_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    custom_css: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    agent = relationship("Agent", back_populates="branding")

    def __repr__(self) -> str:
        return f"<BrandingConfig(agent_id={self.agent_id})>"
