from fastapi.testclient import TestClient

from backend.main import app
from backend import services


def test_diagnosed_incident_generates_pending_approval_package(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "remediation.db"))
    event = services.scan("database")[0]
    report = services.run_investigation(event["event_id"], "database")
    package = services.generate_remediation(report["id"])
    assert package["status"] == "PENDING_HUMAN_APPROVAL"
    assert package["decision_status"] == "PENDING_HUMAN_APPROVAL"
    assert package["execution_status"] == "NOT_EXECUTED"
    assert package["recommendation_only"] is True
    assert package["recommended_action"]
    assert package["risk_assessment"]
    assert package["validation_steps"]
    assert package["rollback_procedure"]
    assert package["supporting_evidence"]
    assert package["confidence"] > 0


def test_human_decision_is_recorded_without_execution(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "decision.db"))
    event = services.scan("gateway")[0]
    report = services.run_investigation(event["event_id"], "gateway")
    package = services.generate_remediation(report["id"])
    client = TestClient(app)
    response = client.post(
        f"/api/approval-packages/{report['id']}/decision",
        json={"decision": "APPROVED", "reviewer": "Demo reviewer", "comments": "Reviewed package"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "APPROVED_BY_HUMAN"
    assert body["human_decision"] == "APPROVED"
    assert body["execution_status"] == "NOT_EXECUTED"
    assert body["reviewer"] == "Demo reviewer"
    assert package["status"] == "PENDING_HUMAN_APPROVAL"


def test_pipeline_returns_remediation_and_stops_at_gate(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "pipeline-remediation.db"))
    for env in ("PROMETHEUS_URL", "JAEGER_URL", "OPENSEARCH_URL"):
        monkeypatch.delenv(env, raising=False)
    client = TestClient(app)
    response = client.post("/api/pipeline/run", json={})
    assert response.status_code == 200
    body = response.json()
    assert body["investigation"]["status"] == "DIAGNOSED"
    assert body["remediation"]["status"] == "PENDING_HUMAN_APPROVAL"
    assert body["remediation"]["execution_status"] == "NOT_EXECUTED"
    assert body["remediation"]["stop_message"].startswith("STOPPED")


def test_inconclusive_incident_has_no_remediation(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "inconclusive.db"))
    event = services.scan("unclear")[0]
    report = services.run_investigation(event["event_id"], "unclear")
    assert report["status"] == "INSUFFICIENT_EVIDENCE"
    assert services.generate_remediation(report["id"]) is None
