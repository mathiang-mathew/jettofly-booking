"""
Pretend Amadeus, for testing the pages before the Amadeus keys arrive.

Each function returns a reply in the same shape as the real Amadeus API
(Flight Offers Search, Flight Offers Price, Flight Create Orders), so the
rest of the code cannot tell the difference. The official example replies
from Amadeus's specs are kept in mock/ and the tests check offers.py
against them too.

None of these flights, prices or references are real.
"""
import random
import string
from copy import deepcopy
from datetime import datetime, timedelta

from airports import AIRPORT_COUNTRY

# Hours ahead of UTC, used to work out local arrival times.
UTC_OFFSET = {
    "JUB": 2, "NBO": 3, "EBB": 3, "ADD": 3, "KGL": 2, "DAR": 3, "JNB": 2, "CAI": 2,
    "DXB": 4, "DOH": 3, "JED": 3, "IST": 3, "LHR": 0, "DEL": 5.5, "LOS": 1,
}

# Flying time in minutes between two airports (works both ways).
FLIGHT_MINUTES = {
    ("JUB", "NBO"): 115, ("JUB", "EBB"): 75, ("JUB", "ADD"): 120, ("JUB", "DXB"): 330, ("JUB", "CAI"): 240,
    ("NBO", "EBB"): 65, ("NBO", "ADD"): 115, ("NBO", "KGL"): 75, ("NBO", "DAR"): 80, ("NBO", "JNB"): 235,
    ("NBO", "DXB"): 300, ("NBO", "CAI"): 290, ("NBO", "LHR"): 525, ("NBO", "DOH"): 330, ("NBO", "LOS"): 330,
    ("ADD", "EBB"): 125, ("ADD", "KGL"): 140, ("ADD", "DAR"): 170, ("ADD", "JNB"): 300, ("ADD", "CAI"): 230,
    ("ADD", "DXB"): 225, ("ADD", "DOH"): 200, ("ADD", "JED"): 140, ("ADD", "IST"): 370, ("ADD", "LHR"): 505,
    ("ADD", "DEL"): 345, ("ADD", "LOS"): 330,
    ("EBB", "KGL"): 60, ("EBB", "DXB"): 330, ("EBB", "DAR"): 85, ("EBB", "JNB"): 225, ("EBB", "LHR"): 520,
    ("DXB", "LHR"): 470, ("DXB", "IST"): 290, ("DXB", "DEL"): 200, ("DXB", "JED"): 150, ("DXB", "DOH"): 70,
    ("DXB", "CAI"): 230, ("DXB", "KGL"): 340, ("DXB", "DAR"): 330, ("DXB", "JNB"): 485,
}

# Airlines that fly straight from Juba in this pretend data.
DIRECT_FROM_JUBA = {"NBO": "KQ", "EBB": "UR", "ADD": "ET", "DXB": "FZ", "CAI": "MS"}

# Airlines that connect passengers through their home airport.
HUBS = {"KQ": "NBO", "ET": "ADD", "UR": "EBB", "FZ": "DXB"}

CARRIER_NAMES = {"KQ": "KENYA AIRWAYS", "ET": "ETHIOPIAN AIRLINES", "UR": "UGANDA AIRLINES", "FZ": "FLYDUBAI", "MS": "EGYPTAIR"}

# Rough return fare in USD, per adult in economy, used to set prices.
RETURN_FARE = {
    "NBO": 450, "EBB": 340, "ADD": 540, "DXB": 1230, "CAI": 680, "KGL": 560, "DAR": 620,
    "JNB": 960, "IST": 1130, "DOH": 1160, "LHR": 1630, "JED": 870, "DEL": 1280, "LOS": 1380,
}
CLASS_FACTOR = {"ECONOMY": 1.0, "PREMIUM_ECONOMY": 1.6, "BUSINESS": 3.2, "FIRST": 5.0}
BRANDS = {"ECONOMY": ["ECONOMY SAVER", "ECONOMY CLASSIC"], "PREMIUM_ECONOMY": ["PREMIUM ECONOMY"], "BUSINESS": ["BUSINESS"], "FIRST": ["FIRST"]}
DEPARTURE_TIMES = ["07:00", "09:30", "13:40", "16:10", "19:20", "22:05"]


def flying_minutes(start, end):
    return FLIGHT_MINUTES.get((start, end)) or FLIGHT_MINUTES.get((end, start)) or 240


