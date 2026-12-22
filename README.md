# QA Integration Case Studies

Nine integration case studies from connected travel booking systems, with a runnable mock supplier and tests that reproduce the failures.

## The nine cases

Each case is one integration or transaction failure, written from a real investigation and cleaned of anything confidential. A case README holds the incident, the expected and actual behaviour, the test coverage it called for, and the outcome.

| # | Case | What the case is about |
|---|---|---|
| 01 | [Recurring gateway failures](cases/01-recurring-gateway-failures/) | Connection failures recurred for about three days across a large share of partner accounts, in login, search and booking. The recurrence and its impact are confirmed, but the case is still open with no final cause or fix. |
| 02 | [Missing supplier results](cases/02-missing-supplier-results/) | One provider's offers vanished from search, though that provider showed availability for the same market and date; its supplier check returned an error instead of offers. After the fix the provider reappeared, the other results were unaffected, and the case closed. |
| 03 | [Fare discount mismatch](cases/03-fare-discount-mismatch/) | The platform total differed from a reference distribution-channel amount, and the fare card was too thin to reconcile it. Splitting the total into base fare, taxes, markup, discount, currency and rounding found a real calculation defect; it was fixed and the case closed. |
| 04 | [Mixed-carrier rule consistency](cases/04-mixed-carrier-rule-consistency/) | One through-fare itinerary, two segments, two carriers, one fare reference: the discount used Carrier B, the plating carrier, at hold and Carrier A at execution, with no documented rule change. The carrier-selection basis had changed for the same offer; it was corrected, retested across the booking stages, and the case closed. |
| 05 | [Duplicate wallet deduction](cases/05-duplicate-wallet-deduction/) | One booking amount was deducted more than once from the agency wallet, and the money was refunded operationally. Tracing the reference across the booking record, both debits and the supplier confirmation found the cause, a duplicate read of the confirmation on the database side; engineering fixed it, and the statement has shown one deduction per booking since. |
| 06 | [Manual reservation import](cases/06-manual-reservation-import/) | A reservation under a known distribution-system profile was rejected at the start of manual import, with the matching profile selected, and another import context in the same market rejected it the same way. The workflow stop point was identified and the requirement raised for the authorisation, mapping, status, pricing and duplicate checks that must pass; the import issue was fixed and the case closed. |
| 07 | [Booking status mismatch](cases/07-booking-status-mismatch/) | A hold could return `Hold Offline` and a booking could return `Booked (Confirmed) Offline`, two states that mix a final and a non-final indicator. That ambiguity invites a retry of an action that already succeeded, or a valid booking treated as unavailable; the case separates the scenarios and defines the state model for failed, held, confirmed, uncertain and recovered outcomes, and is still open. |
| 08 | [Baggage allowance mismatch](cases/08-baggage-allowance-mismatch/) | Search showed `23 kg + 23 kg` while a later booking stage showed `20 kg`, which matched the supplier. Two pieces of 23 kg is a piece-based entitlement and 20 kg is a weight-based one, so the two are not equivalent; checking quantity, weight, unit, passenger, segment, supplier, fare and brand pointed to a mapping or fallback fault in the earlier display, which was corrected and the case closed after the journey was retested. |
| 09 | [OTP delivery interruption](cases/09-otp-delivery-interruption/) | One-time passwords stopped arriving on both email and SMS after a confirmed successful receipt. Testing both channels pointed away from one inbox, device or telecom provider and at the shared generation and dispatch flow; delivery was restored, both channels were retested, and the case closed. |

## What is in this repository

| Path | What it holds |
|---|---|
| `cases/` | Nine case studies, each from a real investigation and cleaned of anything confidential |
| `mock_supplier/` | A small Flask service for search, fare rules, baggage, hold, book, ticket and booking status |
| `tests/` | A pytest suite against the mock: smoke, regression and the defect tests |
| `.github/workflows/tests.yml` | Continuous integration on every push and pull request |

The cases explain the reasoning. The mock and the tests make it checkable: one request reproduces each defect, one test catches it.

## Everything here is synthetic

Every carrier, airport, price, booking reference, agency and payload here is invented. Carrier Alpha and Carrier Bravo, AAA, BBB and CCC, and the `CUR` currency are placeholders, not airline data. No employer endpoint, credential, agency identifier, booking reference, customer record, supplier payload or production screenshot appears in this repository, and nothing here connects to a real service.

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

Expected output:

```
36 passed, 9 xfailed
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
- `curl` in PowerShell is an alias for `Invoke-WebRequest` and breaks the query string. Use `curl.exe`, or open `http://127.0.0.1:5000/health` in a browser.
- If `flask` is not recognised after activation, run `python -m flask --app mock_supplier.app run`.

## Smoke and regression suites

Two markers split the suite: a quick check of the critical path, then the deeper guard.

```
pytest -q -m smoke
```

```
7 passed, 38 deselected
```

The smoke suite walks the critical path once, in order: health, search, fare rules, hold, book, ticket with a retry, and a final check that the booking and the wallet agree. If any of it fails, the build is not worth deeper testing.

```
pytest -q -m regression
```

```
9 passed, 35 deselected, 1 xfailed
```

The regression suite pins the behaviour next to each seeded defect, so a fix cannot quietly break its neighbours. An ordinary booking still debits exactly the fare, two different bookings are still two debits, the fare total stays correct while the discount line is missing, and ticket issuance still completes after the gateway defect. The single expected failure is the duplicate debit itself, which is still seeded.

```
pytest -q
```

```
36 passed, 9 xfailed
```

## Endpoints

