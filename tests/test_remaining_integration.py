from fastapi.testclient import TestClient

from backend.main import app
from backend.pdf import make_pdf
from monitoring.pipeline import normalize_logs, normalize_prometheus, normalize_traces


def test_monitoring_response_normalization():
    prometheus = {
        "status": "success",
        "data": {"result": [{"metric": {"__name__": "http_errors", "service": "payment-service"},
                             "value": [1700000000, "12.5"]}]},
    }
    rows = normalize_prometheus(prometheus)
    assert rows[0]["service"] == "payment-service"
    assert rows[0]["metric"] == "http_errors"
    assert rows[0]["current" if "current" in rows[0] else "value"] == 12.5

    logs = normalize_logs({"hits": {"hits": [{"_source": {
        "@timestamp": "2026-12-23T12:00:00Z", "service": "payment-service",
        "level": "ERROR", "message": "gateway timeout",
    }}]}})
    assert logs[0]["message"] == "gateway timeout"
    assert logs[0]["source"] == "OpenSearch"

    traces = normalize_traces({"data": [{
        "traceID": "trace-1", "service": "payment-service",
        "spans": [{"traceID": "trace-1", "operationName": "gateway-call",
                   "duration": 2500000, "tags": [{"key": "error", "value": True}]}],
    }]})
    assert traces[0]["calls"] == "gateway-call"
    assert traces[0]["duration_ms"] == 2500.0


def test_pipeline_demo_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "pipeline.db"))
    for env in ("PROMETHEUS_URL", "JAEGER_URL", "OPENSEARCH_URL"):
        monkeypatch.delenv(env, raising=False)
    client = TestClient(app)
    response = client.post("/api/pipeline/run", json={})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "DEMO DATA"
    assert body["demo"] is True
    assert body["anomalies"]
    assert body["investigation"] is not None
    assert body["investigation"]["hypotheses"]


def test_pdf_contains_investigation_evidence(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "report.db"))
    from backend import services
    event = services.scan("gateway")[0]
    report = services.run_investigation(event["event_id"], "gateway")
    pdf = make_pdf(report)
    assert pdf.startswith(b"%PDF")
    assert report["hypotheses"]
    assert report["timeline"]
    assert "confidence" in str(report)


def test_report_api_pdf_and_json(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "api-report.db"))
    from backend import services
    event = services.scan("gateway")[0]
    report = services.run_investigation(event["event_id"], "gateway")
    client = TestClient(app)
    json_response = client.get(f"/api/reports/{report['id']}/json")
    assert json_response.status_code == 200
    assert json_response.json()["hypotheses"]
    pdf_response = client.get(f"/api/reports/{report['id']}/pdf")
    assert pdf_response.status_code == 200
    assert pdf_response.headers["content-type"].startswith("application/pdf")
    assert pdf_response.content.startswith(b"%PDF")
