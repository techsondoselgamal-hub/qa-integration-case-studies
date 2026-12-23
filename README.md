# QA Integration Case Studies

Nine cases from connected travel booking systems. Each one is written up, and there is a mock supplier and a test suite that reproduce the failures.

## The nine cases

Every case began as a real investigation. The write-up covers the incident, what was expected, what actually happened, the tests it called for, and how it ended. Anything that could identify a company, a supplier or a customer is gone.

| # | Case | What the case is about |
|---|---|---|
| 01 | [Recurring gateway failures](cases/01-recurring-gateway-failures/) | Login, search and booking kept failing for about three days, across a large share of partner accounts. The same errors came up on different routes and at different times, so one bad request could not explain them. Still open. No cause found, no fix yet. |
| 02 | [Missing supplier results](cases/02-missing-supplier-results/) | Offers from one provider disappeared from search, though that provider's own channel showed seats on the same route and date. A supplier check came back with an error instead of offers, which showed the absence was not normal. After the fix the provider reappeared, nothing else moved, and the case closed. |
| 03 | [Fare discount mismatch](cases/03-fare-discount-mismatch/) | The platform total did not match a reference amount from the distribution channel, and the fare card was too thin to explain the difference. Breaking the total into base fare, taxes, markup, discount, currency and rounding turned up a real calculation error. It was fixed and the case closed. |
| 04 | [Mixed-carrier rule consistency](cases/04-mixed-carrier-rule-consistency/) | One itinerary, two segments, two carriers, one fare reference. The discount used Carrier B, the carrier that plated the ticket, at hold, then switched to Carrier A at execution. Nothing in the fare rules explained the switch. It was corrected, retested at each booking stage, and the case closed. |
| 05 | [Duplicate wallet deduction](cases/05-duplicate-wallet-deduction/) | One booking came out of the agency wallet more than once, and the money was refunded by hand. The refund fixed the balance and answered nothing, so the booking reference was traced through the booking record, both debits and the supplier confirmation. The confirmation had been read twice on the database side. Engineering fixed the read, and the statement has shown one deduction per booking since. |
| 06 | [Manual reservation import](cases/06-manual-reservation-import/) | A reservation was rejected at the start of manual import, even with the matching distribution profile selected. Another import context in the same market rejected it the same way. The workflow stopped at a known point, so the case turned into a requirement: the authorisation, mapping, status, pricing and duplicate checks that have to pass. The import was fixed and the case closed. |
| 07 | [Booking status mismatch](cases/07-booking-status-mismatch/) | A hold could come back as `Hold Offline`, and a booking could come back as `Booked (Confirmed) Offline`. Both mix a final answer with a non-final one. That invites a retry of something that already went through, or a valid booking treated as dead. The case separates the two and sets out one state model: failed, held, confirmed, uncertain, recovered. Still open. |
| 08 | [Baggage allowance mismatch](cases/08-baggage-allowance-mismatch/) | Search said `23 kg + 23 kg`. A later booking stage said `20 kg`, which is what the supplier had. Two bags of 23 kg is a count of bags. 20 kg is a weight. They are not the same thing. Checking quantity, weight, unit, passenger, segment, supplier, fare and brand pointed at the earlier display, a mapping or fallback error. It was corrected, the journey was retested, and the case closed. |
| 09 | [OTP delivery interruption](cases/09-otp-delivery-interruption/) | One-time passwords stopped arriving, by email and by SMS, after one had clearly been received. Testing both channels at once took one inbox, one phone and one telecom provider out of the picture. That pointed at the flow they share: generation, dispatch, provider acceptance, delivery, validation. Delivery came back, both channels were retested, and the case closed. |

## What is in this repository

| Path | What it holds |
|---|---|
| `cases/` | Nine case studies, each from a real investigation and cleaned of anything confidential |
| `mock_supplier/` | A small Flask service that answers search, fare rules, baggage, hold, book, ticket and booking status |
| `tests/` | A pytest suite that runs against the mock: smoke, regression and the defect tests |
| `.github/workflows/tests.yml` | Runs the suite on every push and pull request |

