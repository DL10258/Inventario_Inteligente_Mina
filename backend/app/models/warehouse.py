from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import WarehouseCode

if TYPE_CHECKING:
    from app.models.dispatch_order import DispatchOrder
    from app.models.machine import Machine
    from app.models.stock_item import StockItem


class Warehouse(Base):
    """Almacén físico dentro de la red logística (MINA o LIMA)."""

    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    code: Mapped[WarehouseCode] = mapped_column(
        SAEnum(WarehouseCode, native_enum=False, length=16),
        unique=True,
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    machines: Mapped[list["Machine"]] = relationship(back_populates="warehouse")
    stock_items: Mapped[list["StockItem"]] = relationship(back_populates="warehouse")
    outgoing_dispatches: Mapped[list["DispatchOrder"]] = relationship(
        back_populates="origin_warehouse",
        foreign_keys="DispatchOrder.origin_warehouse_id",
    )
    incoming_dispatches: Mapped[list["DispatchOrder"]] = relationship(
        back_populates="destination_warehouse",
        foreign_keys="DispatchOrder.destination_warehouse_id",
    )
