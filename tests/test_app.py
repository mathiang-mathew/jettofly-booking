"""
Tests for the booking website.

Run them with:  python3 -m pytest
They use the mock data and Amadeus's official example replies, so they
never call Amadeus.
"""
import glob
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# The tests use their own empty database and email folder, never your real ones.
TEST_FOLDER = tempfile.mkdtemp(prefix="jettofly-tests-")
OUTBOX = os.path.join(TEST_FOLDER, "outbox")
os.environ["FLIGHT_DATA"] = "mock"
os.environ["PEAK_SEASON"] = ""
# Set TEST_DATABASE_URL to run the tests on PostgreSQL instead of a temporary file.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or "sqlite:///" + os.path.join(TEST_FOLDER, "test.db")
os.environ["MAIL_OUTBOX"] = OUTBOX
os.environ["MAIL_SERVER"] = ""
os.environ["STAFF_ALERT_EMAIL"] = "staff@example.com"
os.environ["RATE_LIMITS"] = "1"
os.environ["TURNSTILE_SITE_KEY"] = ""
os.environ["TURNSTILE_SECRET_KEY"] = ""

import pyotp  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

import amadeus  # noqa: E402
import mock_amadeus  # noqa: E402
from airports import find_airport  # noqa: E402
from markup import add_markup, markup_for_fare, ticket_types  # noqa: E402
from app import app  # noqa: E402
from models import Booking, StaffUser, db, expire_overdue, juba_now, remove_old_personal_data  # noqa: E402
from security import limiter  # noqa: E402

# Limits are switched on only in the test that checks them.
limiter.enabled = False
from offers import duration_minutes, format_minutes, format_price, parse_offers, parse_order, parse_priced_offer  # noqa: E402


def example(name):
    with open(os.path.join(ROOT, "mock", name)) as file:
        return json.load(file)


def make_search(trip="return", destination="NBO", adults=1, infants=0):
    depart = date.today() + timedelta(days=20)
    return {
        "trip": trip,
        "origin": "JUB",
        "destination": destination,
        "depart": depart.isoformat(),
        "return_date": (depart + timedelta(days=7)).isoformat() if trip == "return" else None,
        "adults": adults,
        "children": 0,
        "infants": infants,
        "cabin": "Economy",
    }


# ---------- Small helpers ----------

def test_find_airport():
    assert find_airport("Nairobi (NBO)") == "NBO"
    assert find_airport("nbo") == "NBO"
    assert find_airport("Addis Ababa") == "ADD"
    assert find_airport("") is None


def test_formatting():
    assert duration_minutes("PT14H15M") == 855
    assert format_minutes(115) == "1h 55m"
    assert format_price(470.0) == "$470"
    assert format_price(1250.5) == "$1,250.50"


# ---------- Amadeus's official examples ----------

def test_official_search_example():
    offers = parse_offers(example("flight_offers_search_example.json"))
    assert len(offers) == 2
    first = offers[0]
    assert first["airline"] == "Philippine Airlines"
    assert first["legs"][0]["stops_text"] == "1 stop, MNL"
    assert first["legs"][0]["dep_time"] == "11:35"
    assert first["baggage"] == "25kg checked"
    assert first["price"] == 355.34
    assert first["raw"]["id"] == "1"


def test_official_price_example():
    priced = parse_priced_offer(example("flight_offers_price_example.json"))
    assert priced["price"] == 2778.98
    assert priced["legs"]


def test_official_order_example():
    order = parse_order(example("flight_create_orders_example.json"))
    assert order["airline_reference"] == "2ZYVAL"
    assert order["cancel_at"].startswith("2018-08-21")


# ---------- Mock replies follow the same format ----------

def test_mock_search_return_trip():
    offers = parse_offers(mock_amadeus.search_reply(make_search()))
    assert offers
    for offer in offers:
        assert len(offer["legs"]) == 2
        assert offer["legs"][0]["from"] == "JUB"
        assert offer["legs"][1]["to"] == "JUB"
        assert offer["fee"] == 0
        assert offer["countries"]["NBO"] == "KE"
    prices = [offer["price"] for offer in offers]
    assert prices == sorted(prices)


# ---------- Markup rules from Jettofly's guide ----------

