# Baggage Allowance Mismatch Across Booking Stages

> The search UI showed two checked bags of 23 kg each, while later booking details and supplier evidence showed a 20 kg allowance.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | Closed |
| Product area | Search result, trip details, and booking confirmation |
| Business risk | Customers purchase based on an incorrect entitlement and may face unexpected airport charges |
| Evidence used | UI values across booking stages and supplier baggage response |

## Incident

The search result displayed `23 kg + 23 kg`, while a later booking stage displayed `20 kg`, matching the supplier evidence.

The discrepancy was not a formatting variation. Two pieces of 23 kg represent a piece-based entitlement, while 20 kg represents a weight-based entitlement; the two cannot be treated as equivalent.

## My QA Contribution

- Compared baggage values across search, details, and confirmation stages
- Validated the displayed allowance against supplier evidence
- Distinguished piece-based and weight-based baggage concepts
- Checked quantity, weight, unit, passenger, segment, supplier, fare, and brand applicability
- Identified the earlier display as a mapping or fallback issue requiring correction

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| Search, details, and confirmation show the same supplier entitlement. | Search showed `23 kg + 23 kg`; a later stage showed `20 kg`. |
| Piece and weight allowances are mapped separately. | The search UI showed an unrelated piece-based value. |
| Passenger and segment applicability are preserved. | The UI alone did not explain the source of the inconsistent allowance. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| One weight-based checked allowance | Positive | The correct weight and unit appear at every stage. |
| Two piece-based checked bags | Positive | Quantity and per-piece limit are displayed accurately. |
| No checked baggage included | Negative | The UI clearly shows that no checked bag is included. |
| Different allowance by segment | Edge | Each segment displays its applicable entitlement. |
| Different allowance by passenger type | Edge | Adult, child, and infant mappings remain separate. |
| Missing or malformed baggage field | Exception | A safe unknown state appears instead of a fabricated default. |

## Outcome

The baggage discrepancy was resolved, the affected journey was retested against supplier evidence, consistent allowance behavior was restored, and the case was closed.

## Supporting Synthetic Evidence

See [synthetic-baggage-response.json](synthetic-baggage-response.json) for a reduced privacy-safe response example.

## Skills Demonstrated

JSON response analysis, field mapping, cross-stage consistency testing, boundary and edge coverage, entitlement validation, and regression testing.
