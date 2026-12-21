import pytest

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"
AGENCY = "AGENCY-A"


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-006: a repeated booking request debits the agency wallet twice")
def test_repeated_booking_request_debits_the_wallet_once(client):
    payload = {"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "retry-key-1"}

    first = client.post("/book", json=payload)
    second = client.post("/book", json=payload)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.get_json()["bookingReference"] == first.get_json()["bookingReference"]

    wallet = client.get(f"/wallet/{AGENCY}").get_json()
    assert wallet["debitCount"] == 1


def test_one_booking_creates_one_debit(client, booking):
    wallet = client.get(f"/wallet/{AGENCY}").get_json()

    assert wallet["debitCount"] == 1
    assert wallet["debits"][0]["bookingReference"] == booking["bookingReference"]
    assert wallet["debits"][0]["amount"] == 920.00


def test_wallet_balance_equals_the_sum_of_its_debits(client, booking):
    wallet = client.get(f"/wallet/{AGENCY}").get_json()

    assert wallet["balance"] == round(sum(entry["amount"] for entry in wallet["debits"]), 2)


def test_booking_exposes_its_debit_count(client, booking):
    stored = client.get(f"/bookings/{booking['bookingReference']}").get_json()

    assert stored["debitCount"] == 1
    assert stored["amount"] == 920.00
