import pytest

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-002: the applied discount is reported as zero in the fare breakdown")
def test_breakdown_components_reconcile_with_the_total(client):
    response = client.get(f"/offers/{OFFER_ALPHA}/fare-rules")

    body = response.get_json()
    components = body["components"]
    # The discount is subtracted, not added: base + taxes + markup - discount.
    parts = components["baseFare"] + components["taxes"] + components["markup"] - components["discount"]
    assert round(parts, 2) == body["total"]


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason="DEF-002: the fare card does not expose the discount it applied")
def test_breakdown_reports_the_discount_that_was_applied(client):
    response = client.get(f"/offers/{OFFER_ALPHA}/fare-rules")

    assert response.get_json()["components"]["discount"] == 60.00


def test_total_matches_the_price_shown_in_search(client):
    search = client.get("/search?origin=AAA&destination=BBB&date=2026-03-14").get_json()
    priced = next(offer for offer in search["offers"] if offer["offerId"] == OFFER_ALPHA)

    rules = client.get(f"/offers/{OFFER_ALPHA}/fare-rules").get_json()

    assert rules["total"] == priced["total"]


def test_fare_rules_return_the_rule_conditions(client):
    rules = client.get(f"/offers/{OFFER_ALPHA}/fare-rules").get_json()

    assert rules["conditions"]["market"] == "AAA-BBB"
    assert rules["conditions"]["bookingClass"] == "Y"


def test_pricing_xml_is_marked_synthetic(client):
    response = client.get(f"/offers/{OFFER_ALPHA}/pricing.xml")

    assert response.status_code == 200
    assert response.mimetype == "application/xml"
    assert b"not a production supplier payload" in response.data
    assert b'platingCarrier="CA"' in response.data


def test_unknown_offer_returns_not_found(client):
    response = client.get("/offers/OFFER-DOES-NOT-EXIST/fare-rules")

    assert response.status_code == 404
    assert response.get_json()["error"] == "unknown_offer"
