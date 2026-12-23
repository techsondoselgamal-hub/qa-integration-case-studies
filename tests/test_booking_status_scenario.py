"""Case 07 walked as a hold, an uncertain answer, and a retry.

The incident was a status that mixed a final and a non-final indicator, which
invites a retry of something that already succeeded. One call cannot show that,
so this test walks the flow on one service instance: hold the offer, read the
state, retry the same hold, then take a hold whose answer never arrived, retry
it, and reconcile it to one state.
"""

import pytest

from mock_supplier.app import create_app

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"

# Every outcome must map to exactly one of these.
STATES = {"Held", "Confirmed", "Failed", "Uncertain"}

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole flow, so state carries between steps."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


@pytest.mark.xfail(strict=True, reason="DEF-005: a hold comes back as 'Hold Offline', which mixes a final and a non-final indicator")
def test_a_hold_has_one_state_and_a_retry_keeps_it(journey):
    # Step 1: hold the offer.
    first = journey.post("/hold", json={"offerId": OFFER_ALPHA, "idempotencyKey": "case07-hold"})
    assert first.status_code == 201
    hold = first.get_json()
    assert hold["status"] in STATES, f"the hold came back as {hold['status']!r}"

    # Step 2: retry the same hold, the way a client does when the state is unclear.
    retry = journey.post("/hold", json={"offerId": OFFER_ALPHA, "idempotencyKey": "case07-hold"})
    assert retry.status_code == 200
    assert retry.get_json()["bookingReference"] == hold["bookingReference"], "a retry created a second hold"

    # Step 3: the stored hold reports the same single state.
    stored = journey.get(f"/holds/{hold['bookingReference']}")
    assert stored.status_code == 200
    assert stored.get_json()["status"] in STATES


@pytest.mark.xfail(strict=True, reason="DEF-005: an uncertain hold reconciles to 'Hold Offline' instead of one state")
def test_an_uncertain_hold_reconciles_to_one_state(journey):
    # Step 1: the supplier accepts the hold, but the answer never arrives.
    timed_out = journey.post(
        "/hold",
        json={"offerId": OFFER_ALPHA, "idempotencyKey": "case07-uncertain", "timeoutAfterSuccess": True},
    )
    assert timed_out.status_code == 504

    # Step 2: the client retries with the same key and gets the same hold back.
    retry = journey.post("/hold", json={"offerId": OFFER_ALPHA, "idempotencyKey": "case07-uncertain"})
    assert retry.status_code == 200
    reference = retry.get_json()["bookingReference"]
    assert retry.get_json()["status"] == "Uncertain", "an unanswered hold must be uncertain, not assumed"

    # Step 3: reconciliation resolves it against the supplier record.
    resolved = journey.post("/reconcile", json={"bookingReference": reference})
    assert resolved.status_code == 200
    assert resolved.get_json()["status"] in STATES, f"reconciled to {resolved.get_json()['status']!r}"

    # Step 4: the same hold is still there, and there is only one of it.
    stored = journey.get(f"/holds/{reference}")
    assert stored.status_code == 200
    assert stored.get_json()["status"] in STATES
