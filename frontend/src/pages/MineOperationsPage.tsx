import { useEffect } from 'react';
import { ActiveAlertsPanel } from '../components/mine/ActiveAlertsPanel';
import { MachineStatusTable } from '../components/mine/MachineStatusTable';
import { KpiMetricTile } from '../components/shared/KpiMetricTile';
import { PageHeader } from '../components/shared/PageHeader';
import type { MachineSummary, PredictiveAlertItem } from '../types/inventory';

const INITIAL_MACHINES: MachineSummary[] = [
  {
    id: '1',
    code: 'CAT-797F-01',
    name: 'Camión de Acarreo Caterpillar 797F #01',
    area: 'Tajo Abierto Norte',
    status: 'OPERATIONAL',
    monitoredPart: 'HYD-PUMP-900',
    stockInMine: 1,
  },
  {
    id: '2',
    code: 'KOM-980E-02',
    name: 'Camión Eléctrico Komatsu 980E-5 #02',
    area: 'Rampa Principal Sur',
    status: 'WARNING',
    monitoredPart: 'BRK-DISC-450',
    stockInMine: 2,
  },
  {
    id: '3',
    code: 'EPI-282-03',
    name: 'Jumbo de Perforación Epiroc Boomer 282 #03',
    area: 'Galería Subterránea Nivel 420',
    status: 'MAINTENANCE_REQUIRED',
    monitoredPart: 'DRL-BIT-120',
    stockInMine: 0,
  },
];

const INITIAL_ALERTS: PredictiveAlertItem[] = [
  {
    id: 'al-1',
    machineCode: 'EPI-282-03',
    componentCode: 'DRL-BIT-120',
    partName: 'Broca de Perforación Carburo Tungsteno 45mm',
    severity: 'REPLACE_NOW',
    metricValue: 98.2,
    timestamp: '2026-12-01T20:45:00Z',
  },
  {
    id: 'al-2',
    machineCode: 'KOM-980E-02',
    componentCode: 'BRK-DISC-450',
    partName: 'Disco de Freno Húmedo Reforzado',
    severity: 'WARNING',
    metricValue: 76.8,
    timestamp: '2026-12-01T20:40:15Z',
  },
];

export function MineOperationsPage() {
  useEffect(() => {
    document.title = 'Operaciones Mina | Inventario Inteligente Mina';
  }, []);

  return (
    <div className="page-container">
      <PageHeader
        headingId="mine-operations-heading"
        title="Operaciones Mina"
        subtitle="Monitoreo de salud de maquinaria pesada, alertas predictivas del sensor y disponibilidad inmediata en el almacén local (MINA)."
        badgeText="SEDE: ALMACÉN MINA"
        badgeType="teal"
      />

      <div className="kpi-grid">
        <KpiMetricTile
          label="Equipos Monitoreados"
          value={INITIAL_MACHINES.length}
          helperText="Conectados vía contrato HTTP /api/v1/telemetry"
        />
        <KpiMetricTile
          label="Alertas Críticas (REPLACE_NOW)"
          value={1}
          helperText="Requiere cambio inmediato de repuesto"
        />
        <KpiMetricTile
          label="Alertas Preventivas (WARNING)"
          value={1}
          helperText="Programar inspección en próximo turno"
        />
      </div>

      <MachineStatusTable machines={INITIAL_MACHINES} />
      <ActiveAlertsPanel alerts={INITIAL_ALERTS} />
    </div>
  );
}
