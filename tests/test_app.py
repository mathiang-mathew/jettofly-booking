"""
Tests for the booking website.

Run them with:  python3 -m pytest
They use the mock data and Amadeus's official example replies, so they
never call Amadeus.
"""
import json
import os
import re
import sys
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["FLIGHT_DATA"] = "mock"
os.environ["SERVICE_FEE_USD"] = "20"

import amadeus  # noqa: E402
import mock_amadeus  # noqa: E402
from airports import find_airport  # noqa: E402
from app import BOOKINGS, app  # noqa: E402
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
    offers = parse_offers(mock_amadeus.search_reply(make_search()), fee_per_traveller=20)
    assert offers
    for offer in offers:
        assert len(offer["legs"]) == 2
        assert offer["legs"][0]["from"] == "JUB"
        assert offer["legs"][1]["to"] == "JUB"
        assert offer["fee"] == 20
    prices = [offer["price"] for offer in offers]
    assert prices == sorted(prices)


def test_infant_pays_no_service_fee():
    offers = parse_offers(mock_amadeus.search_reply(make_search(adults=1, infants=1)), fee_per_traveller=20)
    assert offers[0]["fee"] == 20


def test_order_request_body():
    search = make_search()
    offer = parse_offers(mock_amadeus.search_reply(search))[0]
    person = {"first_name": "John", "middle_name": "Majok", "last_name": "Deng", "date_of_birth": "1990-05-01", "gender": "MALE"}
    contact = {"email": "test@example.com", "country_code": "211", "phone": "912345678"}
    body = amadeus.order_body(offer["raw"], [person], contact, 1, ["TEST"])
    data = body["data"]
    assert data["ticketingAgreement"] == {"option": "DELAY_TO_CANCEL", "delay": "1D"}
    assert data["travelers"][0]["name"] == {"firstName": "JOHN MAJOK", "lastName": "DENG"}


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
    assert "Hold my seat" in page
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
    assert BOOKINGS[reference]["travellers"][0]["last_name"] == "Deng"

    # Manage booking needs the right surname.
    manage_page = client.get("/manage").get_data(as_text=True)
    token = re.search(r'name="csrf" value="([^"]+)"', manage_page).group(1)
    assert client.post("/manage", data={"csrf": token, "reference": reference, "surname": "wrong"}).status_code == 404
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
        "gender_1": "FEMALE", "nationality_1": "South Sudan",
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
    for words in ["Top destinations from Juba", "Offers", "Tourism and hotels", "Juba to Nairobi from", "Hold your seat in minutes"]:
        assert words in text, words
    # A destination card fills in the search form.
    filled = client.get("/", query_string={"to": "Nairobi (NBO)"}).get_data(as_text=True)
    assert 'value="Nairobi (NBO)"' in filled
