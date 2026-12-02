from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum as SAEnum, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import TelemetryStatus

if TYPE_CHECKING:
    from app.models.machine import Machine
    from app.models.part import Part


class MachineComponentState(Base):
    """Último estado y timestamp conocido por cada par (máquina, componente) para evitar lecturas atrasadas."""

    __tablename__ = "machine_component_states"
    __table_args__ = (
        UniqueConstraint("machine_id", "part_id", name="uq_machine_part_component_state"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    machine_id: Mapped[int] = mapped_column(
        ForeignKey("machines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    part_id: Mapped[int] = mapped_column(
        ForeignKey("parts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    last_status: Mapped[TelemetryStatus] = mapped_column(
        SAEnum(TelemetryStatus, native_enum=False, length=24),
        nullable=False,
    )
    last_metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    last_sensor_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    machine: Mapped["Machine"] = relationship()
    part: Mapped["Part"] = relationship()