def test_calculator_examples():
    # The three examples on the Calculator sheet.
    assert markup_for_fare(270, 10) == 10   # Short regional: Juba to Nairobi
    assert markup_for_fare(700, 30) == 30   # Long-haul: Juba to Istanbul
    assert markup_for_fare(200, 50) == 20   # Urgent, cheap ticket: the 10% limit applies
    assert markup_for_fare(50, 20) == 10    # Never below $10
    assert markup_for_fare(125, 50) == 13   # 12.5 rounds up, as in Excel


def single_offer(destination="NBO", adults=1, infants=0, days_away=20, trip="one_way"):
    search = make_search(trip=trip, destination=destination, adults=adults, infants=infants)
    search["depart"] = (date.today() + timedelta(days=days_away)).isoformat()
    offer = parse_offers(mock_amadeus.search_reply(search))[0]
    return offer, search


def route_offer(*stops):
    """An offer flying through the given airports, one segment per hop."""
    offer, search = single_offer("NBO")
    segment = offer["legs"][0]["segments"][0]
    offer["legs"] = [{"segments": [dict(segment, **{"from": a, "to": b}) for a, b in zip(stops, stops[1:])]}]
    return offer, search


def test_ticket_type_by_route():
    assert ticket_types(*route_offer("JUB", "NBO")) == ["short_regional"]
    assert ticket_types(*route_offer("JUB", "ADD", "EBB")) == ["short_regional"]
    assert ticket_types(*route_offer("JUB", "NBO", "JNB")) == ["africa"]
    assert ticket_types(*route_offer("JUB", "ADD", "DXB")) == ["long_haul"]
    assert ticket_types(*route_offer("JUB", "ADD", "IST")) == ["long_haul"]
    # An airport we do not know: treated as long-haul.
    assert ticket_types(*route_offer("JUB", "XXX")) == ["long_haul"]


def test_website_total_is_fare_plus_markup():
    offer, search = single_offer("IST", adults=2)
    add_markup(offer, search)
    fares = [float(p["price"]["total"]) for p in offer["raw"]["travelerPricings"]]
    expected = sum(min(30, max(10, int(fare * 0.1 + 0.5))) for fare in fares)
    assert offer["fee"] == expected
    assert offer["price"] == offer["fare_total"] + expected
    assert offer["ticket_type"] == "Long-haul economy"
    assert offer["sell_online"]


def test_infant_on_lap_gets_no_markup():
    offer, search = single_offer("NBO", adults=1, infants=1)
    add_markup(offer, search)
    adult = [p for p in offer["raw"]["travelerPricings"] if p["travelerType"] == "ADULT"][0]
    assert offer["fee"] == markup_for_fare(float(adult["price"]["total"]), 10 if offer["ticket_type"] == "Short regional economy" else 20)


def test_higher_markup_wins_and_team_only_types():
    # Departing tomorrow: urgent ($50, team only) beats the route's markup.
    offer, search = single_offer("IST", days_away=1)
    add_markup(offer, search)
    assert offer["ticket_type"] == "Urgent or same-day"
    assert not offer["sell_online"]

    # Business class is booked with the team.
    offer, search = single_offer("NBO")
    offer["cabin"] = "Business"
    add_markup(offer, search)
    assert offer["ticket_type"] == "Business class" and not offer["sell_online"]

    # Two airlines on one trip count as "Multi-city or peak season".
    offer, search = single_offer("NBO")
    offer["legs"][0]["segments"][0]["carrier"] = "ZZ"
    offer["legs"][0]["segments"].append(dict(offer["legs"][0]["segments"][0], carrier="YY"))
    assert "multi_peak" in ticket_types(offer, search)


def test_badr_airlines_is_sold_online():
    offer, search = single_offer("NBO")
    for leg in offer["legs"]:
        for segment in leg["segments"]:
            segment["carrier"] = "J4"
    add_markup(offer, search)
    assert offer["ticket_type"] == "Badr Airlines economy" and offer["sell_online"]


