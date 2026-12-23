from fastapi.testclient import TestClient
from backend.auth import hash_password
from backend.main import app
from integrations import clients


def test_optional_auth(monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_AUTH_ENABLED", "true")
    monkeypatch.setenv("MICROSLEUTH_ADMIN_USER", "analyst")
    monkeypatch.setenv("MICROSLEUTH_PASSWORD_HASH", hash_password("correct horse"))
    client = TestClient(app)
    assert client.get("/auth/status").json()["enabled"] is True
    assert client.get("/api/anomalies").status_code == 401
    assert client.get("/api/anomalies", auth=("analyst", "correct horse")).status_code == 200


def test_monitoring_health_handles_missing_services(monkeypatch):
    monkeypatch.delenv("PROMETHEUS_URL", raising=False)
    monkeypatch.delenv("JAEGER_URL", raising=False)
    monkeypatch.delenv("OPENSEARCH_URL", raising=False)
    status = clients.health()
    assert set(status) == {"prometheus", "jaeger", "opensearch"}
    assert all(not value["configured"] for value in status.values())
