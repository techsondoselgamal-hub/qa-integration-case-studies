import pytest


def test_search_returns_offers_for_a_single_carrier_route(client):
    response = client.get("/search?origin=BBB&destination=CCC&date=2026-03-21")

    assert response.status_code == 200
    offers = response.get_json()["offers"]
    assert len(offers) == 1
    assert {offer["carrier"] for offer in offers} == {"CB"}


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-001: a second carrier's offers disappear from a multi-carrier search")
def test_search_returns_every_carrier_with_availability(client):
    response = client.get("/search?origin=AAA&destination=BBB&date=2026-03-14")

    assert response.status_code == 200
    offers = response.get_json()["offers"]
    assert {offer["carrier"] for offer in offers} == {"CA", "CB"}


def test_search_returns_an_empty_list_for_a_date_without_flights(client):
    response = client.get("/search?origin=AAA&destination=BBB&date=2026-03-15")

    assert response.status_code == 200
    assert response.get_json()["offers"] == []


def test_search_rejects_an_unknown_airport(client):
    response = client.get("/search?origin=ZZZ&destination=BBB")

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_route"


def test_offer_summary_carries_the_price_and_carrier_name(client):
    response = client.get("/search?origin=BBB&destination=CCC")

    offer = response.get_json()["offers"][0]
    assert offer["carrierName"] == "Carrier Bravo"
    assert offer["currency"] == "CUR"
    assert offer["total"] == 1100.00
