import os
from anomaly_detection.detector import detect
from database import db
from monitoring.scenarios import build

def path():
    return os.getenv("MICROSLEUTH_DB", "microsleuth.db")

def scan(scenario="gateway", **limits):
    events = detect(build(scenario)["metrics"], **limits)
    for e in events:  # stable id, so rescans do not duplicate
        e["event_id"] = f"{scenario}-{e['service']}-{e['metric']}"
    db.save(events, path())
    return events

def run_investigation(event_id, scenario="gateway", data=None):
    from ai_investigation.graph import investigate
    events = db.load(path())
    event = next((e for e in events if e["event_id"] == event_id), None)
    if event is None:
        return None
    related = [e for e in events if e["event_id"].startswith(f"{scenario}-") or e is event]
    report = investigate(event, related, scenario, data=data)
    db.save_report(report, path())
    if report["status"] == "DIAGNOSED":
        generate_remediation(report["id"])
    return report

def generate_remediation(investigation_id):
    from backend.remediation import build_remediation
    existing = db.remediation(investigation_id, path())
    if existing:
        return existing
    report = next((r for r in db.reports(path()) if r["id"] == investigation_id), None)
    if report is None:
        return None
    if report["status"] != "DIAGNOSED":
        return None
    package = build_remediation(report)
    db.save_remediation(package, path())
    return package
