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
import type { DispatchOrderStatus, DispatchQueueItem } from '../../types/inventory';

interface DispatchQueueTableProps {
  orders: DispatchQueueItem[];
}

const HEADERS = [
  { key: 'orderCode', header: 'Orden Despacho' },
  { key: 'componentCode', header: 'SKU Repuesto' },
  { key: 'partName', header: 'Repuesto' },
  { key: 'quantity', header: 'Cant. a Enviar' },
  { key: 'stockAvailableLima', header: 'Stock Central Lima' },
  { key: 'priority', header: 'Prioridad' },
  { key: 'status', header: 'Estado Envío' },
];

function renderOrderStatusTag(status: DispatchOrderStatus) {
  switch (status) {
    case 'PENDING':
      return <Tag type="purple">PENDIENTE DE DESPACHO</Tag>;
    case 'IN_TRANSIT':
      return <Tag type="blue">EN TRÁNSITO A MINA</Tag>;
    case 'DELIVERED':
      return <Tag type="green">ENTREGADO EN MINA</Tag>;
    default:
      return <Tag type="gray">CANCELADO</Tag>;
  }
}

export function DispatchQueueTable({ orders }: DispatchQueueTableProps) {
  const sectionHeadingId = useId();
  const orderMap = new Map(orders.map((item) => [item.id, item]));

  return (
    <section className="panel-section">
      <h2 id={sectionHeadingId} className="panel-section__title">
        Cola de Repuestos por Despachar (Almacén Central LIMA → Unidad MINA)
      </h2>
      <div
        tabIndex={0}
        role="region"
        aria-labelledby={sectionHeadingId}
        className="responsive-table-region"
      >
        <DataTable rows={orders} headers={HEADERS}>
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
                  const item = orderMap.get(row.id);
                  return (
                    <TableRow key={key} {...rowProps}>
                      {row.cells.map((cell) => {
                        if (cell.info.header === 'status' && item) {
                          return (
                            <TableCell key={cell.id}>
                              {renderOrderStatusTag(item.status)}
                            </TableCell>
                          );
                        }
                        if (cell.info.header === 'priority' && item) {
                          return (
                            <TableCell key={cell.id}>
                              <Tag type={item.priority === 'URGENT' ? 'red' : 'cool-gray'}>
                                {item.priority}
                              </Tag>
                            </TableCell>
                          );
                        }
                        return <TableCell key={cell.id}>{cell.value}</TableCell>;
                      })}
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
