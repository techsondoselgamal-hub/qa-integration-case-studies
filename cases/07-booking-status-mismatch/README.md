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

The mock supplier walks the flow rather than showing two status strings: a hold, its state, a retry of the same hold, a hold whose answer never arrived, and the reconciliation that resolves it.

| Item | Detail |
|---|---|
| Endpoints | `POST /hold`, `GET /holds/<booking_reference>`, `POST /reconcile` |
| Seeded defect | `DEF-005` |
| Tests | `tests/test_booking_status_scenario.py::test_a_hold_has_one_state_and_a_retry_keeps_it` and `::test_an_uncertain_hold_reconciles_to_one_state`, plus the single-call checks in `tests/test_booking_status.py` |
| What the mock does | A hold returns `Hold Offline`, a booking returns `Booked (Confirmed) Offline`, and an uncertain hold reconciles to `Hold Offline`. |
| What a correct service does | Maps each outcome to one state: Held, Confirmed, Failed or Uncertain. |

The scenario test walks these steps in order:

1. `POST /hold` the offer and read its state, which must be one of the four.
2. Retry the same hold with the same idempotency key, which must return the same hold rather than a second one.
3. `GET /holds/<booking_reference>` to read the stored state.
4. A hold whose response times out after the supplier accepted it must be stored as `Uncertain`, not assumed.
5. `POST /reconcile` resolves it against the supplier record to one state, with the same single hold left behind.

## Current Outcome

The case remains in progress. The active objective is to produce one safe and traceable platform state for each supplier outcome and to prevent duplicate action while reconciliation is unresolved.

## Skills Demonstrated

State-transition testing, supplier-to-platform reconciliation, recovery testing, duplicate prevention, transaction-risk analysis, and end-to-end workflow design.
