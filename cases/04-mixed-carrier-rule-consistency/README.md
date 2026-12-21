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

## Supporting Synthetic Evidence

See [synthetic-pricing-response.xml](synthetic-pricing-response.xml) for a reduced privacy-safe example of the response fields used in the analysis.

## Skills Demonstrated

XML analysis, business-rule testing, requirement clarification, mixed-carrier pricing analysis, cross-stage consistency testing, and evidence-based decision making.
