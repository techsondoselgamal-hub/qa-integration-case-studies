"""Case 06 walked from the reservation to the second import context.

The incident was a reservation rejected at the start of manual import with the
matching profile selected, and rejected the same way through another import
context in the same market. This test walks the whole flow in order on one
service instance: create the reservation, import it through the first context,
import it again through the second, then show that the checks still refuse a
context the profile is not authorised for and a reservation that does not map to
the selected profile.
"""

import pytest

from mock_supplier.app import create_app

pytestmark = pytest.mark.defect


@pytest.fixture(scope="module")
def journey():
    """One service instance for the whole flow, so the reservation state carries."""
    application = create_app()
    application.config.update(TESTING=True)
    return application.test_client()


@pytest.mark.xfail(strict=True, reason="DEF-009: the import rejects the reservation at the start, before any check runs")
def test_a_reservation_imports_and_the_checks_still_refuse_the_wrong_cases(journey):
    # Step 1: create the reservation under the known profile.
    created = journey.post("/reservations", json={"profile": "PROFILE-A", "total": 1450.0})
    assert created.status_code == 201
    reference = created.get_json()["reservationId"]

    # Step 2: import it through the first authorised context.
    first = journey.post(
        "/import",
        json={"reservationId": reference, "profile": "PROFILE-A", "context": "IMPORT-WEB"},
    )
    assert first.status_code == 201, f"the first import answered {first.status_code}: {first.get_json()}"
    checks = first.get_json()["checks"]
    assert checks == {
        "authorisation": True,
        "mapping": True,
        "status": True,
        "pricing": True,
        "duplicate": False,
    }, f"the checks reported {checks}"

    # Step 3: the same reservation through the second authorised context is a
    # duplicate, not a rejection, which means the checks ran and the context was allowed.
    second = journey.post(
        "/import",
        json={"reservationId": reference, "profile": "PROFILE-A", "context": "IMPORT-API"},
    )
    assert second.status_code == 409, f"the second context answered {second.status_code}: {second.get_json()}"
    assert second.get_json()["checks"]["authorisation"] is True
    assert second.get_json()["checks"]["duplicate"] is True

    # Step 4: a context the profile is not authorised for is still refused, by name.
    another = journey.post("/reservations", json={"profile": "PROFILE-A", "total": 980.0}).get_json()
    unauthorised = journey.post(
        "/import",
        json={"reservationId": another["reservationId"], "profile": "PROFILE-A", "context": "IMPORT-MANUAL"},
    )
    assert unauthorised.status_code == 403
    assert unauthorised.get_json()["checks"]["authorisation"] is False

    # Step 5: a reservation created under another profile does not map to this one.
    other = journey.post("/reservations", json={"profile": "PROFILE-B", "total": 1200.0}).get_json()
    mismatched = journey.post(
        "/import",
        json={"reservationId": other["reservationId"], "profile": "PROFILE-A", "context": "IMPORT-WEB"},
    )
    assert mismatched.status_code == 422
    assert mismatched.get_json()["checks"]["mapping"] is False
