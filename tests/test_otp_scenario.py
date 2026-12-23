"""Case 09 walked from the request to the lockout.

The incident was one-time passwords that stopped arriving on email and SMS at
the same time, which pointed at the dispatch step the two channels share rather
than at one inbox or one network. This test walks the flow in order on one
service instance: request, dispatch on both channels, a resend inside the
cooldown, a resend after it, expiry, and the attempt limit.
"""

import pytest

from mock_supplier.app import create_app

ACCOUNT = "PARTNER-A"

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole flow, so the code and the clock persist."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


def advance(journey, seconds):
    moved = journey.post("/test/clock", json={"advanceSeconds": seconds})
    assert moved.status_code == 200


@pytest.mark.xfail(strict=True, reason="DEF-008: the shared dispatch step fails, so neither channel delivers the code")
def test_a_code_reaches_both_channels_and_the_limits_hold(journey):
    # Step 1: request a code on both channels.
    requested = journey.post("/otp/request", json={"accountId": ACCOUNT, "channels": ["email", "sms"]})
    assert requested.status_code == 201
    body = requested.get_json()
    request_id = body["requestId"]
    deliveries = {item["channel"]: item["status"] for item in body["deliveries"]}

    # Step 2: both channels must carry the code, and neither may fail on its own.
    assert deliveries == {"email": "delivered", "sms": "delivered"}, (
        f"the code was generated but the channels reported {deliveries}"
    )

    # Step 3: a resend inside the cooldown is refused and says how long to wait.
    too_soon = journey.post(f"/otp/{request_id}/resend")
    assert too_soon.status_code == 429
    assert too_soon.get_json()["retryAfterSeconds"] > 0

    # Step 4: after the cooldown, the resend goes out on both channels again.
    advance(journey, 61)
    resent = journey.post(f"/otp/{request_id}/resend")
    assert resent.status_code == 200
    code = resent.get_json()["code"]
    assert {item["status"] for item in resent.get_json()["deliveries"]} == {"delivered"}

    # Step 5: a code past its expiry is refused rather than accepted.
    advance(journey, 301)
    expired = journey.post(f"/otp/{request_id}/verify", json={"code": code})
    assert expired.status_code == 410
    assert expired.get_json()["error"] == "expired"

    # Step 6: the attempt limit locks the request instead of allowing endless guesses.
    fresh = journey.post("/otp/request", json={"accountId": ACCOUNT, "channels": ["email", "sms"]}).get_json()
    attempts = [
        journey.post(f"/otp/{fresh['requestId']}/verify", json={"code": "000000"}).status_code
        for _ in range(3)
    ]
    assert attempts == [401, 401, 423], f"the attempt limit answered {attempts}"

    # Step 7: and the correct code does not unlock a locked request.
    still_locked = journey.post(f"/otp/{fresh['requestId']}/verify", json={"code": fresh["code"]})
    assert still_locked.status_code == 423