The cases explain the thinking. The mock and the tests let anyone check it: one request brings a defect back, one test catches it.

## Everything here is synthetic

Nothing here is real. The carriers, the airports (AAA, BBB, CCC), the prices, the booking references, the agencies and every payload were made up for this repository. `CUR` is not a currency. No employer endpoint, credential, agency identifier, booking reference, customer record, supplier payload or production screenshot appears here, and nothing connects to a live service.

## Get the code

```
git clone https://github.com/techsondoselgamal-hub/qa-integration-case-studies.git
cd qa-integration-case-studies
```

## Run the tests

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

You should see:

```
38 passed, 20 xfailed
```

## Run the mock supplier

```
flask --app mock_supplier.app run
```

Then:

```
curl http://127.0.0.1:5000/health
curl "http://127.0.0.1:5000/search?origin=AAA&destination=BBB&date=2026-03-14"
curl http://127.0.0.1:5000/offers/OFFER-AAA-BBB-CA-001/fare-rules
```

The index at `GET /` lists every endpoint and every seeded defect.

## On Windows

- Activate the environment with `.venv\Scripts\activate`, or `.venv\Scripts\Activate.ps1` in PowerShell.
- `curl` in PowerShell is an alias for `Invoke-WebRequest`, and it mangles the query string. Use `curl.exe`, or open `http://127.0.0.1:5000/health` in a browser.
- If `flask` is not recognised after activation, run `python -m flask --app mock_supplier.app run`.

## Smoke and regression suites

Two markers split the suite. One checks the critical path. The other guards it.

```
pytest -q -m smoke
```

```
7 passed, 50 deselected
```

Smoke walks the critical path once, in order: health, search, fare rules, hold, book, ticket with a retry. The last step checks that the booking and the wallet agree. If that run fails, there is no point testing deeper.

```
pytest -q -m regression
```

```
9 passed, 47 deselected, 1 xfailed
```

Regression pins the behaviour around each seeded defect, so a fix cannot quietly break its neighbours. An ordinary booking still debits exactly the fare. Two different bookings are still two debits. The fare total stays right while the discount line is missing, and ticket issuance still completes after the gateway defect. One test is expected to fail: the duplicate debit itself, which is still seeded.

```
pytest -q
```

```
38 passed, 20 xfailed
```

## Endpoints

| Method and path | What it answers |
|---|---|
| `GET /health` | Whether the service is up |
| `GET /search?origin=&destination=&date=` | What is available on a route and date, one entry per offer |
| `GET /offers/<offer_id>/fare-rules` | Fare components, the total, and the rules that produced it |
| `GET /offers/<offer_id>/pricing.xml` | The same offer as a smaller supplier-style XML payload |
| `GET /offers/<offer_id>/baggage` | The baggage allowance, with its value, unit and basis |
| `POST /hold` | Places a hold, returns its reference and state |
| `POST /book` | Books an offer for an agency and debits the agency wallet |
| `POST /ticket` | Issues a ticket for a booking |
| `GET /bookings/<booking_reference>` | Booking state, ticket number, and the wallet debits attached to it |
| `GET /wallet/<agency_id>` | Agency wallet balance and its debit ledger |
| `POST /confirmations` | Reads a supplier confirmation for a booking; a correct service processes each confirmation once |
| `GET /statements/<agency_id>` | The agency statement: one line per wallet debit, with a duplicate flag |
| `POST /login` | Starts a partner session; requests that carry its token are the ones the gateway faults hit |
| `POST /test/clock` | Test hook: moves the mock's simulated clock, so three days of recurrence can be walked |
| `GET /holds/<booking_reference>` | A hold's stored state |
| `POST /reconcile` | Resolves a hold or booking whose supplier answer never arrived |
| `GET /supplier/availability` | What the provider's own channel shows, independent of the platform |
| `GET /supplier/check` | The internal supplier check: ok, error, or disabled |
| `POST /config/providers` | Test hook: switches a provider on or off |
| `GET /channels/<channel_id>/price` | A reference amount for the same offer from another channel |
| `GET /offers/<offer_id>/rules` | Whether the offer's discount rule applies to a booking class |
| `GET /offers/<offer_id>/rule` | The carrier-selection rule applied at a named stage, and the fallback when the fare owner is missing |
| `POST /otp/request` | Generates a one-time code and dispatches it on every configured channel |
| `POST /otp/<request_id>/resend` | Resends inside the cooldown rules |
| `POST /otp/<request_id>/verify` | Checks a code against expiry and the attempt limit |
| `POST /reservations` | Creates a reservation under a distribution profile |
| `POST /import` | Imports a reservation, running the authorisation, mapping, status, pricing and duplicate checks |

