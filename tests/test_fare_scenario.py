"""Case 03 walked from the reference channel through to the booking.

The incident was a total that could not be reconciled from its own fare card,
against a reference amount from another distribution channel. This test walks
it in order on one service instance: the reference amount, the fare card, the
rule that produced the discount, then the same offer at hold and at booking.
"""

import pytest

from mock_supplier.app import create_app

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"
AGENCY = "AGENCY-A"

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole flow, so the offer stays the same."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


@pytest.mark.xfail(strict=True, reason="DEF-002: the discount is reported as zero, so the fare card cannot be reconciled with the reference channel")
def test_the_total_reconciles_from_the_card_to_the_booking(journey):
    # Step 1: the same offer priced on another distribution channel.
    reference = journey.get(f"/channels/GDS-X/price?offerId={OFFER_ALPHA}").get_json()

    # Step 2: the fare card the customer sees.
    rules = journey.get(f"/offers/{OFFER_ALPHA}/fare-rules").get_json()
    components = rules["components"]

    # Step 3: the parts must add up to the total the customer pays.
    parts_total = round(
        components["baseFare"] + components["taxes"] + components["markup"] - components["discount"], 2
    )
    assert parts_total == rules["total"], (
        f"the card shows {components} which adds up to {parts_total}, but the total is {rules['total']}"
    )

    # Step 4: and the total must match the reference channel for the same offer.
    assert rules["total"] == reference["total"], (
        f"the platform total is {rules['total']}, the reference channel shows {reference['total']}"
    )

    # Step 5: the discount rule is traceable to the conditions that made it apply.
    eligible = journey.get(f"/offers/{OFFER_ALPHA}/rules?bookingClass=Y").get_json()
    assert eligible["eligible"] is True
    assert eligible["discount"] == components["discount"]
    ineligible = journey.get(f"/offers/{OFFER_ALPHA}/rules?bookingClass=K").get_json()
    assert ineligible["eligible"] is False
    assert ineligible["discount"] == 0.0

    # Step 6: the same offer keeps its total at hold and at booking.
    hold = journey.post("/hold", json={"offerId": OFFER_ALPHA, "idempotencyKey": "case03-hold"})
    assert hold.status_code == 201
    assert hold.get_json()["total"] == rules["total"]

    booking = journey.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "case03-book"},
    )
    assert booking.status_code == 201
    assert booking.get_json()["amount"] == rules["total"]
