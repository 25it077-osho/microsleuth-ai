from anomaly_detection.detector import detect
from database.db import save
from monitoring.demo import generate

events = detect(generate())
save(events)
print("DEMO DATA - simulated telemetry")
for e in events:
    print(f"[{e['severity']}] {e['description']} ({e['deviation_pct']}%, seen {e['occurrences']}x)")
