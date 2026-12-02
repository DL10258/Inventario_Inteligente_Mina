import sys
from collections.abc import Generator
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.core.config import get_settings
from app.db.base import Base
from app.db.seed import seed_database
from app.db.session import get_db


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "test_mining_inventory.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(Engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    with TestingSessionLocal() as seed_session:
        seed_database(seed_session)

    def _override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    original_engine = main_module.engine
    main_module.engine = test_engine
    main_module.app.dependency_overrides[get_db] = _override_get_db

    try:
        with TestClient(main_module.app) as test_client:
            yield test_client
    finally:
        main_module.app.dependency_overrides.clear()
        main_module.engine = original_engine
        test_engine.dispose()


def _auth_headers() -> dict[str, str]:
    return {"X-API-Key": get_settings().telemetry_api_key}


def test_telemetry_api_key_security(client: TestClient) -> None:
    payload = {
        "machine_id": "CAT-797F-01",
        "component_code": "HYD-PUMP-900",
        "status": "OK",
        "metric_value": 42.5,
        "timestamp": "2026-12-01T20:30:00Z",
    }

    resp_missing = client.post("/api/v1/telemetry", json=payload)
    assert resp_missing.status_code == 401

    resp_invalid = client.post(
        "/api/v1/telemetry",
        json=payload,
        headers={"X-API-Key": "wrong-key"},
    )
    assert resp_invalid.status_code == 401

    resp_valid = client.post(
        "/api/v1/telemetry",
        json=payload,
        headers=_auth_headers(),
    )
    assert resp_valid.status_code == 202
    assert resp_valid.json()["action"] == "TELEMETRY_OK"


