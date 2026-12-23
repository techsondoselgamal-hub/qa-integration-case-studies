"""Invented inventory for the mock supplier.

Carrier codes, airport codes, prices and references here are placeholders in
the same style as the synthetic fixtures under cases/, not real airline data.
"""

CURRENCY = "CUR"

CARRIERS = {
    "CA": {"code": "CA", "name": "Carrier Alpha"},
    "CB": {"code": "CB", "name": "Carrier Bravo"},
}

AIRPORTS = {
    "AAA": {"code": "AAA", "name": "Alpha City"},
    "BBB": {"code": "BBB", "name": "Bravo Town"},
    "CCC": {"code": "CCC", "name": "Charlie Bay"},
}

# Each offer carries the priced components a supplier would return. The
# discount is applied to the total, which is what makes the missing line in
# the breakdown (DEF-002) visible.
OFFERS = {
    "OFFER-AAA-BBB-CA-001": {
        "offerId": "OFFER-AAA-BBB-CA-001",
        "carrier": "CA",
        "origin": "AAA",
        "destination": "BBB",
        "departureDate": "2026-03-14",
        "cabin": "Economy",
        "bookingClass": "Y",
        "fare": {
            "currency": CURRENCY,
            "baseFare": 820.00,
            "taxes": 120.00,
            "markup": 40.00,
            "discount": 60.00,
            "total": 920.00,
        },
        "fareBasis": "ALPHA-Y-SYNTHETIC",
        "privateFare": False,
        "segments": [
            {"segmentKey": "SEG-ONE", "marketingCarrier": "CA", "operatingCarrier": "CA",
             "origin": "AAA", "destination": "BBB", "fareInfoRef": "FARE-ONE"},
        ],
        "baggage": {"value": 20, "unit": "Kilograms", "basis": "Weight", "passengerType": "ADT"},
    },
    "OFFER-AAA-BBB-CB-002": {
        "offerId": "OFFER-AAA-BBB-CB-002",
        "carrier": "CB",
        "origin": "AAA",
        "destination": "BBB",
        "departureDate": "2026-03-14",
        "cabin": "Economy",
        "bookingClass": "Y",
        "fare": {
            "currency": CURRENCY,
            "baseFare": 790.00,
            "taxes": 118.50,
            "markup": 45.00,
            "discount": 0.00,
            "total": 953.50,
        },
        "fareBasis": "BRAVO-Y-SYNTHETIC",
        "privateFare": False,
        "segments": [
            {"segmentKey": "SEG-ONE", "marketingCarrier": "CB", "operatingCarrier": "CB",
             "origin": "AAA", "destination": "BBB", "fareInfoRef": "FARE-ONE"},
        ],
        "baggage": {"value": 1, "unit": "Pieces", "basis": "Piece", "passengerType": "ADT"},
    },
    "OFFER-BBB-CCC-CB-003": {
        "offerId": "OFFER-BBB-CCC-CB-003",
        "carrier": "CB",
        "origin": "BBB",
        "destination": "CCC",
        "departureDate": "2026-03-21",
        "cabin": "Economy",
        "bookingClass": "Y",
        "fare": {
            "currency": CURRENCY,
            "baseFare": 1000.00,
            "taxes": 130.00,
            "markup": 50.00,
            "discount": 80.00,
            "total": 1100.00,
        },
        "fareBasis": "MIXED-CA-CB-SYNTHETIC",
        "privateFare": True,
        "segments": [
            {"segmentKey": "SEG-A", "marketingCarrier": "CA", "operatingCarrier": "CA",
             "origin": "AAA", "destination": "BBB", "fareInfoRef": "FARE-ONE"},
            {"segmentKey": "SEG-B", "marketingCarrier": "CB", "operatingCarrier": "CB",
             "origin": "BBB", "destination": "CCC", "fareInfoRef": "FARE-ONE"},
        ],
        "baggage": {"value": 30, "unit": "Kilograms", "basis": "Weight", "passengerType": "ADT"},
    },
}

# Agency wallet used by the booking tests. AGENCY-A is invented.
AGENCIES = {
    "AGENCY-A": {"agencyId": "AGENCY-A", "name": "Agency Alpha (synthetic)", "currency": CURRENCY},
}

# Partner accounts used by the gateway case. Invented.
PARTNER_ACCOUNTS = {
    "PARTNER-A": {"accountId": "PARTNER-A", "name": "Partner Alpha (synthetic)"},
    "PARTNER-B": {"accountId": "PARTNER-B", "name": "Partner Bravo (synthetic)"},
    "PARTNER-C": {"accountId": "PARTNER-C", "name": "Partner Charlie (synthetic)"},
    "PARTNER-D": {"accountId": "PARTNER-D", "name": "Partner Delta (synthetic)"},
}

# Distribution profiles for the manual import case. Invented.
DISTRIBUTION_PROFILES = {
    "PROFILE-A": {
        "profileId": "PROFILE-A",
        "name": "Profile Alpha (synthetic)",
        "market": "EG",
        "authorizedContexts": ["IMPORT-WEB", "IMPORT-API"],
    },
    "PROFILE-B": {
        "profileId": "PROFILE-B",
        "name": "Profile Bravo (synthetic)",
        "market": "AE",
        "authorizedContexts": ["IMPORT-WEB"],
    },
}
