# Duplicate Agency-Wallet Deduction

> A booking amount was deducted more than once, creating an immediate financial discrepancy and a wider transaction-integrity risk.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | In Progress |
| Product area | Booking payment and agency wallet |
| Business risk | Direct financial loss, reconciliation effort, and unsafe retries |
| Evidence used | Agency statement report, booking data, wallet debits, and operational correction record |

## Incident

The agency statement showed that one booking amount had been deducted more than once. The duplicated balance impact was confirmed and the affected amount was returned operationally.

The financial correction resolved the immediate balance issue, but the technical investigation remains active because a wallet return alone does not prove that the duplicate path has been prevented.

## My QA Contribution

- Used the statement report to verify that the financial impact was duplicated
- Supported the operational correction with evidence linking the duplicated deduction to the booking
- Separated immediate customer recovery from technical root-cause investigation
- Identified the records required to trace booking, wallet, fulfillment, retry, and offline-processing states
- Defined duplicate-prevention and reconciliation coverage for the active investigation

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| One successful booking creates one authorized wallet deduction. | The booking amount was deducted more than once. |
| Retrying an uncertain transaction does not create another debit. | The financial record alone could not confirm the duplicate-prevention path. |
| Booking, ticket, and wallet records reconcile through traceable references. | Additional technical investigation was required to identify the duplicate source. |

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

The duplicate path is reproduced in the mock supplier with an idempotency key, which is the control a booking-to-wallet handoff needs and the one this case is about.

| Item | Detail |
|---|---|
| Endpoint | `POST /book` |
| Seeded defect | `DEF-006` |
| Test | `tests/test_wallet_idempotency.py::test_repeated_booking_request_debits_the_wallet_once` |
| What the mock does | The same request sent twice with the same idempotency key creates two bookings and two wallet debits. |
| What a correct service does | Returns the first booking and creates no second debit. |

The wallet ledger is exposed at `GET /wallet/<agency_id>` and the debits attached to a booking at `GET /bookings/<booking_reference>`, which is the same reconciliation view the incident needed.

### What would close this case

A confirmed duplicate path, a preventive change on the booking-to-wallet handoff, and a reconciliation check showing one debit per booking reference across retries and process restarts.

## Current Outcome

The duplicated balance impact was confirmed and corrected. The technical investigation, preventive fix, and final recurrence validation remain in progress.

## Skills Demonstrated

Financial-impact validation, transaction-state analysis, idempotency testing, recovery testing, reconciliation, risk assessment, and audit-trail review.