def route_plans(origin, destination):
    """Which airlines could fly this route, and through which airports."""
    plans = []
    other_end = destination if origin == "JUB" else origin if destination == "JUB" else None
    if other_end in DIRECT_FROM_JUBA:
        plans.append((DIRECT_FROM_JUBA[other_end], []))

    detours = []
    for carrier, hub in HUBS.items():
        if hub not in (origin, destination):
            detours.append((flying_minutes(origin, hub) + flying_minutes(hub, destination), carrier, hub))

    # Skip silly detours, such as Juba to Nairobi through Dubai.
    times = [minutes for minutes, carrier, hub in detours]
    direct = FLIGHT_MINUTES.get((origin, destination)) or FLIGHT_MINUTES.get((destination, origin))
    if direct:
        times.append(direct)
    limit = min(times) * 2.2 if times else 0
    for minutes, carrier, hub in detours:
        if minutes <= limit:
            plans.append((carrier, [hub]))
    return plans


def iso_duration(minutes):
    hours, rest = divmod(int(minutes), 60)
    return "PT" + str(hours) + "H" + str(rest) + "M"


def make_itinerary(rng, carrier, airports, day, dep_time, next_id):
    """One itinerary in Amadeus's shape, e.g. airports ["JUB", "ADD", "NBO"]."""
    segments = []
    departs = datetime.strptime(day + " " + dep_time, "%Y-%m-%d %H:%M")
    first_departure = departs
    for start, end in zip(airports, airports[1:]):
        minutes = flying_minutes(start, end)
        time_change = UTC_OFFSET.get(end, 3) - UTC_OFFSET.get(start, 3)
        arrives = departs + timedelta(minutes=minutes) + timedelta(hours=time_change)
        segments.append({
            "departure": {"iataCode": start, "at": departs.strftime("%Y-%m-%dT%H:%M:00")},
            "arrival": {"iataCode": end, "at": arrives.strftime("%Y-%m-%dT%H:%M:00")},
            "carrierCode": carrier,
            "number": str(rng.randint(100, 899)),
            "aircraft": {"code": rng.choice(["738", "7M8", "E90", "320"])},
            "operating": {"carrierCode": carrier},
            "duration": iso_duration(minutes),
            "id": str(next_id + len(segments)),
            "numberOfStops": 0,
            "blacklistedInEU": False,
        })
        last_arrival = arrives
        departs = arrives + timedelta(minutes=rng.choice([75, 95, 120, 150]))

    # Total time in the air and waiting, corrected for the time zones crossed.
    time_change = UTC_OFFSET.get(airports[-1], 3) - UTC_OFFSET.get(airports[0], 3)
    total_utc_minutes = (last_arrival - first_departure).total_seconds() / 60 - time_change * 60
    return {"duration": iso_duration(total_utc_minutes), "segments": segments}


def search_reply(search):
    """A pretend Flight Offers Search reply for this search."""
    seed = "-".join([search["origin"], search["destination"], search["depart"], search.get("return_date") or "", search["cabin"]])
    rng = random.Random(seed)
    travel_class = {"Economy": "ECONOMY", "PremiumEconomy": "PREMIUM_ECONOMY", "Business": "BUSINESS", "First": "FIRST"}[search["cabin"]]

    other_city = search["destination"] if search["origin"] == "JUB" else search["origin"]
    per_adult = RETURN_FARE.get(other_city, 900) * CLASS_FACTOR[travel_class]
    if search["trip"] != "return":
        per_adult = per_adult * 0.6

    offers = []
    segment_count = 0
    for carrier, hubs in route_plans(search["origin"], search["destination"]):
        fare = per_adult * (1.0 if not hubs else 1.3) * rng.uniform(0.92, 1.12)
        for dep_time in rng.sample(DEPARTURE_TIMES, 2):
            itineraries = []
            airports = [search["origin"]] + hubs + [search["destination"]]
            itineraries.append(make_itinerary(rng, carrier, airports, search["depart"], dep_time, segment_count))
            segment_count += len(itineraries[-1]["segments"])
            if search["trip"] == "return":
                back_time = rng.choice(DEPARTURE_TIMES)
                itineraries.append(make_itinerary(rng, carrier, list(reversed(airports)), search["return_date"], back_time, segment_count))
                segment_count += len(itineraries[-1]["segments"])
            offers.append(make_offer(rng, str(len(offers) + 1), carrier, itineraries, fare, search, travel_class))

    return {
        "meta": {"count": len(offers)},
        "data": offers,
        "dictionaries": {
            "carriers": {code: CARRIER_NAMES.get(code, code) for code in {offer["validatingAirlineCodes"][0] for offer in offers}},
            "currencies": {"USD": "US DOLLAR"},
            "locations": {code: {"countryCode": country} for code, country in AIRPORT_COUNTRY.items()},
        },
    }


