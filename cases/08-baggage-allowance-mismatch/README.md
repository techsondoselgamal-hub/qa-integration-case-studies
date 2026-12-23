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

## Portfolio Reproduction

The mock supplier walks the case across the stages where the allowance is shown: search, then the booking that follows, then the supplier's own record. The booking stage and the supplier agree; the search stage is where the defect shows.

| Item | Detail |
|---|---|
| Endpoints | `GET /search`, `POST /book`, `GET /bookings/<booking_reference>`, `GET /offers/<offer_id>/baggage` |
| Seeded defect | `DEF-003` |
| Test | `tests/test_baggage_scenario.py::test_allowance_holds_from_search_through_booking`, plus the single-call checks in `tests/test_baggage.py` |
| What the mock does | Search advertises two checked bags of 23 kg each while the supplier, and the booking that follows, allow 20 kg. |
| What a correct service does | Shows the same allowance at search, at booking and at the supplier. |

The scenario test walks these steps in order:

1. `GET /search` and read the allowance the customer sees first.
2. `POST /book` the offer and read the allowance the booking carries.
3. `GET /offers/<offer_id>/baggage` for the supplier's own measurement.
4. Check the booking stage agrees with the supplier, in value, unit and basis.
5. Check the booking record carries the same allowance.
6. Check the search stage agrees with them, which is where the mismatch appears.

## Supporting Synthetic Evidence

See [synthetic-baggage-response.json](synthetic-baggage-response.json) for a reduced privacy-safe response example.

## Skills Demonstrated

JSON response analysis, field mapping, cross-stage consistency testing, boundary and edge coverage, entitlement validation, and regression testing.
