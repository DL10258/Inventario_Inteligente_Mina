from enum import Enum


class WarehouseCode(str, Enum):
    MINA = "MINA"
    LIMA = "LIMA"


class MachineStatus(str, Enum):
    OPERATIONAL = "OPERATIONAL"
    WARNING = "WARNING"
    MAINTENANCE_REQUIRED = "MAINTENANCE_REQUIRED"
    OFFLINE = "OFFLINE"


class TelemetryStatus(str, Enum):
    OK = "OK"
    WARNING = "WARNING"
    REPLACE_NOW = "REPLACE_NOW"


class AlertStatus(str, Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"


class DispatchOrderStatus(str, Enum):
    PENDING = "PENDING"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class DispatchPriority(str, Enum):
    NORMAL = "NORMAL"
    URGENT = "URGENT"


class DispatchRequestSource(str, Enum):
    SENSOR_AUTO = "SENSOR_AUTO"
    SENSOR_PREDICTIVE = "SENSOR_PREDICTIVE"
    MANUAL = "MANUAL"


class TelemetryAction(str, Enum):
    TELEMETRY_OK = "TELEMETRY_OK"
    ALERT_CREATED = "ALERT_CREATED"
    ALERT_DEDUPLICATED = "ALERT_DEDUPLICATED"
    ALERT_ESCALATED = "ALERT_ESCALATED"
    IGNORED_STALE_TIMESTAMP = "IGNORED_STALE_TIMESTAMP"
