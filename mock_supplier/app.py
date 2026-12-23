"""Mock supplier API used by the QA integration case studies.

The service answers the same questions a travel supplier API answers during a
booking: search, fare rules, baggage, hold, book, ticket issuance and booking
status. Several defects are deliberately seeded in it, each one described in
mock_supplier/defects.py and caught by a test marked as an expected failure.

Run it with:  flask --app mock_supplier.app run
"""

from __future__ import annotations

import itertools
import zlib

from flask import Flask, Response, jsonify, request

from . import defects
from .data import AGENCIES, AIRPORTS, CARRIERS, CURRENCY, DISTRIBUTION_PROFILES, OFFERS, PARTNER_ACCOUNTS


# The simulated clock starts here. The gateway case walks three days of
# recurrence by moving it, rather than waiting three real days.
CLOCK_START = 1_800_000_000
INCIDENT_WINDOW_SECONDS = 72 * 3600


def _new_state():
    return {
        "wallet": {},
        "bookings": {},
        "idempotency": {},
        "ticket_attempts": {},
        "confirmations": {},
        "sessions": {},
        "holds": {},
        "otp": {},
        "reservations": {},
        "imported": set(),
        "providers": {"CA": True, "CB": True},
        "clock": {"now": CLOCK_START},
        "booking_seq": itertools.count(1001),
        "ticket_seq": itertools.count(5001),
        "confirmation_seq": itertools.count(5001),
        "session_seq": itertools.count(7001),
        "otp_seq": itertools.count(9001),
        "reservation_seq": itertools.count(3001),
    }


