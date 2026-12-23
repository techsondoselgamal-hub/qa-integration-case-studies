"""Case 02 walked from the supplier's own channel to the search results.

The incident was a provider with availability that never reached search, while
the supplier check answered with an error instead of offers. This test walks the
comparison in order on one service instance: the provider's own channel, the
supplier check, the search result, then the configuration switch that takes a
provider out on purpose and says so.
"""

import pytest

from mock_supplier.app import create_app

ROUTE = "origin=AAA&destination=BBB&date=2026-03-14"

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole comparison, so the switch persists."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


@pytest.mark.xfail(strict=True, reason="DEF-001: the provider's offers never reach search and the supplier check answers with an error")
def test_a_provider_with_availability_reaches_search(journey):
    # Step 1: the provider's own channel shows availability for the market and date.
    availability = journey.get(f"/supplier/availability?provider=CB&{ROUTE}").get_json()
    assert availability["offers"], "the provider has availability on its own channel"

    # Step 2: the supplier check answers with usable offers, not an error.
    check = journey.get(f"/supplier/check?provider=CB&{ROUTE}").get_json()
    assert check["status"] == "ok", f"the supplier check answered {check['status']!r}"
    assert check["offers"] == len(availability["offers"])

    # Step 3: the search result carries that provider's offers too.
    search = journey.get(f"/search?{ROUTE}").get_json()
    carriers = {offer["carrier"] for offer in search["offers"]}
    assert carriers == {"CA", "CB"}, (
        f"search returned {sorted(carriers)} while the provider shows "
        f"{len(availability['offers'])} offers on its own channel"
    )


def test_a_disabled_provider_is_excluded_and_traceable(journey):
    off = journey.post("/config/providers", json={"provider": "CB", "enabled": False})
    assert off.status_code == 200

    search = journey.get(f"/search?{ROUTE}").get_json()
    assert {offer["carrier"] for offer in search["offers"]} == {"CA"}

    check = journey.get(f"/supplier/check?provider=CB&{ROUTE}").get_json()
    assert check["status"] == "disabled", "an intentional exclusion must be traceable, not an error"

    back_on = journey.post("/config/providers", json={"provider": "CB", "enabled": True})
    assert back_on.get_json()["providers"]["CB"] is True
