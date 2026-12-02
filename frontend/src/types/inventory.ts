export type WarehouseCode = 'MINA' | 'LIMA';

export type TelemetryStatus = 'OK' | 'WARNING' | 'REPLACE_NOW';

export type MachineStatus =
  | 'OPERATIONAL'
  | 'WARNING'
  | 'MAINTENANCE_REQUIRED'
  | 'OFFLINE';

export type DispatchOrderStatus =
  | 'PENDING'
  | 'IN_TRANSIT'
  | 'DELIVERED'
  | 'CANCELLED';

export interface MachineSummary {
  id: string;
  code: string;
  name: string;
  area: string;
  status: MachineStatus;
  monitoredPart: string;
  stockInMine: number;
}

export interface PredictiveAlertItem {
  id: string;
  machineCode: string;
  componentCode: string;
  partName: string;
  severity: TelemetryStatus;
  metricValue: number;
  timestamp: string;
}

export interface DispatchQueueItem {
  id: string;
  orderCode: string;
  componentCode: string;
  partName: string;
  quantity: number;
  origin: WarehouseCode;
  destination: WarehouseCode;
  priority: 'NORMAL' | 'URGENT';
  status: DispatchOrderStatus;
  stockAvailableLima: number;
}