def make_offer(rng, offer_id, carrier, itineraries, fare_per_adult, search, travel_class):
    """One flight offer in Amadeus's shape, priced for every traveller."""
    segment_ids = [segment["id"] for itinerary in itineraries for segment in itinerary["segments"]]
    brand = rng.choice(BRANDS[travel_class])
    bags = {"weight": 23, "weightUnit": "KG"} if carrier != "ET" else {"quantity": 2}

    pricings = []
    total = 0
    groups = [("ADULT", search["adults"], 1.0), ("CHILD", search["children"], 0.75), ("HELD_INFANT", search["infants"], 0.1)]
    for traveller_type, count, share in groups:
        for _ in range(count):
            person_total = round(fare_per_adult * share)
            person_base = round(person_total * 0.78)
            total += person_total
            pricing = {
                "travelerId": str(len(pricings) + 1),
                "fareOption": "STANDARD",
                "travelerType": traveller_type,
                "price": {"currency": "USD", "total": "%.2f" % person_total, "base": "%.2f" % person_base},
                "fareDetailsBySegment": [
                    {"segmentId": segment_id, "cabin": travel_class, "fareBasis": "YOWSS", "brandedFare": brand.replace(" ", ""),
                     "brandedFareLabel": brand.title(), "class": "Y", "includedCheckedBags": bags}
                    for segment_id in segment_ids
                ],
            }
            if traveller_type == "HELD_INFANT":
                pricing["associatedAdultId"] = "1"
            pricings.append(pricing)

    base = round(total * 0.78)
    last_ticketing = min(datetime.strptime(search["depart"], "%Y-%m-%d"), datetime.now() + timedelta(days=3))
    return {
        "type": "flight-offer",
        "id": offer_id,
        "source": "GDS",
        "instantTicketingRequired": False,
        "nonHomogeneous": False,
        "oneWay": search["trip"] != "return",
        "lastTicketingDate": last_ticketing.strftime("%Y-%m-%d"),
        "numberOfBookableSeats": rng.choice([2, 4, 7, 9]),
        "itineraries": itineraries,
        "price": {
            "currency": "USD",
            "total": "%.2f" % total,
            "base": "%.2f" % base,
            "fees": [{"amount": "0.00", "type": "SUPPLIER"}, {"amount": "0.00", "type": "TICKETING"}],
            "grandTotal": "%.2f" % total,
        },
        "pricingOptions": {"fareType": ["PUBLISHED"], "includedCheckedBagsOnly": True},
        "validatingAirlineCodes": [carrier],
        "travelerPricings": pricings,
    }


def price_reply(raw_offer):
    """A pretend Flight Offers Price reply: the same offer, confirmed."""
    offer = deepcopy(raw_offer)
    offer.pop("oneWay", None)
    offer.pop("numberOfBookableSeats", None)
    offer["paymentCardRequired"] = False
    offer["price"]["billingCurrency"] = offer["price"].get("currency", "USD")
    return {"data": {"type": "flight-offers-pricing", "flightOffers": [offer]}, "dictionaries": {}}


def order_reply(body):
    """A pretend Flight Create Orders reply: the seat is held."""
    order = body["data"]
    days = int(order.get("ticketingAgreement", {}).get("delay", "1D").rstrip("D") or 1)
    reference = "".join(random.choice(string.ascii_uppercase + "23456789") for _ in range(6))
    return {
        "data": {
            "type": "flight-order",
            "id": "mock-" + reference,
            "queuingOfficeId": order.get("queuingOfficeId", "JUB562902"),
            "associatedRecords": [{
                "reference": reference,
                "creationDateTime": datetime.now().strftime("%Y-%m-%dT%H:%M:00"),
                "originSystemCode": "1A",
                "flightOfferId": order["flightOffers"][0]["id"],
            }],
            "travelers": order["travelers"],
            "flightOffers": order["flightOffers"],
            "ticketingAgreement": {"option": "DELAY_TO_CANCEL", "dateTime": (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:00")},
        },
        "dictionaries": {},
    }