def test_predictive_warning_dispatch_deduplication_and_escalation(client: TestClient) -> None:
    # 1. WARNING sobre EPI-282-03 + DRL-BIT-120 (stock MINA=0, min_threshold=2, lead_time=24h)
    r1 = client.post(
        "/api/v1/telemetry",
        json={
            "machine_id": "EPI-282-03",
            "component_code": "DRL-BIT-120",
            "status": "WARNING",
            "metric_value": 75.0,
            "timestamp": "2026-12-01T21:00:00Z",
        },
        headers=_auth_headers(),
    )
    assert r1.status_code == 202
    body1 = r1.json()
    assert body1["action"] == "ALERT_CREATED"
    assert body1["alert_id"] is not None
    assert body1["dispatch_order_code"] is not None

    alerts = client.get("/api/v1/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["severity"] == "WARNING"
    assert alerts[0]["occurrence_count"] == 1

    dispatches = client.get("/api/v1/dispatches").json()
    assert len(dispatches) == 1
    assert dispatches[0]["request_source"] == "SENSOR_PREDICTIVE"
    assert dispatches[0]["quantity"] == 2
    assert dispatches[0]["priority"] == "NORMAL"

    # 2. Ráfaga repetida de WARNING: deduplica sin duplicar alerta ni orden
    r2 = client.post(
        "/api/v1/telemetry",
        json={
            "machine_id": "EPI-282-03",
            "component_code": "DRL-BIT-120",
            "status": "WARNING",
            "metric_value": 79.3,
            "timestamp": "2026-12-01T21:01:00Z",
        },
        headers=_auth_headers(),
    )
    assert r2.status_code == 202
    body2 = r2.json()
    assert body2["action"] == "ALERT_DEDUPLICATED"
    assert body2["alert_id"] == body1["alert_id"]
    assert body2["dispatch_order_code"] is None

    alerts = client.get("/api/v1/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["occurrence_count"] == 2
    assert len(client.get("/api/v1/dispatches").json()) == 1

    # 3. Escalamiento a REPLACE_NOW: sube severidad, máquina a MAINTENANCE_REQUIRED y orden a URGENT
    r3 = client.post(
        "/api/v1/telemetry",
        json={
            "machine_id": "EPI-282-03",
            "component_code": "DRL-BIT-120",
            "status": "REPLACE_NOW",
            "metric_value": 98.2,
            "timestamp": "2026-12-01T21:02:00Z",
        },
        headers=_auth_headers(),
    )
    assert r3.status_code == 202
    body3 = r3.json()
    assert body3["action"] == "ALERT_ESCALATED"
    assert body3["dispatch_order_code"] == body1["dispatch_order_code"]

    alerts = client.get("/api/v1/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["severity"] == "REPLACE_NOW"
    assert alerts[0]["occurrence_count"] == 3

    machines = {m["code"]: m for m in client.get("/api/v1/machines").json()}
    assert machines["EPI-282-03"]["status"] == "MAINTENANCE_REQUIRED"

    dispatches = client.get("/api/v1/dispatches").json()
    assert len(dispatches) == 1
    assert dispatches[0]["priority"] == "URGENT"


def test_local_reserve_in_mine_and_threshold_replenishment(client: TestClient) -> None:
    # CAT-797F-01 + HYD-PUMP-900 tiene quantity=1, min_threshold=1 en MINA
    r = client.post(
        "/api/v1/telemetry",
        json={
            "machine_id": "CAT-797F-01",
            "component_code": "HYD-PUMP-900",
            "status": "REPLACE_NOW",
            "metric_value": 99.1,
            "timestamp": "2026-12-01T21:10:00Z",
        },
        headers=_auth_headers(),
    )
    assert r.status_code == 202
    body = r.json()
    assert body["action"] == "ALERT_CREATED"
    assert body["reserved_in_mine"] is True
    assert body["dispatch_order_code"] is not None

    mina_inv = {
        item["component_code"]: item
        for item in client.get("/api/v1/inventory?warehouse=MINA").json()
    }
    pump = mina_inv["HYD-PUMP-900"]
    assert pump["quantity"] == 1
    assert pump["reserved_quantity"] == 1
    assert pump["available_quantity"] == 0
    assert pump["pending_inbound"] == 1

    dispatches = client.get("/api/v1/dispatches").json()
    assert len(dispatches) == 1
    assert dispatches[0]["request_source"] == "SENSOR_AUTO"
    assert dispatches[0]["quantity"] == 1


def test_stale_timestamp_protection_and_offline_batch(client: TestClient) -> None:
    # 1. Registrar lectura reciente crítica
    r1 = client.post(
        "/api/v1/telemetry",
        json={
            "machine_id": "CAT-797F-01",
            "component_code": "HYD-PUMP-900",
            "status": "REPLACE_NOW",
            "metric_value": 94.0,
            "timestamp": "2026-12-01T20:50:00Z",
        },
        headers=_auth_headers(),
    )
    assert r1.status_code == 202

    # 2. Llega lectura atrasada con estado OK anterior en el tiempo -> debe ignorarse
    r_stale = client.post(
        "/api/v1/telemetry",
        json={
            "machine_id": "CAT-797F-01",
            "component_code": "HYD-PUMP-900",
            "status": "OK",
            "metric_value": 35.0,
            "timestamp": "2026-12-01T20:40:00Z",
        },
        headers=_auth_headers(),
    )
    assert r_stale.status_code == 202
    assert r_stale.json()["action"] == "IGNORED_STALE_TIMESTAMP"

    machines = {m["code"]: m for m in client.get("/api/v1/machines").json()}
    assert machines["CAT-797F-01"]["status"] == "MAINTENANCE_REQUIRED"

    # 3. Lote offline con lecturas desordenadas para KOM-980E-02 + BRK-DISC-450
    batch_resp = client.post(
        "/api/v1/telemetry/batch",
        json={
            "readings": [
                {
                    "machine_id": "KOM-980E-02",
                    "component_code": "BRK-DISC-450",
                    "status": "WARNING",
                    "metric_value": 79.0,
                    "timestamp": "2026-12-01T21:10:00Z",
                },
                {
                    "machine_id": "KOM-980E-02",
                    "component_code": "BRK-DISC-450",
                    "status": "OK",
                    "metric_value": 40.0,
                    "timestamp": "2026-12-01T21:05:00Z",
                },
            ]
        },
        headers=_auth_headers(),
    )
    assert batch_resp.status_code == 202
    batch_data = batch_resp.json()
    assert batch_data["total_received"] == 2
    assert batch_data["processed_count"] == 2
    assert batch_data["ignored_stale_count"] == 0
    assert batch_data["results"][0]["action"] == "TELEMETRY_OK"
    assert batch_data["results"][1]["action"] == "ALERT_CREATED"


def test_manual_dispatch_in_transit_accounting_and_auto_reserve(client: TestClient) -> None:
    # 1. Rechazar pedido manual que excede stock libre en LIMA (BRK-DISC-450 tiene 14)
    bad_order = client.post(
        "/api/v1/dispatches",
        json={
            "component_code": "BRK-DISC-450",
            "quantity": 99,
            "priority": "URGENT",
            "requested_by": "Supervisor Mina",
        },
    )
    assert bad_order.status_code == 409

    # 2. Crear pedido manual válido por 2 unidades
    create_resp = client.post(
        "/api/v1/dispatches",
        json={
            "component_code": "BRK-DISC-450",
            "quantity": 2,
            "priority": "URGENT",
            "target_machine_code": "KOM-980E-02",
            "requested_by": "Jefe Guardia Mina",
            "notes": "Refuerzo preventivo para turno noche",
        },
    )
    assert create_resp.status_code == 201
    order = create_resp.json()
    order_id = order["id"]
    assert order["status"] == "PENDING"
    assert order["request_source"] == "MANUAL"
    assert order["target_machine_code"] == "KOM-980E-02"

    # 3. Despachar (PENDING -> IN_TRANSIT): descuenta en LIMA, aún no suma en MINA
    ship_resp = client.post(f"/api/v1/dispatches/{order_id}/ship")
    assert ship_resp.status_code == 200
    assert ship_resp.json()["status"] == "IN_TRANSIT"

    lima_inv = {
        i["component_code"]: i for i in client.get("/api/v1/inventory?warehouse=LIMA").json()
    }
    mina_inv = {
        i["component_code"]: i for i in client.get("/api/v1/inventory?warehouse=MINA").json()
    }
    assert lima_inv["BRK-DISC-450"]["quantity"] == 12
    assert mina_inv["BRK-DISC-450"]["quantity"] == 2
    assert mina_inv["BRK-DISC-450"]["in_transit_inbound"] == 2

    # 4. Confirmar recepción en MINA (IN_TRANSIT -> DELIVERED): suma stock en MINA
    deliver_resp = client.post(f"/api/v1/dispatches/{order_id}/deliver")
    assert deliver_resp.status_code == 200
    assert deliver_resp.json()["status"] == "DELIVERED"

    mina_inv_after = {
        i["component_code"]: i for i in client.get("/api/v1/inventory?warehouse=MINA").json()
    }
    assert mina_inv_after["BRK-DISC-450"]["quantity"] == 4
    assert mina_inv_after["BRK-DISC-450"]["in_transit_inbound"] == 0

    # 5. Probar cancelación de una orden PENDING y bloqueo si ya fue entregada
    cancel_delivered = client.post(f"/api/v1/dispatches/{order_id}/cancel")
    assert cancel_delivered.status_code == 409

    order_to_cancel = client.post(
        "/api/v1/dispatches",
        json={"component_code": "TRB-CORE-700", "quantity": 1},
    ).json()
    cancel_ok = client.post(f"/api/v1/dispatches/{order_to_cancel['id']}/cancel")
    assert cancel_ok.status_code == 200
    assert cancel_ok.json()["status"] == "CANCELLED"

    # 6. Auto-asignación al llegar orden de DRL-BIT-120 cuando hay alerta REPLACE_NOW en espera
    tel_resp = client.post(
        "/api/v1/telemetry",
        json={
            "machine_id": "EPI-282-03",
            "component_code": "DRL-BIT-120",
            "status": "REPLACE_NOW",
            "metric_value": 97.4,
            "timestamp": "2026-12-01T21:15:00Z",
        },
        headers=_auth_headers(),
    )
    assert tel_resp.status_code == 202
    assert tel_resp.json()["reserved_in_mine"] is False
    alert_id = tel_resp.json()["alert_id"]

    pending_orders = client.get("/api/v1/dispatches?status=PENDING").json()
    drl_order = next(o for o in pending_orders if o["component_code"] == "DRL-BIT-120")
    assert client.post(f"/api/v1/dispatches/{drl_order['id']}/ship").status_code == 200
    assert client.post(f"/api/v1/dispatches/{drl_order['id']}/deliver").status_code == 200

    alerts_after = {a["id"]: a for a in client.get("/api/v1/alerts").json()}
    assert alerts_after[alert_id]["reserved_in_mine"] is True


def test_resolve_alert_consumes_reserved_stock_and_recovers_machine(client: TestClient) -> None:
    r = client.post(
        "/api/v1/telemetry",
        json={
            "machine_id": "CAT-797F-01",
            "component_code": "HYD-PUMP-900",
            "status": "REPLACE_NOW",
            "metric_value": 95.0,
            "timestamp": "2026-12-01T21:20:00Z",
        },
        headers=_auth_headers(),
    )
    alert_id = r.json()["alert_id"]

    ack = client.post(f"/api/v1/alerts/{alert_id}/acknowledge")
    assert ack.status_code == 200
    assert ack.json()["status"] == "ACKNOWLEDGED"

    res = client.post(f"/api/v1/alerts/{alert_id}/resolve")
    assert res.status_code == 200
    assert res.json()["status"] == "RESOLVED"
    assert res.json()["reserved_in_mine"] is False

    mina_inv = {
        i["component_code"]: i for i in client.get("/api/v1/inventory?warehouse=MINA").json()
    }
    assert mina_inv["HYD-PUMP-900"]["quantity"] == 0
    assert mina_inv["HYD-PUMP-900"]["reserved_quantity"] == 0
    assert mina_inv["HYD-PUMP-900"]["available_quantity"] == 0

    machines = {m["code"]: m for m in client.get("/api/v1/machines").json()}
    assert machines["CAT-797F-01"]["status"] == "OPERATIONAL"


def test_sse_events_stream_handshake(client: TestClient) -> None:
    resp = client.get("/api/v1/events/stream?max_events=1")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    assert "event: connected" in resp.text
    assert '"subscribed"' in resp.text
