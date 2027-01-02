"""
The words and photos for the service pages: Hotels, Tours, Visa, About and
Contact. They all use one template (templates/service.html), so to change a
page you only change its entry here.

Each enquiry form is sent by the customer on WhatsApp or by email. Nothing
is stored on the website.
"""

WHATSAPP_NUMBER = "211929467747"
EMAIL = "info@jettoflytravels.com"

# Office hours. Fill in the missing days once Jettofly confirms them.
OFFICE_HOURS = [
    ("Monday to Friday", "To be confirmed"),
    ("Saturday", "9:00 AM - 3:00 PM"),
    ("Sunday", "To be confirmed"),
]

# The fields every enquiry form starts with.
CONTACT_FIELDS = [
    {"name": "name", "label": "Full name", "type": "text", "autocomplete": "name", "required": True},
    {"name": "phone", "label": "Phone (WhatsApp)", "type": "tel", "placeholder": "+211 912 345 678", "autocomplete": "tel", "required": True},
    {"name": "email", "label": "Email address", "type": "email", "placeholder": "name@example.com", "autocomplete": "email"},
]

HOW_IT_WORKS = [
    {"title": "Tell us your plans", "text": "Send the form, message us on WhatsApp or visit the office."},
    {"title": "Get options from our team", "text": "We reply with options and prices for you to choose from."},
    {"title": "Confirm and pay", "text": "Pay in cash or by bank transfer and we send your confirmation."},
]