## Seeded defects

The mock has nine defects built in on purpose. Each one comes from a case, and each one is listed in `mock_supplier/defects.py`.

| ID | Case | Endpoint | What the mock does | What a correct service does | Test |
|---|---|---|---|---|---|
| DEF-001 | 02 Missing supplier results | `GET /search`, `GET /supplier/check` | Offers from a second carrier silently disappear from a search across carriers, and the supplier check answers with an error instead of offers | Returns every carrier with availability, and the check answers with the offers it found | `tests/test_search_scenario.py`, `tests/test_search.py` |
| DEF-002 | 03 Fare discount mismatch | `GET /offers/<id>/fare-rules` | The discount sits inside the total but is reported as zero in the breakdown | Reports the discount it applied, so the parts add up to the total | `tests/test_fare_scenario.py`, `tests/test_fare_rules.py` |
| DEF-003 | 08 Baggage allowance mismatch | `GET /search` and `GET /offers/<id>/baggage` | Search advertises two checked bags of 23 kg each. The supplier allowance for the same offer is 20 kg | The allowance at search matches the supplier | `tests/test_baggage.py` |
| DEF-004 | 01 Recurring gateway failures | `POST /login`, `GET /search`, `POST /book`, `POST /ticket` | Inside a three day window, partner sessions hit generic `502`s on login, search and booking, and the first two ticket attempts return `502` | Completes every journey, or returns a specific error that can be traced on the first attempt | `tests/test_gateway_scenario.py`, `tests/test_issuance.py` |
| DEF-005 | 07 Booking status mismatch | `POST /hold`, `POST /book`, `POST /reconcile` | A hold returns `Hold Offline`, a booking returns `Booked (Confirmed) Offline`, and an uncertain hold reconciles to `Hold Offline` | Maps each outcome to one state: Held, Confirmed, Failed or Uncertain | `tests/test_booking_status_scenario.py`, `tests/test_booking_status.py` |
| DEF-006 | 05 Duplicate wallet deduction | `POST /book` | The same request repeated with the same idempotency key debits the wallet twice | Returns the first booking and creates no second debit | `tests/test_wallet_idempotency.py` |
| DEF-007 | 04 Mixed-carrier rule consistency | `POST /hold`, `POST /book` | The hold applies the plating carrier's discount and execution recalculates with the first segment's marketing carrier | One carrier-selection rule at every stage, with a named fallback when the fare owner is missing | `tests/test_mixed_carrier_scenario.py` |
| DEF-008 | 09 OTP delivery interruption | `POST /otp/request`, `POST /otp/<id>/resend` | The shared dispatch step fails, so the code is generated but never leaves the platform on either channel | Dispatches on every configured channel, and reports a channel failure as a failure rather than a silent non-delivery | `tests/test_otp_scenario.py` |
| DEF-009 | 06 Manual reservation import | `POST /import` | The import rejects the reservation at the start, before any check runs, in every context | Runs the checks in order and names the one that failed, so an authorised profile and context imports | `tests/test_import_scenario.py` |

## How to read a test run

`38 passed, 20 xfailed` is a clean run.

An `xfail` is a test aimed at a seeded defect. It runs, it fails, and pytest records the failure as expected. The suite stays green while the defect and the test that catches it sit in plain sight.

The markers are strict (`xfail(strict=True)`). Fix a seeded defect and leave the marker in place, and that test passes unexpectedly and the suite goes red. That is the point: a fix has to remove the marker and the entry in `mock_supplier/defects.py` in the same change.

