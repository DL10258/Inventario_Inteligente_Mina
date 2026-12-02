import { Tile } from '@carbon/react';

interface KpiMetricTileProps {
  label: string;
  value: string | number;
  helperText: string;
}

export function KpiMetricTile({ label, value, helperText }: KpiMetricTileProps) {
  return (
    <Tile className="kpi-tile">
      <span className="kpi-tile__label">{label}</span>
      <strong className="kpi-tile__value">{value}</strong>
      <span className="kpi-tile__helper">{helperText}</span>
    </Tile>
  );
}
