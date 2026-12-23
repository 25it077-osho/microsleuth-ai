"""Central, deterministic DEMO DATA provider for the MicroSleuth dashboard.

This module is intentionally isolated from real monitoring integrations.
No values in this module should be interpreted as production telemetry.
"""

from datetime import datetime, timedelta, timezone
import math
import random


DATA_LABEL = "DEMO DATA"
GENERATED_AT = datetime(2026, 12, 23, 21, 30, tzinfo=timezone.utc)


def services():
    return [
        {"name": "payment-service", "health": "Healthy", "cpu": 68, "memory": 74, "requests": 1840, "latency": 286, "errors": 2.8, "uptime": 99.97, "incident": False},
        {"name": "order-service", "health": "Healthy", "cpu": 47, "memory": 61, "requests": 2210, "latency": 142, "errors": 0.7, "uptime": 99.99, "incident": False},
        {"name": "user-service", "health": "Healthy", "cpu": 39, "memory": 52, "requests": 980, "latency": 96, "errors": 0.4, "uptime": 99.98, "incident": False},
        {"name": "authentication-service", "health": "Degraded", "cpu": 81, "memory": 79, "requests": 1650, "latency": 418, "errors": 4.1, "uptime": 99.82, "incident": True},
        {"name": "inventory-service", "health": "Healthy", "cpu": 52, "memory": 58, "requests": 760, "latency": 128, "errors": 0.9, "uptime": 99.96, "incident": False},
        {"name": "notification-service", "health": "Healthy", "cpu": 31, "memory": 48, "requests": 540, "latency": 174, "errors": 1.1, "uptime": 99.94, "incident": False},
        {"name": "database-service", "health": "Critical", "cpu": 91, "memory": 88, "requests": 3180, "latency": 792, "errors": 8.6, "uptime": 98.91, "incident": True},
        {"name": "API-gateway", "health": "Degraded", "cpu": 76, "memory": 70, "requests": 4520, "latency": 352, "errors": 3.5, "uptime": 99.71, "incident": True},
    ]


def anomalies():
    base = GENERATED_AT
    rows = [
        ("ANM-2026-0841", "database-service", "Connection pool utilization", 72.0, 96.4, 34.0, "CRITICAL", "Database connection acquisition is saturating and requests are waiting.", 0),
        ("ANM-2026-0842", "payment-service", "Payment gateway latency", 285.0, 2406.0, 744.2, "CRITICAL", "Payment gateway calls exceeded the latency threshold for 12 consecutive samples.", 2),
        ("ANM-2026-0843", "API-gateway", "P95 API response time", 198.0, 352.0, 77.8, "HIGH", "Gateway P95 latency rose after a deployment and remains above baseline.", 5),
        ("ANM-2026-0844", "authentication-service", "Authentication error rate", 0.8, 4.1, 412.5, "HIGH", "Token validation failures increased across multiple downstream regions.", 8),
        ("ANM-2026-0845", "payment-service", "Payment success rate", 99.2, 91.7, 7.6, "HIGH", "Payment completion success fell below the 95 percent operational target.", 11),
        ("ANM-2026-0846", "order-service", "Request traffic", 2210.0, 3084.0, 39.6, "MEDIUM", "Order traffic is unexpectedly elevated relative to the hourly baseline.", 14),
        ("ANM-2026-0847", "notification-service", "Queue depth", 120.0, 618.0, 415.0, "MEDIUM", "Notification queue depth is growing faster than consumer throughput.", 19),
        ("ANM-2026-0848", "inventory-service", "Lock wait time", 34.0, 121.0, 255.9, "MEDIUM", "Inventory reservation lock waits increased following the catalog update.", 23),
    ]
    result = []
    for event_id, service, metric, baseline, current, deviation, severity, desc, minutes in rows:
        result.append({
            "event_id": event_id, "service": service, "metric": metric, "baseline": baseline,
            "current": current, "deviation_pct": deviation, "severity": severity,
            "timestamp": (base - timedelta(minutes=minutes)).isoformat(),
            "description": desc, "source": DATA_LABEL,
        })
    return result


