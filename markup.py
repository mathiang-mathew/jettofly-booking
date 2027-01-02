"""
Jettofly's markup: the service fee added to each airline fare.

The rules come from Jettofly's "Airline markup guide" spreadsheet.

1. Each flight gets a ticket type (see RULES). When more than one type
   matches, the higher markup is used, never both added together.
2. The markup for each ticket is then limited to 10% of that ticket's
   airline fare, but is never less than $10. This is the spreadsheet's
   Calculator formula:
        markup = MIN(type markup, MAX($10, ROUND(fare x 10%)))
   Example: Juba to Nairobi at $270 is "Short regional economy" ($10),
   10% of $270 is $27, so the markup is $10 and the client pays $280.
3. Some ticket types are sold only by the office or on WhatsApp. Those
   flights still show on the website, with a button to book with the team.

The amounts, the 10% limit and the $10 minimum can be changed here or in
.env without touching the rest of the site.
"""
import os
from datetime import date, datetime

from airports import AIRPORT_COUNTRY
from offers import format_price

# key: (ticket type, markup in USD, where it is sold)
RULES = {
    "short_regional": ("Short regional economy", 10, "online"),
    "africa": ("Other Africa economy", 20, "online"),
    "badr": ("Badr Airlines economy", 20, "online"),
    "long_haul": ("Long-haul economy", 30, "online"),
    "local": ("Local airlines", 30, "office"),
    "multi_peak": ("Multi-city or peak season", 40, "office"),
    "business": ("Business class", 50, "office"),
    "urgent": ("Urgent or same-day", 50, "office"),
    "group": ("Group or corporate", 50, "office"),
}

# "Short regional" trips stay within these airports: Juba, Addis Ababa, Nairobi, Entebbe.
SHORT_REGIONAL_AIRPORTS = {"JUB", "ADD", "NBO", "EBB"}

BADR_AIRLINES = "J4"

# Local South Sudan airlines (Premier, Sabar and others). Their codes are
# added with the local flights update.
LOCAL_AIRLINE_CODES = set()

# Countries in Africa (ISO codes), to tell "Other Africa" from long-haul.
AFRICA = {
    "DZ", "AO", "BJ", "BW", "BF", "BI", "CV", "CM", "CF", "TD", "KM", "CG", "CD", "CI", "DJ",
    "EG", "GQ", "ER", "SZ", "ET", "GA", "GM", "GH", "GN", "GW", "KE", "LS", "LR", "LY", "MG",
    "MW", "ML", "MR", "MU", "MA", "MZ", "NA", "NE", "NG", "RW", "ST", "SN", "SC", "SL", "SO",
    "ZA", "SS", "SD", "TZ", "TG", "TN", "UG", "ZM", "ZW", "RE", "YT", "SH", "EH",
}


def number(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def in_peak_season(day):
    """
    PEAK_SEASON in .env lists date ranges as month-day:month-day, separated
    by commas. Example: 12-15:01-15,07-01:08-31 (a range may cross New Year).
    """
    text = os.environ.get("PEAK_SEASON", "").strip()
    for part in text.split(","):
        if ":" not in part:
            continue
        start, end = part.strip().split(":")
        # Year 2000 is a leap year, so 29 February works too.
        try:
            start = datetime.strptime("2000-" + start.strip(), "%Y-%m-%d").date()
            end = datetime.strptime("2000-" + end.strip(), "%Y-%m-%d").date()
        except ValueError:
            continue
        check = day.replace(year=2000)
        if start <= end and start <= check <= end:
            return True
        if start > end and (check >= start or check <= end):
            return True
    return False


def ticket_types(offer, search, today=None):
    """Every ticket type this flight matches, as keys of RULES."""
    today = today or date.today()
    segments = [segment for leg in offer["legs"] for segment in leg["segments"]]
    airports = {segment["from"] for segment in segments} | {segment["to"] for segment in segments}
    airlines = {segment["carrier"] for segment in segments}
    countries = offer.get("countries", {})

    def country(code):
        return countries.get(code) or AIRPORT_COUNTRY.get(code)

    matches = []
    # The type of route. Each flight has exactly one of these.
    if BADR_AIRLINES in airlines:
        matches.append("badr")
    elif airports <= SHORT_REGIONAL_AIRPORTS:
        matches.append("short_regional")
    elif all(country(code) in AFRICA for code in airports):
        matches.append("africa")
    else:
        matches.append("long_haul")

    # Anything else that also applies.
    if airlines & LOCAL_AIRLINE_CODES:
        matches.append("local")
    if len(airlines) > 1:
        matches.append("multi_peak")
    depart = datetime.strptime(search["depart"], "%Y-%m-%d").date()
    travel_days = [depart]
    if search.get("return_date"):
        travel_days.append(datetime.strptime(search["return_date"], "%Y-%m-%d").date())
    if any(in_peak_season(day) for day in travel_days):
        matches.append("multi_peak")
    if offer.get("cabin") in ("Business", "First"):
        matches.append("business")
    if (depart - today).days <= int(number("URGENT_DAYS", 1)):
        matches.append("urgent")
    travellers = search.get("adults", 1) + search.get("children", 0) + search.get("infants", 0)
    if travellers >= int(number("GROUP_SIZE", 10)):
        matches.append("group")
    return matches


def markup_for_fare(fare, type_markup):
    """The spreadsheet formula: MIN(type markup, MAX(lowest markup, ROUND(fare x limit)))."""
    limit = number("MARKUP_LIMIT_PERCENT", 10) / 100
    lowest = number("MARKUP_MIN_USD", 10)
    # Excel rounds 0.5 up, so do the same (Python's round() would not).
    ten_percent = int(fare * limit + 0.5)
    return min(type_markup, max(lowest, ten_percent))


def add_markup(offer, search, today=None):
    """
    Work out the markup for one offer and add it to the price.
    Adds these keys to the offer: fee, price, ticket_type, sell_online.
    """
    matches = ticket_types(offer, search, today)
    # If two types match, use the higher markup, never both.
    key = max(matches, key=lambda match: RULES[match][1])
    name, type_markup, where = RULES[key]

    fee = 0
    for pricing in offer["raw"].get("travelerPricings", []):
        # Infants on a lap have no seat, so no markup is added for them.
        if pricing.get("travelerType") == "HELD_INFANT":
            continue
        fare = float(pricing["price"]["total"])
        fee += markup_for_fare(fare, type_markup)

    offer["fee"] = fee
    offer["price"] = offer["fare_total"] + fee
    offer["price_text"] = format_price(offer["price"], offer["currency"])
    offer["ticket_type"] = name
    # Sold online only if every matching type may be sold online.
    offer["sell_online"] = all(RULES[match][2] == "online" for match in matches)
    return offer
