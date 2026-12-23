# Duplicate Agency-Wallet Deduction

> A booking amount was deducted more than once, creating an immediate financial discrepancy and a wider transaction-integrity risk.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | Closed |
| Product area | Booking payment and agency wallet |
| Business risk | Direct financial loss, reconciliation effort, and unsafe retries |
| Evidence used | Agency statement report, booking data, wallet debits, and operational correction record |

## Incident

The agency statement showed that one booking amount had been deducted more than once. The duplicated balance impact was confirmed and the affected amount was returned operationally.

The refund corrected the balance but it did not explain the second debit, so the investigation continued until the cause was found: the booking confirmation was read twice on the database side, and one booking produced two deductions from the agency wallet. Engineering corrected the duplicate read. The statement has shown a single deduction per booking since, and the case was closed after that scenario was retested.

## My QA Contribution

- Used the statement report to verify that the financial impact was duplicated
- Supported the operational correction with evidence linking the duplicated deduction to the booking
- Treated the refund as recovery, not as the fix, and kept the investigation on the second debit
- Traced the booking reference across the booking record, both wallet debits and the supplier confirmation
- Located the step where the confirmation was consumed twice, which identified the duplicate read as the cause
- Retested the same scenario after the correction and confirmed a single deduction

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| One successful booking creates one authorized wallet deduction. | The booking amount was deducted more than once. |
| Reading a booking confirmation twice does not create a second debit. | The confirmation was read twice on the database side, so one booking produced two deductions. |
| Booking, ticket, and wallet records reconcile through traceable references. | The booking reference reconciled the statement, both debits and the confirmation, which is how the duplicate read was found. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| One successful booking | Positive | One booking and one wallet debit are recorded. |
| Double-click or repeated submission | Negative | Only one financial transaction is accepted. |
| Timeout after supplier success | Edge | Retry returns the existing result without another debit. |
| Supplier failure before confirmation | Recovery | No final debit remains. |
| Processing interruption or restart | Recovery | Transaction state is recovered and reconciled once. |
| Manual wallet correction | Audit | The correction remains linked to the original duplicate debit. |

## Portfolio Reproduction

The mock supplier walks the incident as a flow rather than a single call: a booking is created, the receiving side reads the supplier confirmation twice, the wallet and the statement are read the way the agency reads them, the booking is retried with the same idempotency key, and a timeout that landed after the booking had already succeeded is recovered.

| Item | Detail |
|---|---|
| Endpoints | `POST /book`, `POST /confirmations`, `GET /wallet/<agency_id>`, `GET /statements/<agency_id>` |
| Seeded defect | `DEF-006` |
| Tests | `tests/test_wallet_scenario.py::test_one_booking_survives_the_confirmation_flow` and `::test_timeout_after_success_recovers_without_a_second_debit`, plus the single-call checks in `tests/test_wallet_idempotency.py` |
| What the mock does | Every read of the same confirmation writes another wallet debit, and a repeated booking request books and debits again. |
| What a correct service does | Processes each confirmation once, returns the first booking for a repeated request, and leaves one debit per booking. |

The scenario test walks these steps in order:

1. `POST /book` creates the booking and returns a supplier confirmation.
2. `POST /confirmations` reads that confirmation.
3. `POST /confirmations` reads the same confirmation again, as the receiving side did in the incident.
4. `GET /wallet/<agency_id>` must still show one debit.
5. `GET /statements/<agency_id>` must show one line for that booking, with no duplicate flag.
6. `POST /book` with the same idempotency key returns the first booking and does not debit again.
7. A booking whose response times out after the supplier accepted it is recovered by the same retry, with one debit and one statement line.

It is a stand-in for the duplicate read rather than a copy of the production path, and the control it exercises is the one the incident needed: one debit per booking reference.

### What closed this case

A confirmed cause, a preventive change to the duplicate confirmation read, and a reconciliation check showing one debit per booking reference across retries and process restarts. The statement showed a single deduction after the correction.

## Current Outcome

The duplicated balance impact was confirmed and corrected. Engineering fixed the duplicate confirmation read, the statement has shown a single deduction since, and the case was closed after the scenario was retested.

## Skills Demonstrated

Financial-impact validation, transaction-state analysis, idempotency testing, recovery testing, reconciliation, risk assessment, and audit-trail review.
