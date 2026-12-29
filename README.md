# MicroSleuth AI

MicroSleuth AI is a hackathon-ready payment operations prototype for detecting anomalies and performing evidence-based root-cause analysis. It uses FastAPI, SQLite, Streamlit, Plotly, and a rule-based LangGraph workflow. Optional LLM and OpenTelemetry integrations are supported.

**All built-in demo telemetry is simulated. It is never presented as production monitoring data.**

## Architecture

```mermaid
flowchart LR
  UI[Streamlit dashboard] -->|HTTP| API[FastAPI]
  API --> DB[(SQLite)]
  API --> DET[Anomaly detector]
  API --> INV[Investigation workflow]
  INV --> DB
  API -. optional read-only .-> PROM[Prometheus]
  API -. optional read-only .-> JAEG[Jaeger]
  API -. optional read-only .-> OS[OpenSearch]
```

## Implemented features

- FastAPI endpoints for health, services/dependencies, metrics, logs, traces, anomalies, investigations, reports, summary, and monitoring health.
- `/api/pipeline/run` runs normalized monitoring/demo data through anomaly detection and investigation.
- `/api/demo/catalog` supplies clearly labeled dashboard demo data when the API is available.
- Central Streamlit HTTP API client with timeout and connection error handling.
- Rule-based `OBSERVE → DETECT → INVESTIGATE → VERIFY → DIAGNOSE → RECOMMEND → RISK ASSESSMENT → APPROVAL PACKAGE → HUMAN APPROVAL GATE → STOP` workflow.
- Structured remediation recommendation generation for diagnosed incidents.
- Mandatory human approval gate with PENDING_HUMAN_APPROVAL status.
- Approval package, risk, validation, rollback, affected service/dependency, severity, priority, confidence, and evidence fields.
- Human decisions recorded in SQLite only: APPROVED, REJECTED, or CHANGES_REQUESTED.
- No remediation execution path. Approve does not execute remediation.
- SQLite anomaly, investigation, hypothesis, evidence, stage, report, and monitored-service persistence.
- Explicit inconclusive handling and evidence-based confidence (not statistical probability).
- DEMO DATA fallback that is clearly labeled.
- Optional HTTP Basic authentication.
- Optional read-only Prometheus, Jaeger, and OpenSearch clients.
- Optional OpenAI-compatible LLM assessment with automatic rule-based fallback.
- Optional OpenTelemetry instrumentation hook and structured JSON application logging.
- JSON and PDF reports.
- Streamlit dark-purple dashboard.
- Docker and Docker Compose definitions.

## Technology stack

Python 3.12+, FastAPI, Streamlit, LangGraph, SQLite, Plotly, NetworkX, httpx, Pandas, ReportLab.

## Local Windows setup

```powershell
cd "C:\Users\Oshovardini G.S\Downloads\microsleuth-ai-full\microsleuth-ai"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m pytest -q
```

The suite covers API, dashboard, persistence, monitoring normalization, pipeline, authentication, observability, inconclusive/evidence, report, remediation, and human approval behavior.

Start backend and frontend in separate terminals:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
$env:MICROSLEUTH_API_URL="http://127.0.0.1:8000"
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
```

When running from this repository with the provided parent virtual environment:

```powershell
cd "C:\Users\Oshovardini G.S\Downloads\microsleuth-ai-full\microsleuth-ai"
..\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
cd "C:\Users\Oshovardini G.S\Downloads\microsleuth-ai-full\microsleuth-ai"
..\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

Dashboard: http://127.0.0.1:8501

API docs: http://127.0.0.1:8000/docs

API health: http://127.0.0.1:8000/health

## Environment variables

| Variable | Purpose |
|---|---|
| `MICROSLEUTH_DB` | SQLite path (default `microsleuth.db`) |
| `MICROSLEUTH_API_URL` | Streamlit API base URL |
| `PROMETHEUS_URL` | Optional Prometheus base URL |
| `JAEGER_URL` | Optional Jaeger base URL |
| `OPENSEARCH_URL` | Optional OpenSearch base URL |
| `MICROSLEUTH_AUTH_ENABLED` | `true` enables HTTP Basic auth |
| `MICROSLEUTH_ADMIN_USER` | Basic-auth username |
| `MICROSLEUTH_ADMIN_PASSWORD` | Basic-auth password (development mode) |
| `MICROSLEUTH_PASSWORD_HASH` | Preferred PBKDF2 password hash |
| `MICROSLEUTH_LLM_API_KEY` | Optional compatible LLM API key |
| `MICROSLEUTH_LLM_API_URL` | Optional OpenAI-compatible chat-completions URL |
| `MICROSLEUTH_LLM_MODEL` | Optional model name |
| `MICROSLEUTH_OTEL_ENABLED` | Enable FastAPI OpenTelemetry instrumentation |

