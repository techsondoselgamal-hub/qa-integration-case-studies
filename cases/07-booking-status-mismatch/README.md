# Booking Status Mismatch After Supplier Execution

> Booking attempts produced ambiguous offline platform states even when the visible outcome included a confirmed supplier-side result.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | In Progress |
| Product area | Hold, immediate booking, and status reconciliation |
| Business risk | Duplicate action, missed servicing, incorrect operational decisions, and possible financial exposure |
| Evidence used | Requested action, error note, platform status, and available booking or confirmation references |

## Incident

The resulting platform state varied by requested action:

- A hold attempt could return `Hold Offline`.
- An immediate booking attempt could return `Booked (Confirmed) Offline`.

The second state is especially risky because `Confirmed` and `Offline` communicate different operational meanings. A user may retry an action that already succeeded externally or treat a valid booking as unavailable for servicing.

## My QA Contribution

- Separated hold and immediate-booking scenarios instead of grouping them under one error
- Compared the requested action, supplier outcome, platform status, and available confirmation evidence
- Identified unsafe retry and duplicate-booking risks
- Defined the required state model for failed, held, confirmed, uncertain, and recovery scenarios
- Prepared confirmation and regression coverage for the active investigation

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| Supplier and platform states are reconciled before a final outcome is shown. | The platform returned an offline state after execution handling. |
| A confirmed supplier booking has one unambiguous platform status. | One state combined confirmed and offline indicators. |
| An uncertain response blocks unsafe retry until reconciliation completes. | The visible outcome did not establish whether retry was safe. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| Successful hold | Positive | Supplier and platform both show a held state. |
| Successful immediate booking | Positive | One confirmed booking is visible. |
| Supplier rejects before creation | Negative | A clear failure appears with no active record or deduction. |
| Supplier succeeds but response times out | Edge | State is reconciled before retry is enabled. |
| Platform persistence fails after supplier success | Recovery | The booking is recovered without duplication. |
| User retries an uncertain transaction | Negative | Duplicate booking and duplicate deduction are prevented. |

## Portfolio Reproduction

Both ambiguous states are reproduced in the mock supplier, so the difference between them can be seen without touching a production record.

| Item | Detail |
|---|---|
| Endpoints | `POST /hold` and `POST /book` |
| Seeded defect | `DEF-005` |
| Tests | `tests/test_booking_status.py::test_hold_returns_one_unambiguous_state` and `::test_booking_returns_one_unambiguous_state` |
| What the mock does | A hold returns `Hold Offline` and an immediate booking returns `Booked (Confirmed) Offline`. |
| What a correct service does | Maps each supplier outcome to one state: Held, Confirmed or Failed, with no combined indicator. |

### What would close this case

A documented state model covering failed, held, confirmed, uncertain and recovered outcomes, and confirmation that no visible state combines a final and a non-final indicator.

## Current Outcome

The case remains in progress. The active objective is to produce one safe and traceable platform state for each supplier outcome and to prevent duplicate action while reconciliation is unresolved.

## Skills Demonstrated

State-transition testing, supplier-to-platform reconciliation, recovery testing, duplicate prevention, transaction-risk analysis, and end-to-end workflow design.
