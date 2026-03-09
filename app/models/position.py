from datetime import datetime
from app.core.time import utc_now_naive
from sqlalchemy import String, DateTime, Integer, Float, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Position(Base):
    __tablename__ = 'positions'
    __table_args__ = (UniqueConstraint('market_id', 'asset_id', name='uq_positions_market_asset'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    market_id: Mapped[str] = mapped_column(String(128), index=True)
    asset_id: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    question: Mapped[str | None] = mapped_column(String(512), nullable=True)
    quantity: Mapped[float] = mapped_column(Float, default=0.0)
    avg_price: Mapped[float] = mapped_column(Float, default=0.5)
    mark_price: Mapped[float] = mapped_column(Float, default=0.5)
    realized_pnl: Mapped[float] = mapped_column(Float, default=0.0)
    unrealized_pnl: Mapped[float] = mapped_column(Float, default=0.0)
    turnover: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utc_now_naive, onupdate=utc_now_naive)