| Method and path | What it answers |
|---|---|
| `GET /health` | Service liveness |
| `GET /search?origin=&destination=&date=` | Availability for a route and date, one entry per offer |
| `GET /offers/<offer_id>/fare-rules` | Fare components, the total, and the rule conditions that produced it |
| `GET /offers/<offer_id>/pricing.xml` | The same offer as a reduced supplier-style XML payload |
| `GET /offers/<offer_id>/baggage` | The baggage allowance with its value, unit and basis |
| `POST /hold` | Places a hold and returns its reference and state |
| `POST /book` | Books an offer for an agency and debits the agency wallet |
| `POST /ticket` | Issues a ticket for a booking |
| `GET /bookings/<booking_reference>` | Booking state, ticket number and the wallet debits attached to it |
| `GET /wallet/<agency_id>` | Agency wallet balance and its debit ledger |

## Seeded defects

Six defects are deliberately built into the mock. Each one comes from a case study, and each one is described in `mock_supplier/defects.py`.

| ID | Case | Endpoint | What the mock does | What a correct service does | Test |
|---|---|---|---|---|---|
| DEF-001 | 02 Missing supplier results | `GET /search` | Offers from a second carrier silently disappear from a multi-carrier search | Returns every carrier with availability | `tests/test_search.py` |
| DEF-002 | 03 Fare discount mismatch | `GET /offers/<id>/fare-rules` | The applied discount sits inside the total but is reported as zero in the breakdown | Reports the discount it applied so the components reconcile with the total | `tests/test_fare_rules.py` |
| DEF-003 | 08 Baggage allowance mismatch | `GET /search` and `GET /offers/<id>/baggage` | Search advertises two checked bags of 23 kg each; the supplier allowance for the same offer is 20 kg | The allowance shown at search matches the supplier allowance | `tests/test_baggage.py` |
| DEF-004 | 01 Recurring gateway failures | `POST /ticket` | The first two attempts return a generic `502` before one succeeds | Issues a ticket or returns a specific, traceable error on the first attempt | `tests/test_issuance.py` |
| DEF-005 | 07 Booking status mismatch | `POST /hold`, `POST /book` | A hold returns `Hold Offline`; a booking returns `Booked (Confirmed) Offline` | Maps each outcome to one state: Held, Confirmed or Failed | `tests/test_booking_status.py` |
| DEF-006 | 05 Duplicate wallet deduction | `POST /book` | The same request repeated with the same idempotency key debits the wallet twice | Returns the first booking and creates no second debit | `tests/test_wallet_idempotency.py` |

## How to read a test run

`36 passed, 9 xfailed` is a clean run.

An `xfail` is a test aimed at a seeded defect. It runs, it fails, and pytest records the failure as expected, so the suite is green while the defect and the test that catches it are both visible.

The markers are strict (`xfail(strict=True)`). Fix a seeded defect and leave the marker in place, and that test passes unexpectedly and the suite goes red. That is intended: a fix must remove the marker and the entry in `mock_supplier/defects.py` in the same change.

To watch it happen, set `"enabled": False` for `DEF-006` in `mock_supplier/defects.py` and run `pytest -q tests/test_wallet_idempotency.py`. The duplicate-debit test reports `XPASS(strict)` and the run fails.

## Where each case is reproduced

| Case | Status | Reproduction in this repository |
|---|---|---|
| 01 Recurring gateway failures | In Progress | `DEF-004`, `POST /ticket`, [tests/test_issuance.py](tests/test_issuance.py), plus [tests/test_regression.py](tests/test_regression.py) for the behaviour around it |
| 02 Missing supplier results | Closed | `DEF-001`, `GET /search`, [tests/test_search.py](tests/test_search.py) |
| 03 Fare discount mismatch | Closed | `DEF-002`, `GET /offers/<id>/fare-rules`, [tests/test_fare_rules.py](tests/test_fare_rules.py) |
| 04 Mixed-carrier rule consistency | Closed | The synthetic pricing payload is served by `GET /offers/<id>/pricing.xml` |
| 05 Duplicate wallet deduction | Closed | `DEF-006`, `POST /book`, [tests/test_wallet_idempotency.py](tests/test_wallet_idempotency.py), plus [tests/test_regression.py](tests/test_regression.py) for the debit arithmetic and the replay contract |
| 06 Manual reservation import | Closed | Not reproduced in the mock |
| 07 Booking status mismatch | In Progress | `DEF-005`, `POST /hold` and `POST /book`, [tests/test_booking_status.py](tests/test_booking_status.py), plus [tests/test_regression.py](tests/test_regression.py) for reference and state separation |
| 08 Baggage allowance mismatch | Closed | `DEF-003`, `GET /offers/<id>/baggage`, [tests/test_baggage.py](tests/test_baggage.py) |
| 09 OTP delivery interruption | Closed | Not reproduced in the mock |

Three of the nine cases are not reproduced here. The mock covers supplier, pricing, booking and wallet behaviour, but not import configuration or message delivery. Those three stay written up with no runnable example rather than a pretend one.

## What this demonstrates

- Turning a production incident into expected and actual behaviour a machine can check
- Reading supplier and platform evidence side by side: fare components, payload units, booking state, wallet ledger
- Testing idempotency and recovery, not only the happy path
- Writing a test that documents a defect instead of hiding it, and goes red the day the defect is fixed
- Keeping a reproduction honest: the mock models the failure the case describes and says so in its own defect register

## Privacy

Provider names, routes, dates, account identifiers, booking references, financial values, endpoints, credentials and internal screenshots are removed, generalized or replaced with synthetic examples. The rule in `cases/` applies here too: nothing in this repository may identify an employer, a supplier or a customer.