Want to see it happen? Set `"enabled": False` for `DEF-006` in `mock_supplier/defects.py` and run `pytest -q tests/test_wallet_idempotency.py`. The duplicate debit test reports `XPASS(strict)` and the run fails.

## Where each case is reproduced

| Case | Status | Reproduction in this repository |
|---|---|---|
| 01 Recurring gateway failures | In Progress | `DEF-004`, `POST /login`, `GET /search`, `POST /book` and `POST /ticket`, [tests/test_gateway_scenario.py](tests/test_gateway_scenario.py) for three days of partner journeys, plus [tests/test_issuance.py](tests/test_issuance.py) for the ticket 502 |
| 02 Missing supplier results | Closed | `DEF-001`, `GET /supplier/availability`, `GET /supplier/check`, `GET /search` and `POST /config/providers`, [tests/test_search_scenario.py](tests/test_search_scenario.py) for the comparison, plus [tests/test_search.py](tests/test_search.py) |
| 03 Fare discount mismatch | Closed | `DEF-002`, `GET /channels/<id>/price`, `GET /offers/<id>/fare-rules`, `GET /offers/<id>/rules`, `POST /hold` and `POST /book`, [tests/test_fare_scenario.py](tests/test_fare_scenario.py) for the reconciliation, plus [tests/test_fare_rules.py](tests/test_fare_rules.py) |
| 04 Mixed-carrier rule consistency | Closed | `DEF-007`, `POST /hold`, `POST /book` and `GET /offers/<id>/rule`, [tests/test_mixed_carrier_scenario.py](tests/test_mixed_carrier_scenario.py) for search through execution, plus the payload at `GET /offers/<id>/pricing.xml` |
| 05 Duplicate wallet deduction | Closed | `DEF-006`, `POST /book` and `POST /confirmations`, [tests/test_wallet_idempotency.py](tests/test_wallet_idempotency.py) and [tests/test_wallet_scenario.py](tests/test_wallet_scenario.py) for the whole flow, plus [tests/test_regression.py](tests/test_regression.py) for the debit arithmetic and the replay contract |
| 06 Manual reservation import | Closed | `DEF-009`, `POST /reservations` and `POST /import`, [tests/test_import_scenario.py](tests/test_import_scenario.py) for creation through both import contexts |
| 07 Booking status mismatch | In Progress | `DEF-005`, `POST /hold`, `GET /holds/<id>` and `POST /reconcile`, [tests/test_booking_status_scenario.py](tests/test_booking_status_scenario.py) for the state model and the uncertain hold, plus [tests/test_booking_status.py](tests/test_booking_status.py) |
| 08 Baggage allowance mismatch | Closed | `DEF-003`, `GET /search`, `POST /book` and `GET /offers/<id>/baggage`, [tests/test_baggage_scenario.py](tests/test_baggage_scenario.py) for search through booking, plus [tests/test_baggage.py](tests/test_baggage.py) |
| 09 OTP delivery interruption | Closed | `DEF-008`, `POST /otp/request`, `POST /otp/<id>/resend` and `POST /otp/<id>/verify`, [tests/test_otp_scenario.py](tests/test_otp_scenario.py) for request through lockout |

All nine are reproduced here. Each one has a scenario test that walks its flow in order and fails while its defect is seeded. The mock is still a stand-in, not a copy of any production system, and every defect it carries is listed in `mock_supplier/defects.py`.

## What this demonstrates

- Turning a production incident into expected and actual behaviour a machine can check
- Reading supplier evidence and platform evidence side by side: fare components, payload units, booking state, wallet ledger
- Testing idempotency and recovery, not just the happy path
- Writing a test that documents a defect instead of hiding it, and that goes red the day someone fixes it
- Keeping the reproduction honest: the mock models the failure the case describes, and says so in its own defect register

## Privacy

Provider names, routes, dates, account identifiers, booking references, money values, endpoints, credentials and internal screenshots are removed, generalised or replaced with made-up examples. The rule in `cases/` applies here too: nothing in this repository may identify an employer, a supplier or a customer.
