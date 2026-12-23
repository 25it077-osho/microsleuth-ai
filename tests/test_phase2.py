from fastapi.testclient import TestClient
from backend.main import app

def test_api(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "a.db"))
    c = TestClient(app)
    for url in ["/health", "/api/services", "/api/metrics", "/api/logs", "/api/traces", "/api/anomalies"]:
        assert c.get(url).status_code == 200
    assert c.get("/api/anomalies/nope").status_code == 404
    assert c.post("/api/anomalies", json={}).status_code == 422
