# Contrato de Integración de Hardware (Chip / Sensor)

Este documento define el contrato HTTP/JSON estándar entre el módulo de telemetría embebido (desarrollado por un tercero) y el backend del **Sistema de Inventario Minero y Mantenimiento Predictivo**.

> **Principio de desacoplamiento**: El sistema central desconoce el firmware, protocolo físico interno o fabricante del sensor. Toda comunicación hacia la plataforma se realiza exclusivamente mediante peticiones HTTP `POST` con carga útil JSON.

---

## 1. Endpoints de Recepción y Seguridad

- **Lectura individual**: `POST /api/v1/telemetry`
- **Lote offline (*store-and-forward*)**: `POST /api/v1/telemetry/batch`
- **Headers requeridos**:
  - `Content-Type: application/json`
  - `Accept: application/json`
  - `X-API-Key: <clave-configurada>` (obligatorio cuando `TELEMETRY_API_KEY` está definido en el servidor)

---

## 2. Estructura Mínima del Payload JSON

| Campo | Tipo | Obligatorio | Descripción | Restricciones / Formato |
| :--- | :--- | :---: | :--- | :--- |
| `machine_id` | `string` | Sí | Identificador único del equipo minero monitoreado (código operativo). | No vacío. Ej: `"CAT-797F-01"` |
| `component_code` | `string` | Sí | Código SKU/técnico del repuesto o componente censado. | No vacío. Ej: `"HYD-PUMP-900"` |
| `status` | `string` | Sí | Estado operativo diagnosticado por el chip. | Enum estricto: `"OK"`, `"WARNING"`, `"REPLACE_NOW"` |
| `metric_value` | `number` (`float`) | Sí | Valor numérico de la métrica medida por el sensor (vibración mm/s, temperatura °C, presión PSI, desgaste %, etc.). | Número finito (`float` / `int`). Ej: `87.4` |
| `timestamp` | `string` | Sí | Fecha y hora exacta de la lectura en el dispositivo. | Formato **ISO 8601** en UTC recomendado. Ej: `"2026-12-01T20:45:00Z"` |

### Significado de `status`

- `"OK"`: Parámetros dentro del rango nominal de operación. Actualiza telemetría de salud; no sobrescribe alertas activas no resueltas ni acepta timestamps más antiguos que la última lectura procesada.
- `"WARNING"`: Desgaste o anomalía incipiente detectada. Registra o deduplica alerta preventiva y, si `stock disponible en MINA == 0` sin pedidos entrantes y `lead_time_hours > 0`, dispara una orden predictiva desde `LIMA`.
- `"REPLACE_NOW"`: Umbral crítico superado; requiere cambio inmediato de repuesto. Registra o escala alerta crítica, reserva 1 unidad en `MINA` si hay disponibilidad (pidiendo reposición a `LIMA` si cae bajo el mínimo) o genera/escala orden `URGENT` desde `LIMA` ante quiebre de stock.

---

## 3. Ejemplos de Petición

### Ejemplo A — Operación normal (`OK`)

```json
{
  "machine_id": "CAT-797F-01",
  "component_code": "HYD-PUMP-900",
  "status": "OK",
  "metric_value": 42.5,
  "timestamp": "2026-12-01T20:30:00Z"
}
```

### Ejemplo B — Reemplazo inmediato requerido (`REPLACE_NOW`)

```json
{
  "machine_id": "EPI-282-03",
  "component_code": "DRL-BIT-120",
  "status": "REPLACE_NOW",
  "metric_value": 98.2,
  "timestamp": "2026-12-01T20:45:00Z"
}
```

### Ejemplo C — Lote offline (`POST /api/v1/telemetry/batch`)

Ideal para gateways en interior mina o tajos profundos que acumulan lecturas sin señal y las envían juntas al recuperar conectividad (el servidor ordena cronológicamente por `timestamp`):

```json
{
  "readings": [
    {
      "machine_id": "EPI-282-03",
      "component_code": "DRL-BIT-120",
      "status": "WARNING",
      "metric_value": 78.4,
      "timestamp": "2026-12-01T20:40:00Z"
    },
    {
      "machine_id": "EPI-282-03",
      "component_code": "DRL-BIT-120",
      "status": "REPLACE_NOW",
      "metric_value": 98.2,
      "timestamp": "2026-12-01T20:45:00Z"
    }
  ]
}
```

---

## 4. Comportamiento ante Ráfagas y Lecturas Atrasadas

- **Deduplicación anti-spam**: Si ya existe una alerta activa (`OPEN` o `ACKNOWLEDGED`) para el par `(machine_id, component_code)`, las lecturas repetidas actualizan `metric_value`, `sensor_timestamp` e incrementan `occurrence_count` sin duplicar alertas ni órdenes en Lima.
- **Escalamiento automático**: Si una alerta activa en `WARNING` recibe posteriormente `REPLACE_NOW`, se escala a `REPLACE_NOW` (y su orden `PENDING` asociada sube a `URGENT`).
- **Protección fuera de orden**: Si una lectura llega con un `timestamp` anterior al último `last_sensor_timestamp` registrado para ese `(machine_id, component_code)`, el servidor responde `202 Accepted` con `action: "IGNORED_STALE_TIMESTAMP"` sin alterar el estado actual.

---

## 5. Respuestas del Servidor

### `202 Accepted` — Lectura recibida y procesada

```json
{
  "accepted": true,
  "message": "Señal crítica (REPLACE_NOW) procesada correctamente.",
  "telemetry": {
    "machine_id": "EPI-282-03",
    "component_code": "DRL-BIT-120",
    "status": "REPLACE_NOW",
    "metric_value": 98.2,
    "timestamp": "2026-12-01T20:45:00Z"
  },
  "received_at": "2026-12-01T20:45:01.120450Z",
  "action": "ALERT_CREATED",
  "alert_id": 1,
  "dispatch_order_code": "DSP-2026-0001",
  "reserved_in_mine": false
}
```

Valores posibles de `action`:
- `"TELEMETRY_OK"`
- `"ALERT_CREATED"`
- `"ALERT_DEDUPLICATED"`
- `"ALERT_ESCALATED"`
- `"IGNORED_STALE_TIMESTAMP"`

### `401 Unauthorized` — Credencial inválida o ausente

Se devuelve cuando `TELEMETRY_API_KEY` está configurado en el backend y el header `X-API-Key` falta o no coincide.

### `404 Not Found` — Equipo o componente desconocido

Se devuelve cuando `machine_id` o `component_code` no existen en la base de datos.

### `422 Unprocessable Entity` — Error de formato o validación

Se devuelve automáticamente cuando falta un campo obligatorio, `status` no pertenece a `"OK" | "WARNING" | "REPLACE_NOW"`, `metric_value` no es numérico o `timestamp` no cumple ISO 8601.
