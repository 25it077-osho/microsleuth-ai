"""DEMO DATA scenarios: metrics, logs and trace spans."""
from monitoring.demo import generate

DEPENDENCIES = [("api-gateway", "auth-service"), ("api-gateway", "payment-service"),
                ("payment-service", "database"), ("payment-service", "payment-gateway"),
                ("auth-service", "database")]
SCENARIOS = ["gateway", "database", "unclear"]

def build(name="gateway"):
    rows = generate()
    logs, spans = [], []
    if name != "unclear":
        target = "payment-gateway" if name == "gateway" else "database"
        message = ("gateway connection timeout" if name == "gateway"
                   else "database connection pool exhausted")
        for i in range(30, 40):
            ts = rows[i * 24]["timestamp"]
            logs.append({"timestamp": ts, "service": "payment-service", "level": "ERROR",
                         "message": message, "source": "DEMO DATA"})
            for dep, bad in (("payment-gateway", name == "gateway"), ("database", name == "database")):
                spans.append({"timestamp": ts, "trace_id": f"t{i}", "service": "payment-service",
                              "calls": dep, "duration_ms": 2100 if bad else 25,
                              "error": bad, "source": "DEMO DATA"})
    return {"metrics": rows, "logs": logs, "traces": spans}