def test_peak_season(monkeypatch):
    offer, search = single_offer("NBO", days_away=30)
    depart = datetime.strptime(search["depart"], "%Y-%m-%d")
    monkeypatch.setenv("PEAK_SEASON", depart.strftime("%m-%d") + ":" + depart.strftime("%m-%d"))
    add_markup(offer, search)
    assert offer["ticket_type"] == "Multi-city or peak season" and not offer["sell_online"]


def test_team_only_flight_opens_whatsapp():
    client = app.test_client()
    depart = (date.today() + timedelta(days=1)).isoformat()
    page = client.get("/flights", query_string={"trip": "one_way", "from": "Juba (JUB)", "to": "Nairobi (NBO)", "depart": depart}).get_data(as_text=True)
    assert "Book with our team" in page
    assert "/book/" not in page.split("Book with our team")[0].rsplit("flight-card", 1)[-1]


def test_order_request_body():
    search = make_search()
    offer = parse_offers(mock_amadeus.search_reply(search))[0]
    person = {"first_name": "John", "middle_name": "Majok", "last_name": "Deng", "date_of_birth": "1990-05-01", "gender": "MALE"}
    contact = {"email": "test@example.com", "country_code": "211", "phone": "912345678"}
    body = amadeus.order_body(offer["raw"], [person], contact, 1, ["TEST"])
    data = body["data"]
    assert data["ticketingAgreement"] == {"option": "DELAY_TO_CANCEL", "delay": "1D"}
    assert data["travelers"][0]["name"] == {"firstName": "JOHN MAJOK", "lastName": "DENG"}


# ---------- Helpers for the page tests ----------

def csrf_from(page):
    return re.search(r'name="csrf" value="([^"]+)"', page.get_data(as_text=True)).group(1)


def hold_booking(client, last_name="Deng", email="test@example.com", destination="Nairobi (NBO)", pay="cash", days_away=20):
    """Search, open the first flight and book it. Returns the reference."""
    depart = (date.today() + timedelta(days=days_away)).isoformat()
    results = client.get("/flights", query_string={"trip": "one_way", "from": "Juba (JUB)", "to": destination, "depart": depart})
    book_link = re.search(r'href="(/book/[^"]+)"', results.get_data(as_text=True)).group(1)
    token = csrf_from(client.get(book_link))
    held = client.post(book_link, data={
        "csrf": token, "email": email, "country_code": "211", "phone": "912345678",
        "title_1": "Mr", "first_name_1": "John", "last_name_1": last_name, "dob_1": "1990-05-01",
        "gender_1": "MALE", "nationality_1": "South Sudan", "payment_method": pay,
        "passport_number_1": "PA1234567", "passport_expiry_1": (date.today() + timedelta(days=900)).isoformat(), "passport_country_1": "SS", "agree_terms": "1"
    })
    assert held.status_code == 302
    return held.headers["Location"].rsplit("/", 1)[1]


def find_booking(reference):
    with app.app_context():
        found = Booking.query.filter_by(reference=reference).first()
        db.session.expunge_all()
        return found


def emails_to(address):
    found = []
    for path in glob.glob(os.path.join(OUTBOX, "*.eml")):
        with open(path) as file:
            text = file.read()
        if "To: " + address in text:
            found.append(text)
    return found


def make_staff(username="akol"):
    secret = pyotp.random_base32()
    with app.app_context():
        if not StaffUser.query.filter_by(username=username).first():
            db.session.add(StaffUser(username=username, name="Akol Staff", password_hash=generate_password_hash("a long password"), totp_secret=secret))
            db.session.commit()
        else:
            secret = StaffUser.query.filter_by(username=username).first().totp_secret
    return secret


def staff_login(client, username="akol"):
    secret = make_staff(username)
    token = csrf_from(client.get("/staff/login"))
    signed_in = client.post("/staff/login", data={"csrf": token, "username": username, "password": "a long password", "code": pyotp.TOTP(secret).now()})
    assert signed_in.status_code == 302
    return csrf_from(client.get("/staff/"))


# ---------- Pages ----------

