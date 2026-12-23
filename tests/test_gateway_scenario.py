"""Case 01 walked as three days of partner journeys.

The incident was not one failed call. Login, search and booking failed for a
large share of partner accounts, on different routes and at different times,
for about three days. This test walks that: four accounts, two routes, three
days, with the mock's clock moved forward instead of waiting, and a retry after
each gateway error the way a client would retry. It closes on the state the
failed calls must not damage: the same search returns the same offers, and every
booking that did complete is readable afterwards.
"""

import pytest

from mock_supplier.app import create_app

AGENCY = "AGENCY-A"
PARTNERS = ["PARTNER-A", "PARTNER-B", "PARTNER-C", "PARTNER-D"]
ROUTES = [("AAA", "BBB", "2026-03-14"), ("BBB", "CCC", "2026-03-21")]
DAYS = 3

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole three days, so state carries."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


def call_with_retry(call, attempts=3):
    """A client retrying a gateway error, which is what a partner does."""
    response = call()
    for _ in range(attempts - 1):
        if response.status_code != 502:
            return response
        response = call()
    return response


@pytest.mark.xfail(strict=True, reason="DEF-004: gateway failures recur across partner accounts, routes and days")
def test_three_days_of_partner_journeys_complete(journey):
    broken = []
    completed = []

    for day in range(DAYS):
        for partner in PARTNERS:
            login = call_with_retry(
                lambda: journey.post("/login", json={"accountId": partner})
            )
            if login.status_code != 201:
                broken.append((day, partner, "login", login.status_code))
                continue

            headers = {"X-Partner-Session": login.get_json()["sessionToken"]}

            for origin, destination, date in ROUTES:
                search = call_with_retry(
                    lambda: journey.get(
                        f"/search?origin={origin}&destination={destination}&date={date}",
                        headers=headers,
                    )
                )
                if search.status_code != 200:
                    broken.append((day, partner, f"search {origin}-{destination}", search.status_code))
                    continue

                offers = [item["offerId"] for item in search.get_json()["offers"]]

                # The user's criteria are preserved: the same search returns the same offers.
                repeated = call_with_retry(
                    lambda: journey.get(
                        f"/search?origin={origin}&destination={destination}&date={date}",
                        headers=headers,
                    )
                )
                if repeated.status_code != 200:
                    broken.append((day, partner, f"search retry {origin}-{destination}", repeated.status_code))
                    continue
                if [item["offerId"] for item in repeated.get_json()["offers"]] != offers:
                    broken.append((day, partner, f"search criteria lost {origin}-{destination}", repeated.status_code))
                    continue

                booking = call_with_retry(
                    lambda: journey.post(
                        "/book",
                        json={
                            "offerId": offers[0],
                            "agencyId": AGENCY,
                            "idempotencyKey": f"{partner}-{day}-{offers[0]}",
                        },
                        headers=headers,
                    )
                )
                if booking.status_code != 201:
                    broken.append((day, partner, "book", booking.status_code))
                    continue
                completed.append(booking.get_json()["bookingReference"])

        # Move to the next day of the incident window.
        moved = journey.post("/test/clock", json={"advanceSeconds": 86400})
        assert moved.status_code == 200

    assert not broken, f"{len(broken)} of {DAYS * len(PARTNERS) * len(ROUTES)} journeys broke on the gateway: {broken[:4]}"

    # State the failed calls must not damage: every completed booking is readable.
    for reference in completed:
        stored = journey.get(f"/bookings/{reference}")
        assert stored.status_code == 200
        assert stored.get_json()["bookingReference"] == reference
        assert stored.get_json()["status"] in {"Confirmed", "Booked (Confirmed) Offline"}
