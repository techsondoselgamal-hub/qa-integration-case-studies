"""Case 04 walked from search to execution.

The case is a through fare with two carriers and one fare reference, where the
hold applied one carrier's discount and execution recalculated with the other.
One payload cannot show that, so this test walks the stages in order on one
service instance: search the mixed itinerary, hold it, book it, then compare the
rule each stage applied, and check the fallback when the fare owner is missing.
"""

import pytest

from mock_supplier.app import create_app

MIXED_OFFER = "OFFER-BBB-CCC-CB-003"
AGENCY = "AGENCY-A"

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole flow, so the offer stays the same."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


@pytest.mark.xfail(strict=True, reason="DEF-007: the hold applies Carrier B's discount and execution recalculates with Carrier A")
def test_the_same_rule_applies_at_hold_and_at_execution(journey):
    # Step 1: search the mixed-carrier market and find the itinerary.
    search = journey.get("/search?origin=BBB&destination=CCC&date=2026-03-21")
    assert search.status_code == 200
    offer = next(item for item in search.get_json()["offers"] if item["offerId"] == MIXED_OFFER)
    assert offer["segmentCount"] == 2

    # Step 2: hold the itinerary and read the rule the hold applied.
    hold = journey.post("/hold", json={"offerId": MIXED_OFFER, "idempotencyKey": "case04-hold"})
    assert hold.status_code == 201
    at_hold = hold.get_json()["rule"]
    assert at_hold["carrier"] == "CB", f"the hold used {at_hold['carrier']}"

    # Step 3: book the same itinerary and read the rule execution applied.
    booking = journey.post(
        "/book",
        json={"offerId": MIXED_OFFER, "agencyId": AGENCY, "idempotencyKey": "case04-book"},
    )
    assert booking.status_code == 201
    at_execution = booking.get_json()["rule"]

    # Step 4: the two stages must select the same carrier for the same offer.
    assert at_execution["carrier"] == at_hold["carrier"], (
        f"hold used {at_hold['carrier']} ({at_hold['basis']}) and execution used "
        f"{at_execution['carrier']} ({at_execution['basis']})"
    )

    # Step 5: and the discount and the total must not move between stages.
    assert at_execution["discount"] == at_hold["discount"]
    assert at_execution["total"] == at_hold["total"]
    assert booking.get_json()["amount"] == at_hold["total"]


def test_a_missing_fare_owner_falls_back_deterministically(journey):
    first = journey.get(f"/offers/{MIXED_OFFER}/rule?stage=execute&fareOwner=missing")
    second = journey.get(f"/offers/{MIXED_OFFER}/rule?stage=execute&fareOwner=missing")

    assert first.status_code == 200
    body = first.get_json()
    assert body["basis"].startswith("fallback"), f"the fallback was not named: {body['basis']!r}"
    assert body["carrier"] == "CA", "the fallback must be the first segment's marketing carrier"
    assert body == second.get_json(), "the fallback must be the same every time"
