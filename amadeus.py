"""
Talks to Amadeus.

A booking uses three calls, in this order:
1. search_offers()  Flight Offers Search: find flights and fares.
2. price_offer()    Flight Offers Price: check the chosen fare is still
                    open and get the final price.
3. create_order()   Flight Create Orders: hold the seat (create the PNR)
                    without issuing the ticket.

Staff issue the ticket in Amadeus after the customer pays at the office.

The request and reply formats follow Amadeus's published API specs:
github.com/amadeus4dev/amadeus-open-api-specification
If Amadeus gives Jettofly a different API (for example Quick-Connect),
only this file and offers.py should need to change.

All keys come from the .env file. Nothing secret is written here.
"""
import json
import os
import time
from urllib.parse import quote

import requests

BASE_URLS = {
    "test": "https://test.api.amadeus.com",
    "production": "https://api.amadeus.com",
}

TRAVEL_CLASSES = {
    "Economy": "ECONOMY",
    "PremiumEconomy": "PREMIUM_ECONOMY",
    "Business": "BUSINESS",
    "First": "FIRST",
}

# The token is kept here between calls and renewed shortly before it runs out.
saved_token = {"value": None, "expires_at": 0}


class AmadeusError(Exception):
    """Raised when Amadeus cannot be reached or sends back an error."""


def setting(name, default=""):
    return os.environ.get(name, default).strip()


def environment():
    """"test" or "production"."""
    if setting("AMADEUS_ENV", "test").lower() == "production":
        return "production"
    return "test"


def base_url():
    # Amadeus may give Jettofly its own address (for Enterprise or Quick-Connect).
    return setting("AMADEUS_BASE_URL") or BASE_URLS[environment()]


def live():
    """True when FLIGHT_DATA=amadeus, False for the mock (pretend) data."""
    return setting("FLIGHT_DATA", "mock").lower() == "amadeus"


def has_credentials():
    return bool(setting("AMADEUS_CLIENT_ID") and setting("AMADEUS_CLIENT_SECRET"))


def get_token():
    """Sign in to Amadeus, or reuse the token we already have."""
    if saved_token["value"] and time.time() < saved_token["expires_at"] - 60:
        return saved_token["value"]

    form = {
        "grant_type": "client_credentials",
        "client_id": setting("AMADEUS_CLIENT_ID"),
        "client_secret": setting("AMADEUS_CLIENT_SECRET"),
    }
    try:
        reply = requests.post(base_url() + "/v1/security/oauth2/token", data=form, timeout=30)
    except requests.RequestException:
        raise AmadeusError("Could not reach the Amadeus sign-in server. Check your internet connection.")

    if reply.status_code != 200:
        raise AmadeusError(
            "Amadeus sign-in failed (HTTP " + str(reply.status_code) + "). "
            "Check AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET in your .env file."
        )

    data = reply.json()
    saved_token["value"] = data["access_token"]
    saved_token["expires_at"] = time.time() + int(data.get("expires_in", 1799))
    return saved_token["value"]


def error_message(data, status):
    """The first readable error in an Amadeus reply."""
    for error in data.get("errors", []):
        text = error.get("detail") or error.get("title")
        if text:
            return text
    return "Amadeus returned an error (HTTP " + str(status) + ")."


def save_reply(name, data):
    """Keep the last reply of each kind in replies/, to compare with offers.py."""
    if setting("AMADEUS_SAVE_REPLIES") != "1":
        return
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "replies")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name + ".json"), "w") as file:
        json.dump(data, file, indent=2)


