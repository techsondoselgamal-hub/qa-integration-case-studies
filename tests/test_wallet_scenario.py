"""Case 05 walked end to end, in the order the incident happened.

The other tests in this suite call one endpoint at a time, with prepared data.
This file walks the whole flow on one service instance: a booking is created,
the receiving side reads the supplier confirmation twice, the wallet and the
statement are read the way the agency reads them, the booking is retried with
the same idempotency key, and a timeout that landed after the booking had
already succeeded is recovered.

The cause in the incident was a confirmation read twice on the receiving side,
which left two deductions for one booking. DEF-006 seeds exactly that, so both
tests below are expected failures until the duplicate read is fixed.
"""

import pytest

from mock_supplier.app import create_app

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"
AGENCY = "AGENCY-A"

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole journey, so state carries between steps."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


@pytest.mark.xfail(strict=True, reason="DEF-006: the confirmation is read twice, so one booking leaves two debits")
def test_one_booking_survives_the_confirmation_flow(journey):
    # Step 1: the booking is created and the supplier returns a confirmation.
    response = journey.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "case05-book"},
    )
    assert response.status_code == 201
    booking = response.get_json()
    reference = booking["bookingReference"]
    confirmation = booking["supplierConfirmation"]
    assert confirmation["bookingReference"] == reference

    wallet = journey.get(f"/wallet/{AGENCY}").get_json()
    assert wallet["debitCount"] == 1, "one booking must leave one debit"

    # Step 2: the receiving side reads the confirmation for the first time.
    first_read = journey.post("/confirmations", json=confirmation)
    assert first_read.status_code in (200, 201)

    # Step 3: the same confirmation is read again, the way it was in the incident.
    second_read = journey.post("/confirmations", json=confirmation)
    assert second_read.status_code in (200, 201)
    assert second_read.get_json()["reads"] == 2

    # Step 4: the wallet still holds one deduction for one booking.
    wallet = journey.get(f"/wallet/{AGENCY}").get_json()
    assert wallet["debitCount"] == 1, f"one booking left {wallet['debitCount']} debits"

    # Step 5: the statement the agency reads shows one line for that booking.
    statement = journey.get(f"/statements/{AGENCY}").get_json()
    lines = [line for line in statement["lines"] if line["bookingReference"] == reference]
    assert len(lines) == 1, f"the statement shows {len(lines)} lines for one booking"
    assert lines[0]["duplicate"] is False
    assert lines[0]["confirmationId"] == confirmation["confirmationId"]

    # Step 6: the idempotency fix holds, so a retry of the booking does not debit again.
    retry = journey.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "case05-book"},
    )
    assert retry.status_code == 200
    assert retry.get_json()["bookingReference"] == reference

    wallet = journey.get(f"/wallet/{AGENCY}").get_json()
    assert wallet["debitCount"] == 1


@pytest.mark.xfail(strict=True, reason="DEF-006: a retry after a timeout that landed after success debits the wallet twice")
def test_timeout_after_success_recovers_without_a_second_debit(journey):
    before = journey.get(f"/wallet/{AGENCY}").get_json()["debitCount"]

    # The supplier accepts the booking, but the response times out on the way back.
    timed_out = journey.post(
        "/book",
        json={
            "offerId": OFFER_ALPHA,
            "agencyId": AGENCY,
            "idempotencyKey": "case05-timeout",
            "timeoutAfterSuccess": True,
        },
    )
    assert timed_out.status_code == 504
    after_timeout = journey.get(f"/wallet/{AGENCY}").get_json()["debitCount"]
    assert after_timeout == before + 1, "the booking succeeded, so it is debited once"

    # The client retries the same request with the same idempotency key.
    retry = journey.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "case05-timeout"},
    )
    assert retry.status_code == 200, "the retry must return the booking that already exists"
    after_retry = journey.get(f"/wallet/{AGENCY}").get_json()["debitCount"]
    assert after_retry == before + 1, "a retry after a successful booking must not debit again"

    # The statement shows one line for the recovered booking, not two.
    statement = journey.get(f"/statements/{AGENCY}").get_json()
    reference = retry.get_json()["bookingReference"]
    lines = [line for line in statement["lines"] if line["bookingReference"] == reference]
    assert len(lines) == 1
    assert lines[0]["duplicate"] is False
