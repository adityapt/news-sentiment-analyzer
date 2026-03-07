"""SQLAlchemy models for news and sentiment. Compatible with SQLAlchemy 1.4 and 2.x."""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Column, Date, DateTime, Float, Integer, String, Text, UniqueConstraint, func

try:
    from sqlalchemy.orm import DeclarativeBase
    class Base(DeclarativeBase):
        pass
except ImportError:
    from sqlalchemy.ext.declarative import declarative_base
    Base = declarative_base()


class DailySentiment(Base):
    """Sentiment tracked over time: one row per (date, ticker) with daily aggregates."""

    __tablename__ = "daily_sentiment"
    __table_args__ = (UniqueConstraint("date", "ticker", name="uq_daily_sentiment_date_ticker"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False)
    ticker = Column(String(16), nullable=False)
    article_count = Column(Integer, nullable=False, default=0)
    mean_score = Column(Float, nullable=False)
    positive_count = Column(Integer, nullable=False, default=0)
    negative_count = Column(Integer, nullable=False, default=0)
    neutral_count = Column(Integer, nullable=False, default=0)

    def __repr__(self) -> str:
        return f"<DailySentiment(date={self.date}, ticker={self.ticker})>"


class Article(Base):
    """Stored news article; sentiment fields added in Phase 2."""

    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(1024), nullable=False)
    description = Column(Text, nullable=True)
    url = Column(String(2048), unique=True, nullable=False)
    source_id = Column(String(64), nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)
    raw_content = Column(Text, nullable=True)
    tickers = Column(String(512), nullable=True)  # JSON array as string
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    sentiment_label = Column(String(32), nullable=True)  # positive/negative/neutral
    sentiment_score = Column(Float, nullable=True)

    def __repr__(self) -> str:
        return f"<Article(id={self.id}, title={self.title[:50]!r}...)>"
