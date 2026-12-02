from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.part import Part
    from app.models.warehouse import Warehouse


class StockItem(Base):
    """Existencias de un repuesto específico dentro de un almacén (MINA o LIMA)."""

    __tablename__ = "stock_items"
    __table_args__ = (
        UniqueConstraint("warehouse_id", "part_id", name="uq_warehouse_part_stock"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    warehouse_id: Mapped[int] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    part_id: Mapped[int] = mapped_column(
        ForeignKey("parts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reserved_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    min_threshold: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    warehouse: Mapped["Warehouse"] = relationship(back_populates="stock_items")
    part: Mapped["Part"] = relationship(back_populates="stock_items")

    @property
    def available_quantity(self) -> int:
        return max(0, self.quantity - self.reserved_quantity)