def test_full_booking_flow():
    client = app.test_client()
    depart = (date.today() + timedelta(days=20)).isoformat()
    back = (date.today() + timedelta(days=27)).isoformat()

    assert client.get("/").status_code == 200

    results = client.get("/flights", query_string={"trip": "return", "from": "Juba (JUB)", "to": "Nairobi (NBO)", "depart": depart, "return": back})
    assert results.status_code == 200
    book_link = re.search(r'href="(/book/[^"]+)"', results.get_data(as_text=True)).group(1)

    form_page = client.get(book_link)
    assert form_page.status_code == 200
    page = form_page.get_data(as_text=True)
    assert "Book now" in page
    token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)

    details = {
        "csrf": token,
        "email": "test@example.com",
        "country_code": "211",
        "phone": "0912 345 678",
        "title_1": "Mr",
        "first_name_1": "John",
        "last_name_1": "Deng",
        "dob_1": "1990-05-01",
        "gender_1": "MALE",
        "nationality_1": "South Sudan",
        "passport_number_1": "PA1234567",
        "passport_expiry_1": (date.today() + timedelta(days=900)).isoformat(),
        "passport_country_1": "SS",
        "agree_terms": "1",
        "payment_method": "cash",
    }

    missing_name = client.post(book_link, data=dict(details, first_name_1=""))
    assert missing_name.status_code == 400
    assert "first name" in missing_name.get_data(as_text=True)

    no_token = client.post(book_link, data=dict(details, csrf="wrong"))
    assert no_token.status_code == 400

    held = client.post(book_link, data=details)
    assert held.status_code == 302
    confirmation = client.get(held.headers["Location"])
    text = confirmation.get_data(as_text=True)
    assert "Your seat is held" in text
    reference = re.search(r"JTF[A-Z0-9]{5}", text).group(0)
    saved = find_booking(reference)
    assert saved.travellers[0]["last_name"] == "Deng"
    assert saved.status == "held"
    assert saved.deadline > juba_now()

    # Manage booking needs the right surname.
    manage_page = client.get("/manage").get_data(as_text=True)
    token = re.search(r'name="csrf" value="([^"]+)"', manage_page).group(1)
    assert client.post("/manage", data={"csrf": token, "reference": reference, "surname": "wrong"}).status_code == 404
    assert client.post("/manage", data={"csrf": token, "reference": reference, "surname": ""}).status_code == 404
    found = client.post("/manage", data={"csrf": token, "reference": reference.lower(), "surname": "deng"})
    assert found.status_code == 200
    assert reference in found.get_data(as_text=True)


def test_other_browsers_cannot_open_a_booking_link():
    owner = app.test_client()
    depart = (date.today() + timedelta(days=20)).isoformat()
    results = owner.get("/flights", query_string={"trip": "one_way", "from": "JUB", "to": "ADD", "depart": depart})
    book_link = re.search(r'href="(/book/[^"]+)"', results.get_data(as_text=True)).group(1)
    page = owner.get(book_link).get_data(as_text=True)
    token = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
    held = owner.post(book_link, data={
        "csrf": token, "email": "a@example.com", "country_code": "211", "phone": "912345678",
        "title_1": "Ms", "first_name_1": "Mary", "last_name_1": "Akol", "dob_1": "1995-02-03",
        "gender_1": "FEMALE", "nationality_1": "South Sudan", "payment_method": "cash",
        "passport_number_1": "PA1234567", "passport_expiry_1": (date.today() + timedelta(days=900)).isoformat(), "passport_country_1": "SS", "agree_terms": "1",
    })
    stranger = app.test_client()
    assert stranger.get(held.headers["Location"]).status_code == 302


def test_search_errors():
    client = app.test_client()
    depart = (date.today() + timedelta(days=20)).isoformat()
    same_airport = client.get("/flights", query_string={"from": "JUB", "to": "JUB", "depart": depart, "return": depart})
    assert same_airport.status_code == 400
    assert "are the same" in same_airport.get_data(as_text=True)
    assert client.get("/book/unknown/1").status_code == 404


def test_service_and_blog_pages():
    client = app.test_client()
    for path in ["/hotels", "/tours", "/visa", "/about", "/contact", "/blog", "/blog?topic=Hotels"]:
        page = client.get(path)
        assert page.status_code == 200, path
        assert "jettoflytravels.com/" not in page.get_data(as_text=True).split("<footer")[0], path

    article = client.get("/blog/before-you-fly-from-juba")
    assert article.status_code == 200
    text = article.get_data(as_text=True)
    assert "Check your passport" in text
    assert 'href="#tip-1"' in text

    sample = client.get("/blog/weekend-in-nairobi")
    assert "Sample article" in sample.get_data(as_text=True)

    assert client.get("/blog/no-such-post").status_code == 404
    assert client.get("/hotel").status_code == 404