def time_series(points=48):
    rng = random.Random(20261223)
    start = GENERATED_AT - timedelta(minutes=points * 5)
    series = []
    for i in range(points):
        t = start + timedelta(minutes=5 * i)
        trend = i / max(points - 1, 1)
        incident = 0.7 if i > points * 0.58 else 0
        series.append({
            "timestamp": t,
            "cpu": round(42 + 8 * math.sin(i / 5) + trend * 12 + incident * 8 + rng.uniform(-2, 2), 1),
            "memory": round(56 + 5 * math.sin(i / 7) + trend * 7 + incident * 5 + rng.uniform(-1.5, 1.5), 1),
            "latency": round(168 + 28 * math.sin(i / 6) + incident * 145 + rng.uniform(-12, 12), 1),
            "traffic": round(3100 + 480 * math.sin(i / 8) + trend * 380 + rng.uniform(-120, 120), 0),
            "errors": round(0.8 + incident * 2.7 + rng.uniform(-0.3, 0.3), 2),
            "payment_success": round(99.0 - incident * 5.8 + rng.uniform(-0.25, 0.25), 2),
            "payment_failure": round(1.0 + incident * 5.8 + rng.uniform(-0.25, 0.25), 2),
        })
    return series


def investigations():
    diagnosed = [
        {
            "id": "INV-DEMO-001", "title": "Payment gateway timeout", "status": "Diagnosed",
            "service": "payment-service", "confidence": 94,
            "diagnosis": "Payment gateway timeout due to an upstream regional endpoint saturation.",
            "hypotheses": [
                ("Upstream gateway saturation", "Selected", "Gateway span durations increased 9x; regional 429/504 logs align.", "Payment-service CPU remained below autoscale trigger."),
                ("Payment service memory leak", "Rejected", "Heap remained stable across the incident window.", "No unbounded allocation growth observed."),
                ("Database contention", "Rejected", "Database wait rate normalized while gateway spans remained slow.", "No lock escalation correlated with payment failures."),
            ],
            "stages": ["Trigger", "Collect context", "Generate hypotheses", "Collect evidence", "Self-verify", "Diagnose"],
            "recommendations": ["Fail over payment gateway traffic to the secondary region.", "Reduce upstream timeout and enable bounded retries.", "Add gateway saturation and queue-age alerts."],
        },
        {
            "id": "INV-DEMO-002", "title": "Database connection failure", "status": "Diagnosed",
            "service": "database-service", "confidence": 91,
            "diagnosis": "Connection pool exhaustion caused by an undersized pool and a long-running inventory transaction.",
            "hypotheses": [
                ("Connection pool exhaustion", "Selected", "Pool waiters reached 184 and acquisition failures rose together.", "Database CPU was high but remained below the outage threshold."),
                ("Database host outage", "Rejected", "Readiness probes remained healthy throughout.", "Replication lag did not cross baseline."),
                ("DNS resolution failure", "Rejected", "Established connections continued receiving traffic.", "Application restarts did not change resolution behavior."),
            ],
            "stages": ["Trigger", "Collect context", "Generate hypotheses", "Collect evidence", "Self-verify", "Diagnose"],
            "recommendations": ["Tune pool size for measured concurrency.", "Terminate or optimize the blocking inventory transaction.", "Alert on pool utilization and acquisition wait time."],
        },
        {
            "id": "INV-DEMO-003", "title": "Network latency issue", "status": "Diagnosed",
            "service": "API-gateway", "confidence": 87,
            "diagnosis": "Inter-zone network latency was amplified by asymmetric route health after the edge policy update.",
            "hypotheses": [
                ("Inter-zone route degradation", "Selected", "Cross-zone RTT rose 6.4x after the edge policy update.", "Application CPU stayed within normal bounds."),
                ("Gateway pod resource exhaustion", "Rejected", "Pod CPU and memory recovered without route changes.", "No pod restarts occurred during the first latency window."),
                ("Origin overload", "Rejected", "Origin P95 normalized while gateway P95 remained elevated.", "Traffic remained below origin capacity."),
            ],
            "stages": ["Trigger", "Collect context", "Generate hypotheses", "Collect evidence", "Self-verify", "Diagnose"],
            "recommendations": ["Rollback the edge route policy or revalidate route weights.", "Enable inter-zone health checks.", "Track RTT and packet loss by availability zone."],
        },
        {
            "id": "INV-DEMO-004", "title": "Intermittent notification delay", "status": "Inconclusive",
            "service": "notification-service", "confidence": 48,
            "diagnosis": "No single cause could be established; queue growth and consumer restarts are plausible but not correlated at sufficient confidence.",
            "hypotheses": [
                ("Consumer restart churn", "Plausible", "Two consumer restarts occurred near queue growth.", "Restarts have not been reproduced in a test environment."),
                ("Broker partition imbalance", "Plausible", "Partition lag is uneven across consumers.", "Broker health samples are incomplete."),
                ("Downstream provider throttling", "Plausible", "One provider region has elevated retries.", "No provider error correlation spans the full incident."),
            ],
            "stages": ["Trigger", "Collect context", "Generate hypotheses", "Collect evidence", "Self-verify"],
            "recommendations": ["Retain broker, consumer, and provider traces for the next interval.", "Replay the queue growth window in staging.", "Add partition lag and consumer restart alerts."],
        },
    ]
    return diagnosed


