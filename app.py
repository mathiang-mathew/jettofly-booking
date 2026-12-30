"""
Jettofly flight booking website.

Start it with:   python3 app.py
Then open:       http://127.0.0.1:5050

The booking steps, in order:
1. Search      /flights           Flight Offers Search
2. Choose      /book/...          Flight Offers Price (checks the fare is still open)
3. Hold        /book/... (form)   Flight Create Orders (holds the seat, no ticket yet)
4. Pay         at the Juba office, then staff issue the ticket in Amadeus

FLIGHT_DATA in the .env file decides where the flights come from:
    mock      pretend Amadeus replies, for testing the pages
    amadeus   the real Amadeus API (needs the keys)
"""
import os
import re
import secrets
import time
from datetime import date, datetime, timedelta

from dotenv import load_dotenv
from flask import Flask, abort, redirect, render_template, request, session, url_for
from markupsafe import Markup

import amadeus
import mock_amadeus
from airports import AIRPORTS, airport_label, city_name, find_airport
from blog_posts import POSTS, TOPICS, contents, find_post, related_posts
from offers import format_price, parse_offers, parse_order, parse_priced_offer
from pages import CONTACT_FIELDS, EMAIL, HOME, OFFICE_HOURS, PAGES

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(16)

CABINS = {
    "Economy": "Economy",
    "PremiumEconomy": "Premium economy",
    "Business": "Business",
    "First": "First",
}
TITLES = ["Mr", "Mrs", "Ms", "Miss", "Dr"]
NATIONALITIES = ["South Sudan", "Kenya", "Uganda", "Ethiopia", "Sudan", "Other"]
COUNTRY_CODES = [("211", "+211 South Sudan"), ("254", "+254 Kenya"), ("256", "+256 Uganda"), ("251", "+251 Ethiopia"), ("250", "+250 Rwanda")]
EXTRAS = {
    "visa_support": "Visa support",
    "whatsapp_ticket": "Ticket by WhatsApp",
    "insurance": "Travel insurance",
}
WHATSAPP_NUMBER = "211929467747"
NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z '\-]{0,49}$")

# Kept in memory for now. A later stage moves these into the database.
SEARCHES = {}        # recent searches, so the booking page can find the chosen flight
SEARCH_CACHE = {}    # the same search within a few minutes reuses the last reply
BOOKINGS = {}        # held bookings, by Jettofly reference
MAX_SAVED = 300


# ---------- Settings from the .env file ----------

def data_source():
    """"amadeus" or "mock"."""
    if os.environ.get("FLIGHT_DATA", "mock").strip().lower() == "amadeus":
        return "amadeus"
    return "mock"


