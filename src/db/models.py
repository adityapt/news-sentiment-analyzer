"""SQLAlchemy models for news and sentiment."""
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Article(Base):
    """Stored news article; sentiment fields added in Phase 2."""

    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(1024), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String(2048), unique=True, nullable=False)
    source_id: Mapped[str] = mapped_column(String(64), nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    raw_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tickers: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)  # JSON array as string
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Sentiment (Phase 2)
    sentiment_label: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # positive/negative/neutral
    sentiment_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    def __repr__(self) -> str:
        return f"<Article(id={self.id}, title={self.title[:50]!r}...)>"
