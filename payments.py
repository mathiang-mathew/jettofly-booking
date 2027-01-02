"""
How customers pay for a booking.

There is no online payment yet. At "Book now" the customer chooses:
    cash  - paid at the Jettofly office, or collected by staff
    bank  - a bank transfer in USD to Jettofly's account

Bank transfer is only offered when the money has time to arrive before
the ticket must be issued: the trip is at least BANK_TRANSFER_MIN_DAYS
away, and the airline lets us wait at least BANK_MIN_HOLD_DAYS before
ticketing. Staff issue the ticket once the transfer reaches the account.

The bank details live in .env, so Jettofly can change them without
changing the code.
"""
import os
from datetime import date, datetime

METHODS = {
    "cash": "Cash",
    "bank": "Bank transfer",
}

# Shown to the customer in this order. Empty ones are left out.
BANK_FIELDS = [
    ("BANK_ACCOUNT_NAME", "Account name"),
    ("BANK_NAME", "Bank"),
    ("BANK_ACCOUNT_NUMBER", "Account number"),
    ("BANK_ROUTING_NUMBER", "Routing number (ABA)"),
    ("BANK_SWIFT", "SWIFT code"),
    ("BANK_ADDRESS", "Bank address"),
]

# Used only in test mode when no real details are set, so the page can be checked.
SAMPLE_BANK = {
    "BANK_ACCOUNT_NAME": "Jettofly Travelling Agency (sample)",
    "BANK_NAME": "Sample Bank, test only",
    "BANK_ACCOUNT_NUMBER": "000000000",
    "BANK_ROUTING_NUMBER": "000000000",
    "BANK_SWIFT": "SAMPLEXX",
}

# How staff record a payment when they confirm it.
PAID_OPTIONS = [
    ("bank", "Bank transfer received"),
    ("office", "Cash paid at the office"),
    ("collected", "Cash collected by me"),
]


def number(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def test_mode():
    return os.environ.get("FLIGHT_DATA", "mock").strip().lower() != "amadeus"


def bank_details():
    """A list of (label, value) for the bank account, or [] if none is set."""
    values = {key: os.environ.get(key, "").strip() for key, label in BANK_FIELDS}
    if not values["BANK_ACCOUNT_NUMBER"] and test_mode():
        values = {key: SAMPLE_BANK.get(key, "") for key, label in BANK_FIELDS}
    if not values["BANK_ACCOUNT_NUMBER"]:
        return []
    return [(label, values[key]) for key, label in BANK_FIELDS if values[key]]


def hold_days(method):
    """How many days to ask the airline to hold the seat."""
    if method == "bank":
        return max(1, int(number("BANK_HOLD_DAYS", 3)))
    return max(1, int(number("HOLD_DAYS", 1)))


def bank_transfer_check(depart, offer, today=None):
    """
    Can this booking be paid by bank transfer?
    Returns (True, "") or (False, the reason to show the customer).
    """
    today = today or date.today()
    min_days = int(number("BANK_TRANSFER_MIN_DAYS", 7))
    min_hold = int(number("BANK_MIN_HOLD_DAYS", 2))

    if not bank_details():
        return False, "Bank transfer is not available yet."
    if (depart - today).days < min_days:
        return False, "Bank transfer is available for trips at least {} days away, so the money has time to reach us.".format(min_days)

    last_day = offer.get("last_ticketing_date")
    if last_day:
        ticket_by = datetime.strptime(last_day, "%Y-%m-%d").date()
        if (ticket_by - today).days < min_hold:
            return False, "The airline needs this fare ticketed by {}, which is too soon for a bank transfer to arrive.".format(ticket_by.strftime("%d %b"))
    return True, ""
