import json
import sqlite3
from contextlib import closing

COLUMNS = ["event_id", "timestamp", "service", "metric", "baseline", "current",
           "deviation_pct", "severity", "description", "occurrences", "source"]

def save(events, path="microsleuth.db"):
    with closing(sqlite3.connect(path)) as con, con:
        con.execute(f"CREATE TABLE IF NOT EXISTS anomalies ({','.join(COLUMNS)}, "
                    "PRIMARY KEY (event_id))")
        con.executemany(f"INSERT OR REPLACE INTO anomalies VALUES ({','.join('?' * len(COLUMNS))})",
                        [[e[c] for c in COLUMNS] for e in events])

def load(path="microsleuth.db"):
    with closing(sqlite3.connect(path)) as con:
        con.row_factory = sqlite3.Row
        con.execute(f"CREATE TABLE IF NOT EXISTS anomalies ({','.join(COLUMNS)}, "
                    "PRIMARY KEY (event_id))")
        return [dict(r) for r in con.execute("SELECT * FROM anomalies ORDER BY timestamp")]

SCHEMA = """
CREATE TABLE IF NOT EXISTS monitored_services(name PRIMARY KEY);
CREATE TABLE IF NOT EXISTS investigations(id PRIMARY KEY, event_id, service, severity, status,
 root_cause, confidence REAL, created, report);
CREATE TABLE IF NOT EXISTS hypotheses(investigation_id REFERENCES investigations(id), name, score REAL, verdict);
CREATE TABLE IF NOT EXISTS evidence(investigation_id REFERENCES investigations(id), hypothesis, kind, source, detail, timestamp);
CREATE TABLE IF NOT EXISTS investigation_events(investigation_id REFERENCES investigations(id), stage, result);
CREATE TABLE IF NOT EXISTS remediation_packages(investigation_id PRIMARY KEY, status, package);
CREATE TABLE IF NOT EXISTS approval_decisions(investigation_id, decision, reviewer, comments, created);
CREATE INDEX IF NOT EXISTS ix_inv ON investigations(service, created);
CREATE INDEX IF NOT EXISTS ix_ev ON evidence(investigation_id);
"""

def save_report(r, path="microsleuth.db"):
    with closing(sqlite3.connect(path)) as con, con:
        con.executescript(SCHEMA)
        i = r["id"]
        con.execute("INSERT INTO investigations VALUES (?,?,?,?,?,?,?,?,?)",
                    [i, r["event_id"], r["service"], r["severity"], r["status"],
                     r["root_cause"], r["confidence"], r["created"], json.dumps(r)])
        con.execute("INSERT OR IGNORE INTO monitored_services VALUES (?)", [r["service"]])
        for h in r["hypotheses"]:
            con.execute("INSERT INTO hypotheses VALUES (?,?,?,?)", [i, h["name"], h["score"], h["verdict"]])
            for kind in ("supporting", "contradicting"):
                con.executemany("INSERT INTO evidence VALUES (?,?,?,?,?,?)",
                    [[i, h["name"], kind, e["source"], e["detail"], e["timestamp"]] for e in h[kind]])
        con.executemany("INSERT INTO investigation_events VALUES (?,?,?)",
                        [[i, t["stage"], t["result"]] for t in r["timeline"]])

def reports(path="microsleuth.db"):
    with closing(sqlite3.connect(path)) as con:
        con.executescript(SCHEMA)
        return [json.loads(x[0]) for x in con.execute("SELECT report FROM investigations ORDER BY created DESC")]

def save_remediation(package, path="microsleuth.db"):
    with closing(sqlite3.connect(path)) as con, con:
        con.executescript(SCHEMA)
        con.execute("INSERT OR REPLACE INTO remediation_packages VALUES (?,?,?)",
                    [package["investigation_id"], package["status"], json.dumps(package)])

def remediation(investigation_id, path="microsleuth.db"):
    with closing(sqlite3.connect(path)) as con:
        con.executescript(SCHEMA)
        row = con.execute("SELECT package FROM remediation_packages WHERE investigation_id=?",
                          [investigation_id]).fetchone()
        return json.loads(row[0]) if row else None

def remediations(path="microsleuth.db"):
    with closing(sqlite3.connect(path)) as con:
        con.executescript(SCHEMA)
        return [json.loads(x[0]) for x in con.execute(
            "SELECT package FROM remediation_packages ORDER BY investigation_id DESC")]

def save_decision(investigation_id, decision, reviewer, comments, created, path="microsleuth.db"):
    package = remediation(investigation_id, path)
    if package is None:
        return None
    status_map = {
        "APPROVED": "APPROVED_BY_HUMAN",
        "REJECTED": "REJECTED_BY_HUMAN",
        "CHANGES_REQUESTED": "CHANGES_REQUESTED",
    }
    package["human_decision"] = decision
    package["decision_status"] = status_map[decision]
    package["status"] = status_map[decision]
    package["execution_status"] = "NOT_EXECUTED"
    package["reviewer"] = reviewer
    package["comments"] = comments
    package["decision_recorded_at"] = created
    package["stop_message"] = "HUMAN DECISION RECORDED. This package is a recommendation only. No remediation has been executed."
    with closing(sqlite3.connect(path)) as con, con:
        con.executescript(SCHEMA)
        con.execute("INSERT INTO approval_decisions VALUES (?,?,?,?,?)",
                    [investigation_id, decision, reviewer, comments, created])
        con.execute("UPDATE remediation_packages SET status=?, package=? WHERE investigation_id=?",
                    [package["status"], json.dumps(package), investigation_id])
    return package