def test_home_page_sections():
    client = app.test_client()
    text = client.get("/").get_data(as_text=True)
    for words in ["Top destinations from Juba", "Offers", "Tourism and hotels", "Juba to Nairobi from", "Book your seat in minutes"]:
        assert words in text, words
    # A destination card fills in the search form.
    filled = client.get("/", query_string={"to": "Nairobi (NBO)"}).get_data(as_text=True)
    assert 'value="Nairobi (NBO)"' in filled


def test_booking_emails_are_sent():
    client = app.test_client()
    reference = hold_booking(client, email="emails@example.com")
    to_customer = emails_to("emails@example.com")
    assert len(to_customer) == 1
    assert reference in to_customer[0]
    assert any(reference in text for text in emails_to("staff@example.com"))


def test_staff_pages_need_sign_in():
    client = app.test_client()
    assert client.get("/staff/").status_code == 302
    assert client.get("/staff/log").status_code == 302


def test_staff_wrong_code_and_lockout():
    client = app.test_client()
    make_staff("locktest")
    token = csrf_from(client.get("/staff/login"))
    for attempt in range(5):
        wrong = client.post("/staff/login", data={"csrf": token, "username": "locktest", "password": "a long password", "code": "000000"})
        assert wrong.status_code == 401
    with app.app_context():
        user = StaffUser.query.filter_by(username="locktest").first()
        assert user.locked_until is not None
        secret = user.totp_secret
    # Even the right code is refused while the account is locked.
    locked = client.post("/staff/login", data={"csrf": token, "username": "locktest", "password": "a long password", "code": pyotp.TOTP(secret).now()})
    assert locked.status_code == 401
    assert "Too many failed attempts" in locked.get_data(as_text=True)


def test_staff_pays_and_tickets_a_booking():
    customer = app.test_client()
    reference = hold_booking(customer, last_name="Garang", email="ticket@example.com")

    staff = app.test_client()
    token = staff_login(staff)
    listing = staff.get("/staff/").get_data(as_text=True)
    assert reference in listing
    assert "Garang" in staff.get("/staff/", query_string={"q": "garang"}).get_data(as_text=True)

    page = staff.get("/staff/booking/" + reference)
    assert page.status_code == 200
    assert "GARANG" in page.get_data(as_text=True)

    # Tickets cannot be added before payment.
    staff.post("/staff/booking/" + reference + "/ticketed", data={"csrf": token, "tickets": "7061234567890"})
    assert find_booking(reference).status == "held"

    staff.post("/staff/booking/" + reference + "/paid", data={"csrf": token, "paid_how": "office", "amount": "", "receipt": "R1"})
    assert find_booking(reference).status == "held"
    staff.post("/staff/booking/" + reference + "/paid", data={"csrf": token, "paid_how": "collected", "amount": "500", "receipt": "R-1001"})
    paid = find_booking(reference)
    assert paid.status == "paid"
    assert paid.receipt_number == "R-1001"

    # A short ticket number is refused.
    staff.post("/staff/booking/" + reference + "/ticketed", data={"csrf": token, "tickets": "12345"})
    assert find_booking(reference).status == "paid"
    staff.post("/staff/booking/" + reference + "/ticketed", data={"csrf": token, "tickets": "706-1234567890"})
    ticketed = find_booking(reference)
    assert ticketed.status == "ticketed"
    assert ticketed.tickets == ["7061234567890"]
    assert any("7061234567890" in text for text in emails_to("ticket@example.com"))

    # The customer sees the ticket in Manage booking.
    token_manage = csrf_from(customer.get("/manage"))
    shown = customer.post("/manage", data={"csrf": token_manage, "reference": reference, "surname": "Garang"}).get_data(as_text=True)
    assert "Your ticket is issued" in shown
    assert "7061234567890" in shown

    log_page = staff.get("/staff/log").get_data(as_text=True)
    assert "Ticket issued" in log_page and "Marked as paid" in log_page


