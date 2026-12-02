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
import type { MachineStatus, MachineSummary } from '../../types/inventory';

interface MachineStatusTableProps {
  machines: MachineSummary[];
}

const HEADERS = [
  { key: 'code', header: 'Código Máquina' },
  { key: 'name', header: 'Equipo' },
  { key: 'area', header: 'Zona Operativa' },
  { key: 'monitoredPart', header: 'Componente Censado' },
  { key: 'stockInMine', header: 'Stock en MINA' },
  { key: 'status', header: 'Estado' },
];

function renderMachineStatusTag(status: MachineStatus) {
  switch (status) {
    case 'OPERATIONAL':
      return <Tag type="green">OPERATIVO</Tag>;
    case 'WARNING':
      return <Tag type="warm-gray">PREVENTIVO (WARNING)</Tag>;
    case 'MAINTENANCE_REQUIRED':
      return <Tag type="red">CAMBIO REQUERIDO</Tag>;
    default:
      return <Tag type="gray">FUERA DE LÍNEA</Tag>;
  }
}

export function MachineStatusTable({ machines }: MachineStatusTableProps) {
  const sectionHeadingId = useId();
  const statusById = new Map(machines.map((item) => [item.id, item.status]));

  return (
    <section className="panel-section">
      <h2 id={sectionHeadingId} className="panel-section__title">
        Estado de Flota y Equipos en Unidad Minera
      </h2>
      <div
        tabIndex={0}
        role="region"
        aria-labelledby={sectionHeadingId}
        className="responsive-table-region"
      >
        <DataTable rows={machines} headers={HEADERS}>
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
                  const rawStatus = statusById.get(row.id) ?? 'OFFLINE';
                  return (
                    <TableRow key={key} {...rowProps}>
                      {row.cells.map((cell) => (
                        <TableCell key={cell.id}>
                          {cell.info.header === 'status'
                            ? renderMachineStatusTag(rawStatus)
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
