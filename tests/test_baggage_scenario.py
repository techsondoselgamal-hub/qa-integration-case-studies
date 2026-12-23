"""Case 08 walked from search to the booking stage.

The case is a baggage allowance that reads 23 kg + 23 kg at search and 20 kg at
a later booking stage, where 20 kg is what the supplier actually allows. One
call to one endpoint cannot show that, so this test walks the stages in order on
one service instance: search, the allowance the search shows, the booking that
follows, the allowance the booking carries, and the supplier's own record.
"""

import pytest

from mock_supplier.app import create_app

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"
AGENCY = "AGENCY-A"

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole journey, so the stages share state."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


@pytest.mark.xfail(strict=True, reason="DEF-003: search advertises two 23 kg bags while the booking stage and the supplier allow 20 kg")
def test_allowance_holds_from_search_through_booking(journey):
    # Step 1: search the route and read the allowance the customer sees first.
    search = journey.get("/search?origin=AAA&destination=BBB&date=2026-03-14")
    assert search.status_code == 200
    offer = next(item for item in search.get_json()["offers"] if item["offerId"] == OFFER_ALPHA)
    at_search = offer["baggageSummary"]

    # Step 2: book the offer and read the allowance the booking stage carries.
    booked = journey.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "case08-book"},
    )
    assert booked.status_code == 201
    booking = booked.get_json()
    at_booking = booking["baggageAllowance"]

    # Step 3: read the supplier's own allowance for the same offer.
    supplier = journey.get(f"/offers/{OFFER_ALPHA}/baggage").get_json()["baggageAllowances"][0]["measurement"]

    # Step 4: the later stage agrees with the supplier.
    assert at_booking["value"] == supplier["value"]
    assert at_booking["unit"] == supplier["unit"]
    assert at_booking["basis"] == supplier["basis"]

    # Step 5: the booking record carries the same allowance, so the confirmation
    # stage does not drift either.
    stored = journey.get(f"/bookings/{booking['bookingReference']}").get_json()
    assert stored["baggageAllowance"]["value"] == supplier["value"]

    # Step 6: and the allowance the customer saw at search must match them.
    assert at_search["weightKg"] == supplier["value"], (
        f"search says {at_search['weightKg']} kg, the booking stage and the supplier say "
        f"{supplier['value']} {supplier['unit']}"
    )
    assert at_search["pieces"] == 1, (
        f"search says {at_search['pieces']} pieces, the supplier allows "
        f"{supplier['value']} {supplier['unit']} by {supplier['basis'].lower()}"
    )
