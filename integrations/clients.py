"""Read-only GET clients for optional Prometheus, Jaeger, and OpenSearch services."""
import os
import httpx


def _get(env, route, params):
    base = os.getenv(env)
    if not base:
        raise RuntimeError(f"{env} is not set")
    r = httpx.get(base.rstrip("/") + route, params=params, timeout=float(os.getenv("MICROSLEUTH_MONITORING_TIMEOUT", "5")))
    r.raise_for_status()
    return r.json()


def prometheus(query): return _get("PROMETHEUS_URL", "/api/v1/query", {"query": query})
def jaeger(service): return _get("JAEGER_URL", "/api/traces", {"service": service, "limit": 20})
def opensearch(text): return _get("OPENSEARCH_URL", "/_search", {"q": text, "size": 20})


def health():
    """Best-effort read-only connection checks; unavailable services never crash startup."""
    checks = {}
    for name, env, route in (
        ("prometheus", "PROMETHEUS_URL", "/-/ready"),
        ("jaeger", "JAEGER_URL", "/api/services"),
        ("opensearch", "OPENSEARCH_URL", "/"),
    ):
        base = os.getenv(env)
        if not base:
            checks[name] = {"configured": False, "healthy": False}
            continue
        try:
            response = httpx.get(base.rstrip("/") + route, timeout=float(os.getenv("MICROSLEUTH_MONITORING_TIMEOUT", "5")))
            checks[name] = {"configured": True, "healthy": response.status_code < 400, "status_code": response.status_code}
        except (httpx.RequestError, httpx.TimeoutException):
            checks[name] = {"configured": True, "healthy": False}
    return checks
