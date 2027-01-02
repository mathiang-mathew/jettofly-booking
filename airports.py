"""
Airport and airline names used on the website.

Amadeus sends codes such as "NBO" and "KQ". These lists turn them into
names people recognise. Add more as Jettofly needs them.
"""

# Airport code: (city, country)
AIRPORTS = {
    "JUB": ("Juba", "South Sudan"),
    "NBO": ("Nairobi", "Kenya"),
    "EBB": ("Entebbe", "Uganda"),
    "ADD": ("Addis Ababa", "Ethiopia"),
    "KGL": ("Kigali", "Rwanda"),
    "DAR": ("Dar es Salaam", "Tanzania"),
    "JNB": ("Johannesburg", "South Africa"),
    "CAI": ("Cairo", "Egypt"),
    "DXB": ("Dubai", "United Arab Emirates"),
    "DOH": ("Doha", "Qatar"),
    "JED": ("Jeddah", "Saudi Arabia"),
    "IST": ("Istanbul", "Turkey"),
    "LHR": ("London Heathrow", "United Kingdom"),
    "DEL": ("New Delhi", "India"),
    "LOS": ("Lagos", "Nigeria"),
}

# Airport code: country code, used for the markup rules (Africa or long-haul).
# Amadeus also sends the country of every airport, which is used first.
AIRPORT_COUNTRY = {
    "JUB": "SS", "NBO": "KE", "EBB": "UG", "ADD": "ET", "KGL": "RW", "DAR": "TZ",
    "JNB": "ZA", "CAI": "EG", "DXB": "AE", "DOH": "QA", "JED": "SA", "IST": "TR",
    "LHR": "GB", "DEL": "IN", "LOS": "NG",
}

# Airline code: name
AIRLINES = {
    "KQ": "Kenya Airways",
    "ET": "Ethiopian Airlines",
    "UR": "Uganda Airlines",
    "WB": "RwandAir",
    "FZ": "flydubai",
    "MS": "Egyptair",
    "EK": "Emirates",
    "QR": "Qatar Airways",
    "TK": "Turkish Airlines",
    "SV": "Saudia",
    "KL": "KLM",
}


def airport_label(code):
    """Turn "NBO" into "Nairobi (NBO)"."""
    if code in AIRPORTS:
        return AIRPORTS[code][0] + " (" + code + ")"
    return code


def city_name(code):
    """Turn "NBO" into "Nairobi"."""
    if code in AIRPORTS:
        return AIRPORTS[code][0]
    return code


def airline_name(code):
    """Turn "KQ" into "Kenya Airways"."""
    return AIRLINES.get(code, code)


def find_airport(text):
    """
    Read what the customer typed and return an airport code, or None.

    Accepts "Nairobi (NBO)", "NBO", "nbo" or "Nairobi".
    Any other three letter code is accepted too, so Amadeus can decide
    whether it is a real airport.
    """
    text = (text or "").strip()
    if not text:
        return None

    # "Nairobi (NBO)": take the code between the brackets.
    if text.endswith(")") and "(" in text:
        text = text[text.rfind("(") + 1:-1].strip()

    if len(text) == 3 and text.isalpha():
        return text.upper()

    # A city name such as "Nairobi".
    for code, (city, country) in AIRPORTS.items():
        if text.lower() == city.lower():
            return code
    return None
