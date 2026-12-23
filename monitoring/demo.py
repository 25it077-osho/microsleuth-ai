"""Simulated telemetry. Every sample is DEMO DATA, never real production data."""
import random
from datetime import datetime, timedelta, timezone

SERVICES = ["api-gateway", "auth-service", "payment-service", "database"]
NORMAL = {"cpu_pct": 35, "memory_pct": 55, "request_rate": 120,
          "latency_ms": 180, "error_rate_pct": 1.0, "up": 1}
PAYMENT_FAULT = {"latency_ms": 2400, "error_rate_pct": 28.0}

def generate(points=40, fault_at=30, seed=7):
    """fault_at=None gives a fully healthy run."""
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = []
    for i in range(points):
        for service in SERVICES:
            for metric, normal in NORMAL.items():
                faulty = (fault_at is not None and i >= fault_at
                          and service == "payment-service" and metric in PAYMENT_FAULT)
                value = PAYMENT_FAULT[metric] if faulty else normal
                if metric != "up":
                    value = round(value * rng.uniform(0.95, 1.05), 2)
                rows.append({"timestamp": (start + timedelta(seconds=10 * i)).isoformat(),
                             "service": service, "metric": metric,
                             "value": value, "source": "DEMO DATA"})
    return rows