PAGES = {
    "hotels": {
        "menu": "Hotels",
        "eyebrow": "HOTEL BOOKING",
        "heading": "The right stay for every trip",
        "intro": "Hotels in Juba and across Africa, the Middle East and beyond, booked by our team in Juba.",
        "photo": "hotel-garden.jpg",
        "photo_alt": "Hotel garden and pool with city towers behind",
        "photo_position": "center 60%",
        "button": "Request a hotel",
        "whatsapp_text": "Hello Jettofly, I would like help booking a hotel.",
        "overview_title": "Hotels booked for you",
        "overview": [
            "Tell us where you are going, your dates and your budget. Our team finds hotels that fit and sends you the options with prices.",
            "Flying with us too? We can book your flight and hotel together, so the dates match and you pay once.",
        ],
        "included": [
            "Hotels in Juba for work, family and visitors",
            "Hotels across Africa, the Middle East and beyond",
            "Rooms for families, groups and work trips",
            "Flight and hotel in one booking",
            "Visa support if your trip needs one",
        ],
        "cards_title": "Popular stays",
        "cards_intro": "Places our travellers often ask us about.",
        "cards": [
            {"photo": "juba-hotel.jpg", "alt": "Pyramid Continental Hotel in Juba at dusk", "title": "Juba", "text": "Hotels for work trips, visitors and family stays.", "link_text": "Ask about hotels"},
            {"photo": "nairobi.jpg", "alt": "Nairobi city skyline", "title": "Nairobi", "text": "City hotels for business, medical and family travel.", "link_text": "Ask about hotels"},
            {"photo": "dubai-resort.jpg", "alt": "Seafront resort hotel with the Dubai skyline across the water", "position": "center 65%", "title": "Dubai", "text": "Resorts and city hotels for holidays and shopping trips.", "link_text": "Ask about hotels"},
            {"photo": "beach.jpg", "alt": "White sand beach with palm trees and a turquoise sea", "title": "Beach holidays", "text": "Beach hotels for a family break or a honeymoon.", "link_text": "Ask about hotels"},
        ],
        "steps_title": "How hotel booking works",
        "steps": HOW_IT_WORKS,
        "form_title": "Request a hotel",
        "form_intro": "Tell us about your stay and our team sends you options.",
        "form_group": "Your stay",
        "form_fields": [
            {"name": "city", "label": "Destination city", "type": "text", "placeholder": "e.g. Nairobi"},
            {"name": "check_in", "label": "Check-in date", "type": "date"},
            {"name": "check_out", "label": "Check-out date", "type": "date"},
            {"name": "rooms", "label": "Rooms", "type": "select", "options": ["1 room", "2 rooms", "3 rooms", "4 or more"]},
            {"name": "guests", "label": "Guests", "type": "select", "options": ["1 adult", "2 adults", "2 adults, 1 child", "2 adults, 2 children", "Group (5 or more)"]},
            {"name": "budget", "label": "Budget per night (optional)", "type": "text", "placeholder": "e.g. $120"},
            {"name": "notes", "label": "Anything else? (optional)", "type": "textarea", "placeholder": "Area, star rating, breakfast, airport pick-up"},
        ],
        "email_subject": "Hotel enquiry",
    },

    "tours": {
        "menu": "Tours",
        "eyebrow": "TOUR PACKAGES",
        "heading": "Holidays and group tours",
        "intro": "Holiday packages, group tours and trips planned around you, with flights, hotels and visas handled by our team.",
        "photo": "cheetah.jpg",
        "photo_alt": "Cheetah resting on a mound in the savannah",
        "photo_position": "center 45%",
        "button": "Plan my trip",
        "whatsapp_text": "Hello Jettofly, I would like to plan a holiday or tour.",
        "overview_title": "Trips planned from Juba",
        "overview": [
            "Tell us where you would like to go, when, and who is travelling. Our team puts together a trip with flights, hotels and things to do, and sends you the plan with prices.",
            "We plan family holidays, honeymoons, church and school groups, and team trips.",
        ],
        "included": [
            "Return flights from Juba",
            "Hotels for the whole trip",
            "Tours and activities at your destination",
            "Visa support for your destination",
            "Travel insurance on request",
        ],
        "cards_title": "Ideas for your next trip",
        "cards_intro": "Tell us which one you like and we plan the rest.",
        "cards": [
            {"photo": "beach.jpg", "alt": "White sand beach with palm trees and a turquoise sea", "title": "Beach holidays", "text": "Sun, sea and time off for families and couples.", "link_text": "Plan this trip"},
            {"photo": "dubai-burj.jpg", "alt": "Dubai skyline at night with the Burj Khalifa", "position": "center 70%", "title": "Dubai city breaks", "text": "Shopping, sights and family days out.", "link_text": "Plan this trip"},
            {"photo": "cairo.jpg", "alt": "The Nile running through Cairo", "title": "Cairo and the Nile", "text": "History, river views and city life.", "link_text": "Plan this trip"},
            {"photo": "kigali.jpg", "alt": "Kigali Convention Centre lit up at night", "position": "65% center", "title": "Kigali", "text": "A clean, green city close to home.", "link_text": "Plan this trip"},
        ],
        "steps_title": "How tour booking works",
        "steps": HOW_IT_WORKS,
        "form_title": "Plan my trip",
        "form_intro": "Tell us about your trip and our team sends you a plan.",
        "form_group": "Your trip",
        "form_fields": [
            {"name": "where", "label": "Where would you like to go?", "type": "text", "placeholder": "e.g. Dubai, or not sure yet"},
            {"name": "trip_type", "label": "Type of trip", "type": "select", "options": ["Holiday package", "Group tour", "Honeymoon", "Family holiday", "Work or team trip", "Not sure yet"]},
            {"name": "leaving", "label": "Leaving on", "type": "date"},
            {"name": "returning", "label": "Coming back on", "type": "date"},
            {"name": "travellers", "label": "Travellers", "type": "select", "options": ["1 traveller", "2 travellers", "3 to 5 travellers", "6 to 10 travellers", "More than 10"], "selected": "2 travellers"},
            {"name": "notes", "label": "Anything else? (optional)", "type": "textarea", "placeholder": "Budget, interests, special occasions"},
        ],
        "email_subject": "Tour enquiry",
    },

    "visa": {
        "menu": "Visa",
        "eyebrow": "VISA PROCESSING",
        "heading": "Visas made simple",
        "intro": "Tell us where you are going and our team guides your application, from the documents you need to the bookings that go with it.",
        "photo": "passport.jpg",
        "photo_alt": "Smiling traveller in a Jettofly shirt holding up her passport",
        "photo_position": "right center",
        "button": "Start your visa",
        "whatsapp_text": "Hello Jettofly, I need help with a visa.",
        "overview_title": "Help with your visa",
        "overview": [
            "Every country has its own rules. Tell us where you are going, your nationality and why you are travelling, and our team tells you what you need and how to apply.",
            "Many visa applications ask for a flight booking and a hotel booking. We can make both for you, matched to your travel dates.",
        ],
        "included": [
            "Checking what your destination asks for",
            "Help with the forms and documents",
            "Flight and hotel bookings for your application",
            "Guidance until you have your visa",
        ],
        "included_note": "Visa decisions are made by the embassy or immigration office of the country you visit. Fees and processing times depend on the country.",
        "checklist_title": "What to have ready",
        "checklist_intro": "Most applications ask for these. Our team confirms the exact list for your trip.",
        "checklist": [
            "A passport valid for at least six months",
            "Recent passport photos",
            "Your travel dates and where you will stay",
            "A letter from your employer, school or host, if you have one",
            "Bank statements, if the country asks for them",
            "Your yellow fever certificate, if the country asks for it",
        ],
        "steps_title": "How visa support works",
        "steps": [
            {"title": "Tell us about your trip", "text": "Your destination, nationality, travel dates and reason for travel."},
            {"title": "Get your checklist", "text": "Our team tells you what to prepare and how the application works."},
            {"title": "Apply with our help", "text": "We help with the forms and bookings, and you pay any fees through our team."},
        ],
        "form_title": "Start your visa",
        "form_intro": "Tell us about your trip and our team gets back to you.",
        "form_group": "Your trip",
        "form_fields": [
            {"name": "country", "label": "Country you are visiting", "type": "text", "placeholder": "e.g. United Arab Emirates"},
            {"name": "nationality", "label": "Your nationality", "type": "select", "options": ["South Sudan", "Kenya", "Uganda", "Ethiopia", "Sudan", "Other"]},
            {"name": "reason", "label": "Reason for travel", "type": "select", "options": ["Tourism", "Business", "Visiting family", "Medical", "Study", "Other"]},
            {"name": "travel_date", "label": "Planned travel date", "type": "date"},
            {"name": "travellers", "label": "Travellers", "type": "select", "options": ["1 traveller", "2 travellers", "3 to 5 travellers", "More than 5"]},
            {"name": "notes", "label": "Anything else? (optional)", "type": "textarea", "placeholder": "For example, if you have applied before"},
        ],
        "email_subject": "Visa enquiry",
    },

    "about": {
        "menu": "About Jettofly",
        "eyebrow": "ABOUT US",
        "heading": "Your travel agency in Juba",
        "intro": "Flights, hotels, tours and visas for travellers in South Sudan and for visitors coming to Juba.",
        "photo": "hero.jpg",
        "photo_alt": "Smiling traveller holding tickets, with a plane and city towers behind her",
        "photo_position": "right 30%",
        "button": "Get in touch",
        "whatsapp_text": "Hello Jettofly, I have a question.",
        "overview_title": "Who we are",
        "overview": [
            "Jettofly Travelling Agency is a travel agency based at Juba International Airport. Our team books flights, hotels, tours and visas, and helps travellers plan every part of the trip.",
            "You can search flights and book online, then pay in cash or by bank transfer. Or talk to us on WhatsApp and we do the booking with you.",
        ],
        "highlights": [
            {"title": "IATA accredited", "text": "An accredited agency, booking with airlines worldwide."},
            {"title": "Leading agency 2026", "text": "Named South Sudan's Leading Travel Agency 2026."},
            {"title": "Book online, pay your way", "text": "Book your seat online, then pay in cash or by bank transfer."},
            {"title": "A team on WhatsApp", "text": "Questions, bookings and e-tickets in one chat."},
        ],
        "cards_title": "What we do",
        "cards_intro": "Everything your trip needs, booked in one place.",
        "cards": [
            {"photo": "nairobi.jpg", "alt": "Nairobi city skyline", "title": "Flights", "text": "Search, book online and pay in cash or by transfer.", "link_text": "Learn more", "page": "home"},
            {"photo": "dubai-resort.jpg", "alt": "Seafront resort hotel with the Dubai skyline across the water", "position": "center 65%", "title": "Hotels", "text": "Stays in Juba and across Africa and beyond.", "link_text": "Learn more", "page": "hotels"},
            {"photo": "cheetah.jpg", "alt": "Cheetah resting on a mound in the savannah", "position": "center 45%", "title": "Tours", "text": "Holiday packages and group tours.", "link_text": "Learn more", "page": "tours"},
            {"photo": "passport.jpg", "alt": "Smiling traveller in a Jettofly shirt holding up her passport", "position": "right center", "title": "Visa support", "text": "Help with documents, forms and bookings.", "link_text": "Learn more", "page": "visa"},
        ],
        "steps_title": "How booking a flight works",
        "steps": [
            {"title": "Search and book", "text": "Pick your flight online and we hold it with the airline."},
            {"title": "Pay in cash or by transfer", "text": "Pay at our office, have us collect the cash, or send a bank transfer before the deadline."},
            {"title": "Get your e-ticket", "text": "Our team issues your ticket and sends it to you."},
        ],
        "form_title": "Send us a message",
        "form_intro": "Questions about a trip, a booking or group travel? Write to us.",
        "form_group": "Your message",
        "form_fields": [
            {"name": "topic", "label": "What is it about?", "type": "select", "options": ["Flights", "Hotels", "Tours", "Visa", "Group travel", "Something else"]},
            {"name": "message", "label": "Message", "type": "textarea", "placeholder": "How can we help?", "required": True},
        ],
        "email_subject": "Message from the website",
    },

    "contact": {
        "menu": "Contact us",
        "eyebrow": "CONTACT US",
        "heading": "We are here to help",
        "intro": "Visit our office at Juba International Airport, call us, or chat with our team on WhatsApp.",
        "photo": "office.jpg",
        "photo_alt": "The Jettofly office, with a lit world map and the Jettofly sign on the wall",
        "photo_position": "right center",
        "button": "Send a message",
        "whatsapp_text": "Hello Jettofly, I have a question.",
        "methods": [
            {"icon": "location_on", "title": "Visit our office", "lines": ["D&L Building, UNMISS Road", "next to Aviation Plaza,", "Juba International Airport"], "link_text": "Get directions", "link": "https://www.google.com/maps/search/?api=1&query=Juba%20International%20Airport"},
            {"icon": "call", "title": "Call us", "lines": ["+211 922 199 004", "+211 922 229 387"], "link_text": "Call the office", "link": "tel:+211922199004"},
            {"icon": "whatsapp", "title": "WhatsApp", "lines": ["+211 929 467 747", "Bookings, questions and e-tickets"], "link_text": "Start a chat", "link": "https://wa.me/" + WHATSAPP_NUMBER},
            {"icon": "mail", "title": "Email", "lines": [EMAIL, "For documents and group bookings"], "link_text": "Send an email", "link": "mailto:" + EMAIL},
        ],
        "form_title": "Send us a message",
        "form_intro": "Fill in the form and choose how to send it. Our team gets back to you.",
        "form_group": "Your message",
        "form_fields": [
            {"name": "topic", "label": "What is it about?", "type": "select", "options": ["Flights", "An existing booking", "Hotels", "Tours", "Visa", "Group travel", "Something else"]},
            {"name": "reference", "label": "Booking reference (optional)", "type": "text", "placeholder": "e.g. JTF7K2Q4"},
            {"name": "message", "label": "Message", "type": "textarea", "placeholder": "How can we help?", "required": True},
        ],
        "email_subject": "Message from the website",
        "show_hours": True,
    },
}