def test_staff_cancels_a_booking():
    reference = hold_booking(app.test_client(), last_name="Nyok", email="cancel@example.com")
    staff = app.test_client()
    token = staff_login(staff)
    staff.post("/staff/booking/" + reference + "/cancel", data={"csrf": token, "reason": "Customer asked to cancel"})
    cancelled = find_booking(reference)
    assert cancelled.status == "cancelled"
    assert any("cancelled" in text.lower() for text in emails_to("cancel@example.com"))


def test_staff_actions_need_the_form_token():
    reference = hold_booking(app.test_client(), last_name="Token")
    staff = app.test_client()
    staff_login(staff)
    refused = staff.post("/staff/booking/" + reference + "/paid", data={"csrf": "wrong", "amount": "10", "receipt": "R"})
    assert refused.status_code == 400
    assert find_booking(reference).status == "held"


def test_unpaid_holds_expire_and_get_reminders():
    reference = hold_booking(app.test_client(), last_name="Remind", email="remind@example.com")
    with app.app_context():
        found = Booking.query.filter_by(reference=reference).first()
        found.deadline = juba_now() + timedelta(hours=2)
        db.session.commit()
    result = app.test_cli_runner().invoke(args=["send-reminders"])
    assert "reminder(s) sent" in result.output
    assert any("Reminder" in text for text in emails_to("remind@example.com"))
    assert find_booking(reference).reminder_sent_at is not None

    with app.app_context():
        found = Booking.query.filter_by(reference=reference).first()
        found.deadline = juba_now() - timedelta(minutes=1)
        db.session.commit()
        expire_overdue()
    assert find_booking(reference).status == "expired"


def test_old_personal_data_is_removed():
    reference = hold_booking(app.test_client(), last_name="Old", email="old@example.com")
    with app.app_context():
        found = Booking.query.filter_by(reference=reference).first()
        found.travel_date = date.today() - timedelta(days=91)
        db.session.commit()
        remove_old_personal_data(90)
    cleaned = find_booking(reference)
    assert cleaned.personal_data_removed_at is not None
    assert cleaned.contact_email is None
    assert "Old" not in cleaned.travellers_json


def test_legal_pages_and_security_headers():
    client = app.test_client()
    for path, words in [("/terms", "Booking and paying"), ("/privacy-policy", "How long we keep it")]:
        page = client.get(path)
        assert page.status_code == 200
        assert words in page.get_data(as_text=True)
    home = client.get("/")
    assert "Content-Security-Policy" in home.headers
    assert home.headers["X-Content-Type-Options"] == "nosniff"
    assert "noindex" in client.get("/manage").headers.get("X-Robots-Tag", "")


def test_rate_limit_on_staff_sign_in():
    limiter.enabled = True
    try:
        client = app.test_client()
        token = csrf_from(client.get("/staff/login"))
        codes = [client.post("/staff/login", data={"csrf": token, "username": "nobody", "password": "x", "code": "1"}).status_code for attempt in range(12)]
        assert 429 in codes
    finally:
        limiter.enabled = False


# ---------- Cash or bank transfer ----------

def open_booking_form(client, days_away):
    depart = (date.today() + timedelta(days=days_away)).isoformat()
    results = client.get("/flights", query_string={"trip": "one_way", "from": "Juba (JUB)", "to": "Nairobi (NBO)", "depart": depart})
    book_link = re.search(r'href="(/book/[^"]+)"', results.get_data(as_text=True)).group(1)
    return book_link, client.get(book_link).get_data(as_text=True)


def test_bank_transfer_only_for_trips_a_week_away():
    client = app.test_client()
    book_link, soon = open_booking_form(client, 3)
    assert 'value="bank"' in soon and "disabled" in soon
    assert "at least 7 days away" in soon

    # Sending "bank" anyway for a trip in 3 days is refused.
    refused = client.post(book_link, data={
        "csrf": csrf_from(client.get(book_link)), "email": "a@example.com", "country_code": "211", "phone": "912345678",
        "title_1": "Mr", "first_name_1": "John", "last_name_1": "Soon", "dob_1": "1990-05-01",
        "gender_1": "MALE", "nationality_1": "South Sudan", "payment_method": "bank",
        "passport_number_1": "PA1234567", "passport_expiry_1": (date.today() + timedelta(days=900)).isoformat(), "passport_country_1": "SS", "agree_terms": "1",
    })
    assert refused.status_code == 400
    assert "Please choose cash" in refused.get_data(as_text=True)

    book_link, later = open_booking_form(client, 20)
    assert "at least 7 days away" not in later


