from fastapi.testclient import TestClient
from verdict_engine.api import create_app
from verdict_engine.config import load_config
from verdict_engine.models import Dimension
from verdict_helpers import WORKED_EXAMPLE, make_request

client = TestClient(create_app(load_config()))


def test_health_and_ready() -> None:
    assert client.get("/health").json() == {"status": "ok"}
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["engine"] == "m11@v1"


def test_verdict_endpoint_worked_example() -> None:
    body = make_request(WORKED_EXAMPLE).model_dump(mode="json")
    resp = client.post("/verdict", json=body)
    assert resp.status_code == 200
    data = resp.json()
    assert data["verdict"] == "GO"
    assert data["stability"] == "BORDERLINE"
    assert data["score"] == 70.5
    assert data["gates"]["evidence"]["status"] == "pass"
    assert data["sensitivity"]["runs"] == 14
    assert data["versions"]["engine"] == "m11@v1"


def test_whatif_endpoint_applies_overrides() -> None:
    body = make_request(WORKED_EXAMPLE).model_dump(mode="json")
    body["overrides"] = {"score_overrides": {Dimension.COMPETITION.value: 3.0}}
    resp = client.post("/whatif", json=body)
    assert resp.status_code == 200
    assert resp.json()["score"] == 73.5


def test_invalid_request_is_rejected_with_422() -> None:
    body = make_request(WORKED_EXAMPLE).model_dump(mode="json")
    body["scores"] = body["scores"][:4]
    assert client.post("/verdict", json=body).status_code == 422
    body = make_request(WORKED_EXAMPLE).model_dump(mode="json")
    body["profile"]["hours_per_week"] = 0
    assert client.post("/verdict", json=body).status_code == 422


def test_ready_reports_503_when_rules_cannot_load(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("VERDICT_CONFIG_PATH", "does-not-exist.yaml")
    broken = TestClient(create_app(None))
    assert broken.get("/health").status_code == 200  # process alive
    assert broken.get("/ready").status_code == 503  # cannot serve