def incidents():
    return [
        ("INC-20261223-001", "2026-12-23 18:42 UTC", "Database connection pool exhaustion", "Critical", "database-service, order-service", 91, "Resolved"),
        ("INC-20261223-002", "2026-12-23 16:18 UTC", "Payment gateway regional saturation", "Critical", "payment-service, API-gateway", 94, "Resolved"),
        ("INC-20261223-003", "2026-12-23 13:07 UTC", "Asymmetric edge route policy", "High", "API-gateway, order-service", 87, "Resolved"),
        ("INC-20261222-019", "2026-12-22 22:31 UTC", "Authentication token issuer drift", "High", "authentication-service, user-service", 89, "Resolved"),
        ("INC-20261222-018", "2026-12-22 19:54 UTC", "Notification broker partition lag", "Medium", "notification-service", 48, "Monitoring"),
        ("INC-20261222-017", "2026-12-22 15:20 UTC", "Inventory lock contention", "Medium", "inventory-service, database-service", 82, "Resolved"),
        ("INC-20261221-016", "2026-12-21 23:11 UTC", "API deployment error budget burn", "High", "API-gateway, payment-service", 93, "Resolved"),
        ("INC-20261221-015", "2026-12-21 17:46 UTC", "Order worker autoscaling delay", "Medium", "order-service", 78, "Resolved"),
        ("INC-20261220-014", "2026-12-20 12:03 UTC", "User profile cache stampede", "Medium", "user-service, database-service", 84, "Resolved"),
        ("INC-20261219-013", "2026-12-19 09:27 UTC", "Notification provider throttling", "Low", "notification-service", 71, "Resolved"),
    ]


def dependencies():
    return [
        ("API-gateway", "authentication-service"),
        ("API-gateway", "payment-service"),
        ("API-gateway", "order-service"),
        ("API-gateway", "user-service"),
        ("order-service", "inventory-service"),
        ("order-service", "database-service"),
        ("payment-service", "database-service"),
        ("authentication-service", "database-service"),
        ("payment-service", "notification-service"),
        ("inventory-service", "database-service"),
        ("user-service", "database-service"),
        ("notification-service", "database-service"),
    ]
