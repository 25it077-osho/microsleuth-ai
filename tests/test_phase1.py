from anomaly_detection.detector import detect
from database.db import load, save
from monitoring.demo import generate

def test_healthy_run_has_no_anomalies():
    assert detect(generate(fault_at=None)) == []

def test_payment_fault_is_detected_and_grouped():
    events = detect(generate())
    assert {(e["service"], e["metric"]) for e in events} == {
        ("payment-service", "latency_ms"), ("payment-service", "error_rate_pct")}
    assert all(e["occurrences"] == 10 for e in events)

def test_service_down_is_critical():
    rows = generate(fault_at=None)
    rows[-1]["value"] = 0  # last row is database "up"
    assert [e["severity"] for e in detect(rows)] == ["CRITICAL"]

def test_database_round_trip(tmp_path):
    events = detect(generate())
    save(events, tmp_path / "t.db")
    assert len(load(tmp_path / "t.db")) == len(events)
