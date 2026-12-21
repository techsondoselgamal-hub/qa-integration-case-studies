# QA Integration Case Studies

Risk analysis, integration evidence and defect investigation from connected travel booking systems, with a runnable mock supplier and a test suite that reproduces the failures the cases describe.

## What is in this repository

| Path | What it holds |
|---|---|
| `cases/` | Nine case studies, each one written from a real investigation and cleaned of anything confidential |
| `mock_supplier/` | A small Flask service that answers search, fare rules, baggage, hold, book, ticket and booking status requests |
| `tests/` | A pytest suite that runs against the mock: smoke, regression, and the defect tests |
| `.github/workflows/tests.yml` | Continuous integration: the suite runs on every push and pull request |

The cases explain the reasoning. The mock and the tests make the reasoning checkable: each defect described in a case can be reproduced by one request and caught by one test.

## Everything here is synthetic

Every carrier, airport, price, booking reference, agency and payload in this repository is invented. Carrier Alpha and Carrier Bravo, AAA, BBB and CCC, and the `CUR` currency are placeholders, not airline data. No employer endpoint, credential, agency identifier, booking reference, customer record, supplier payload or production screenshot appears anywhere in this repository, and nothing here connects to a real service.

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

Two markers split the suite by purpose, so a build can be checked quickly and then guarded in depth.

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

The regression suite pins the behaviour next to each seeded defect, so a fix cannot quietly break its neighbours: an ordinary booking still debits exactly the fare, two different bookings are still two debits, the fare total stays correct while the discount line is missing, and ticket issuance still completes after the gateway defect. The single expected failure in it is the duplicate debit itself, which is still seeded.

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

An `xfail` is a test that is expected to fail because it is aimed at a seeded defect. It runs, it fails, and pytest records the failure as expected, so the suite is green while the defect and the test that catches it are both visible in the repository.

The markers are strict (`xfail(strict=True)`). If someone fixes a seeded defect and leaves the marker in place, that test starts passing unexpectedly and the suite goes red. That is the intended behaviour: fixing a defect should force the marker, and the entry in `mock_supplier/defects.py`, to be removed in the same change.

To watch it happen, set `"enabled": False` for `DEF-006` in `mock_supplier/defects.py` and run `pytest -q tests/test_wallet_idempotency.py`. The duplicate-debit test reports `XPASS(strict)` and the run fails.

## Case to test map

| Case | Status | Reproduction in this repository |
|---|---|---|
| 01 Recurring gateway failures | In Progress | `DEF-004`, `POST /ticket`, `tests/test_issuance.py`, plus `tests/test_regression.py` for the behaviour around it |
| 02 Missing supplier results | Closed | `DEF-001`, `GET /search`, `tests/test_search.py` |
| 03 Fare discount mismatch | Closed | `DEF-002`, `GET /offers/<id>/fare-rules`, `tests/test_fare_rules.py` |
| 04 Mixed-carrier rule consistency | Closed | The synthetic pricing payload is served by `GET /offers/<id>/pricing.xml` |
| 05 Duplicate wallet deduction | In Progress | `DEF-006`, `POST /book`, `tests/test_wallet_idempotency.py`, plus `tests/test_regression.py` for the debit arithmetic and the replay contract |
| 06 Manual reservation import | Closed | Not reproduced in the mock |
| 07 Booking status mismatch | In Progress | `DEF-005`, `POST /hold` and `POST /book`, `tests/test_booking_status.py`, plus `tests/test_regression.py` for reference and state separation |
| 08 Baggage allowance mismatch | Closed | `DEF-003`, `GET /offers/<id>/baggage`, `tests/test_baggage.py` |
| 09 OTP delivery interruption | Closed | Not reproduced in the mock |

Three of the nine cases are not reproduced here. The mock covers supplier, pricing, booking and wallet behaviour; it does not model import configuration or message delivery, so those cases stay written up without a runnable example rather than pretending to a reproduction they do not have.

## What this demonstrates

- Turning a production incident into expected and actual behaviour that a machine can check
- Reading supplier and platform evidence side by side: fare components, payload units, booking state, wallet ledger
- Testing idempotency and recovery, not only the happy path
- Designing a test that documents a defect instead of hiding it, and that turns red the day the defect is fixed
- Keeping a reproduction honest: the mock models the failure the case describes, and says so in its own defect register

## Privacy

Provider names, routes, dates, account identifiers, booking references, financial values, endpoints, credentials and internal screenshots are removed, generalized or replaced with synthetic examples. The rule in `cases/` applies here too: nothing in this repository may identify an employer, a supplier or a customer.
