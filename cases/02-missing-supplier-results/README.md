# Missing Supplier Results Despite Confirmed Availability

> Supplier-side availability existed for valid criteria, but the affected provider's offers were missing from the platform while other provider results remained visible.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | Closed |
| Product area | Flight search and supplier integration |
| Business risk | Valid sellable inventory is hidden from users |
| Evidence used | Platform results, supplier-side availability, and an internal supplier-check error |

## Incident

For valid search criteria, the platform returned offers from two connected providers while the affected provider was absent. The same market and travel date had confirmed availability in the provider's own channel.

The internal supplier-checking option displayed an error instead of a successful usable-offer response. This established that the absence was abnormal, although the error did not identify whether the failure originated within the platform, during connectivity or request handling, at the supplier side, or while processing the response.

## My QA Contribution

- Reproduced the search using consistent market and travel criteria
- Compared the platform result set with supplier-side availability
- Reviewed the affected integration through the internal supplier-checking option
- Distinguished the incident from a legitimate zero-availability result
- Narrowed the investigation to the supplier integration path without assigning an unsupported cause

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| A provider expected to participate with valid availability contributes eligible offers. | Other provider offers appeared, while the affected provider was absent. |
| The internal supplier check completes successfully or identifies the failed stage. | It displayed an error that did not identify whether the failure was internal or supplier-side. |
| Equivalent supplier and platform searches produce explainable results. | Supplier-side availability existed, but the corresponding platform offers were missing. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| Provider enabled with confirmed supplier-side availability | Positive / Reproduction | Eligible offers appear with the other provider results. |
| Supplier channel has no availability | Zero-results control | Other results remain visible and the internal check records a valid empty result rather than an integration error. |
| Provider timeout or connection failure | Exception | Other results remain intact and diagnostics distinguish the failure from zero availability. |
| Response contains an offer missing mandatory data | Negative | The invalid offer is rejected according to validation rules without removing other valid offers. |
| Supported city or airport mapping variation | Edge | Valid results are not lost because of the supported code variation. |
| Provider intentionally disabled by configuration | Configuration | No request is sent and the intentional exclusion is traceable. |

## Outcome

After the fix, the affected provider appeared again in the platform results. Other provider results continued to appear without adverse impact, and the case was closed.

## Portfolio Reproduction

The mock supplier walks the comparison in order: what the provider's own channel shows, what the internal supplier check answers, what the platform search returns, and what happens when a provider is switched off on purpose.

| Item | Detail |
|---|---|
| Endpoints | `GET /supplier/availability`, `GET /supplier/check`, `GET /search`, `POST /config/providers` |
| Seeded defect | `DEF-001` |
| Tests | `tests/test_search_scenario.py::test_a_provider_with_availability_reaches_search` and `::test_a_disabled_provider_is_excluded_and_traceable`, plus the single-call checks in `tests/test_search.py` |
| What the mock does | The provider's offers never reach the multi-carrier search, and the supplier check answers with an error instead of offers. |
| What a correct service does | Returns every carrier with availability, and the check answers with the offers it found. |

The scenario test walks these steps in order:

1. `GET /supplier/availability` for the affected provider on the market and date, which shows it has availability.
2. `GET /supplier/check` for the same provider, which must answer with usable offers rather than an error.
3. `GET /search` for the same market and date, which must carry that provider's offers.
4. `POST /config/providers` switches the provider off, and the test checks the exclusion is visible in search and reported as disabled rather than as an error.
5. The provider is switched back on.

## Skills Demonstrated

Integration testing, supplier-to-platform comparison, diagnostic analysis, result-completeness testing, negative controls, retesting, and focused regression.
