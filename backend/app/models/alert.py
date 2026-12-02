from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import AlertStatus, TelemetryStatus

if TYPE_CHECKING:
    from app.models.dispatch_order import DispatchOrder
    from app.models.machine import Machine
    from app.models.part import Part


class Alert(Base):
    """Alerta operativa o predictiva generada por una lectura del sensor/chip."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    machine_id: Mapped[int] = mapped_column(
        ForeignKey("machines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    part_id: Mapped[int] = mapped_column(
        ForeignKey("parts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    severity: Mapped[TelemetryStatus] = mapped_column(
        SAEnum(TelemetryStatus, native_enum=False, length=24),
        nullable=False,
    )
    status: Mapped[AlertStatus] = mapped_column(
        SAEnum(AlertStatus, native_enum=False, length=24),
        default=AlertStatus.OPEN,
        nullable=False,
        index=True,
    )
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    reserved_in_mine: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sensor_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    message: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    machine: Mapped["Machine"] = relationship(back_populates="alerts")
    part: Mapped["Part"] = relationship(back_populates="alerts")
    dispatch_orders: Mapped[list["DispatchOrder"]] = relationship(back_populates="alert")