def number_setting(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def service_fee():
    """Jettofly's fee per traveller in USD (infants on a lap pay none)."""
    return number_setting("SERVICE_FEE_USD", 0)


def hold_days():
    """How many days Amadeus holds an unpaid seat before cancelling it."""
    return max(1, int(number_setting("HOLD_DAYS", 1)))


@app.context_processor
def shared_values():
    """Values every page template can use."""
    return {
        "data_source": data_source(),
        "amadeus_env": amadeus.environment(),
        "main_site": os.environ.get("MAIN_SITE_URL", "https://jettoflytravels.com"),
        "whatsapp_number": WHATSAPP_NUMBER,
        "email": EMAIL,
        "office_hours": OFFICE_HOURS,
        "year": date.today().year,
        "csrf_token": csrf_token,
    }


# ---------- Icons ----------

ICONS = {}


def icon(name, extra_class=""):
    """
    Put a Google Material Symbols icon from static/icons straight into the
    page, so it shows at once with no icon font to download.
    """
    if name not in ICONS:
        with open(os.path.join(app.root_path, "static", "icons", name + ".svg")) as file:
            ICONS[name] = file.read()
    classes = ("icon " + extra_class).strip()
    svg = ICONS[name].replace("<svg ", '<svg class="' + classes + '" aria-hidden="true" focusable="false" ', 1)
    return Markup(svg)


app.jinja_env.globals["icon"] = icon


# ---------- Form safety ----------

def csrf_token():
    """A secret per visitor, put in every form, so other sites cannot post our forms."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def check_csrf():
    sent = request.form.get("csrf", "")
    if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
        abort(400)


def keep_size(store):
    """Drop the oldest entries so memory does not keep growing."""
    while len(store) > MAX_SAVED:
        del store[next(iter(store))]


# ---------- Reading and checking the search form ----------

def to_number(text, default):
    try:
        return int(text)
    except (TypeError, ValueError):
        return default


def read_date(text):
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def nice_date(day):
    """A date such as "Wed, 20 Jan"."""
    return day.strftime("%a, ") + str(day.day) + day.strftime(" %b")


def nice_time(moment):
    """A date and time such as "Thu, 31 Dec, 3:00 PM"."""
    return nice_date(moment) + ", " + moment.strftime("%I:%M %p").lstrip("0")


def read_values(args):
    """What the customer entered, with sensible starting values."""
    today = date.today()
    return {
        "trip": "one_way" if args.get("trip") == "one_way" else "return",
        "from": args.get("from", "Juba (JUB)"),
        "to": args.get("to", ""),
        "depart": args.get("depart", (today + timedelta(days=14)).isoformat()),
        "return": args.get("return", (today + timedelta(days=21)).isoformat()),
        "adults": to_number(args.get("adults"), 1),
        "children": to_number(args.get("children"), 0),
        "infants": to_number(args.get("infants"), 0),
        "cabin": args.get("cabin") if args.get("cabin") in CABINS else "Economy",
    }


def check_search(values):
    """Return (search, errors). search is None when something needs fixing."""
    errors = []
    origin = find_airport(values["from"])
    destination = find_airport(values["to"])
    depart = read_date(values["depart"])
    back = read_date(values["return"]) if values["trip"] == "return" else None
    today = date.today()

    if not origin:
        errors.append("Choose where you are flying from.")
    if not destination:
        errors.append("Choose where you are flying to.")
    if origin and origin == destination:
        errors.append("The departure and arrival airports are the same.")
    if not depart:
        errors.append("Choose a departure date.")
    elif depart < today:
        errors.append("The departure date has already passed.")
    elif depart > today + timedelta(days=330):
        errors.append("Airlines only sell seats up to about 11 months ahead.")
    if values["trip"] == "return":
        if not back:
            errors.append("Choose a return date, or switch to one way.")
        elif depart and back < depart:
            errors.append("The return date is before the departure date.")
    if not 1 <= values["adults"] <= 9:
        errors.append("Choose between 1 and 9 adults.")
    if not 0 <= values["children"] <= 8:
        errors.append("Choose up to 8 children.")
    if values["infants"] < 0 or values["infants"] > values["adults"]:
        errors.append("Each infant needs an adult to sit with.")
    if values["adults"] + values["children"] > 9:
        errors.append("Online bookings are limited to 9 travellers. For groups, please contact us.")

    if errors:
        return None, errors

    search = {
        "trip": values["trip"],
        "origin": origin,
        "destination": destination,
        "depart": depart.isoformat(),
        "return_date": back.isoformat() if back else None,
        "adults": values["adults"],
        "children": values["children"],
        "infants": values["infants"],
        "cabin": values["cabin"],
    }
    return search, []


def travellers_text(search):
    """2 adults and 1 child becomes "2 Adults, 1 Child"."""
    parts = []
    for count, one, many in [
        (search["adults"], "Adult", "Adults"),
        (search["children"], "Child", "Children"),
        (search["infants"], "Infant", "Infants"),
    ]:
        if count:
            parts.append(str(count) + " " + (one if count == 1 else many))
    return ", ".join(parts)


def search_summary(search):
    """The words that describe a search, used at the top of several pages."""
    dates = nice_date(read_date(search["depart"]))
    if search["trip"] == "return":
        dates = dates + " - " + nice_date(read_date(search["return_date"]))
    trip = "Round trip" if search["trip"] == "return" else "One way"
    return {
        "from": airport_label(search["origin"]),
        "to": airport_label(search["destination"]),
        "route": city_name(search["origin"]) + " to " + city_name(search["destination"]),
        "details": " · ".join([dates, trip, travellers_text(search), CABINS[search["cabin"]]]),
        "travellers": travellers_text(search),
        "trip": trip,
    }


# ---------- Step 1: search ----------

def find_offers(search):
    """
    Get offers for a search. Returns (offers, problem message or None).

    The same search within SEARCH_CACHE_MINUTES reuses the last reply.
    Amadeus watches how many searches an agency makes for each booking
    (the look-to-book ratio), so repeated searches should not all go to Amadeus.
    """
    key = tuple(sorted(search.items()))
    cached = SEARCH_CACHE.get(key)
    if cached and time.time() - cached["time"] < number_setting("SEARCH_CACHE_MINUTES", 10) * 60:
        return cached["offers"], None

    if data_source() == "mock":
        reply = mock_amadeus.search_reply(search)
    elif not amadeus.has_credentials():
        return [], "The Amadeus keys are missing. Add them to the .env file, or set FLIGHT_DATA=mock."
    else:
        try:
            reply = amadeus.search_offers(search)
        except amadeus.AmadeusError as error:
            app.logger.warning("Amadeus search failed: %s", error)
            return [], str(error)

    offers = parse_offers(reply, service_fee())
    SEARCH_CACHE[key] = {"time": time.time(), "offers": offers}
    keep_size(SEARCH_CACHE)
    return offers, None


def filter_counts(offers):
    """How many flights fall under each filter on the left of the results."""
    stops = {"0": 0, "1": 0, "2": 0}
    times = {"morning": 0, "afternoon": 0, "evening": 0, "night": 0}
    airlines = {}
    for offer in offers:
        stops[str(min(offer["max_stops"], 2))] += 1
        times[offer["time_of_day"]] += 1
        airlines[offer["airline"]] = airlines.get(offer["airline"], 0) + 1

    counts = {"stops": stops, "times": times, "airlines": sorted(airlines.items())}
    if offers:
        cheapest = min(offers, key=lambda offer: offer["price"])
        dearest = max(offers, key=lambda offer: offer["price"])
        fastest = min(offers, key=lambda offer: offer["total_minutes"])
        earliest = min(offers, key=lambda offer: offer["first_departure"])
        counts["price_range"] = cheapest["price_text"] + " - " + dearest["price_text"]
        counts["cheapest"] = cheapest["price_text"]
        counts["fastest"] = fastest["legs"][0]["duration_text"]
        counts["earliest"] = earliest["legs"][0]["dep_time"]
    return counts


def best_deals(offers):
    """The cheapest fare for each airline, split into direct, 1 stop and 2+ stops."""
    cheapest = {}
    for offer in offers:
        if offer["airline"] not in cheapest or offer["price"] < cheapest[offer["airline"]]:
            cheapest[offer["airline"]] = offer["price"]
    airlines = sorted(cheapest, key=lambda name: cheapest[name])[:5]

    rows = []
    for stops, label in [(0, "Direct"), (1, "1 stop"), (2, "2+ stops")]:
        cells = []
        for airline in airlines:
            matching = [o for o in offers if o["airline"] == airline and min(o["max_stops"], 2) == stops]
            cells.append(min(matching, key=lambda o: o["price"])["price_text"] if matching else None)
        if any(cells):
            rows.append({"label": label, "cells": cells})
    return {"airlines": airlines, "rows": rows}


# ---------- Step 2: check the price ----------

def confirm_price(offer):
    """
    Ask Amadeus to confirm the fare before taking passenger details.
    Returns (priced offer, note about a price change, problem message).
    """
    if data_source() == "mock":
        reply = mock_amadeus.price_reply(offer["raw"])
    else:
        try:
            reply = amadeus.price_offer(offer["raw"])
        except amadeus.AmadeusError as error:
            app.logger.warning("Amadeus pricing failed: %s", error)
            return None, None, "This fare is no longer available. Please choose another flight."

    priced = parse_priced_offer(reply, service_fee())
    note = None
    if abs(priced["price"] - offer["price"]) >= 0.01:
        note = "The airline changed this fare from " + offer["price_text"] + " to " + priced["price_text"] + " since you searched."
    return priced, note, None


# ---------- Step 3: passenger details and seat hold ----------

def traveller_slots(search):
    """One entry per traveller, in the same order Amadeus prices them."""
    slots = []
    for kind, count in [("Adult", search["adults"]), ("Child", search["children"]), ("Infant", search["infants"])]:
        for _ in range(count):
            slots.append({"number": len(slots) + 1, "kind": kind})
    return slots


def age_on(birthday, day):
    return day.year - birthday.year - ((day.month, day.day) < (birthday.month, birthday.day))


def read_booking_form(form, search):
    """Return (travellers, contact, extras, errors)."""
    errors = []
    travellers = []
    depart = read_date(search["depart"])

    for slot in traveller_slots(search):
        n = str(slot["number"])
        label = "Traveller " + n
        person = {
            "kind": slot["kind"],
            "title": form.get("title_" + n, ""),
            "first_name": form.get("first_name_" + n, "").strip(),
            "middle_name": form.get("middle_name_" + n, "").strip(),
            "last_name": form.get("last_name_" + n, "").strip(),
            "date_of_birth": form.get("dob_" + n, ""),
            "gender": form.get("gender_" + n, ""),
            "nationality": form.get("nationality_" + n, ""),
        }
        if person["title"] not in TITLES:
            errors.append(label + ": choose a title.")
        if not NAME_PATTERN.match(person["first_name"]):
            errors.append(label + ": enter the first name as on the passport (letters only).")
        if person["middle_name"] and not NAME_PATTERN.match(person["middle_name"]):
            errors.append(label + ": the middle name can only use letters.")
        if not NAME_PATTERN.match(person["last_name"]):
            errors.append(label + ": enter the surname as on the passport (letters only).")
        if person["gender"] not in ("MALE", "FEMALE"):
            errors.append(label + ": choose a gender.")
        if person["nationality"] not in NATIONALITIES:
            errors.append(label + ": choose a nationality.")

        birthday = read_date(person["date_of_birth"])
        if not birthday or birthday > date.today():
            errors.append(label + ": enter a valid date of birth.")
        else:
            age = age_on(birthday, depart)
            if slot["kind"] == "Adult" and age < 12:
                errors.append(label + ": an adult must be 12 or older on the day of travel.")
            if slot["kind"] == "Child" and not 2 <= age <= 11:
                errors.append(label + ": a child must be 2 to 11 years old on the day of travel.")
            if slot["kind"] == "Infant" and age >= 2:
                errors.append(label + ": an infant must be under 2 on the day of travel.")
        travellers.append(person)

    contact = {
        "email": form.get("email", "").strip(),
        "country_code": form.get("country_code", "211"),
        "phone": re.sub(r"\D", "", form.get("phone", "")).lstrip("0"),
    }
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", contact["email"]):
        errors.append("Enter a valid email address.")
    if contact["country_code"] not in [code for code, label in COUNTRY_CODES]:
        errors.append("Choose a country code.")
    if not 7 <= len(contact["phone"]) <= 12:
        errors.append("Enter a valid phone number.")

    extras = [key for key in EXTRAS if form.get("extra_" + key)]
    return travellers, contact, extras, errors


def new_reference():
    """A Jettofly booking reference such as JTF7K2Q4 (no 0, O, 1 or I)."""
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        reference = "JTF" + "".join(secrets.choice(letters) for _ in range(5))
        if reference not in BOOKINGS:
            return reference


def payment_deadline(order, offer):
    """
    The time the customer must pay by: the earliest of our hold time, the
    automatic cancellation Amadeus reports, and noon on the airline's last
    ticketing day (so staff still have time to issue the ticket).
    """
    deadlines = [datetime.now() + timedelta(days=hold_days())]
    text = order.get("cancel_at") or ""
    try:
        if "T" in text:
            deadlines.append(datetime.strptime(text[:16], "%Y-%m-%dT%H:%M"))
        elif text:
            deadlines.append(datetime.strptime(text[:10], "%Y-%m-%d"))
    except ValueError:
        pass
    if offer.get("last_ticketing_date"):
        deadlines.append(datetime.strptime(offer["last_ticketing_date"], "%Y-%m-%d").replace(hour=12))
    return min(deadlines)


def hold_seat(priced, travellers, contact, extras, reference):
    """Create the booking in Amadeus (or the mock). Returns (order, problem)."""
    remarks = ["JETTOFLY WEB BOOKING " + reference]
    if extras:
        remarks.append("EXTRAS " + ", ".join(EXTRAS[key].upper() for key in extras))

    if data_source() == "mock":
        body = amadeus.order_body(priced["raw"], travellers, contact, hold_days(), remarks)
        return parse_order(mock_amadeus.order_reply(body)), None
    try:
        reply = amadeus.create_order(priced["raw"], travellers, contact, hold_days(), remarks)
    except amadeus.AmadeusError as error:
        app.logger.warning("Amadeus booking failed: %s", error)
        return None, "We could not hold this seat: " + str(error)
    return parse_order(reply), None


def find_search(search_id, offer_id):
    saved = SEARCHES.get(search_id)
    if not saved or offer_id not in saved["offers"]:
        return None, None
    return saved, saved["offers"][offer_id]


def expired_page():
    return render_template(
        "message.html",
        title="This search has expired",
        text="Fares change often, so please search again to see the latest prices.",
    ), 404


# ---------- Pages ----------

@app.route("/")
def home():
    values = read_values(request.args)
    return render_template("home.html", values=values, errors=[], airports=AIRPORTS, cabins=CABINS, home=HOME)


@app.route("/flights")
def flights():
    values = read_values(request.args)
    search, errors = check_search(values)
    if errors:
        return render_template("home.html", values=values, errors=errors, airports=AIRPORTS, cabins=CABINS, home=HOME), 400

    offers, problem = find_offers(search)
    search_id = secrets.token_urlsafe(8)
    SEARCHES[search_id] = {"search": search, "values": values, "offers": {o["id"]: o for o in offers}, "priced": {}}
    keep_size(SEARCHES)

    return render_template(
        "results.html",
        search=search,
        values=values,
        summary=search_summary(search),
        offers=offers,
        problem=problem,
        search_id=search_id,
        counts=filter_counts(offers),
        deals=best_deals(offers),
    )


@app.route("/book/<search_id>/<offer_id>", methods=["GET", "POST"])
def book(search_id, offer_id):
    saved, offer = find_search(search_id, offer_id)
    if not saved:
        return expired_page()
    search = saved["search"]

    def show_form(priced, note=None, errors=None, form=None, status=200):
        return render_template(
            "book.html",
            offer=priced,
            search=search,
            values=saved["values"],
            summary=search_summary(search),
            slots=traveller_slots(search),
            note=note,
            errors=errors or [],
            form=form or {},
            titles=TITLES,
            nationalities=NATIONALITIES,
            country_codes=COUNTRY_CODES,
            extras=EXTRAS,
            fee_text=format_price(priced["fee"], priced["currency"]),
            fare_text=format_price(priced["base"], priced["currency"]),
            taxes_text=format_price(priced["taxes"], priced["currency"]),
        ), status

    if request.method == "GET":
        # Step 2: check the fare is still open before asking for details.
        priced, note, problem = confirm_price(offer)
        if problem:
            return render_template("message.html", title="Fare no longer available", text=problem), 409
        saved["priced"][offer_id] = priced
        return show_form(priced, note)

    # Step 3: the customer sent their details.
    check_csrf()
    priced = saved["priced"].get(offer_id)
    if not priced:
        return expired_page()

    travellers, contact, extras, errors = read_booking_form(request.form, search)
    if errors:
        return show_form(priced, errors=errors, form=request.form, status=400)

    reference = new_reference()
    order, problem = hold_seat(priced, travellers, contact, extras, reference)
    if problem:
        return show_form(priced, errors=[problem], form=request.form, status=502)

    deadline = payment_deadline(order, priced)
    BOOKINGS[reference] = {
        "reference": reference,
        "airline_reference": order["airline_reference"],
        "order_id": order["order_id"],
        "status": "held",
        "created": datetime.now(),
        "deadline": deadline,
        "deadline_text": nice_time(deadline),
        "offer": priced,
        "summary": search_summary(search),
        "travellers": travellers,
        "contact": contact,
        "extras": [EXTRAS[key] for key in extras],
    }
    keep_size(BOOKINGS)

    # Remember on this browser that this visitor made the booking.
    session["my_bookings"] = (session.get("my_bookings", []) + [reference])[-10:]
    return redirect(url_for("booking", reference=reference))


@app.route("/booking/<reference>")
def booking(reference):
    found = BOOKINGS.get(reference)
    # Only the browser that made the booking sees it here. Others use Manage booking.
    if not found or reference not in session.get("my_bookings", []):
        return redirect(url_for("manage"))
    return render_template("booking.html", booking=found, just_booked=True)


@app.route("/manage", methods=["GET", "POST"])
def manage():
    if request.method == "GET":
        return render_template("manage.html", error=None, reference="")

    check_csrf()
    reference = request.form.get("reference", "").strip().upper()
    surname = request.form.get("surname", "").strip().upper()
    found = BOOKINGS.get(reference)
    surnames = [person["last_name"].upper() for person in found["travellers"]] if found else []
    if not found or surname not in surnames:
        return render_template(
            "manage.html",
            error="We could not find a booking with that reference and surname.",
            reference=reference,
        ), 404
    return render_template("booking.html", booking=found, just_booked=False)


# ---------- Service pages and blog ----------

@app.route("/<any(hotels, tours, visa, about, contact):slug>")
def page(slug):
    """Hotels, Tours, Visa, About and Contact all share one template."""
    return render_template("service.html", page=PAGES[slug], contact_fields=CONTACT_FIELDS)


@app.route("/blog")
def blog():
    topic = request.args.get("topic")
    if topic not in TOPICS:
        topic = None

    featured = None
    if topic:
        posts = [post for post in POSTS if post["topic"] == topic]
    else:
        featured = next((post for post in POSTS if post.get("featured")), None)
        posts = [post for post in POSTS if post is not featured]
    return render_template("blog.html", posts=posts, featured=featured, topic=topic, topics=TOPICS)


@app.route("/blog/<slug>")
def blog_post(slug):
    post = find_post(slug)
    if not post:
        abort(404)
    return render_template(
        "post.html",
        post=post,
        toc=contents(post),
        related=related_posts(post),
        topics=TOPICS,
        page_url=request.url,
    )


@app.errorhandler(400)
def bad_request(error):
    return render_template("message.html", title="Please try again", text="That form had expired. Please go back and send it again."), 400


@app.errorhandler(404)
def not_found(error):
    return render_template("message.html", title="Page not found", text="The page you asked for does not exist."), 404


@app.errorhandler(500)
def server_error(error):
    return render_template("message.html", title="Something went wrong", text="Please try again in a moment."), 500


if __name__ == "__main__":
    # Port 5050, because macOS uses 5000 for AirPlay.
    # Debug mode shows errors in the browser. Never turn it on for the live site.
    app.run(port=int(os.environ.get("PORT", 5050)), debug=os.environ.get("FLASK_DEBUG") == "1")
