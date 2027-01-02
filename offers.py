"""
Turns Amadeus replies into simple offers for the pages.

Amadeus sends each flight offer as one complete trip: one "itinerary" for
a one-way trip, two for a return trip, with the total price for everyone.
This file reads those offers. markup.py then adds Jettofly's service fee.

Each offer it returns looks like this:
    {
        "id": "1",
        "airline": "Kenya Airways", "airline_code": "KQ",
        "price": 490.0, "price_text": "$490",       (what the customer pays)
        "base": 360.0, "taxes": 110.0, "fee": 20.0,  (how that price is made up)
        "currency": "USD",
        "brand": "Economy Classic", "cabin": "Economy", "baggage": "23kg checked",
        "seats_left": 4, "last_ticketing_date": "2027-01-15",
        "legs": [ {departure leg}, {return leg} ],
        "total_minutes": 230, "max_stops": 0,
        "first_departure": 420, "time_of_day": "morning",
        "raw": { the offer exactly as Amadeus sent it },
    }

"raw" is kept because Amadeus wants the offer sent back unchanged when we
check the price and when we hold the seat.
"""
import re
from datetime import datetime

from airports import AIRLINES

CABIN_NAMES = {
    "ECONOMY": "Economy",
    "PREMIUM_ECONOMY": "Premium economy",
    "BUSINESS": "Business",
    "FIRST": "First",
}


def parse_offers(data):
    """Read a Flight Offers Search reply. Returns offers, cheapest first."""
    carriers = data.get("dictionaries", {}).get("carriers", {})
    locations = data.get("dictionaries", {}).get("locations", {})
    offers = []
    for raw in data.get("data", []):
        try:
            offers.append(make_offer(raw, carriers, locations))
        except (KeyError, IndexError, ValueError):
            # Skip an offer we cannot read rather than break the whole page.
            continue
    offers.sort(key=lambda offer: (offer["price"], offer["total_minutes"]))
    return offers


def parse_priced_offer(data):
    """Read a Flight Offers Price reply. Returns the confirmed offer."""
    raw = data["data"]["flightOffers"][0]
    carriers = data.get("dictionaries", {}).get("carriers", {})
    locations = data.get("dictionaries", {}).get("locations", {})
    return make_offer(raw, carriers, locations)


def parse_order(data):
    """Read a Flight Create Orders reply: the airline reference and hold deadline."""
    order = data["data"]
    records = order.get("associatedRecords", [])
    # Amadeus's own example spells it "ticketingAggreement", so accept both.
    agreement = order.get("ticketingAgreement") or order.get("ticketingAggreement") or {}
    return {
        "order_id": order.get("id"),
        "airline_reference": records[0]["reference"] if records else None,
        "cancel_at": agreement.get("dateTime"),
    }


def make_offer(raw, carriers, locations=None):
    """
    Build one offer (what a results card shows) from one Amadeus flight offer.
    The price here is the airline fare only. markup.add_markup() adds the fee.
    """
    legs = []
    for number, itinerary in enumerate(raw["itineraries"]):
        leg = make_leg(itinerary)
        leg["label"] = "Depart" if number == 0 else "Return"
        legs.append(leg)

    # The country of each airport on the trip, when Amadeus sends it.
    countries = {}
    for code, place in (locations or {}).items():
        if place.get("countryCode"):
            countries[code] = place["countryCode"]

    price = raw["price"]
    fare_total = float(price.get("grandTotal") or price["total"])
    base = float(price.get("base", fare_total))
    currency = price.get("currency", "USD")
    fee = 0
    total = fare_total

    first_code = raw.get("validatingAirlineCodes", [legs[0]["segments"][0]["carrier"]])[0]
    details = first_fare_details(raw)

    return {
        "id": str(raw["id"]),
        "airline": airline_name(first_code, carriers),
        "airline_code": first_code,
        "price": total,
        "price_text": format_price(total, currency),
        "base": base,
        "taxes": round(fare_total - base, 2),
        "fee": fee,
        "fare_total": fare_total,
        "currency": currency,
        "brand": details.get("brandedFareLabel") or details.get("brandedFare"),
        "cabin": CABIN_NAMES.get(details.get("cabin"), "Economy"),
        "baggage": baggage_text(details.get("includedCheckedBags")),
        "seats_left": raw.get("numberOfBookableSeats"),
        "last_ticketing_date": raw.get("lastTicketingDate"),
        "legs": legs,
        "total_minutes": sum(leg["minutes"] for leg in legs),
        "max_stops": max(leg["stops"] for leg in legs),
        "first_departure": legs[0]["dep_minutes"],
        "time_of_day": time_of_day(legs[0]["dep_minutes"]),
        "countries": countries,
        "raw": raw,
    }


