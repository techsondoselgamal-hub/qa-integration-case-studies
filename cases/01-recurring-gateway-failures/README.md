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

The mock supplier walks the incident as three days of partner journeys rather than one failing call: four partner accounts log in, search two routes and book, with a retry after every gateway error, while the mock's clock moves one day at a time. The failure pattern is deterministic per account, endpoint and hour, so a retry inside the same hour meets the same failing dependency, which is why the incident recurred instead of clearing.

| Item | Detail |
|---|---|
| Endpoints | `POST /login`, `GET /search`, `POST /book`, `POST /ticket`, `POST /test/clock` |
| Seeded defect | `DEF-004` |
| Test | `tests/test_gateway_scenario.py::test_three_days_of_partner_journeys_complete`, plus `tests/test_issuance.py::test_first_ticket_attempt_is_not_a_gateway_error` for the ticket side |
| What the mock does | Inside a three day window, partner sessions hit generic `502`s on login, search and booking, and the first two ticket attempts return `502`. |
| What a correct service does | Completes every journey, or returns a specific and traceable error on the first attempt. |

The scenario test walks these steps in order:

1. `POST /login` for a partner account, retried on `502`.
2. `GET /search` on a route, then the same search again to show the criteria are preserved.
3. `POST /book` the first offer, retried on `502`.
4. Repeat for four accounts and two routes.
5. `POST /test/clock` moves one day forward, and the same journeys run again, three days in total.
6. Every booking that completed is read back at `GET /bookings/<booking_reference>`.

`POST /test/clock` is a test hook, not a supplier endpoint. It exists so three days of recurrence can be walked in a test instead of waiting.

### What would close this case

A confirmed cause for the recurring failures on the shared dependency, a fix in place, and a retest across the journeys above showing one clean pass with no repeat inside the observed window.

## Current Outcome

The incident remains in progress. The confirmed portfolio evidence establishes recurrence, breadth, and business impact; a final cause, fix, and retest outcome will only be added after the active case is resolved.

## Skills Demonstrated

Reliability testing, incident pattern analysis, risk assessment, cross-flow regression design, defect reporting, and evidence-based escalation.
