# Recurring Gateway Failures Across Critical User Journeys

> Repeated gateway and generic system failures disrupted login, search, and booking for multiple partner accounts.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | In Progress |
| Product area | Authentication, search, and booking |
| Business risk | Service unavailability, lost bookings, and interrupted user journeys |
| Evidence used | Repeated incidents across accounts, routes, actions, and times; generic errors; `502 Bad Gateway`; host-unavailable response |

## Incident

Temporary connection failures can occur in distributed systems, but this incident became abnormal because it recurred frequently over approximately three days and affected a large proportion of partner accounts.

The impact was not limited to one search or one user. Failures appeared during login, search, and booking using different accounts, routes, and time windows.

## My QA Contribution

- Collected examples across multiple accounts, routes, times, and affected actions
- Distinguished a recurring service-level pattern from an isolated invalid request
- Documented the impact on both read-oriented and transaction-oriented workflows
- Reported the visible errors without assuming that different messages had the same technical cause
- Defined the retest and regression areas required after a fix is delivered

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| Login, search, and booking remain available under normal operating conditions. | Users repeatedly received gateway or generic system errors. |
| A temporary failure is handled without losing the user's criteria or transaction context. | Users could be forced to retry without a confirmed preserved state. |
| Failures provide consistent and traceable diagnostic information. | Different visible errors appeared across affected journeys. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| Valid login under normal service conditions | Positive | Authentication completes successfully. |
| Valid searches across different accounts and routes | Reliability | Results return without recurring gateway failures. |
| Booking after a successful search | End to end | The transaction completes once with a clear final state. |
| Dependency timeout during search | Exception | A controlled error is shown and search criteria are preserved. |
| Retry after an uncertain booking response | Recovery | The retry does not create a duplicate booking or deduction. |
| Session expiry during an action | Edge | The user is redirected safely without leaving a partial transaction. |

## Portfolio Reproduction

The failure pattern is reproduced in the mock supplier, so the behaviour can be checked without any production access.

| Item | Detail |
|---|---|
| Endpoint | `POST /ticket` |
| Seeded defect | `DEF-004` |
| Test | `tests/test_issuance.py::test_first_ticket_attempt_is_not_a_gateway_error` |
| What the mock does | The first two ticket attempts for a booking return a generic `502 Bad Gateway` body, then the third succeeds. |
| What a correct service does | Issues a ticket, or returns a specific and traceable error, on the first attempt. |

The test is marked as an expected failure, so the suite stays green while the defect is seeded. Removing the marker and setting the defect to disabled in `mock_supplier/defects.py` is the same change a fix would require.

### What would close this case

A confirmed cause for the recurring failures on the shared dependency, a fix in place, and a retest across the journeys above showing one clean pass with no repeat inside the observed window.

## Current Outcome

The incident remains in progress. The confirmed portfolio evidence establishes recurrence, breadth, and business impact; a final cause, fix, and retest outcome will only be added after the active case is resolved.

## Skills Demonstrated

Reliability testing, incident pattern analysis, risk assessment, cross-flow regression design, defect reporting, and evidence-based escalation.