def first_fare_details(raw):
    """Fare details (cabin, brand, bags) for the first traveller's first flight."""
    for pricing in raw.get("travelerPricings", []):
        for details in pricing.get("fareDetailsBySegment", []):
            return details
    return {}


def make_leg(itinerary):
    """One direction of the trip: its flights, stops, times and duration."""
    flights = itinerary["segments"]
    segments = []
    waiting_minutes = 0

    for number, flight in enumerate(flights):
        departs = read_time(flight["departure"]["at"])
        arrives = read_time(flight["arrival"]["at"])
        code = flight["carrierCode"]
        segment = {
            "carrier": code,
            "airline": AIRLINES.get(code, code),
            "flight_number": code + " " + str(flight.get("number", "")),
            "from": flight["departure"]["iataCode"],
            "to": flight["arrival"]["iataCode"],
            "dep_time": departs.strftime("%H:%M"),
            "dep_date_text": short_date(departs),
            "arr_time": arrives.strftime("%H:%M"),
            "arr_date_text": short_date(arrives),
            "duration_text": format_minutes(duration_minutes(flight.get("duration"))),
            "layover_before": None,
        }
        if number > 0:
            # Both times are at the same airport, so the gap is the real wait.
            previous_arrival = read_time(flights[number - 1]["arrival"]["at"])
            wait = int((departs - previous_arrival).total_seconds() // 60)
            waiting_minutes += wait
            segment["layover_before"] = format_minutes(wait) + " stop in " + segment["from"]
        segments.append(segment)

    first_departs = read_time(flights[0]["departure"]["at"])
    last_arrives = read_time(flights[-1]["arrival"]["at"])

    minutes = duration_minutes(itinerary.get("duration"))
    if not minutes:
        minutes = sum(duration_minutes(flight.get("duration")) for flight in flights) + waiting_minutes

    stops = len(flights) - 1
    stop_airports = [segment["from"] for segment in segments[1:]]
    if stops == 0:
        stops_text = "Direct"
    elif stops == 1:
        stops_text = "1 stop, " + stop_airports[0]
    else:
        stops_text = str(stops) + " stops, " + ", ".join(stop_airports)

    return {
        "label": "",
        "from": segments[0]["from"],
        "to": segments[-1]["to"],
        "date_text": short_date(first_departs),
        "dep_time": first_departs.strftime("%H:%M"),
        "arr_time": last_arrives.strftime("%H:%M"),
        "plus_days": (last_arrives.date() - first_departs.date()).days,
        "dep_minutes": first_departs.hour * 60 + first_departs.minute,
        "minutes": minutes,
        "duration_text": format_minutes(minutes),
        "stops": stops,
        "stops_text": stops_text,
        "segments": segments,
    }


def airline_name(code, carriers):
    """Our own name for the airline, or Amadeus's (sent in capitals)."""
    if code in AIRLINES:
        return AIRLINES[code]
    if code in carriers:
        return carriers[code].title()
    return code


def baggage_text(bags):
    """Short baggage note: "23kg checked", "2 bags checked" or "No checked bag"."""
    if not bags:
        return None
    if bags.get("weight"):
        return str(bags["weight"]) + bags.get("weightUnit", "KG").lower() + " checked"
    quantity = bags.get("quantity")
    if quantity == 0:
        return "No checked bag"
    if quantity == 1:
        return "1 bag checked"
    if quantity:
        return str(quantity) + " bags checked"
    return None


def read_time(text):
    """Amadeus sends local times such as "2027-01-20T07:00:00"."""
    return datetime.strptime(text[:16], "%Y-%m-%dT%H:%M")


def duration_minutes(text):
    """Turn an ISO 8601 duration such as "PT1H55M" or "P1DT2H" into minutes."""
    match = re.match(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?", text or "")
    if not match:
        return 0
    days, hours, minutes = (int(part or 0) for part in match.groups())
    return days * 1440 + hours * 60 + minutes


def format_minutes(minutes):
    """115 becomes "1h 55m"."""
    hours, rest = divmod(int(minutes), 60)
    if hours and rest:
        return str(hours) + "h " + str(rest) + "m"
    if hours:
        return str(hours) + "h"
    return str(rest) + "m"


def format_price(amount, currency="USD"):
    """470.0 becomes "$470"; 470.5 becomes "$470.50"."""
    if amount == int(amount):
        number = "{:,.0f}".format(amount)
    else:
        number = "{:,.2f}".format(amount)
    if currency == "USD":
        return "$" + number
    return currency + " " + number


def short_date(moment):
    """A date such as "Wed, 20 Jan"."""
    return moment.strftime("%a, ") + str(moment.day) + moment.strftime(" %b")


def time_of_day(minutes):
    """Which part of the day a departure falls in, for the filters."""
    hour = minutes // 60
    if 6 <= hour < 12:
        return "morning"
    if 12 <= hour < 18:
        return "afternoon"
    if hour >= 18:
        return "evening"
    return "night"
