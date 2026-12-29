"""Rule-based remediation recommendation generation.

This module creates recommendation-only approval packages. It has no execution,
deployment, database mutation, shell, or infrastructure-change capability.
"""

from datetime import datetime, timezone


CAUSE_REMEDIATIONS = {
    "Database connectivity problem": {
        "action": "Apply a controlled database connection pool increase for payment-service after confirming database capacity and active transaction health.",
        "reason": "The diagnosis is supported by database connection pool exhaustion evidence. A bounded pool increase can restore acquisition capacity without changing database data.",
        "alternatives": [
            "Terminate or optimize identified long-running database transactions.",
            "Restart payment-service to clear stale connections.",
            "Route payment traffic to a standby payment-service capacity pool.",
        ],
        "risks": [
            "A larger pool can overload the database if capacity is insufficient.",
            "Restarting or terminating transactions can interrupt in-flight payment work.",
            "A pool change can mask a transaction leak instead of correcting it.",
        ],
        "impact": "Payment API latency and error rate should recover as connection acquisition wait time falls. Database CPU and active connection count may rise.",
        "affected": ["payment-service", "database"],
        "dependencies": ["database connection pool", "database capacity", "payment-service connection configuration"],
        "prechecks": [
            "Confirm database CPU, memory, I/O, active sessions, and max_connections capacity.",
            "Confirm payment-service pool utilization, acquisition wait time, and active/idle connection counts.",
            "Identify long-running transactions and verify no destructive database action is required.",
            "Confirm the approved pool target and rollback target with the service owner.",
        ],
        "validation": [
            "Observe payment-service connection acquisition wait time for 15 minutes.",
            "Compare payment API latency and error rate against the incident baseline.",
            "Verify database active connections remain below the approved safety ceiling.",
            "Check payment success and timeout rates during the validation window.",
        ],
        "expected": [
            "Pool acquisition wait time decreases.",
            "Payment API p95 latency returns toward baseline.",
            "Payment error rate decreases without database saturation.",
            "No sustained increase in database CPU, I/O, or active sessions.",
        ],
        "rollback_considerations": "Rollback if database saturation, elevated database CPU/I/O, payment errors, or connection acquisition failures increase.",
        "rollback": [
            "Stop the validation window and notify the incident commander.",
            "Restore the previous approved connection pool target.",
            "Verify payment-service reconnects and acquisition wait time stabilizes.",
            "Monitor payment latency, error rate, database CPU/I/O, and active sessions.",
            "Escalate if rollback does not restore the prior stable state.",
        ],
        "recovery": "Estimated recovery impact: 10-30 minutes to observe improvement, with 15-30 minutes of validation. Actual recovery depends on database capacity and transaction behavior.",
    },
    "Payment gateway connection failure": {
        "action": "Enable bounded retries and fail over payment gateway traffic to the approved secondary region only after gateway health and credential checks.",
        "reason": "Gateway timeout evidence supports upstream gateway connectivity failure. Bounded retry plus a controlled regional failover reduces dependency exposure without changing payment data.",
        "alternatives": [
            "Increase gateway timeout only.",
            "Disable retries and queue payment requests for later processing.",
            "Route all traffic to the secondary gateway region.",
        ],
        "risks": [
            "Retries can amplify gateway load and duplicate upstream work.",
            "Regional failover can change gateway routing, latency, or settlement behavior.",
            "Secondary region capacity may be insufficient for full traffic.",
        ],
        "impact": "Payment API latency and errors should decrease if the secondary gateway region is healthy. Payment routing behavior may change temporarily.",
        "affected": ["payment-service", "payment-gateway", "api-gateway"],
        "dependencies": ["payment gateway health", "secondary region capacity", "gateway credentials", "API gateway routing"],
        "prechecks": [
            "Confirm primary gateway timeout/error evidence and current region health.",
            "Confirm secondary region capacity, credentials, settlement behavior, and routing readiness.",
            "Confirm bounded retry count, timeout, and idempotency controls with the payment owner.",
            "Confirm traffic percentage and rollback trigger.",
        ],
        "validation": [
            "Observe primary and secondary gateway error rates during a limited traffic window.",
            "Compare payment API p95 latency and error rate against the incident baseline.",
            "Verify gateway request IDs and idempotency behavior.",
            "Confirm payment success and settlement records remain consistent.",
        ],
        "expected": [
            "Gateway timeout errors decrease.",
            "Payment API p95 latency returns toward baseline.",
            "Payment success rate improves without duplicate settlements.",
            "Secondary region remains below approved capacity ceiling.",
        ],
        "rollback_considerations": "Rollback if duplicate payment attempts, settlement inconsistencies, secondary region saturation, or increased payment errors occur.",
        "rollback": [
            "Stop additional traffic shift and notify the incident commander.",
            "Restore the previous approved gateway routing and retry settings.",
            "Verify primary/secondary gateway health and payment request idempotency.",
            "Monitor payment latency, error rate, success rate, and settlement consistency.",
            "Escalate for any duplicate or inconsistent settlement.",
        ],
        "recovery": "Estimated recovery impact: 5-20 minutes to observe improvement, with 15-30 minutes of validation. Actual recovery depends on gateway region health and routing propagation.",
    },
}


