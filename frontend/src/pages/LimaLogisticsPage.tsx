import { useEffect } from 'react';
import { DispatchQueueTable } from '../components/lima/DispatchQueueTable';
import { KpiMetricTile } from '../components/shared/KpiMetricTile';
import { PageHeader } from '../components/shared/PageHeader';
import type { DispatchQueueItem } from '../types/inventory';

const INITIAL_DISPATCH_QUEUE: DispatchQueueItem[] = [
  {
    id: 'dsp-1',
    orderCode: 'DSP-2026-0001',
    componentCode: 'DRL-BIT-120',
    partName: 'Broca de Perforación Carburo Tungsteno 45mm',
    quantity: 2,
    origin: 'LIMA',
    destination: 'MINA',
    priority: 'URGENT',
    status: 'PENDING',
    stockAvailableLima: 25,
  },
  {
    id: 'dsp-2',
    orderCode: 'DSP-2026-0002',
    componentCode: 'HYD-PUMP-900',
    partName: 'Bomba Hidráulica Principal de Alta Presión',
    quantity: 1,
    origin: 'LIMA',
    destination: 'MINA',
    priority: 'NORMAL',
    status: 'IN_TRANSIT',
    stockAvailableLima: 6,
  },
];

export function LimaLogisticsPage() {
  useEffect(() => {
    document.title = 'Logística Lima | Inventario Inteligente Mina';
  }, []);

  return (
    <div className="page-container">
      <PageHeader
        headingId="lima-logistics-heading"
        title="Logística Lima"
        subtitle="Cola centralizada de órdenes de despacho de repuestos desde el Centro Logístico Callao (LIMA) hacia la Unidad Minera (MINA)."
        badgeText="SEDE: ALMACÉN CENTRAL LIMA"
        badgeType="purple"
      />

      <div className="kpi-grid">
        <KpiMetricTile
          label="Órdenes Pendientes de Envío"
          value={1}
          helperText="Prioridad urgente por quiebre de stock en MINA"
        />
        <KpiMetricTile
          label="Despachos en Tránsito"
          value={1}
          helperText="Ruta terrestre Lima → Unidad Minera"
        />
        <KpiMetricTile
          label="SKUs con Respaldo en Lima"
          value="100%"
          helperText="Cobertura activa para repuestos críticos"
        />
      </div>

      <DispatchQueueTable orders={INITIAL_DISPATCH_QUEUE} />
    </div>
  );
}
