from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import (
    DispatchOrderStatus,
    DispatchPriority,
    DispatchRequestSource,
)

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.machine import Machine
    from app.models.part import Part
    from app.models.warehouse import Warehouse


class DispatchOrder(Base):
    """Orden logística de transferencia de repuestos (Almacén Central Lima -> Unidad Minera)."""

    __tablename__ = "dispatch_orders"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    order_code: Mapped[str] = mapped_column(String(48), unique=True, index=True, nullable=False)
    origin_warehouse_id: Mapped[int] = mapped_column(
        ForeignKey("warehouses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    destination_warehouse_id: Mapped[int] = mapped_column(
        ForeignKey("warehouses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    part_id: Mapped[int] = mapped_column(
        ForeignKey("parts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    alert_id: Mapped[int | None] = mapped_column(
        ForeignKey("alerts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_machine_id: Mapped[int | None] = mapped_column(
        ForeignKey("machines.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[DispatchOrderStatus] = mapped_column(
        SAEnum(DispatchOrderStatus, native_enum=False, length=24),
        default=DispatchOrderStatus.PENDING,
        nullable=False,
        index=True,
    )
    priority: Mapped[DispatchPriority] = mapped_column(
        SAEnum(DispatchPriority, native_enum=False, length=24),
        default=DispatchPriority.NORMAL,
        nullable=False,
    )
    request_source: Mapped[DispatchRequestSource] = mapped_column(
        SAEnum(DispatchRequestSource, native_enum=False, length=24),
        default=DispatchRequestSource.SENSOR_AUTO,
        nullable=False,
    )
    requested_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    origin_warehouse: Mapped["Warehouse"] = relationship(
        back_populates="outgoing_dispatches",
        foreign_keys=[origin_warehouse_id],
    )
    destination_warehouse: Mapped["Warehouse"] = relationship(
        back_populates="incoming_dispatches",
        foreign_keys=[destination_warehouse_id],
    )
    part: Mapped["Part"] = relationship(back_populates="dispatch_orders")
    alert: Mapped["Alert | None"] = relationship(back_populates="dispatch_orders")
    target_machine: Mapped["Machine | None"] = relationship(foreign_keys=[target_machine_id])
