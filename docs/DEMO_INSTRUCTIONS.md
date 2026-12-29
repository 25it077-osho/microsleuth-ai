# Level 1 + Level 2 demo

1. Start FastAPI and Streamlit.
2. Open the dashboard and select **Investigation Center**.
3. Select **Run demo investigation**.
4. The API runs anomaly detection, evidence collection, hypothesis verification, diagnosis, remediation recommendation, risk assessment, and approval package generation.
5. Review the returned status:
   - Diagnosis: `DIAGNOSED`
   - Remediation: `PENDING_HUMAN_APPROVAL`
   - Execution: `NOT_EXECUTED`
6. Open **Remediation Center**, **Approval Package**, **Risk Assessment**, **Validation Plan**, **Rollback Plan**, and **Human Approval Gate**.
7. Use **Review Approval Package** to inspect the complete package.
8. Use **Approve Recommendation**, **Reject Recommendation**, or **Request Changes** to record a decision in SQLite.
9. Confirm the decision status changed, but execution status remained `NOT_EXECUTED`.

The demo uses simulated telemetry. It never changes monitored systems.