def test_payment_method_is_required():
    client = app.test_client()
    book_link, page = open_booking_form(client, 20)
    missing = client.post(book_link, data={
        "csrf": csrf_from(client.get(book_link)), "email": "a@example.com", "country_code": "211", "phone": "912345678",
        "title_1": "Mr", "first_name_1": "John", "last_name_1": "Nopay", "dob_1": "1990-05-01",
        "gender_1": "MALE", "nationality_1": "South Sudan",
        "passport_number_1": "PA1234567", "passport_expiry_1": (date.today() + timedelta(days=900)).isoformat(), "passport_country_1": "SS", "agree_terms": "1"
    })
    assert missing.status_code == 400
    assert "Choose how you will pay" in missing.get_data(as_text=True)


def test_bank_transfer_booking_shows_bank_details():
    client = app.test_client()
    reference = hold_booking(client, last_name="Transfer", email="bank@example.com", pay="bank")
    saved = find_booking(reference)
    assert saved.payment_method == "bank"

    page = client.get("/booking/" + reference).get_data(as_text=True)
    assert "How to pay: Bank transfer" in page
    assert "SWIFT code" in page and "US dollars (USD)" in page
    assert "Transfer fees are paid by the sender" in page
    assert "never change its bank details" in page

    email = emails_to("bank@example.com")[0]
    assert "BANK TRANSFER" in email and reference in email

    # Staff confirm the transfer, then ticket it.
    staff = app.test_client()
    token = staff_login(staff)
    detail = staff.get("/staff/booking/" + reference).get_data(as_text=True)
    assert "Send payment details on WhatsApp" in detail
    assert "payment+reference" in detail or "payment%20reference" in detail
    staff.post("/staff/booking/" + reference + "/paid", data={"csrf": token, "paid_how": "bank", "amount": "400", "receipt": "FT12345"})
    paid = find_booking(reference)
    assert paid.status == "paid" and paid.paid_by == "Bank transfer" and paid.receipt_number == "FT12345"


def test_cash_booking_explains_office_or_collection():
    client = app.test_client()
    reference = hold_booking(client, last_name="Cash", email="cash@example.com", pay="cash")
    page = client.get("/booking/" + reference).get_data(as_text=True)
    assert "How to pay: Cash" in page
    assert "collect the cash" in page
    assert "SWIFT code" not in page
    staff = app.test_client()
    token = staff_login(staff)
    staff.post("/staff/booking/" + reference + "/paid", data={"csrf": token, "paid_how": "collected", "amount": "400", "receipt": "R-77"})
    assert find_booking(reference).paid_by == "Cash collected by Akol Staff"


def test_old_databases_get_the_new_columns():
    import sqlalchemy
    from models import add_missing_columns
    path = os.path.join(TEST_FOLDER, "old.db")
    engine = sqlalchemy.create_engine("sqlite:///" + path)
    with engine.begin() as connection:
        connection.execute(sqlalchemy.text("CREATE TABLE booking (id INTEGER PRIMARY KEY, reference VARCHAR(8))"))
    with app.app_context():
        old_engine = db.engines[None]
        db.engines[None] = engine
        try:
            add_missing_columns()
        finally:
            db.engines[None] = old_engine
    columns = [column["name"] for column in sqlalchemy.inspect(engine).get_columns("booking")]
    assert "payment_method" in columns and "paid_by" in columns


