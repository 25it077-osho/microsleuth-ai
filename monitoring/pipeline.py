"""Normalize optional monitoring responses into the internal investigation schema."""

from datetime import datetime, timezone


def _timestamp(value=None):
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value / 1000 if value > 10_000_000_000 else value, tz=timezone.utc).isoformat()
        except (ValueError, OverflowError, OSError):
            pass
    return str(value or datetime.now(timezone.utc).isoformat())


def normalize_prometheus(payload):
    """Normalize Prometheus instant-query JSON into detector metric rows."""
    if isinstance(payload, dict) and payload.get("source") == "Prometheus":
        payload = payload.get("data")
    result = payload.get("data", {}).get("result", []) if isinstance(payload, dict) else []
    rows = []
    for item in result:
        metric = item.get("metric", {})
        service = metric.get("service") or metric.get("instance") or "unknown-service"
        name = metric.get("__name__", "prometheus_metric")
        point = item.get("value")
        if not point or len(point) < 2:
            continue
        try:
            value = float(point[1])
        except (TypeError, ValueError):
            continue
        rows.append({
            "timestamp": _timestamp(point[0]),
            "service": service,
            "metric": name,
            "value": value,
            "source": "Prometheus",
        })
    return rows


def normalize_logs(payload):
    if isinstance(payload, dict):
        hits = payload.get("hits", {}).get("hits", [])
        if not hits and "data" in payload:
            hits = payload["data"].get("hits", {}).get("hits", []) if isinstance(payload["data"], dict) else []
    elif isinstance(payload, list):
        hits = payload
    else:
        hits = []
    logs = []
    for hit in hits:
        source = hit.get("_source", hit) if isinstance(hit, dict) else {}
        logs.append({
            "timestamp": _timestamp(source.get("timestamp") or source.get("@timestamp")),
            "service": source.get("service") or source.get("service.name") or "unknown-service",
            "level": source.get("level") or source.get("severity") or "INFO",
            "message": str(source.get("message") or source.get("log") or ""),
            "source": "OpenSearch",
        })
    return logs


def normalize_traces(payload):
    if isinstance(payload, dict):
        data = payload.get("data", payload)
        traces = data.get("data", []) if isinstance(data, dict) else data
    else:
        traces = payload
    if not isinstance(traces, list):
        traces = []
    spans = []
    for trace in traces:
        if not isinstance(trace, dict):
            continue
        process = trace.get("processes", {})
        service = trace.get("service") or trace.get("serviceName") or "unknown-service"
        if not trace.get("service") and process:
            service = next(iter(process.values()), {}).get("serviceName", service)
        for span in trace.get("spans", trace.get("data", [])):
            if not isinstance(span, dict):
                continue
            duration = span.get("duration")
            spans.append({
                "timestamp": _timestamp(span.get("startTime")),
                "trace_id": str(trace.get("traceID") or span.get("traceID") or ""),
                "service": span.get("processID") and process.get(span["processID"], {}).get("serviceName") or service,
                "calls": span.get("operationName") or span.get("operation") or "unknown-operation",
                "duration_ms": round(float(duration) / 1000, 3) if duration is not None else None,
                "error": bool(span.get("tags") and any(t.get("key") == "error" and t.get("value") for t in span["tags"])),
                "source": "Jaeger",
            })
    return spans
