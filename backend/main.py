import os
import time
import logging
from typing import Literal
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.security import HTTPBasicCredentials
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from backend import services
from backend.auth import auth_enabled, basic_security, require_auth
from database import db
from integrations import clients
from anomaly_detection.detector import detect
from monitoring.pipeline import normalize_logs, normalize_prometheus, normalize_traces
from monitoring import demo_data
from monitoring.scenarios import build, SCENARIOS, DEPENDENCIES
from backend.observability import configure_logging, configure_tracing, elapsed_seconds

app = FastAPI(title="MicroSleuth AI (DEMO DATA)")
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "MICROSLEUTH_CORS_ORIGINS",
        "http://127.0.0.1:8501,http://localhost:8501",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
configure_logging()
configure_tracing(app)
logger = logging.getLogger("microsleuth.api")
api_metrics = {"requests": 0, "errors": 0}
Scenario = Literal["gateway", "database", "unclear"]

@app.middleware("http")
async def application_metrics(request, call_next):
    start = time.perf_counter()
    api_metrics["requests"] += 1
    try:
        response = await call_next(request)
    except Exception:
        api_metrics["errors"] += 1
        raise
    if response.status_code >= 400:
        api_metrics["errors"] += 1
    logger.info("request", extra={"extra": {"method": request.method, "path": request.url.path,
                                              "status": response.status_code,
                                              "duration_ms": round(elapsed_seconds(start) * 1000, 3)}})
    response.headers["X-MicroSleuth-Demo"] = "true"
    return response

class Anomaly(BaseModel):
    event_id: str = Field(min_length=1)
    timestamp: str
    service: str
    metric: str
    baseline: float
    current: float
    deviation_pct: float
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    description: str
    occurrences: int = 1
    source: str = "API"

def find(items, key, value):
    for item in items:
        if item[key] == value:
            return item
    raise HTTPException(404, "Not found")

@app.get("/health")
def health(): return {"status": "ok", "metrics": api_metrics}

@app.get("/auth/status")
def auth_status(): return {"enabled": auth_enabled()}

@app.get("/api/monitoring/health")
def monitoring_health(): return clients.health()

@app.get("/api/demo/catalog")
def demo_catalog(principal=Depends(require_auth)):
    return {
        "source": "DEMO DATA",
        "services": demo_data.services(),
        "anomalies": demo_data.anomalies(),
        "time_series": [
            {**row, "timestamp": row["timestamp"].isoformat()} for row in demo_data.time_series()
        ],
        "investigations": demo_data.investigations(),
        "incidents": [
            {"incident_id": r[0], "timestamp": r[1], "root_cause": r[2], "severity": r[3],
             "affected_services": r[4], "confidence": r[5], "resolution": r[6]}
            for r in demo_data.incidents()
        ],
        "dependencies": [{"source": a, "target": b} for a, b in demo_data.dependencies()],
    }

@app.post("/api/pipeline/run")
def run_pipeline(scenario: Scenario = "gateway", principal=Depends(require_auth)):
    source = "DEMO DATA"
    rows = build(scenario)["metrics"]
    logs = build(scenario)["logs"]
    traces = build(scenario)["traces"]
    if os.getenv("PROMETHEUS_URL"):
        try:
            prometheus = clients.prometheus("up")
            normalized = normalize_prometheus(prometheus)
            if normalized:
                rows = normalized
                source = "Prometheus"
        except Exception:
            pass
    if os.getenv("OPENSEARCH_URL"):
        try:
            normalized_logs = normalize_logs(clients.opensearch("*"))
            if normalized_logs:
                logs = normalized_logs
        except Exception:
            pass
    if os.getenv("JAEGER_URL"):
        try:
            normalized_traces = normalize_traces(clients.jaeger("payment-service"))
            if normalized_traces:
                traces = normalized_traces
        except Exception:
            pass
    events = detect(rows)
    for event in events:
        event["event_id"] = f"pipeline-{event['service']}-{event['metric']}"
    db.save(events, services.path())
    report = None
    remediation = None
    if events:
        report = services.run_investigation(
            events[0]["event_id"], scenario,
            data={"metrics": rows, "logs": logs, "traces": traces},
        )
        if report and report["status"] == "DIAGNOSED":
            remediation = services.generate_remediation(report["id"])
    return {
        "source": source,
        "demo": source == "DEMO DATA",
        "metrics": rows,
        "logs": logs,
        "traces": traces,
        "anomalies": events,
        "investigation": report,
        "remediation": remediation,
    }

@app.post("/auth/login")
def login(credentials: HTTPBasicCredentials = Depends(basic_security)):
    if not auth_enabled():
        return {"authenticated": True, "role": "viewer"}
    principal = require_auth(credentials)
    return {"authenticated": True, "role": principal["role"]}

@app.get("/api/services")
def api_services(principal=Depends(require_auth)): return {"dependencies": DEPENDENCIES}

