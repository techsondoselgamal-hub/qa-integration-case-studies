"""Register of the defects deliberately seeded in the mock supplier.

Each entry names the case study the defect comes from, the endpoint that
carries it, and the behaviour a correct implementation would show. The test
suite marks the matching test with @pytest.mark.xfail(strict=True), so a
clean run is green and fixing a defect turns the suite red until the marker
is removed.
"""

SEEDED_DEFECTS = {
    "DEF-001": {
        "case": "02-missing-supplier-results",
        "endpoint": "GET /search",
        "summary": "Offers from a second carrier silently disappear from a multi-carrier search.",
        "expected": "Every carrier with availability for the route and date is returned.",
        "enabled": True,
    },
    "DEF-002": {
        "case": "03-fare-discount-mismatch",
        "endpoint": "GET /offers/<offer_id>/fare-rules",
        "summary": "The applied discount is inside the total but reported as zero in the fare breakdown.",
        "expected": "The breakdown reports the discount it applied, so the components reconcile with the total.",
        "enabled": True,
    },
    "DEF-003": {
        "case": "08-baggage-allowance-mismatch",
        "endpoint": "GET /offers/<offer_id>/baggage",
        "summary": "Search advertises two checked bags of 23 kg each while the supplier allowance for the same offer is 20 kg.",
        "expected": "The allowance shown at search matches the supplier allowance for the same offer.",
        "enabled": True,
    },
    "DEF-004": {
        "case": "01-recurring-gateway-failures",
        "endpoint": "POST /ticket",
        "summary": "The first two ticket attempts return a generic 502 before one succeeds.",
        "expected": "A ticket request either issues a ticket or returns a specific, traceable error.",
        "enabled": True,
    },
    "DEF-005": {
        "case": "07-booking-status-mismatch",
        "endpoint": "POST /hold, POST /book",
        "summary": "A hold returns 'Hold Offline' and an immediate booking returns 'Booked (Confirmed) Offline'.",
        "expected": "Each outcome maps to one unambiguous state: Held, Confirmed or Failed.",
        "enabled": True,
    },
    "DEF-009": {
        "case": "06-manual-reservation-import",
        "endpoint": "POST /import",
        "summary": "The import rejects the reservation at the start, before any of the authorisation, mapping, status, pricing or duplicate checks run, in every context.",
        "expected": "The import runs the checks in order and reports which one failed, so an authorised profile and context imports and a real problem names itself.",
        "enabled": True,
    },
    "DEF-008": {
        "case": "09-otp-delivery-interruption",
        "endpoint": "POST /otp/request, POST /otp/<request_id>/resend",
        "summary": "The shared dispatch step fails, so the code is generated but never leaves the platform on either channel.",
        "expected": "A generated code is dispatched on every configured channel, and a failed channel is reported as a channel failure rather than a silent non-delivery.",
        "enabled": True,
    },
    "DEF-007": {
        "case": "04-mixed-carrier-rule-consistency",
        "endpoint": "POST /hold, POST /book",
        "summary": "The execution stage recalculates the discount with the first segment's marketing carrier instead of the plating carrier the hold used.",
        "expected": "One carrier-selection rule is used for the same itinerary at every stage, with a documented fallback when the fare owner is missing.",
        "enabled": True,
    },
    "DEF-006": {
        "case": "05-duplicate-wallet-deduction",
        "endpoint": "POST /book",
        "summary": "A supplier confirmation read twice is processed twice, so one booking leaves two wallet debits, and a repeated booking request with the same idempotency key books and debits again.",
        "expected": "One confirmation is processed once and one booking leaves one debit, whether the confirmation is read again or the request is retried.",
        "enabled": True,
    },
}


def enabled(defect_id):
    """True when the named defect is currently seeded in the mock."""
    return SEEDED_DEFECTS[defect_id]["enabled"]
