"""LangGraph workflow. Rule-based: no LLM is called."""
import uuid
import os
import httpx
from datetime import datetime, timezone
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from monitoring.scenarios import build

# name: (log keyword, dependency seen in traces, next safe diagnostic step)
CAUSES = {
 "Payment gateway connection failure": ("gateway connection timeout", "payment-gateway", "Check the gateway status page and timeout logs"),
 "Database connectivity problem": ("database connection", "database", "Inspect connection pool and database latency"),
 "Network latency": ("packet loss", None, "Compare latency between hosts"),
 "Authentication service failure": ("auth token", "auth-service", "Review auth-service logs"),
 "Payment service internal error": ("unhandled exception", None, "Review payment-service exception logs and recent releases"),
}
WEIGHT = {"logs": 3, "traces": 3, "metrics": 1}

class State(TypedDict, total=False):
    event: dict
    anomalies: list
    data: dict
    hypotheses: list
    report: dict
    timeline: list

def step(s, stage, result):
    return s.get("timeline", []) + [{"stage": stage, "result": result}]

def trigger(s):
    return {"timeline": step(s, "Trigger", s["event"]["description"])}

def collect(s):
    d = s["data"]
    return {"timeline": step(s, "Collect context", f"{len(s['anomalies'])} anomalies, {len(d['logs'])} logs, {len(d['traces'])} spans")}

def generate_hypotheses(s):
    hs = [{"name": n, "supporting": [], "contradicting": []} for n in CAUSES]
    return {"hypotheses": hs, "timeline": step(s, "Generate hypotheses", f"{len(hs)} candidates")}

def gather(s):
    service, logs, spans = s["event"]["service"], s["data"]["logs"], s["data"]["traces"]
    for h in s["hypotheses"]:
        word, dep, _ = CAUSES[h["name"]]
        def add(kind, source, detail, ts):
            h[kind].append({"source": source, "detail": detail, "timestamp": ts})
        mine = [x for x in logs if x["service"] == service]
        hits = [x for x in mine if word in x["message"]]
        if hits:
            add("supporting", "logs", f"{len(hits)} logs mention '{word}'", hits[-1]["timestamp"])
        elif mine:
            add("contradicting", "logs", f"No '{word}' among {len(mine)} error logs", mine[-1]["timestamp"])
        calls = [x for x in spans if x["calls"] == dep]
        if calls:
            bad = sum(x["error"] for x in calls)
            add("supporting" if bad else "contradicting", "traces",
                f"{bad} of {len(calls)} calls to {dep} failed", calls[-1]["timestamp"])
        metrics = {a["metric"] for a in s["anomalies"] if a["service"] == service}
        if metrics:
            add("supporting", "metrics", f"{service} abnormal: {', '.join(sorted(metrics))} (generic symptom)", s["event"]["timestamp"])
    return {"timeline": step(s, "Collect evidence", "Checked logs, traces and metrics")}

def verify(s):
    available = sum([bool(s["anomalies"]), bool(s["data"]["logs"]), bool(s["data"]["traces"])])
    for h in s["hypotheses"]:
        good = sum(WEIGHT[e["source"]] for e in h["supporting"])
        bad = sum(WEIGHT[e["source"]] for e in h["contradicting"])
        h["score"] = round(100 * good / (good + bad + 0.5) * available / 3, 1)
        h["direct"] = len({e["source"] for e in h["supporting"]} - {"metrics"})
        h["verdict"] = "plausible" if h["direct"] and good > bad else "rejected"
    return {"timeline": step(s, "Self-verify", f"{sum(h['verdict']=='rejected' for h in s['hypotheses'])} rejected; {available}/3 sources available")}

def decide(s):
    ranked = sorted(s["hypotheses"], key=lambda h: -h["score"])
    top, second = ranked[0], ranked[1]
    if not s["data"]["logs"] and not s["data"]["traces"]:
        status = "INSUFFICIENT_EVIDENCE"
    elif top["verdict"] == "plausible" and top["score"] >= 60 and top["score"] - second["score"] >= 15:
        status, top["verdict"] = "DIAGNOSED", "selected"
    else:
        status = "INCONCLUSIVE"
    ok, e = status == "DIAGNOSED", s["event"]
    report = {"id": uuid.uuid4().hex[:10], "event_id": e["event_id"], "service": e["service"],
              "severity": e["severity"], "status": status,
              "root_cause": top["name"] if ok else None,
              "confidence": top["score"] if ok else 0.0,
              "explanation": (f"{top['name']} has direct evidence and leads the next candidate by {top['score']-second['score']:.1f} points." if ok
                              else "The evidence does not single out one cause, so none is named."),
              "next_steps": [CAUSES[h["name"]][2] for h in ranked[:1 if ok else 3]],
              "hypotheses": ranked, "created": datetime.now(timezone.utc).isoformat()}
    return {"report": report, "timeline": step(s, "Decide", status)}

def investigate(event, anomalies, scenario, data=None):
    g = StateGraph(State)
    nodes = [trigger, collect, generate_hypotheses, gather, verify, decide]
    last = START
    for f in nodes:
        g.add_node(f.__name__, f)
        g.add_edge(last, f.__name__)
        last = f.__name__
    g.add_edge(last, END)
    investigation_data = data if data is not None else build(scenario)
    out = g.compile().invoke({"event": event, "anomalies": anomalies, "data": investigation_data})
    report = {**out["report"], "timeline": out["timeline"], "scenario": scenario, "data_label": "DEMO DATA"}
    api_key = os.getenv("MICROSLEUTH_LLM_API_KEY")
    api_url = os.getenv("MICROSLEUTH_LLM_API_URL")
    if api_key and api_url:
        try:
            response = httpx.post(
                api_url,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": os.getenv("MICROSLEUTH_LLM_MODEL", "gpt-4o-mini"),
                    "messages": [
                        {"role": "system", "content": "Summarize root-cause evidence. Do not invent facts or override rule-based diagnosis."},
                        {"role": "user", "content": f"Event: {event}. Hypotheses: {out['report']['hypotheses']}"},
                    ],
                    "temperature": 0,
                },
                timeout=float(os.getenv("MICROSLEUTH_LLM_TIMEOUT", "10")),
            )
            response.raise_for_status()
            payload = response.json()
            report["llm_assessment"] = payload["choices"][0]["message"]["content"]
        except Exception as exc:
            report["llm_assessment"] = f"Optional LLM unavailable; rule-based fallback retained ({type(exc).__name__})."
    else:
        report["llm_assessment"] = "Rule-based fallback (no LLM API key configured)."
    return report
