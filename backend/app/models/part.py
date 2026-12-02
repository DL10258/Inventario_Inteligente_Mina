from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.dispatch_order import DispatchOrder
    from app.models.stock_item import StockItem


class Part(Base):
    """Catálogo maestro de repuestos y componentes críticos."""

    __tablename__ = "parts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    component_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), default="UND", nullable=False)
    criticality: Mapped[str] = mapped_column(String(24), default="HIGH", nullable=False)
    lead_time_hours: Mapped[int] = mapped_column(Integer, default=48, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    stock_items: Mapped[list["StockItem"]] = relationship(back_populates="part")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="part")
    dispatch_orders: Mapped[list["DispatchOrder"]] = relationship(back_populates="part")
