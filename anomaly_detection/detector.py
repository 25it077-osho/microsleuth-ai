"""Compare each sample with a moving baseline of recent healthy samples."""
import uuid
from collections import defaultdict, deque
from statistics import mean, pstdev

WINDOW, MIN_HISTORY, Z_LIMIT, MIN_DEVIATION = 20, 10, 3.0, 30.0
BOTH_WAYS = {"request_rate"}  # a sudden drop matters too

def severity(deviation):
    size = abs(deviation)
    if size >= 500: return "CRITICAL"
    if size >= 200: return "HIGH"
    if size >= 80: return "MEDIUM"
    return "LOW"

def detect(rows, z_limit=Z_LIMIT, min_deviation=MIN_DEVIATION):
    history = defaultdict(lambda: deque(maxlen=WINDOW))
    active, events = {}, []
    for row in rows:
        key = (row["service"], row["metric"])
        past, value = history[key], row["value"]
        baseline = mean(past) if past else value
        deviation = (value - baseline) / baseline * 100 if baseline else 0.0
        if row["metric"] == "up":
            bad = value == 0
        else:
            z = abs(value - baseline) / max(pstdev(past) if past else 0, 1e-9)
            direction = abs(deviation) if row["metric"] in BOTH_WAYS else deviation
            bad = len(past) >= MIN_HISTORY and z >= z_limit and direction >= min_deviation
        if not bad:
            past.append(value)  # only healthy samples shape the baseline
            active.pop(key, None)
        elif key in active:     # group repeats into one event
            active[key]["occurrences"] += 1
        else:
            level = "CRITICAL" if row["metric"] == "up" else severity(deviation)
            event = {"event_id": uuid.uuid4().hex[:12], "timestamp": row["timestamp"],
                     "service": row["service"], "metric": row["metric"],
                     "baseline": round(baseline, 2), "current": value,
                     "deviation_pct": round(deviation, 1), "severity": level,
                     "description": f"{row['service']}: {row['metric']} went from about "
                                    f"{baseline:.1f} to {value}",
                     "occurrences": 1, "source": row["source"]}
            active[key] = event
            events.append(event)
    return events
