# Mixed-Carrier Rule Inconsistency Across Booking Stages

> The same through-fare itinerary used one carrier for a commercial rule at hold and another carrier when the rule was recalculated during execution.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | Closed |
| Product area | Pricing rules across search, hold, and execution |
| Business risk | The same offer can receive a different discount across booking stages |
| Evidence used | Supplier XML, segment and fare references, plating carrier, private-fare indicators, brand data, and applied-rule output |

## Incident

The mixed-carrier itinerary contained two segments, two carriers, one supplier total, and one shared fare reference. The supplier response identified Carrier B as the plating carrier and associated the fare brand with Carrier B.

At hold, the rule engine selected Carrier B and applied its discount. During execution, the calculation selected Carrier A instead.

The defect was not simply that one airline was necessarily correct. The core problem was that the carrier-selection basis changed for the same offer without a documented change to the fare structure or business rule.

## My QA Contribution

- Compared rule behavior at hold and execution for the same selected itinerary
- Traced both segments to one shared fare reference in the supplier XML
- Verified the plating carrier, brand carrier, negotiated-fare indicator, and private-fare classification
- Distinguished `AirlinePrivateFare` as a fare classification rather than proof of fare ownership
- Raised the requirement for an explicit carrier-selection policy and deterministic fallback

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| The same carrier-selection rule is used for one itinerary-level commercial calculation. | Hold used Carrier B, while execution recalculated using Carrier A. |
| Repricing is explicit when relevant fare inputs change. | The carrier basis changed without a confirmed change to the offer structure. |
| Mixed-carrier through fares follow a documented and deterministic policy. | The available evidence did not identify an explicit fare-owning carrier or carrier-precedence rule. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| Single-carrier itinerary | Positive | The same carrier basis is used at every stage. |
| Mixed carriers with one through fare | Core | The documented itinerary-level policy is applied consistently. |
| Separate fares per segment | Branch | Each fare follows the defined segment or fare-owner rule. |
| Marketing and operating carriers differ | Edge | Carrier precedence follows an explicit rule. |
| Fare-owner field is unavailable | Negative | A deterministic fallback is applied and traceable. |
| Repricing changes the fare structure | Exception | The change is visible and the rule is recalculated from the new evidence. |

## Outcome

The inconsistency was resolved, the mixed-carrier flow was retested across the affected booking stages, and the case was closed. The portfolio records the verified consistency objective without presenting an unsupported airline as the universal business-rule owner.

## Portfolio Reproduction

The mock supplier walks the rule across the booking stages rather than serving a payload: the mixed itinerary is searched, held, and booked, and the rule each stage applied is read back and compared. The fallback is exercised too, for the case where the fare owner field is unavailable.

| Item | Detail |
|---|---|
| Endpoints | `GET /search`, `POST /hold`, `POST /book`, `GET /offers/<offer_id>/rule` |
| Seeded defect | `DEF-007` |
| Test | `tests/test_mixed_carrier_scenario.py::test_the_same_rule_applies_at_hold_and_at_execution` and `::test_a_missing_fare_owner_falls_back_deterministically` |
| What the mock does | The hold applies Carrier B's discount, the plating carrier, and execution recalculates with Carrier A, so the carrier, the discount and the total all move between stages. |
| What a correct service does | Uses one carrier-selection rule for the same itinerary at every stage, and names the fallback when the fare owner is missing. |

The scenario test walks these steps in order:

1. `GET /search` for the mixed-carrier market and find the two-segment itinerary.
2. `POST /hold` it and read the rule the hold applied: carrier, basis, discount, total.
3. `POST /book` the same itinerary and read the rule execution applied.
4. Compare the two: the carrier must be the same, so the discount and the total must be the same.
5. `GET /offers/<offer_id>/rule?fareOwner=missing` twice, to show the fallback is named and deterministic.

## Supporting Synthetic Evidence

See [synthetic-pricing-response.xml](synthetic-pricing-response.xml) for a reduced privacy-safe example of the response fields used in the analysis.

## Skills Demonstrated

XML analysis, business-rule testing, requirement clarification, mixed-carrier pricing analysis, cross-stage consistency testing, and evidence-based decision making.