def call(method, path, name, params=None, body=None):
    """Send one request to Amadeus and return the reply as a dictionary."""
    headers = {"Authorization": "Bearer " + get_token(), "Accept": "application/json"}
    try:
        reply = requests.request(method, base_url() + path, params=params, json=body, headers=headers, timeout=60)
    except requests.RequestException:
        raise AmadeusError("Could not reach Amadeus. Please try again.")

    if reply.status_code == 204:
        # Success with nothing to read, for example after a cancellation.
        return {}

    if reply.status_code == 401:
        # The token may have expired early. Forget it so the next call signs in again.
        saved_token["value"] = None
        raise AmadeusError("Amadeus did not accept the sign-in token. Please try again.")

    try:
        data = reply.json()
    except ValueError:
        raise AmadeusError("Amadeus sent a reply we could not read (HTTP " + str(reply.status_code) + ").")

    save_reply(name, data)
    if reply.status_code >= 400:
        raise AmadeusError(error_message(data, reply.status_code))
    return data


# ---------- 1. Flight Offers Search ----------

def search_params(search):
    """Turn our search (from the form) into Flight Offers Search parameters."""
    params = {
        "originLocationCode": search["origin"],
        "destinationLocationCode": search["destination"],
        "departureDate": search["depart"],
        "adults": search["adults"],
        "travelClass": TRAVEL_CLASSES[search["cabin"]],
        "currencyCode": "USD",
        "max": 50,
    }
    if search["trip"] == "return":
        params["returnDate"] = search["return_date"]
    if search["children"]:
        params["children"] = search["children"]
    if search["infants"]:
        params["infants"] = search["infants"]
    return params


def search_offers(search):
    return call("GET", "/v2/shopping/flight-offers", "search", params=search_params(search))


# ---------- 2. Flight Offers Price ----------

def price_body(raw_offer):
    return {"data": {"type": "flight-offers-pricing", "flightOffers": [raw_offer]}}


def price_offer(raw_offer):
    return call("POST", "/v1/shopping/flight-offers/pricing", "price", body=price_body(raw_offer))


# ---------- 3. Flight Create Orders ----------

def order_body(priced_offer, travellers, contact, hold_days, remarks):
    """
    The booking request. ticketingAgreement DELAY_TO_CANCEL means: hold the
    seat, and cancel it automatically if no ticket is issued in time.
    """
    amadeus_travellers = []
    for number, person in enumerate(travellers, start=1):
        first_names = person["first_name"]
        if person.get("middle_name"):
            first_names = first_names + " " + person["middle_name"]
        traveller = {
            "id": str(number),
            "dateOfBirth": person["date_of_birth"],
            "name": {"firstName": first_names.upper(), "lastName": person["last_name"].upper()},
            "gender": person["gender"],
            "contact": {
                "emailAddress": contact["email"],
                "phones": [{"deviceType": "MOBILE", "countryCallingCode": contact["country_code"], "number": contact["phone"]}],
            },
        }
        if person.get("passport_number"):
            # The passport goes on the booking so the airline has it before check-in.
            traveller["documents"] = [{
                "documentType": "PASSPORT",
                "number": person["passport_number"],
                "expiryDate": person["passport_expiry"],
                "issuanceCountry": person["passport_country"],
                "nationality": person["nationality"],
                "holder": True,
            }]
        amadeus_travellers.append(traveller)

    body = {
        "data": {
            "type": "flight-order",
            "flightOffers": [priced_offer],
            "travelers": amadeus_travellers,
            "ticketingAgreement": {"option": "DELAY_TO_CANCEL", "delay": str(hold_days) + "D"},
            "remarks": {"general": [{"subType": "GENERAL_MISCELLANEOUS", "text": text} for text in remarks]},
        }
    }
    office_id = setting("AMADEUS_OFFICE_ID")
    if office_id:
        # Puts the booking in Jettofly's queue so staff see it in Amadeus.
        body["data"]["queuingOfficeId"] = office_id
    return body


def create_order(priced_offer, travellers, contact, hold_days, remarks):
    body = order_body(priced_offer, travellers, contact, hold_days, remarks)
    return call("POST", "/v1/booking/flight-orders", "order", body=body)


# ---------- Cancelling a held booking ----------

def cancel_order(order_id):
    """Flight Order Management: cancel a booking that has not been ticketed."""
    return call("DELETE", "/v1/booking/flight-orders/" + quote(order_id, safe=""), "cancel")
