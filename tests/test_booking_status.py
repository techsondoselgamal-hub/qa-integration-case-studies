import pytest


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-005: a hold comes back as 'Hold Offline' instead of one clear state")
def test_hold_returns_one_unambiguous_state(client):
    response = client.post("/hold", json={"offerId": "OFFER-AAA-BBB-CA-001"})

    assert response.status_code == 201
    assert response.get_json()["status"] == "Held"


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-005: a booking comes back as 'Booked (Confirmed) Offline'")
def test_booking_returns_one_unambiguous_state(client, booking):
    assert booking["status"] == "Confirmed"


def test_hold_and_booking_use_different_references(client):
    hold = client.post("/hold", json={"offerId": "OFFER-AAA-BBB-CA-001"}).get_json()
    booked = client.post(
        "/book",
        json={"offerId": "OFFER-AAA-BBB-CA-001", "agencyId": "AGENCY-A", "idempotencyKey": "distinct-1"},
    ).get_json()

    assert hold["bookingReference"].startswith("HLD-")
    assert booked["bookingReference"].startswith("BKG-")
    assert hold["bookingReference"] != booked["bookingReference"]


def test_booking_rejects_an_unknown_agency(client):
    response = client.post("/book", json={"offerId": "OFFER-AAA-BBB-CA-001", "agencyId": "AGENCY-Z"})

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_agency"


def test_unknown_booking_returns_not_found(client):
    response = client.get("/bookings/BKG-DOES-NOT-EXIST")

    assert response.status_code == 404
    assert response.get_json()["error"] == "unknown_booking"
