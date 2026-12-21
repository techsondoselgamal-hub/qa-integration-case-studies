"""Regression suite: the behaviour next to each seeded defect.

The point of these tests is not to prove the defect is fixed. It is to pin the
behaviour a fix must not disturb: an ordinary booking still debits exactly the
fare, two different bookings are still two debits, and the parts of the service
that were already correct stay correct while the defect is being repaired.
"""

import pytest

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"
AGENCY = "AGENCY-A"

pytestmark = pytest.mark.regression


def test_ordinary_booking_debits_the_offer_total_exactly(client):
    booking = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "reg-1"},
    ).get_json()

    wallet = client.get(f"/wallet/{AGENCY}").get_json()

    assert wallet["debitCount"] == 1
    assert wallet["debits"][0]["amount"] == 920.00
    assert wallet["debits"][0]["bookingReference"] == booking["bookingReference"]


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-006: the duplicate debit is still seeded, so the replay contract is not yet met")
def test_repeated_request_returns_the_first_booking(client):
    payload = {"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "reg-2"}

    first = client.post("/book", json=payload).get_json()
    second = client.post("/book", json=payload).get_json()

    assert second["bookingReference"] == first["bookingReference"]


def test_two_different_bookings_are_two_debits(client):
    first = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "reg-3"},
    ).get_json()
    second = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "reg-4"},
    ).get_json()

    wallet = client.get(f"/wallet/{AGENCY}").get_json()

    assert first["bookingReference"] != second["bookingReference"]
    assert wallet["debitCount"] == 2
    assert wallet["balance"] == 1840.00


def test_wallet_balance_equals_its_ledger(client):
    client.post("/book", json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "reg-5"})

    wallet = client.get(f"/wallet/{AGENCY}").get_json()

    assert wallet["balance"] == round(sum(entry["amount"] for entry in wallet["debits"]), 2)


def test_each_debit_is_attached_to_its_own_booking(client):
    booking = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "reg-6"},
    ).get_json()

    stored = client.get(f"/bookings/{booking['bookingReference']}").get_json()

    assert stored["debitCount"] == 1
    assert stored["debits"][0]["amount"] == 920.00


def test_fare_total_is_unchanged_while_the_discount_line_is_missing(client):
    rules = client.get(f"/offers/{OFFER_ALPHA}/fare-rules").get_json()

    assert rules["total"] == 920.00
    assert rules["conditions"]["market"] == "AAA-BBB"


def test_baggage_endpoint_keeps_reporting_the_measured_unit(client):
    measurement = client.get(f"/offers/{OFFER_ALPHA}/baggage").get_json()["baggageAllowances"][0]["measurement"]

    assert measurement["value"] == 20
    assert measurement["unit"] == "Kilograms"


def test_single_carrier_search_is_unaffected_by_the_multi_carrier_defect(client):
    offers = client.get("/search?origin=BBB&destination=CCC&date=2026-03-21").get_json()["offers"]

    assert len(offers) == 1
    assert offers[0]["carrier"] == "CB"


def test_ticket_issuance_still_completes_after_the_gateway_defect(client):
    booking = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "reg-7"},
    ).get_json()

    for _ in range(3):
        response = client.post("/ticket", json={"bookingReference": booking["bookingReference"]})

    assert response.status_code == 201
    assert response.get_json()["ticketNumber"].startswith("TKT-")


def test_hold_and_booking_references_stay_distinct(client):
    hold = client.post("/hold", json={"offerId": OFFER_ALPHA}).get_json()
    booked = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "reg-8"},
    ).get_json()

    assert hold["bookingReference"].startswith("HLD-")
    assert booked["bookingReference"].startswith("BKG-")
    assert hold["bookingReference"] != booked["bookingReference"]
