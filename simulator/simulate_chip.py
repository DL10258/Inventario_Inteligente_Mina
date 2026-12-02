"""Simulador independiente de señales de hardware (chip/sensor).

Envía payloads HTTP POST compatibles con `docs/chip-contract.md` sin acoplarse
al código interno del backend.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

DEFAULT_ENDPOINT = os.getenv(
    "TELEMETRY_ENDPOINT",
    "http://localhost:8000/api/v1/telemetry",
)
DEFAULT_API_KEY = os.getenv("TELEMETRY_API_KEY", "dev-chip-secret-key-2026")

DEMO_SIGNALS: list[dict[str, Any]] = [
    {
        "machine_id": "CAT-797F-01",
        "component_code": "HYD-PUMP-900",
        "status": "OK",
        "metric_value": 42.5,
    },
    {
        "machine_id": "KOM-980E-02",
        "component_code": "BRK-DISC-450",
        "status": "WARNING",
        "metric_value": 76.8,
    },
    {
        "machine_id": "EPI-282-03",
        "component_code": "DRL-BIT-120",
        "status": "REPLACE_NOW",
        "metric_value": 98.2,
    },
]


def _build_headers(api_key: str) -> dict[str, str]:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key:
        headers["X-API-Key"] = api_key
    return headers


def _iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def send_signal(
    client: httpx.Client,
    endpoint: str,
    api_key: str,
    machine_id: str,
    component_code: str,
    status: str,
    metric_value: float,
) -> None:
    payload = {
        "machine_id": machine_id,
        "component_code": component_code,
        "status": status,
        "metric_value": metric_value,
        "timestamp": _iso_utc(datetime.now(timezone.utc)),
    }

    print(f"-> POST {endpoint}")
    print(f"   Payload: {json.dumps(payload, ensure_ascii=False)}")

    response = client.post(endpoint, json=payload, headers=_build_headers(api_key))
    print(f"<- HTTP {response.status_code}: {response.text}\n")
    response.raise_for_status()


def send_offline_batch_demo(
    client: httpx.Client,
    endpoint: str,
    api_key: str,
) -> None:
    """Simula un gateway saliendo de zona sin cobertura con lecturas desordenadas."""
    batch_endpoint = f"{endpoint.rstrip('/')}/batch"
    now = datetime.now(timezone.utc)

    # Lecturas intencionalmente desordenadas en el array para validar ordenamiento en servidor
    batch_payload = {
        "readings": [
            {
                "machine_id": "EPI-282-03",
                "component_code": "DRL-BIT-120",
                "status": "REPLACE_NOW",
                "metric_value": 97.5,
                "timestamp": _iso_utc(now - timedelta(minutes=2)),
            },
            {
                "machine_id": "EPI-282-03",
                "component_code": "DRL-BIT-120",
                "status": "OK",
                "metric_value": 45.0,
                "timestamp": _iso_utc(now - timedelta(minutes=15)),
            },
            {
                "machine_id": "EPI-282-03",
                "component_code": "DRL-BIT-120",
                "status": "WARNING",
                "metric_value": 78.4,
                "timestamp": _iso_utc(now - timedelta(minutes=8)),
            },
        ]
    }

    print(f"-> POST {batch_endpoint}")
    print(f"   Payload: {json.dumps(batch_payload, ensure_ascii=False)}")

    response = client.post(batch_endpoint, json=batch_payload, headers=_build_headers(api_key))
    print(f"<- HTTP {response.status_code}: {response.text}\n")
    response.raise_for_status()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Simulador de telemetría de sensores mineros (POST /api/v1/telemetry)."
    )
    parser.add_argument(
        "--endpoint",
        default=DEFAULT_ENDPOINT,
        help=f"URL del endpoint de telemetría (por defecto: {DEFAULT_ENDPOINT})",
    )
    parser.add_argument(
        "--api-key",
        default=DEFAULT_API_KEY,
        help="Clave enviada en el header X-API-Key (por defecto desde TELEMETRY_API_KEY).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Envía una ráfaga de prueba con los 3 estados (OK, WARNING, REPLACE_NOW).",
    )
    parser.add_argument(
        "--batch-offline-demo",
        action="store_true",
        help="Envía un lote desordenado a /api/v1/telemetry/batch simulando reconexión offline.",
    )
    parser.add_argument("--machine-id", default="EPI-282-03", help="Código de máquina.")
    parser.add_argument("--component-code", default="DRL-BIT-120", help="Código de repuesto.")
    parser.add_argument(
        "--status",
        choices=["OK", "WARNING", "REPLACE_NOW"],
        default="REPLACE_NOW",
        help="Estado reportado por el chip.",
    )
    parser.add_argument(
        "--metric-value",
        type=float,
        default=95.4,
        help="Valor numérico de la métrica medida.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        with httpx.Client(timeout=10.0) as client:
            if args.batch_offline_demo:
                send_offline_batch_demo(
                    client=client,
                    endpoint=args.endpoint,
                    api_key=args.api_key,
                )
            elif args.demo:
                for sample in DEMO_SIGNALS:
                    send_signal(
                        client=client,
                        endpoint=args.endpoint,
                        api_key=args.api_key,
                        machine_id=sample["machine_id"],
                        component_code=sample["component_code"],
                        status=sample["status"],
                        metric_value=sample["metric_value"],
                    )
            else:
                send_signal(
                    client=client,
                    endpoint=args.endpoint,
                    api_key=args.api_key,
                    machine_id=args.machine_id,
                    component_code=args.component_code,
                    status=args.status,
                    metric_value=args.metric_value,
                )
    except httpx.HTTPError as exc:
        print(f"[ERROR] Falló el envío hacia {args.endpoint}: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
