import { useId } from 'react';
import {
  DataTable,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  Tag,
} from '@carbon/react';
import type { PredictiveAlertItem, TelemetryStatus } from '../../types/inventory';

interface ActiveAlertsPanelProps {
  alerts: PredictiveAlertItem[];
}

const HEADERS = [
  { key: 'machineCode', header: 'Máquina' },
  { key: 'componentCode', header: 'Código Repuesto' },
  { key: 'partName', header: 'Descripción' },
  { key: 'metricValue', header: 'Métrica Sensor' },
  { key: 'severity', header: 'Señal Chip' },
  { key: 'timestamp', header: 'Lectura UTC' },
];

function renderSeverityTag(severity: TelemetryStatus) {
  if (severity === 'REPLACE_NOW') {
    return <Tag type="red">REPLACE_NOW</Tag>;
  }
  if (severity === 'WARNING') {
    return <Tag type="magenta">WARNING</Tag>;
  }
  return <Tag type="green">OK</Tag>;
}

export function ActiveAlertsPanel({ alerts }: ActiveAlertsPanelProps) {
  const sectionHeadingId = useId();
  const severityById = new Map(alerts.map((item) => [item.id, item.severity]));

  return (
    <section className="panel-section">
      <h2 id={sectionHeadingId} className="panel-section__title">
        Alertas Predictivas Recientes (Telemetría /api/v1/telemetry)
      </h2>
      <div
        tabIndex={0}
        role="region"
        aria-labelledby={sectionHeadingId}
        className="responsive-table-region"
      >
        <DataTable rows={alerts} headers={HEADERS}>
          {({ rows, headers, getHeaderProps, getRowProps, getTableProps }) => (
            <Table {...getTableProps()} size="lg">
              <TableHead>
                <TableRow>
                  {headers.map((header) => {
                    const { key, ...headerProps } = getHeaderProps({ header });
                    return (
                      <TableHeader key={key} {...headerProps} scope="col">
                        {header.header}
                      </TableHeader>
                    );
                  })}
                </TableRow>
              </TableHead>
              <TableBody>
                {rows.map((row) => {
                  const { key, ...rowProps } = getRowProps({ row });
                  const severity = severityById.get(row.id) ?? 'OK';
                  return (
                    <TableRow key={key} {...rowProps}>
                      {row.cells.map((cell) => (
                        <TableCell key={cell.id}>
                          {cell.info.header === 'severity'
                            ? renderSeverityTag(severity)
                            : cell.value}
                        </TableCell>
                      ))}
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          )}
        </DataTable>
      </div>
    </section>
  );
}