Monitoring integrations use GET requests only and are read-only. Configure URLs only for systems you are authorized to access.

## Authentication

Authentication is disabled by default to preserve the local demo/test experience. Enable it with:

```powershell
$env:MICROSLEUTH_AUTH_ENABLED="true"
$env:MICROSLEUTH_ADMIN_USER="admin"
$env:MICROSLEUTH_ADMIN_PASSWORD="<a strong local password>"
```

For a password hash, use `backend.auth.hash_password(...)` and set `MICROSLEUTH_PASSWORD_HASH`. Never commit credentials.

## Real monitoring

When a service URL is configured, metrics/log/trace endpoints try that read-only source and fall back to DEMO DATA if unavailable. Integration health is available at `/api/monitoring/health`. Current demo fallback remains explicit and separate from real responses.

## Optional LLM

Set `MICROSLEUTH_LLM_API_KEY` and an OpenAI-compatible `MICROSLEUTH_LLM_API_URL`. The LLM assessment is advisory and cannot override the rule-based verdict. Missing configuration or an unavailable endpoint automatically retains the rule-based fallback.

## Docker

Docker configuration is provided, but Docker was unavailable in the validation environment. Docker Desktop/Engine must be installed and running:

```powershell
docker compose up --build
```

Services:

- API: http://127.0.0.1:8000
- Dashboard: http://127.0.0.1:8501
- SQLite volume: `microsleuth-data`

## Render deployment

A [render.yaml](render.yaml) blueprint is provided for two free web services:

- `microsleuth-api` — FastAPI/Uvicorn
- `microsleuth-dashboard` — Streamlit

The blueprint assumes the default Render service URLs:

- `https://microsleuth-api.onrender.com`
- `https://microsleuth-dashboard.onrender.com`

Service names must be globally available on Render. If Render assigns different URLs, update `MICROSLEUTH_API_URL` on the dashboard and `MICROSLEUTH_CORS_ORIGINS` on the API.

Deploy from the repository root with Render Blueprint. Set secrets in the Render dashboard if authentication or an optional LLM is enabled. Do not commit `.env`, API keys, passwords, or `MICROSLEUTH_PASSWORD_HASH`.

### SQLite and persistence

The provided free-tier blueprint stores SQLite at `/tmp/microsleuth.db`. Render free web services do not provide persistent disk-backed SQLite in this configuration, so incidents and investigations may be lost on restart or redeploy. The demo workflow remains usable, but persistence should not be represented as durable.

For paid/durable SQLite, attach a persistent Render disk to the API and set `MICROSLEUTH_DB` to a path on that disk (for example `/data/microsleuth.db`). PostgreSQL migration is the better fit for a larger multi-instance or production deployment, but is not included as it would require changing the existing SQLite database module.

### Render environment

Backend:

- `MICROSLEUTH_DB=/tmp/microsleuth.db`
- `MICROSLEUTH_CORS_ORIGINS=https://microsleuth-dashboard.onrender.com`
- `MICROSLEUTH_AUTH_ENABLED=false` (or enable and configure secrets)

Dashboard:

- `MICROSLEUTH_API_URL=https://microsleuth-api.onrender.com`

Optional monitoring/LLM/Otel variables may be configured as Render secrets. Real monitoring integrations remain read-only.

## Testing

```powershell
python -m pytest -q
```

## Remediation and approval safety

The remediation engine creates recommendation-only packages. It cannot execute shell commands, deployment commands, database mutations, infrastructure changes, or monitored-system changes. Human approval records a decision in SQLite only. Even after approval, execution status remains `NOT_EXECUTED`.

## Demo instructions

See [docs/DEMO_INSTRUCTIONS.md](docs/DEMO_INSTRUCTIONS.md). Select **Investigation Center → Run demo investigation** to run the complete workflow and stop at the human approval gate.

## API documentation

FastAPI Swagger UI: `/docs`.

Remediation endpoints:

- `POST /api/remediations/{investigation_id}/generate`
- `GET /api/remediations`
- `GET /api/remediations/{investigation_id}`
- `GET /api/approval-packages/{investigation_id}`
- `POST /api/approval-packages/{investigation_id}/decision`

See [docs/API_REMediation.md](docs/API_REMediation.md).

## Demo sequence

1. Start API and dashboard.
2. Open Overview and confirm DEMO MODE.
3. Open Live Monitoring for interactive charts.
4. Open Anomalies and filter severity.
5. Open Investigation and run/select an evidence-backed scenario.
6. Open Reports for diagnosis and JSON download.
7. Open Dependency map and History.

## Known limitations

- Optional integrations require externally available authorized services.
- OpenTelemetry is optional and external exporter configuration is environment/provider dependent.
- The default investigation workflow is rule-based, not a statistical probability model.
- Docker execution could not be verified on this Windows host because Docker was unavailable.
- Streamlit login is basic, intended for local prototype use rather than enterprise identity management.