@app.get("/api/metrics")
def metrics(scenario: Scenario = "gateway", principal=Depends(require_auth)):
    if os.getenv("PROMETHEUS_URL"):
        try:
            return {"source": "Prometheus", "data": clients.prometheus("up")}
        except Exception:
            pass
    return {"source": "DEMO DATA", "data": build(scenario)["metrics"]}

@app.get("/api/logs")
def logs(scenario: Scenario = "gateway", principal=Depends(require_auth)):
    if os.getenv("OPENSEARCH_URL"):
        try:
            return {"source": "OpenSearch", "data": clients.opensearch("*")}
        except Exception:
            pass
    return {"source": "DEMO DATA", "data": build(scenario)["logs"]}

@app.get("/api/traces")
def traces(scenario: Scenario = "gateway", principal=Depends(require_auth)):
    if os.getenv("JAEGER_URL"):
        try:
            return {"source": "Jaeger", "data": clients.jaeger("payment-service")}
        except Exception:
            pass
    return {"source": "DEMO DATA", "data": build(scenario)["traces"]}

@app.get("/api/anomalies")
def anomalies(principal=Depends(require_auth)):
    return db.load(services.path())

@app.post("/api/anomalies", status_code=201)
def add_anomaly(a: Anomaly, principal=Depends(require_auth)):
    db.save([a.model_dump()], services.path())
    return a

@app.get("/api/anomalies/{event_id}")
def anomaly(event_id: str, principal=Depends(require_auth)): return find(anomalies(principal), "event_id", event_id)

class Request(BaseModel):
    event_id: str
    scenario: Scenario = "gateway"

class ApprovalDecision(BaseModel):
    decision: Literal["APPROVED", "REJECTED", "CHANGES_REQUESTED"]
    reviewer: str = Field(min_length=1)
    comments: str = ""

@app.post("/api/investigations", status_code=201)
def start(r: Request, principal=Depends(require_auth)):
    started = time.perf_counter()
    report = services.run_investigation(r.event_id, r.scenario) if anomalies() else None
    duration = elapsed_seconds(started)
    status_value = report["status"] if report else "NOT_FOUND"
    logger.info("investigation", extra={"extra": {"duration_seconds": duration, "status": status_value}})
    if report is None:
        raise HTTPException(404, "Unknown event_id")
    return report

@app.post("/api/remediations/{investigation_id}/generate")
def generate_remediation(investigation_id: str, principal=Depends(require_auth)):
    package = services.generate_remediation(investigation_id)
    if package is None:
        raise HTTPException(404, "Unknown investigation_id")
    return package

@app.get("/api/remediations")
def remediations(principal=Depends(require_auth)): return db.remediations(services.path())

@app.get("/api/remediations/{investigation_id}")
def remediation(investigation_id: str, principal=Depends(require_auth)):
    package = db.remediation(investigation_id, services.path())
    if package is None:
        raise HTTPException(404, "No remediation package for investigation")
    return package

@app.get("/api/approval-packages/{investigation_id}")
def approval_package(investigation_id: str, principal=Depends(require_auth)):
    package = db.remediation(investigation_id, services.path())
    if package is None:
        raise HTTPException(404, "No approval package for investigation")
    return package

@app.post("/api/approval-packages/{investigation_id}/decision")
def approval_decision(investigation_id: str, decision: ApprovalDecision, principal=Depends(require_auth)):
    from datetime import datetime, timezone
    package = db.save_decision(
        investigation_id, decision.decision, decision.reviewer, decision.comments,
        datetime.now(timezone.utc).isoformat(), services.path(),
    )
    if package is None:
        raise HTTPException(404, "No approval package for investigation")
    return package

@app.get("/api/investigations")
def investigations(principal=Depends(require_auth)): return db.reports(services.path())

@app.get("/api/investigations/{investigation_id}")
def investigation(investigation_id: str, principal=Depends(require_auth)): return find(investigations(principal), "id", investigation_id)

@app.get("/api/reports")
def all_reports(principal=Depends(require_auth)): return investigations(principal)

@app.get("/api/reports/{investigation_id}/json")
def report_json(investigation_id: str, principal=Depends(require_auth)):
    report = find(investigations(principal), "id", investigation_id)
    return report

@app.get("/api/reports/{investigation_id}/pdf")
def report_pdf(investigation_id: str, principal=Depends(require_auth)):
    from backend.pdf import make_pdf
    report = find(investigations(principal), "id", investigation_id)
    return Response(
        content=make_pdf(report),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={investigation_id}-demo.pdf"},
    )

@app.get("/api/dashboard/summary")
def summary(principal=Depends(require_auth)):
    done = [r for r in investigations(principal) if r["status"] == "DIAGNOSED"]
    return {"anomalies": len(anomalies(principal)), "investigations": len(investigations(principal)), "diagnosed": len(done),
            "average_confidence": round(sum(r["confidence"] for r in done) / len(done), 1) if done else None}
