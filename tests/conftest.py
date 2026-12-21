import pytest

from mock_supplier.app import create_app
from mock_supplier.data import OFFERS

OFFER_ALPHA = "OFFER-AAA-BBB-CA-001"
OFFER_BRAVO = "OFFER-AAA-BBB-CB-002"
OFFER_MIXED = "OFFER-BBB-CCC-CB-003"
AGENCY = "AGENCY-A"


@pytest.fixture()
def app():
    application = create_app()
    application.config.update(TESTING=True)
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def offer():
    return OFFERS[OFFER_ALPHA]


@pytest.fixture()
def booking(client):
    """One confirmed booking for the synthetic agency, created through the API."""
    response = client.post(
        "/book",
        json={"offerId": OFFER_ALPHA, "agencyId": AGENCY, "idempotencyKey": "fixture-key-1"},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()
