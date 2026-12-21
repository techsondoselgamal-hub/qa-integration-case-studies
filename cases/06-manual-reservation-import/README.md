# Manual Reservation Import Rejected Despite Matching Configuration

> A reservation created under a known distribution profile was rejected even when a compatible profile was selected during manual import.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | Closed |
| Product area | Manual reservation import |
| Business risk | Valid external reservations cannot enter servicing, fulfillment, or reporting workflows |
| Evidence used | Creation profile, selected import profile, market context, import flow, and visible rejection |

## Incident

A reservation was created under a known distribution-system profile. During manual import, the matching profile was selected, but the platform rejected the reservation at the beginning of the flow.

The rejection also occurred through another related import context for the same operating market, so a simple wrong-profile explanation did not account for the behavior.

## My QA Contribution

- Recorded the profile used to create the reservation and the profile selected during import
- Compared multiple authorized import contexts within the same market
- Identified the exact point where the workflow stopped
- Documented the visible rejection and expected validation behavior
- Raised the requirement question defining which authorization, mapping, status, pricing, and duplicate checks must pass

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| A reservation using compatible creation and import profiles proceeds to validation. | The import was rejected despite the matching configuration. |
| A failed validation identifies the condition that was not met. | The visible error did not explain which rule blocked the import. |
| Equivalent authorized import contexts follow consistent rules. | More than one related import context rejected the same scenario. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| Matching creation and import profile | Positive | Import continues when the remaining validation rules pass. |
| Unauthorized profile | Negative | Import is rejected with a specific reason. |
| Equivalent authorized profile in the same market | Branch | Behavior follows the documented access rule. |
| Reservation already imported | Negative | Duplicate import is prevented safely. |
| Supplier price is no longer valid | Exception | A clear pricing or repricing outcome is returned. |
| Unsupported or incomplete reservation data | Edge | Validation identifies the unsupported field or state. |

## Outcome

The import issue was resolved, the affected matching-configuration workflow was retested successfully, and the case was closed.

## Skills Demonstrated

Configuration testing, workflow validation, requirement analysis, negative testing, duplicate prevention, defect reporting, and retesting.
