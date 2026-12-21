import pytest


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-004: the first ticket attempt returns a generic 502")
def test_first_ticket_attempt_is_not_a_gateway_error(client, booking):
    response = client.post("/ticket", json={"bookingReference": booking["bookingReference"]})

    assert response.status_code == 201
    assert response.get_json()["ticketNumber"].startswith("TKT-")


def test_ticket_is_issued_after_retries(client, booking):
    reference = booking["bookingReference"]
    attempts = [client.post("/ticket", json={"bookingReference": reference}) for _ in range(3)]

    assert [attempt.status_code for attempt in attempts] == [502, 502, 201]
    issued = attempts[-1].get_json()
    assert issued["status"] == "Issued"
    assert issued["ticketNumber"].startswith("TKT-")


def test_ticket_number_is_visible_on_the_booking(client, booking):
    reference = booking["bookingReference"]
    for _ in range(3):
        client.post("/ticket", json={"bookingReference": reference})

    stored = client.get(f"/bookings/{reference}").get_json()
    assert stored["ticketNumber"].startswith("TKT-")


def test_ticket_for_unknown_booking_returns_not_found(client):
    response = client.post("/ticket", json={"bookingReference": "BKG-DOES-NOT-EXIST"})

    assert response.status_code == 404
    assert response.get_json()["error"] == "unknown_booking"
