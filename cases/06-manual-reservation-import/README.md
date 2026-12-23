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

## Portfolio Reproduction

The mock supplier walks the import rather than rejecting it blindly: a reservation is created under a profile, imported through the first authorised context, offered again through the second, and then tested against the checks that should refuse a wrong context and a mismatched profile.

| Item | Detail |
|---|---|
| Endpoints | `POST /reservations`, `POST /import` |
| Seeded defect | `DEF-009` |
| Test | `tests/test_import_scenario.py::test_a_reservation_imports_and_the_checks_still_refuse_the_wrong_cases` |
| What the mock does | The import rejects the reservation at the start, before the authorisation, mapping, status, pricing or duplicate checks run, in every context. |
| What a correct service does | Runs the checks in order, imports when they pass, and names the check that failed when one does not. |

The scenario test walks these steps in order:

1. `POST /reservations` under the known profile.
2. `POST /import` through the first authorised context, and read the five checks.
3. `POST /import` the same reservation through the second authorised context, which is a duplicate rather than a rejection.
4. `POST /import` through a context the profile is not authorised for, which is refused by the authorisation check.
5. `POST /import` a reservation created under another profile, which is refused by the mapping check.

## Skills Demonstrated

Configuration testing, workflow validation, requirement analysis, negative testing, duplicate prevention, defect reporting, and retesting.
