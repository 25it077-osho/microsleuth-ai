# Approval package example

```json
{
  "investigation_id": "demo-db-pool",
  "service": "payment-service",
  "root_cause": "Database connectivity problem",
  "status": "PENDING_HUMAN_APPROVAL",
  "execution_status": "NOT_EXECUTED",
  "recommendation_only": true,
  "recommended_action": "Apply a controlled database connection pool increase for payment-service after confirming database capacity and active transaction health.",
  "reason": "Database connection pool exhaustion evidence supports the diagnosis.",
  "alternative_options": ["Terminate or optimize long-running transactions.", "Restart payment-service.", "Route traffic to a standby capacity pool."],
  "risk_assessment": ["A larger pool can overload the database.", "Restarting or terminating transactions can interrupt in-flight work."],
  "expected_system_impact": "Payment latency and errors should recover as acquisition wait time falls.",
  "affected_services": ["payment-service", "database"],
  "severity": "CRITICAL",
  "priority": "P0",
  "pre_remediation_checks": ["Confirm database capacity.", "Confirm pool utilization.", "Identify long-running transactions.", "Confirm rollback target."],
  "validation_steps": ["Observe acquisition wait time.", "Compare payment latency and errors.", "Check database safety ceiling."],
  "expected_validation_results": ["Wait time decreases.", "Payment latency returns toward baseline.", "Database saturation does not increase."],
  "rollback_considerations": "Rollback if database saturation or payment errors increase.",
  "rollback_procedure": ["Stop validation.", "Restore previous pool target.", "Verify reconnect.", "Monitor payment and database health."],
  "estimated_recovery_impact": "10-30 minutes to observe improvement, with 15-30 minutes of validation.",
  "confidence": 82.0,
  "stop_message": "STOPPED AT HUMAN APPROVAL GATE. This package is a recommendation only. No remediation has been executed."
}
```