def create_app():
    app = Flask(__name__)
    app.json.sort_keys = False
    app.extensions["supplier"] = _new_state()
    state = app.extensions["supplier"]

    def debit(agency_id, booking_reference, amount, kind, confirmation_id=None):
        entry = {
            "bookingReference": booking_reference,
            "confirmationId": confirmation_id,
            "amount": amount,
            "currency": CURRENCY,
            "kind": kind,
        }
        state["wallet"].setdefault(agency_id, []).append(entry)
        return entry

    def debits_for(agency_id, booking_reference):
        return [
            entry for entry in state["wallet"].get(agency_id, [])
            if entry["bookingReference"] == booking_reference
        ]

    def search_baggage(offer):
        allowance = offer["baggage"]
        if allowance["basis"] == "Piece":
            return {"pieces": allowance["value"], "weightKg": None}
        if defects.enabled("DEF-003"):
            return {"pieces": 2, "weightKg": 23}
        return {"pieces": 1, "weightKg": allowance["value"]}

    def rule_quote(offer, stage="hold", fare_owner_missing=False):
        """The discount the carrier-selection rule produces for this offer at this stage.

        One itinerary-level rule: the plating carrier owns the commercial
        calculation. When the fare owner is missing, the rule falls back to the
        first segment's marketing carrier and says so, so the fallback is
        traceable rather than silent.
        """
        plating = offer["carrier"]
        if fare_owner_missing:
            carrier = offer["segments"][0]["marketingCarrier"]
            basis = "fallback:first-segment-marketing-carrier"
        elif stage == "execute" and defects.enabled("DEF-007"):
            carrier = offer["segments"][0]["marketingCarrier"]
            basis = "execution:first-segment-marketing-carrier"
        else:
            carrier = plating
            basis = "plating-carrier"

        fare = offer["fare"]
        discount = fare["discount"] if carrier == plating else 0.0
        total = round(fare["baseFare"] + fare["taxes"] + fare["markup"] - discount, 2)
        return {
            "stage": stage,
            "carrier": carrier,
            "basis": basis,
            "discount": discount,
            "total": total,
        }

    def offer_summary(offer):
        return {
            "offerId": offer["offerId"],
            "carrier": offer["carrier"],
            "carrierName": CARRIERS[offer["carrier"]]["name"],
            "origin": offer["origin"],
            "destination": offer["destination"],
            "departureDate": offer["departureDate"],
            "cabin": offer["cabin"],
            "bookingClass": offer["bookingClass"],
            "currency": offer["fare"]["currency"],
            "total": offer["fare"]["total"],
            "segmentCount": len(offer["segments"]),
            "baggageSummary": search_baggage(offer),
        }

    def session_account():
        """The partner account behind this request, if it carries a session."""
        token = request.headers.get("X-Partner-Session")
        if not token:
            return None
        return state["sessions"].get(token)

    def gateway_fault(account_id, endpoint):
        """True when the shared gateway is failing for this account, endpoint and hour.

        The pattern is deterministic, so a retry in the same hour hits the same
        failing dependency, which is what made the incident recur instead of
        clearing on its own. It only applies inside the incident window and only
        to partner sessions, so the other cases are unaffected.
        """
        if not defects.enabled("DEF-004"):
            return False
        elapsed = state["clock"]["now"] - CLOCK_START
        if elapsed >= INCIDENT_WINDOW_SECONDS:
            return False
        hour = elapsed // 3600
        return zlib.crc32(f"{account_id}:{endpoint}:{hour}".encode()) % 3 == 0

    def gateway_error():
        return jsonify({"error": "Bad Gateway", "message": "Upstream host unavailable"}), 502

    @app.post("/login")
    def login():
        body = request.get_json(silent=True) or {}
        account_id = body.get("accountId")
        if account_id not in PARTNER_ACCOUNTS:
            return jsonify({
                "error": "invalid_account",
                "message": "accountId is required and must exist",
                "knownAccounts": sorted(PARTNER_ACCOUNTS),
            }), 400
        if gateway_fault(account_id, "login"):
            return gateway_error()
        token = f"SESSION-{next(state['session_seq'])}"
        state["sessions"][token] = account_id
        return jsonify({"accountId": account_id, "sessionToken": token, "status": "Authenticated"}), 201

    @app.post("/test/clock")
    def test_clock():
        """Test hook: move the mock's simulated clock. Synthetic service only."""
        body = request.get_json(silent=True) or {}
        advance = int(body.get("advanceSeconds", 0))
        state["clock"]["now"] += advance
        elapsed = state["clock"]["now"] - CLOCK_START
        return jsonify({
            "now": state["clock"]["now"],
            "elapsedSeconds": elapsed,
            "day": elapsed // 86400,
            "insideIncidentWindow": elapsed < INCIDENT_WINDOW_SECONDS,
        })

    @app.get("/")
    def index():
        return jsonify({
            "service": "mock-supplier",
            "notice": "Synthetic service for a QA portfolio. Every carrier, airport, price and reference is invented.",
            "endpoints": [
                "GET /health",
                "GET /search?origin=AAA&destination=BBB&date=2026-03-14",
                "GET /offers/<offer_id>/fare-rules",
                "GET /offers/<offer_id>/pricing.xml",
                "GET /offers/<offer_id>/baggage",
                "POST /hold",
                "POST /book",
                "POST /ticket",
                "GET /bookings/<booking_reference>",
                "GET /wallet/<agency_id>",
                "POST /confirmations",
                "GET /statements/<agency_id>",
                "POST /login",
                "POST /test/clock",
                "GET /holds/<booking_reference>",
                "POST /reconcile",
                "GET /supplier/availability",
                "GET /supplier/check",
                "POST /config/providers",
                "GET /channels/<channel_id>/price",
                "GET /offers/<offer_id>/rules",
                "GET /offers/<offer_id>/rule",
                "POST /otp/request",
                "POST /otp/<request_id>/resend",
                "POST /otp/<request_id>/verify",
                "POST /reservations",
                "POST /import",
            ],
            "seededDefects": sorted(defects.SEEDED_DEFECTS),
        })

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "mock-supplier", "synthetic": True})

    @app.get("/search")
    def search():
        account = session_account()
        if account and gateway_fault(account, "search"):
            return gateway_error()

        origin = (request.args.get("origin") or "").upper()
        destination = (request.args.get("destination") or "").upper()
        date = request.args.get("date")

        if origin not in AIRPORTS or destination not in AIRPORTS:
            return jsonify({
                "error": "invalid_route",
                "message": "origin and destination must be known airport codes",
                "knownAirports": sorted(AIRPORTS),
            }), 400

        matches = [
            offer for offer in OFFERS.values()
            if offer["origin"] == origin
            and offer["destination"] == destination
            and (date is None or offer["departureDate"] == date)
        ]

        disabled = {code for code, on in state["providers"].items() if not on}
        matches = [offer for offer in matches if offer["carrier"] not in disabled]

        carriers = {offer["carrier"] for offer in matches}
        if defects.enabled("DEF-001") and len(carriers) > 1:
            keep = sorted(carriers)[0]
            matches = [offer for offer in matches if offer["carrier"] == keep]

        return jsonify({
            "origin": origin,
            "destination": destination,
            "date": date,
            "currency": CURRENCY,
            "offers": [offer_summary(offer) for offer in matches],
        })

    @app.get("/offers/<offer_id>/fare-rules")
    def fare_rules(offer_id):
        offer = OFFERS.get(offer_id)
        if offer is None:
            return jsonify({"error": "unknown_offer", "offerId": offer_id}), 404

        fare = offer["fare"]
        reported_discount = 0.00 if defects.enabled("DEF-002") else fare["discount"]
        components = {
            "baseFare": fare["baseFare"],
            "taxes": fare["taxes"],
            "markup": fare["markup"],
            "discount": reported_discount,
        }
        # The discount is subtracted from the other components, which is how the
        # total is built in data.py. Adding it would make the card unreconcilable
        # even with the defect fixed.
        components_total = round(
            components["baseFare"] + components["taxes"] + components["markup"] - components["discount"], 2
        )

        return jsonify({
            "offerId": offer_id,
            "currency": fare["currency"],
            "components": components,
            "componentsTotal": components_total,
            "total": fare["total"],
            "reconciles": components_total == fare["total"],
            "fareBasis": offer["fareBasis"],
            "privateFare": offer["privateFare"],
            "conditions": {
                "carrier": offer["carrier"],
                "market": f"{offer['origin']}-{offer['destination']}",
                "cabin": offer["cabin"],
                "bookingClass": offer["bookingClass"],
                "ruleStatus": "Active",
            },
        })

    @app.get("/offers/<offer_id>/pricing.xml")
    def pricing_xml(offer_id):
        offer = OFFERS.get(offer_id)
        if offer is None:
            return jsonify({"error": "unknown_offer", "offerId": offer_id}), 404

        fare = offer["fare"]
        segments = "\n".join(
            '    <Segment key="{key}" marketingCarrier="{mc}" operatingCarrier="{oc}" '
            'origin="{o}" destination="{d}" fareInfoRef="{f}" />'.format(
                key=segment["segmentKey"],
                mc=segment["marketingCarrier"],
                oc=segment["operatingCarrier"],
                o=segment["origin"],
                d=segment["destination"],
                f=segment["fareInfoRef"],
            )
            for segment in offer["segments"]
        )
        body = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<!-- Synthetic, reduced example. It is not a production supplier payload. -->\n"
            "<AirPriceResult>\n"
            "  <Itinerary>\n"
            f"{segments}\n"
            "  </Itinerary>\n"
            "  <AirPricingInfo\n"
            f'      platingCarrier="{offer["carrier"]}"\n'
            f'      pricingMethod="{"GuaranteedUsingAirlinePrivateFare" if offer["privateFare"] else "Guaranteed"}"\n'
            f'      totalPrice="{fare["currency"]} {fare["total"]:.2f}">\n'
            f'    <FareInfo key="{offer["fareBasis"]}" privateFare="{"AirlinePrivateFare" if offer["privateFare"] else "PublicFare"}" '
            f'negotiatedFare="{"true" if offer["privateFare"] else "false"}" accountCode="SYNTHETIC" />\n'
            f'    <Brand carrier="{offer["carrier"]}" name="SYNTHETIC {offer["cabin"].upper()}" />\n'
            "  </AirPricingInfo>\n"
            "</AirPriceResult>\n"
        )
        return Response(body, mimetype="application/xml")

    @app.get("/offers/<offer_id>/baggage")
    def baggage(offer_id):
        offer = OFFERS.get(offer_id)
        if offer is None:
            return jsonify({"error": "unknown_offer", "offerId": offer_id}), 404

        allowance = offer["baggage"]

        return jsonify({
            "notice": "Synthetic reduced example; not a production supplier payload",
            "offerId": offer_id,
            "baggageAllowances": [
                {
                    "type": "CheckedBag",
                    "passengerType": allowance["passengerType"],
                    "segmentReferences": [segment["segmentKey"] for segment in offer["segments"]],
                    "measurement": {
                        "value": allowance["value"],
                        "unit": allowance["unit"],
                        "basis": allowance["basis"],
                    },
                }
            ],
        })

    @app.post("/hold")
    def hold():
        body = request.get_json(silent=True) or {}
        offer = OFFERS.get(body.get("offerId"))
        idempotency_key = body.get("idempotencyKey")
        if offer is None:
            return jsonify({"error": "invalid_offer", "message": "offerId is required and must exist"}), 400

        if idempotency_key:
            existing = state["idempotency"].get(("hold", idempotency_key))
            if existing:
                return jsonify(state["holds"][existing]), 200

        reference = f"HLD-{next(state['booking_seq'])}"
        status = "Hold Offline" if defects.enabled("DEF-005") else "Held"
        record = {
            "bookingReference": reference,
            "offerId": offer["offerId"],
            "carrier": offer["carrier"],
            "status": status,
            "total": offer["fare"]["total"],
            "rule": rule_quote(offer, "hold"),
        }
        state["holds"][reference] = record
        state["bookings"][reference] = record
        if idempotency_key:
            state["idempotency"][("hold", idempotency_key)] = reference

        if body.get("timeoutAfterSuccess"):
            record["status"] = "Uncertain"
            return jsonify({
                "error": "upstream_timeout",
                "message": "The supplier accepted the hold but the response timed out. Retry with the same idempotency key.",
            }), 504
        return jsonify(record), 201

    @app.get("/holds/<reference>")
    def hold_status(reference):
        record = state["holds"].get(reference)
        if record is None:
            return jsonify({"error": "unknown_hold", "bookingReference": reference}), 404
        return jsonify(record)

    @app.post("/reconcile")
    def reconcile():
        """Resolve a record whose supplier answer never arrived."""
        body = request.get_json(silent=True) or {}
        reference = body.get("bookingReference")
        record = state["bookings"].get(reference)
        if record is None:
            return jsonify({"error": "unknown_booking", "bookingReference": reference}), 404
        if record.get("status") != "Uncertain":
            return jsonify(record), 200

        is_hold = reference.startswith("HLD-")
        if is_hold:
            record["status"] = "Hold Offline" if defects.enabled("DEF-005") else "Held"
        else:
            record["status"] = "Booked (Confirmed) Offline" if defects.enabled("DEF-005") else "Confirmed"
        record["reconciled"] = True
        return jsonify(record), 200

    OTP_COOLDOWN_SECONDS = 60
    OTP_EXPIRY_SECONDS = 300
    OTP_ATTEMPT_LIMIT = 3

    def dispatch_otp(record):
        """Generate a code and send it on every configured channel.

        One shared dispatch step for both channels, which is why a failure in it
        takes email and SMS down together rather than one at a time.
        """
        now = state["clock"]["now"]
        record["code"] = f"{next(state['otp_seq'])}"
        record["issuedAt"] = now
        record["expiresAt"] = now + OTP_EXPIRY_SECONDS
        record["lastSentAt"] = now
        record["attempts"] = 0
        record["locked"] = False
        status = "dispatch_failed" if defects.enabled("DEF-008") else "delivered"
        record["deliveries"] = [
            {"channel": channel, "status": status, "at": now}
            for channel in record["channels"]
        ]
        return record["deliveries"]

    @app.post("/reservations")
    def create_reservation():
        """A reservation created under a distribution profile, before import."""
        body = request.get_json(silent=True) or {}
        profile_id = body.get("profile")
        profile = DISTRIBUTION_PROFILES.get(profile_id)
        if profile is None:
            return jsonify({"error": "unknown_profile", "profile": profile_id}), 404
        total = float(body.get("total", 0))
        reference = f"RSV-{next(state['reservation_seq'])}"
        reservation = {
            "reservationId": reference,
            "profile": profile_id,
            "market": profile["market"],
            "status": "New",
            "total": total,
            "currency": CURRENCY,
        }
        state["reservations"][reference] = reservation
        return jsonify(reservation), 201

    @app.post("/import")
    def import_reservation():
        """Import a reservation, running the checks the case names, in order."""
        body = request.get_json(silent=True) or {}
        reservation = state["reservations"].get(body.get("reservationId"))
        if reservation is None:
            return jsonify({"error": "unknown_reservation", "reservationId": body.get("reservationId")}), 404

        if defects.enabled("DEF-009"):
            return jsonify({
                "status": "rejected",
                "stage": "start",
                "message": "The reservation was rejected at the start of the import",
                "checks": {},
            }), 422

        profile_id = body.get("profile")
        context = body.get("context")
        profile = DISTRIBUTION_PROFILES.get(profile_id)
        checks = {
            "authorisation": bool(profile and context in profile["authorizedContexts"]),
            "mapping": bool(
                profile
                and reservation["profile"] == profile_id
                and reservation["market"] == profile["market"]
            ),
            "status": reservation["status"] == "New",
            "pricing": reservation["total"] > 0,
            "duplicate": reservation["reservationId"] in state["imported"],
        }

        if not checks["authorisation"]:
            return jsonify({"status": "rejected", "checks": checks}), 403
        if checks["duplicate"]:
            return jsonify({"status": "duplicate", "reservationId": reservation["reservationId"], "checks": checks}), 409
        if not (checks["mapping"] and checks["status"] and checks["pricing"]):
            return jsonify({"status": "rejected", "checks": checks}), 422

        state["imported"].add(reservation["reservationId"])
        reservation["status"] = "Imported"
        return jsonify({
            "status": "imported",
            "reservationId": reservation["reservationId"],
            "profile": profile_id,
            "context": context,
            "checks": checks,
        }), 201

    @app.post("/otp/request")
    def otp_request():
        body = request.get_json(silent=True) or {}
        account_id = body.get("accountId")
        channels = body.get("channels") or ["email", "sms"]
        if not account_id:
            return jsonify({"error": "invalid_account", "message": "accountId is required"}), 400
        if not channels:
            return jsonify({"error": "invalid_channels", "message": "at least one channel is required"}), 400

        request_id = f"OTP-{next(state['otp_seq'])}"
        record = {"requestId": request_id, "accountId": account_id, "channels": list(channels)}
        deliveries = dispatch_otp(record)
        state["otp"][request_id] = record
        return jsonify({
            "notice": "Synthetic service: the code is returned here so a test can verify it.",
            "requestId": request_id,
            "accountId": account_id,
            "channels": record["channels"],
            "deliveries": deliveries,
            "code": record["code"],
            "expiresAt": record["expiresAt"],
            "cooldownSeconds": OTP_COOLDOWN_SECONDS,
        }), 201

    @app.post("/otp/<request_id>/resend")
    def otp_resend(request_id):
        record = state["otp"].get(request_id)
        if record is None:
            return jsonify({"error": "unknown_request", "requestId": request_id}), 404

        elapsed = state["clock"]["now"] - record["lastSentAt"]
        if elapsed < OTP_COOLDOWN_SECONDS:
            return jsonify({
                "error": "cooldown",
                "message": "A code was sent moments ago",
                "retryAfterSeconds": OTP_COOLDOWN_SECONDS - elapsed,
            }), 429

        deliveries = dispatch_otp(record)
        return jsonify({
            "requestId": request_id,
            "deliveries": deliveries,
            "code": record["code"],
            "expiresAt": record["expiresAt"],
        }), 200

    @app.post("/otp/<request_id>/verify")
    def otp_verify(request_id):
        record = state["otp"].get(request_id)
        if record is None:
            return jsonify({"error": "unknown_request", "requestId": request_id}), 404
        if record["locked"]:
            return jsonify({"error": "locked", "message": "Too many attempts"}), 423
        if state["clock"]["now"] >= record["expiresAt"]:
            return jsonify({"error": "expired", "message": "The code has expired"}), 410

        body = request.get_json(silent=True) or {}
        if body.get("code") != record["code"]:
            record["attempts"] += 1
            if record["attempts"] >= OTP_ATTEMPT_LIMIT:
                record["locked"] = True
                return jsonify({"error": "locked", "message": "Too many attempts"}), 423
            return jsonify({
                "error": "invalid_code",
                "attemptsRemaining": OTP_ATTEMPT_LIMIT - record["attempts"],
            }), 401

        return jsonify({"requestId": request_id, "status": "verified"}), 200

    @app.get("/supplier/availability")
    def supplier_availability():
        """What the provider's own channel shows, independent of the platform."""
        provider = (request.args.get("provider") or "").upper()
        origin = (request.args.get("origin") or "").upper()
        destination = (request.args.get("destination") or "").upper()
        date = request.args.get("date")
        if provider not in CARRIERS:
            return jsonify({"error": "unknown_provider", "provider": provider}), 404
        offers = [
            {"offerId": offer["offerId"], "carrier": offer["carrier"], "total": offer["fare"]["total"]}
            for offer in OFFERS.values()
            if offer["carrier"] == provider
            and offer["origin"] == origin
            and offer["destination"] == destination
            and (date is None or offer["departureDate"] == date)
        ]
        return jsonify({"provider": provider, "origin": origin, "destination": destination, "date": date, "offers": offers})

    @app.get("/supplier/check")
    def supplier_check():
        """The internal supplier check: does the provider answer with usable offers?"""
        provider = (request.args.get("provider") or "").upper()
        origin = (request.args.get("origin") or "").upper()
        destination = (request.args.get("destination") or "").upper()
        date = request.args.get("date")
        if provider not in CARRIERS:
            return jsonify({"error": "unknown_provider", "provider": provider}), 404
        if not state["providers"].get(provider, True):
            return jsonify({"provider": provider, "status": "disabled", "offers": 0}), 200
        if defects.enabled("DEF-001"):
            return jsonify({
                "provider": provider,
                "status": "error",
                "message": "The supplier channel returned an error instead of a usable offer response",
            }), 200
        count = sum(
            1 for offer in OFFERS.values()
            if offer["carrier"] == provider
            and offer["origin"] == origin
            and offer["destination"] == destination
            and (date is None or offer["departureDate"] == date)
        )
        return jsonify({"provider": provider, "status": "ok", "offers": count}), 200

    @app.post("/config/providers")
    def configure_provider():
        """Test hook: switch a provider on or off, the way an integration is disabled."""
        body = request.get_json(silent=True) or {}
        provider = (body.get("provider") or "").upper()
        if provider not in CARRIERS:
            return jsonify({"error": "unknown_provider", "provider": provider}), 404
        state["providers"][provider] = bool(body.get("enabled", True))
        return jsonify({"providers": state["providers"]}), 200

    @app.get("/channels/<channel_id>/price")
    def channel_price(channel_id):
        """A reference amount for the same offer from another distribution channel."""
        offer = OFFERS.get(request.args.get("offerId"))
        if offer is None:
            return jsonify({"error": "unknown_offer"}), 404
        return jsonify({
            "channel": channel_id,
            "offerId": offer["offerId"],
            "currency": offer["fare"]["currency"],
            "total": offer["fare"]["total"],
        })

    @app.get("/offers/<offer_id>/rule")
    def rule(offer_id):
        """The carrier-selection rule applied to this offer at a named stage."""
        offer = OFFERS.get(offer_id)
        if offer is None:
            return jsonify({"error": "unknown_offer", "offerId": offer_id}), 404
        stage = request.args.get("stage", "hold")
        missing = request.args.get("fareOwner") == "missing"
        return jsonify({"offerId": offer_id, **rule_quote(offer, stage, missing)})

    @app.get("/offers/<offer_id>/rules")
    def rules(offer_id):
        """Whether the offer's discount rule applies to a given booking class."""
        offer = OFFERS.get(offer_id)
        if offer is None:
            return jsonify({"error": "unknown_offer", "offerId": offer_id}), 404
        booking_class = request.args.get("bookingClass") or offer["bookingClass"]
        eligible = booking_class == offer["bookingClass"]
        return jsonify({
            "offerId": offer_id,
            "bookingClass": booking_class,
            "eligible": eligible,
            "discount": offer["fare"]["discount"] if eligible else 0.0,
        })

    @app.post("/book")
    def book():
        account = session_account()
        if account and gateway_fault(account, "book"):
            return gateway_error()

        body = request.get_json(silent=True) or {}
        offer = OFFERS.get(body.get("offerId"))
        agency_id = body.get("agencyId")
        idempotency_key = body.get("idempotencyKey")

        if offer is None:
            return jsonify({"error": "invalid_offer", "message": "offerId is required and must exist"}), 400
        if agency_id not in AGENCIES:
            return jsonify({
                "error": "invalid_agency",
                "message": "agencyId is required and must exist",
                "knownAgencies": sorted(AGENCIES),
            }), 400

        if idempotency_key:
            existing = state["idempotency"].get((agency_id, idempotency_key))
            if existing and not defects.enabled("DEF-006"):
                return jsonify(state["bookings"][existing]), 200

        reference = f"BKG-{next(state['booking_seq'])}"
        status = "Booked (Confirmed) Offline" if defects.enabled("DEF-005") else "Confirmed"
        amount = offer["fare"]["total"]

        confirmation = {
            "confirmationId": f"CNF-{next(state['confirmation_seq'])}",
            "bookingReference": reference,
            "agencyId": agency_id,
            "amount": amount,
            "currency": CURRENCY,
            "status": "Confirmed",
        }
        state["confirmations"][confirmation["confirmationId"]] = {
            "bookingReference": reference,
            "agencyId": agency_id,
            "reads": 0,
        }

        debit(agency_id, reference, amount, "booking", confirmation["confirmationId"])

        booking = {
            "bookingReference": reference,
            "offerId": offer["offerId"],
            "agencyId": agency_id,
            "carrier": offer["carrier"],
            "status": status,
            "amount": amount,
            "currency": CURRENCY,
            "ticketNumber": None,
            "supplierConfirmation": confirmation,
            "baggageAllowance": dict(offer["baggage"]),
            "rule": rule_quote(offer, "execute"),
        }
        state["bookings"][reference] = booking
        if idempotency_key:
            state["idempotency"][(agency_id, idempotency_key)] = reference
        if body.get("timeoutAfterSuccess"):
            return jsonify({
                "error": "upstream_timeout",
                "message": "The supplier accepted the booking but the response timed out. Retry with the same idempotency key.",
            }), 504
        return jsonify(booking), 201

    @app.post("/confirmations")
    def ingest_confirmation():
        """The receiving side reads a supplier confirmation for a booking.

        A correct receiver processes one confirmation once. DEF-006 makes it
        write a wallet debit every time the same confirmation is read, which is
        the duplicate read behind case 05.
        """
        body = request.get_json(silent=True) or {}
        confirmation_id = body.get("confirmationId")
        record = state["confirmations"].get(confirmation_id)
        if record is None:
            return jsonify({"error": "unknown_confirmation", "confirmationId": confirmation_id}), 404

        booking = state["bookings"][record["bookingReference"]]
        record["reads"] += 1

        # The first read confirms the debit already written at booking time.
        # A second read of the same confirmation must be a no-op; with DEF-006
        # it writes the duplicate deduction the incident showed.
        if defects.enabled("DEF-006") and record["reads"] > 1:
            debit(record["agencyId"], record["bookingReference"], booking["amount"], "confirmation_read", confirmation_id)
            debited = True
        else:
            debited = False

        return jsonify({
            "confirmationId": confirmation_id,
            "bookingReference": record["bookingReference"],
            "processed": True,
            "reads": record["reads"],
            "debited": debited,
            "debitCount": len(debits_for(record["agencyId"], record["bookingReference"])),
        }), 201 if debited else 200

    @app.get("/statements/<agency_id>")
    def statement(agency_id):
        if agency_id not in AGENCIES:
            return jsonify({"error": "unknown_agency", "agencyId": agency_id}), 404

        entries = state["wallet"].get(agency_id, [])
        seen = {}
        for entry in entries:
            key = entry["confirmationId"] or entry["bookingReference"]
            seen[key] = seen.get(key, 0) + 1

        lines = []
        for entry in entries:
            key = entry["confirmationId"] or entry["bookingReference"]
            lines.append({
                "bookingReference": entry["bookingReference"],
                "confirmationId": entry["confirmationId"],
                "amount": entry["amount"],
                "currency": entry["currency"],
                "kind": entry["kind"],
                "duplicate": seen[key] > 1,
            })

        return jsonify({
            "agencyId": agency_id,
            "currency": CURRENCY,
            "balance": round(sum(entry["amount"] for entry in entries), 2),
            "lineCount": len(lines),
            "lines": lines,
        })

    @app.post("/ticket")
    def ticket():
        account = session_account()
        if account and gateway_fault(account, "ticket"):
            return gateway_error()

        body = request.get_json(silent=True) or {}
        reference = body.get("bookingReference")
        booking = state["bookings"].get(reference)
        if booking is None:
            return jsonify({"error": "unknown_booking", "bookingReference": reference}), 404

        attempts = state["ticket_attempts"].get(reference, 0) + 1
        state["ticket_attempts"][reference] = attempts

        if defects.enabled("DEF-004") and attempts <= 2:
            return jsonify({"error": "Bad Gateway", "message": "Upstream host unavailable"}), 502

        number = f"TKT-{next(state['ticket_seq'])}"
        booking["ticketNumber"] = number
        return jsonify({"bookingReference": reference, "ticketNumber": number, "status": "Issued"}), 201

    @app.get("/bookings/<reference>")
    def booking_status(reference):
        booking = state["bookings"].get(reference)
        if booking is None:
            return jsonify({"error": "unknown_booking", "bookingReference": reference}), 404

        agency_id = booking.get("agencyId")
        debits = [
            entry for entry in state["wallet"].get(agency_id, [])
            if entry["bookingReference"] == reference
        ]
        return jsonify({**booking, "debits": debits, "debitCount": len(debits)})

    @app.get("/wallet/<agency_id>")
    def wallet(agency_id):
        if agency_id not in AGENCIES:
            return jsonify({"error": "unknown_agency", "agencyId": agency_id}), 404

        debits = state["wallet"].get(agency_id, [])
        balance = round(sum(entry["amount"] for entry in debits), 2)
        return jsonify({
            "agencyId": agency_id,
            "currency": CURRENCY,
            "balance": balance,
            "debitCount": len(debits),
            "debits": debits,
        })

    return app