# ---------- Home page ----------
# The "from" fares below are SAMPLE fares from the approved design.
# Replace them with Jettofly's real starting fares before the site goes live.

HOME = {
    "hero_slides": [
        {"photo": "hero.jpg", "alt": "Smiling traveller holding tickets, with a plane and city towers behind her", "position": "right 30%",
         "eyebrow": "FLYING LOCAL OR INTERNATIONAL?", "title": "Ready for flight?", "text": "Fly like you own it."},
        {"photo": "dubai-burj.jpg", "alt": "Dubai skyline at night with the Burj Khalifa", "position": "center 70%",
         "eyebrow": "WHERE TO NEXT?", "title": "Juba to the world", "text": "Nairobi, Entebbe, Addis Ababa, Dubai and beyond."},
        {"photo": "office.jpg", "alt": "The Jettofly office, with a lit world map and the Jettofly sign on the wall", "position": "right center",
         "eyebrow": "BOOK ONLINE, NO CARD NEEDED", "title": "Book your seat in minutes", "text": "Book online, then pay in cash or by bank transfer before your payment deadline."},
    ],
    "badges": [
        ("verified_user", "IATA accredited"),
        ("workspace_premium", "South Sudan's Leading Travel Agency 2026"),
        ("payments", "Pay in cash or by bank transfer"),
    ],
    "destinations": [
        {"city": "Nairobi", "country": "Kenya", "airport": "Nairobi (NBO)", "from": "$250+", "photo": "nairobi.jpg", "alt": "Nairobi city skyline"},
        {"city": "Addis Ababa", "country": "Ethiopia", "airport": "Addis Ababa (ADD)", "from": "$560", "photo": "addis-sunset.jpg", "alt": "Addis Ababa skyline at sunset"},
        {"city": "Kampala", "country": "Uganda, via Entebbe", "airport": "Entebbe (EBB)", "from": "$360", "photo": "kampala.jpg", "alt": "Kampala city centre from above"},
        {"city": "Dubai", "country": "United Arab Emirates", "airport": "Dubai (DXB)", "from": "$1,250", "photo": "dubai-night.jpg", "alt": "Dubai skyline at night"},
        {"city": "Cairo", "country": "Egypt", "airport": "Cairo (CAI)", "from": "$700", "photo": "cairo.jpg", "alt": "The Nile running through Cairo"},
        {"city": "Kigali", "country": "Rwanda", "airport": "Kigali (KGL)", "from": "$580", "photo": "kigali.jpg", "alt": "Kigali Convention Centre lit up at night", "position": "65% center"},
    ],
    "offers": [
        {"type": "flights", "title": "Juba → Nairobi", "text": "Premier Airlines · from $250+", "airport": "Nairobi (NBO)", "photo": "nairobi.jpg", "alt": "Nairobi city skyline"},
        {"type": "flights", "title": "Juba → Dubai", "text": "flydubai · from $1,250", "airport": "Dubai (DXB)", "photo": "dubai-night.jpg", "alt": "Dubai skyline at night"},
        {"type": "flights", "title": "Juba → Addis Ababa", "text": "Ethiopian Airlines · from $560", "airport": "Addis Ababa (ADD)", "photo": "addis-towers.jpg", "alt": "Office towers in central Addis Ababa"},
        {"type": "flights", "title": "Juba → Entebbe", "text": "Uganda Airlines · from $360", "airport": "Entebbe (EBB)", "photo": "kampala.jpg", "alt": "Kampala city centre from above"},
        {"type": "hotels", "title": "Hotels in Juba", "text": "For work trips and visitors · ask for rates", "page": "hotels", "photo": "juba-hotel.jpg", "alt": "Pyramid Continental Hotel in Juba at dusk"},
        {"type": "hotels", "title": "Dubai resorts and city hotels", "text": "Holidays and shopping trips · ask for rates", "page": "hotels", "photo": "dubai-resort.jpg", "alt": "Seafront resort hotel with the Dubai skyline across the water", "position": "center 65%"},
    ],
    "tourism": [
        {"title": "Visiting South Sudan", "text": "Coming to Juba for work, family or to explore? We arrange your stay before you land.",
         "points": ["Hotel bookings in Juba", "Visa processing support", "Tours and travel insurance"],
         "button": "Plan your visit", "page": "hotels", "photo": "juba-hotel.jpg", "alt": "Pyramid Continental Hotel in Juba at dusk"},
        {"title": "Holidays and hotel stays", "text": "Hotel stays, holiday packages and group tours, at home or across the region.",
         "points": ["Hotels across Africa and beyond", "Holiday and group tour packages", "Flights and hotels in one booking"],
         "button": "Plan a holiday", "page": "tours", "photo": "beach.jpg", "alt": "White sand beach with palm trees and a turquoise sea"},
    ],
    "promos": [
        {"layout": "centre", "eyebrow": "FLIGHT DEAL", "title": "Juba to Nairobi from $250+", "text": "Premier Airlines. Book online and pay in cash or by bank transfer.",
         "button": "Book now", "airport": "Nairobi (NBO)", "small_print": "T&C apply", "photo": "nairobi-wide.jpg", "alt": "Nairobi city skyline with the KICC tower", "position": "center 0%"},
        {"layout": "left", "eyebrow": "VISA PROCESSING", "title": "Visas made simple", "text": "Tell us where you are going and our team will guide your application.",
         "button": "Start your visa", "page": "visa", "photo": "passport.jpg", "alt": "Smiling traveller in a Jettofly shirt holding up her passport", "position": "right center"},
        {"layout": "centre", "eyebrow": "HOTEL BOOKING", "title": "The right stay for every trip", "text": "Book hotels across Africa and beyond with our team in Juba.",
         "button": "Book a hotel", "page": "hotels", "photo": "dubai-resort.jpg", "alt": "Seafront resort hotel with the Dubai skyline across the water", "position": "center 65%"},
        {"layout": "left", "eyebrow": "TOUR PACKAGES", "title": "Holidays and group tours", "text": "Ask our team about tour packages from Juba.",
         "button": "See tours", "page": "tours", "photo": "cheetah.jpg", "alt": "Cheetah resting on a mound in the savannah", "position": "center 45%"},
    ],
}
