import pytest
from backend import services

@pytest.mark.parametrize("scenario,status,word", [
    ("gateway", "DIAGNOSED", "gateway"), ("database", "DIAGNOSED", "Database"),
    ("unclear", "INSUFFICIENT_EVIDENCE", None)])
def test_investigation(scenario, status, word, tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "i.db"))
    event = services.scan(scenario)[0]
    r = services.run_investigation(event["event_id"], scenario)
    assert r["status"] == status
    assert (word in r["root_cause"]) if word else r["root_cause"] is None
    assert services.db.reports(services.path())[0]["id"] == r["id"]
