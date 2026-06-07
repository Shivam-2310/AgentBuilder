"""Runtime configuration model — auto-generated technical settings."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RuntimeConfig(Base):
    __tablename__ = "runtime_configs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    agent_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agents.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    # RAG config
    chunk_size: Mapped[int] = mapped_column(Integer, nullable=False, default=500)
    chunk_overlap: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    top_k: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=0.7)
    top_p: Mapped[float] = mapped_column(Float, nullable=False, default=0.9)
    retrieval_strategy: Mapped[str] = mapped_column(String(50), nullable=False, default="semantic")
    embedding_model: Mapped[str] = mapped_column(String(100), nullable=False, default="all-MiniLM-L6-v2")
    system_prompt: Mapped[str] = mapped_column(Text, nullable=True)
    max_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=4096)
    conversation_retention: Mapped[int] = mapped_column(Integer, nullable=False, default=20)

    # NL2SQL config
    max_query_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    allowed_tables: Mapped[str] = mapped_column(Text, nullable=True)  # JSON list
    read_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    agent = relationship("Agent", back_populates="runtime_config")

    def __repr__(self) -> str:
        return f"<RuntimeConfig(agent_id={self.agent_id})>"
