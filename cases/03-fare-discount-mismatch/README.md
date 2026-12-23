# Fare Discount Transparency Mismatch

> A price difference was linked to a carrier or channel-specific discount in integration evidence, while the fare card did not clearly explain the displayed amount.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | Closed |
| Product area | Search pricing and rule-engine output |
| Business risk | Incorrect price interpretation, weak auditability, and possible stage-to-stage inconsistency |
| Evidence used | Fare components, applied-discount evidence, supplier or distribution-channel comparison, and UI fare card |

## Incident

The platform amount differed from a reference distribution-channel amount. Internal pricing evidence included a discount value, but the visible fare card did not expose enough detail to reconcile the difference.

The investigation needed to separate a genuine calculation defect from a correct commercial calculation that was not transparent to the user.

## My QA Contribution

- Compared the platform amount with the available external pricing reference
- Broke the total into base fare, taxes, markup, discount, currency, and rounding components
- Reviewed rule conditions such as carrier, market, point of sale, route, dates, cabin, booking class, and rule status
- Checked whether the same selected offer remained commercially consistent across booking stages
- Avoided identifying a faulty component until the price evidence supported it

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| The displayed total can be reconciled from its fare components and applicable rules. | A price difference existed, while the fare card did not explain the discount component. |
| Applied pricing rules are traceable to their eligibility conditions. | Internal evidence contained a discount value, but its visible presentation was incomplete. |
| The selected offer remains consistent across later pricing stages or clearly reprices. | The incident required stage-to-stage validation to confirm the commercial calculation. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| Eligible carrier and active discount rule | Positive | The discount is applied once and the total reconciles. |
| Same offer with no eligible discount rule | Negative | No discount is applied. |
| Rejected or inactive rule | State | The rule has no pricing effect. |
| Two overlapping eligible rules | Edge | Combination or precedence follows the defined policy. |
| Currency conversion and fractional values | Boundary | Rounding remains consistent across calculation and display. |
| Search, details, hold, and booking | End to end | The commercial total remains consistent or repricing is explicit. |

## Outcome

The pricing issue was resolved, the affected behavior was retested, and the case was closed. The public case focuses on the QA reconciliation method and confirmed user-facing behavior rather than internal implementation details.

## Portfolio Reproduction

The mock supplier walks the reconciliation in order: the reference amount from another channel, the fare card, the rule that produced the discount, and the same offer at hold and at booking.

| Item | Detail |
|---|---|
| Endpoints | `GET /channels/<channel_id>/price`, `GET /offers/<offer_id>/fare-rules`, `GET /offers/<offer_id>/rules`, `POST /hold`, `POST /book` |
| Seeded defect | `DEF-002` |
| Tests | `tests/test_fare_scenario.py::test_the_total_reconciles_from_the_card_to_the_booking`, plus the single-call checks in `tests/test_fare_rules.py` |
| What the mock does | The discount sits inside the total but is reported as zero in the breakdown, so the parts add up to 980 while the total is 920. |
| What a correct service does | Reports the discount it applied, so the parts add up to the total and match the reference channel. |

The scenario test walks these steps in order:

1. `GET /channels/GDS-X/price` for the same offer, which is the reference amount from another distribution channel.
2. `GET /offers/<offer_id>/fare-rules` for the fare card the customer sees.
3. Add the parts up, discount subtracted, and compare with the total.
4. Compare the total with the reference amount.
5. `GET /offers/<offer_id>/rules` for an eligible booking class and an ineligible one, to show the discount is traceable to its conditions.
6. `POST /hold` and `POST /book` the same offer, and check the total holds across the stages.

## Skills Demonstrated

Price reconciliation, business-rule testing, boundary analysis, UI and integration comparison, end-to-end validation, and defect risk assessment.