def _generic(root_cause):
    return {
        "action": f"Apply a controlled, owner-approved diagnostic remediation for '{root_cause}' after confirming the affected service and dependency health.",
        "reason": "The diagnosed cause has evidence, but no cause-specific safe action is configured. A controlled owner-approved action is safer than an automatic change.",
        "alternatives": [
            "Continue observation with enhanced metrics, logs, and traces.",
            "Rollback the most recent change affecting the diagnosed service.",
            "Scale or isolate the affected service only with explicit owner approval.",
        ],
        "risks": [
            "A generic action may not address the exact cause.",
            "A change without cause-specific validation can create new incidents.",
            "Service scaling or rollback can affect in-flight work.",
        ],
        "impact": "Expected impact is dependent on the diagnosed service and must be confirmed by the incident owner before any approved change.",
        "affected": ["diagnosed service"],
        "dependencies": ["diagnosed service dependency"],
        "prechecks": [
            "Confirm the root-cause evidence and affected service owner.",
            "Confirm current capacity, health, recent changes, and rollback target.",
            "Define a limited change scope and explicit stop criteria.",
        ],
        "validation": [
            "Compare affected service latency, error rate, and saturation to the incident baseline.",
            "Verify downstream dependency health.",
            "Confirm no new errors or capacity saturation appear.",
        ],
        "expected": [
            "Affected service symptoms move toward baseline.",
            "No new downstream errors appear.",
            "No capacity or dependency safety ceiling is exceeded.",
        ],
        "rollback_considerations": "Rollback immediately if the change increases errors, latency, saturation, or downstream failures.",
        "rollback": [
            "Stop the approved change.",
            "Restore the prior approved configuration or recent change.",
            "Verify affected service and dependency health.",
            "Monitor latency, errors, saturation, and downstream behavior.",
        ],
        "recovery": "Estimated recovery impact is not configured for this cause. The incident owner must define a recovery window before approval.",
    }


def build_remediation(report):
    root_cause = report.get("root_cause")
    if report.get("status") != "DIAGNOSED" or not root_cause:
        raise ValueError("Remediation recommendations require a DIAGNOSED incident")
    source = CAUSE_REMEDIATIONS.get(root_cause, _generic(root_cause))
    selected = next((h for h in report.get("hypotheses", []) if h.get("verdict") == "selected"), None)
    evidence = []
    if selected:
        for kind in ("supporting", "contradicting"):
            for item in selected.get(kind, []):
                evidence.append({
                    "kind": kind,
                    "source": item.get("source"),
                    "detail": item.get("detail"),
                    "timestamp": item.get("timestamp"),
                })
    severity = report.get("severity", "MEDIUM")
    priority = {"CRITICAL": "P0", "HIGH": "P1", "MEDIUM": "P2", "LOW": "P3"}.get(severity, "P2")
    return {
        "investigation_id": report["id"],
        "event_id": report["event_id"],
        "service": report["service"],
        "root_cause": root_cause,
        "status": "PENDING_HUMAN_APPROVAL",
        "decision_status": "PENDING_HUMAN_APPROVAL",
        "execution_status": "NOT_EXECUTED",
        "recommendation_only": True,
        "approval_required": True,
        "recommended_action": source["action"],
        "reason": source["reason"],
        "alternative_options": source["alternatives"],
        "risk_assessment": source["risks"],
        "expected_system_impact": source["impact"],
        "affected_services": source["affected"],
        "affected_dependencies": source["dependencies"],
        "severity": severity,
        "priority": priority,
        "pre_remediation_checks": source["prechecks"],
        "validation_steps": source["validation"],
        "expected_validation_results": source["expected"],
        "rollback_considerations": source["rollback_considerations"],
        "rollback_procedure": source["rollback"],
        "estimated_recovery_impact": source["recovery"],
        "supporting_evidence": evidence,
        "confidence": report.get("confidence", 0.0),
        "human_decision": None,
        "reviewer": None,
        "comments": None,
        "created": datetime.now(timezone.utc).isoformat(),
        "stop_message": "STOPPED AT HUMAN APPROVAL GATE. This package is a recommendation only. No remediation has been executed.",
    }
