# Sistema de Inventario Minero y Mantenimiento Predictivo

Plataforma en arquitectura **monorepo** que conecta en tiempo real una **Unidad Minera (`MINA`)** con el **Almacén Central en Lima (`LIMA`)** para gestionar inventario crítico de repuestos, alertas predictivas, stock en tránsito y órdenes de despacho (automáticas y manuales).

## Arquitectura y Desacoplamiento de Hardware

El chip/sensor embebido en la maquinaria es desarrollado por un tercero. Este sistema **no acopla firmware ni librerías propietarias**: expone los endpoints HTTP `POST /api/v1/telemetry` y `POST /api/v1/telemetry/batch` protegidos por `X-API-Key` y documentados formalmente en [`docs/chip-contract.md`](./docs/chip-contract.md).

```text
Inventario_Inteligente_Mina/
├── backend/       # API REST + SSE en FastAPI, SQLAlchemy 2.0 y Alembic (SQLite -> PostgreSQL ready)
├── frontend/      # SPA en React + TypeScript + Vite + IBM Carbon Design System
├── simulator/     # Cliente CLI independiente en Python para simular envíos del chip
└── docs/          # Contratos de integración y documentación técnica
```

### Trabajo en paralelo sin conflictos de Git (Frontend)
En `frontend/src/components/` los componentes están segmentados por dominio:
- `mine/`: Componentes exclusivos de **Operaciones Mina**.
- `lima/`: Componentes exclusivos de **Logística Lima**.
- `shared/`: Componentes transversales reutilizables.
- `layout/`: Shell principal de navegación Carbon (`Header` + `SideNav`).

---

## Requisitos Previos

- **Python** 3.11+
- **Node.js** 20+ y **npm**

---

## 1. Levantar el Backend (FastAPI + SQLite + Alembic)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Aplicar migraciones de esquema (`Alembic`)

```bash
# Estando dentro de backend/ con el entorno virtual activo:
alembic upgrade head
```

### Poblar datos iniciales de prueba (`seed`)
Crea los almacenes `MINA` y `LIMA`, 3 máquinas operativas, catálogo de repuestos y stock base:

```bash
python -m app.db.seed
```

### Ejecutar pruebas automatizadas (`pytest`)

```bash
pytest -v
```

### Iniciar el servidor de desarrollo

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **API Base**: `http://localhost:8000/api/v1`
- **Swagger UI (OpenAPI)**: `http://localhost:8000/docs`
- **Healthcheck**: `http://localhost:8000/api/v1/health`

### Endpoints principales de la API (`v1`)

| Recurso | Método y Ruta | Descripción |
| :--- | :--- | :--- |
| **Telemetría** | `POST /api/v1/telemetry` | Ingesta de señal del chip (requiere header `X-API-Key`), con deduplicación, reserva y despacho predictivo. |
| **Lote offline** | `POST /api/v1/telemetry/batch` | Ingesta de lecturas acumuladas offline ordenadas cronológicamente por `timestamp`. |
| **Flota e Inventario** | `GET /api/v1/machines`, `GET /api/v1/parts`, `GET /api/v1/inventory` | Estado de equipos, catálogo de repuestos y existencias con `available_quantity`, `pending_inbound` e `in_transit_inbound`. |
| **Alertas** | `GET /api/v1/alerts`, `POST /api/v1/alerts/{id}/acknowledge`, `POST /api/v1/alerts/{id}/resolve` | Seguimiento de alertas y consumo real de repuesto al resolver. |
| **Despachos (Manual/Auto)** | `GET /api/v1/dispatches`, `POST /api/v1/dispatches`, `POST /api/v1/dispatches/{id}/ship`, `POST /api/v1/dispatches/{id}/deliver`, `POST /api/v1/dispatches/{id}/cancel` | Creación manual de pedidos (`POST /api/v1/dispatches`), salida de `LIMA` (`IN_TRANSIT`) y recepción física en `MINA` (`DELIVERED`) con auto-asignación a alertas en espera. |
| **Tiempo Real (SSE)** | `GET /api/v1/events/stream` | Stream Server-Sent Events para actualizaciones en vivo (`telemetry.processed`, `alert.updated`, `dispatch.updated`, `stock.updated`). |

> **Migración futura a PostgreSQL**: Edita `DATABASE_URL` en `backend/.env` (por ejemplo `postgresql+psycopg://user:pass@host:5432/dbname`), instala `psycopg[binary]` y ejecuta `alembic upgrade head`.

---

## 2. Levantar el Frontend (React + TypeScript + Carbon)

En una nueva terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

- **Aplicación Web**: `http://localhost:5173`
- Vistas habilitadas en el menú lateral:
  - **Operaciones Mina** (`/operaciones-mina`)
  - **Logística Lima** (`/logistica-lima`)

---

## 3. Ejecutar el Simulador del Chip (`simulator/`)

En una tercera terminal (con el backend corriendo en el puerto `8000`):

```bash
cd simulator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

> El simulador lee `TELEMETRY_API_KEY` desde `simulator/.env` (o mediante `--api-key`) y lo envía automáticamente en el header `X-API-Key`.

### Enviar ráfaga de demostración (`OK`, `WARNING`, `REPLACE_NOW`)

```bash
python simulate_chip.py --demo
```

### Enviar lote offline desordenado (simulación de zona sin cobertura)

```bash
python simulate_chip.py --batch-offline-demo
```

### Enviar una señal puntual personalizada

```bash
python simulate_chip.py \
  --machine-id EPI-282-03 \
  --component-code DRL-BIT-120 \
  --status REPLACE_NOW \
  --metric-value 98.2
```

---

## Repositorio Remoto

Repositorio oficial: `https://github.com/DL10258/Inventario_Inteligente_Mina.git`
