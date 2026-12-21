import pytest

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-003: search advertises two 23 kg bags while the supplier allowance is 20 kg")
def test_search_baggage_summary_matches_the_supplier_allowance(client):
    summary = client.get("/search?origin=AAA&destination=BBB&date=2026-03-14").get_json()
    offer = next(item for item in summary["offers"] if item["offerId"] == OFFER_ALPHA)
    allowance = client.get(f"/offers/{OFFER_ALPHA}/baggage").get_json()["baggageAllowances"][0]

    assert offer["baggageSummary"]["pieces"] == 1
    assert offer["baggageSummary"]["weightKg"] == allowance["measurement"]["value"]


def test_baggage_endpoint_reports_the_measured_unit(client):
    response = client.get(f"/offers/{OFFER_ALPHA}/baggage")

    measurement = response.get_json()["baggageAllowances"][0]["measurement"]
    assert measurement["value"] == 20
    assert measurement["unit"] == "Kilograms"
    assert measurement["basis"] == "Weight"


def test_baggage_response_is_marked_synthetic(client):
    response = client.get(f"/offers/{OFFER_ALPHA}/baggage")

    body = response.get_json()
    assert "Synthetic" in body["notice"]
    assert body["offerId"] == OFFER_ALPHA


def test_piece_based_allowance_is_reported_as_pieces(client):
    response = client.get("/offers/OFFER-AAA-BBB-CB-002/baggage")

    measurement = response.get_json()["baggageAllowances"][0]["measurement"]
    assert measurement["unit"] == "Pieces"
    assert measurement["basis"] == "Piece"
