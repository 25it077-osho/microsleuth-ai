# Remediation API

All endpoints require the existing authentication dependency when authentication is enabled.

## Generate a recommendation

`POST /api/remediations/{investigation_id}/generate`

Returns a recommendation-only approval package. It returns 404 for an unknown investigation or for an investigation that is not diagnosed.

## List remediation packages

`GET /api/remediations`

Returns all persisted recommendation packages.

## Get a remediation package

`GET /api/remediations/{investigation_id}`

## Get an approval package

`GET /api/approval-packages/{investigation_id}`

The approval package contains diagnosis, recommended action, reason, alternatives, risks, expected impact, affected services/dependencies, severity, priority, prechecks, validation, expected results, rollback, recovery impact, evidence, confidence, and stop status.

## Record a human decision

`POST /api/approval-packages/{investigation_id}/decision`

JSON:

```json
{
  "decision": "APPROVED",
  "reviewer": "On-call incident owner",
  "comments": "Reviewed risk, validation, and rollback."
}
```

Allowed decisions: `APPROVED`, `REJECTED`, `CHANGES_REQUESTED`.

The endpoint records the decision in SQLite and updates the package decision status. It never executes remediation.
