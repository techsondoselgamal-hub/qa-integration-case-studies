"""Smoke suite: the critical path, end to end, in the order a user walks it.

If any of these fail, the build is not worth deeper testing. Every test here
is expected to pass, retries included, because a client retrying a ticket is
part of the normal path rather than a defect.
"""

import pytest

pytestmark = pytest.mark.smoke

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"
AGENCY = "AGENCY-A"


def test_service_answers_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_search_returns_an_offer_for_a_valid_route(client):
    response = client.get("/search?origin=AAA&destination=BBB&date=2026-03-14")

    assert response.status_code == 200
    offers = response.get_json()["offers"]
    assert offers, "a valid route must return at least one offer"


def test_fare_rules_match_the_price_shown_at_search(client):
    search = client.get("/search?origin=AAA&destination=BBB&date=2026-03-14").get_json()
    priced = next(offer for offer in search["offers"] if offer["offerId"] == OFFER_ALPHA)

    rules = client.get(f"/offers/{OFFER_ALPHA}/fare-rules").get_json()

    assert rules["total"] == priced["total"]


def test_hold_returns_a_reference(client):
    response = client.post("/hold", json={"offerId": OFFER_ALPHA})

    assert response.status_code == 201
    assert response.get_json()["bookingReference"].startswith("HLD-")


def test_booking_returns_a_reference_and_debits_the_wallet(client):
    response = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "smoke-book-1"},
    )

    assert response.status_code == 201
    booking = response.get_json()
    assert booking["bookingReference"].startswith("BKG-")

    wallet = client.get(f"/wallet/{AGENCY}").get_json()
    assert wallet["debitCount"] == 1


def test_ticket_is_issued_with_a_retry(client):
    booking = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "smoke-book-2"},
    ).get_json()

    reference = booking["bookingReference"]
    last = None
    for _ in range(3):
        last = client.post("/ticket", json={"bookingReference": reference})
        if last.status_code == 201:
            break

    assert last is not None and last.status_code == 201
    assert last.get_json()["ticketNumber"].startswith("TKT-")


def test_booking_and_wallet_agree_at_the_end_of_the_journey(client):
    booking = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "smoke-book-3"},
    ).get_json()

    stored = client.get(f"/bookings/{booking['bookingReference']}").get_json()
    wallet = client.get(f"/wallet/{AGENCY}").get_json()

    assert stored["debitCount"] == 1
    assert stored["amount"] == wallet["debits"][0]["amount"]
    assert wallet["balance"] == stored["amount"]
