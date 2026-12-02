# Sistema de Inventario Minero y Mantenimiento Predictivo

Plataforma en arquitectura **monorepo** que conecta en tiempo real una **Unidad Minera (`MINA`)** con el **Almacén Central en Lima (`LIMA`)** para gestionar inventario crítico de repuestos y órdenes de despacho a partir de señales predictivas de hardware.

## Arquitectura y Desacoplamiento de Hardware

El chip/sensor embebido en la maquinaria es desarrollado por un tercero. Este sistema **no acopla firmware ni librerías propietarias**: expone únicamente el endpoint estándar `POST /api/v1/telemetry` documentado formalmente en [`docs/chip-contract.md`](./docs/chip-contract.md).

```text
Inventario_Inteligente_Mina/
├── backend/       # API REST en Python + FastAPI + SQLAlchemy 2.0 (SQLite -> PostgreSQL ready)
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

## 1. Levantar el Backend (FastAPI + SQLite)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Poblar datos iniciales de prueba (`seed`)
Crea los almacenes `MINA` y `LIMA`, 3 máquinas operativas, catálogo de repuestos y stock base:

```bash
# Estando dentro de backend/ con el entorno virtual activo:
python -m app.db.seed
```

### Iniciar el servidor de desarrollo

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **API Base**: `http://localhost:8000/api/v1`
- **Swagger UI (OpenAPI)**: `http://localhost:8000/docs`
- **Healthcheck**: `http://localhost:8000/api/v1/health`

> **Migración futura a PostgreSQL**: Edita `DATABASE_URL` en `backend/.env` (por ejemplo `postgresql+psycopg://user:pass@host:5432/dbname`) e instala `psycopg[binary]`. Los modelos ORM ya son agnósticos del motor.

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

### Enviar ráfaga de demostración (`OK`, `WARNING`, `REPLACE_NOW`)

```bash
python simulate_chip.py --demo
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