def test_real_bank_settings_and_correspondent_bank(monkeypatch):
    for key, value in {
        "BANK_ACCOUNT_NAME": "TEST AGENCY LTD", "BANK_ACCOUNT_NUMBER": "1234567890",
        "BANK_NAME": "Test Bank", "BANK_BRANCH": "Test Branch, Juba", "BANK_BRANCH_CODE": "T1",
        "BANK_SWIFT": "TESTSSJB", "BANK_CORRESPONDENT_NAME": "Test Bank New York",
        "BANK_CORRESPONDENT_SWIFT": "TESTUS33", "BANK_CORRESPONDENT_ACCOUNT": "999",
    }.items():
        monkeypatch.setenv(key, value)
    client = app.test_client()
    reference = hold_booking(client, last_name="Abroad", email="abroad@example.com", pay="bank")
    page = client.get("/booking/" + reference).get_data(as_text=True)
    assert "1234567890" in page and "Test Branch, Juba" in page
    assert "sample" not in page.lower().split("how to pay")[1].split("your trip")[0]
    assert "OUTSIDE SOUTH SUDAN" in page and "TESTUS33" in page
    email = emails_to("abroad@example.com")[0]
    assert "TESTUS33" in email and "1234567890" in email



# ---------- Passport and terms ----------

def test_passport_checks_and_terms():
    client = app.test_client()
    book_link, page = open_booking_form(client, 20)
    assert "Passport information" in page and "Lead traveller" in page
    assert 'name="dob_1_day"' in page and 'value="SS"' in page
    base = {
        "csrf": csrf_from(client.get(book_link)), "email": "p@example.com", "country_code": "211", "phone": "912345678",
        "title_1": "Ms", "first_name_1": "Achol", "last_name_1": "Passport",
        "dob_1_day": "7", "dob_1_month": "3", "dob_1_year": "1995",
        "gender_1": "FEMALE", "nationality_1": "SS", "passport_number_1": "pa 123-4567",
        "passport_expiry_1_day": "1", "passport_expiry_1_month": "1", "passport_expiry_1_year": str(date.today().year + 5),
        "passport_country_1": "SS", "agree_terms": "1", "payment_method": "cash",
    }
    # A passport that expires before the trip is refused.
    soon = dict(base, passport_expiry_1_year=str(date.today().year), passport_expiry_1_month=str(date.today().month), passport_expiry_1_day=str(date.today().day))
    refused = client.post(book_link, data=soon)
    assert refused.status_code == 400 and "passport expires before the trip ends" in refused.get_data(as_text=True)
    # Not ticking the terms box is refused.
    no_terms = dict(base)
    no_terms.pop("agree_terms")
    refused = client.post(book_link, data=no_terms)
    assert refused.status_code == 400 and "accept the Terms of Use" in refused.get_data(as_text=True)
    # A real date is needed: 31 February is refused.
    bad_date = dict(base, dob_1_day="31", dob_1_month="2")
    assert client.post(book_link, data=bad_date).status_code == 400

    booked = client.post(book_link, data=base)
    assert booked.status_code == 302
    reference = booked.headers["Location"].rsplit("/", 1)[1]
    person = find_booking(reference).travellers[0]
    assert person["passport_number"] == "PA1234567"
    assert person["date_of_birth"] == "1995-03-07"
    assert person["nationality"] == "SS" and person["passport_country"] == "SS"


def test_passport_goes_to_amadeus():
    search = make_search()
    offer = parse_offers(mock_amadeus.search_reply(search))[0]
    person = {"first_name": "John", "last_name": "Deng", "date_of_birth": "1990-05-01", "gender": "MALE",
              "nationality": "SS", "passport_number": "PA1234567", "passport_expiry": "2030-01-01", "passport_country": "SS"}
    contact = {"email": "test@example.com", "country_code": "211", "phone": "912345678"}
    body = amadeus.order_body(offer["raw"], [person], contact, 1, ["TEST"])
    document = body["data"]["travelers"][0]["documents"][0]
    assert document == {"documentType": "PASSPORT", "number": "PA1234567", "expiryDate": "2030-01-01",
                        "issuanceCountry": "SS", "nationality": "SS", "holder": True}



def test_airline_logo_when_the_file_exists():
    from app import airline_logo
    folder = os.path.join(app.static_folder, "airlines")
    path = os.path.join(folder, "ZZ.png")
    with app.test_request_context():
        assert airline_logo("ZZ") is None
        assert airline_logo("../app") is None
        with open(path, "wb") as file:
            file.write(b"test")
        try:
            assert airline_logo("ZZ").endswith("/static/airlines/ZZ.png")
        finally:
            os.remove(path)
