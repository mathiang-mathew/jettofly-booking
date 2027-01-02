"""
Blog articles.

These are SAMPLE articles for the layout. Jettofly's team writes the real
posts and picks the photos. An article with no "body" shows its summary and
a note that the full text is coming.

Each body is a list of blocks:
    {"h2": "Heading", "id": "anchor"}   a heading (the id makes the contents links work)
    {"p": "A paragraph."}
    {"callout": "Title", "text": "..."} a highlighted box
"""

TOPICS = ["Hotels", "Places to visit", "Trip tips", "Visas"]

POSTS = [
    {
        "slug": "before-you-fly-from-juba",
        "topic": "Trip tips",
        "title": "8 things to sort out before you fly from Juba",
        "summary": "Passport, visa, baggage and timing: a short checklist so nothing catches you out at the airport.",
        "photo": "plane.jpg",
        "photo_alt": "Passenger plane flying in a clear blue sky",
        "photo_position": "center 80%",
        "date": "12 Dec 2026",
        "read_time": "5 min read",
        "featured": True,
        "tags": ["Trip tips", "Flights", "Visas", "Juba"],
        "body": [
            {"p": "A little preparation makes travel much easier. Before you fly from Juba, run through this list so nothing catches you out at the airport or when you land."},
            {"h2": "1. Check your passport", "id": "tip-1"},
            {"p": "Your passport should be valid for at least six months after your trip ends, with blank pages for stamps. If it is close to expiring, renew it before you book, because airlines and immigration officers both check."},
            {"h2": "2. Sort your visa early", "id": "tip-2"},
            {"p": "Some countries issue visas online in a few days. Others need an embassy visit and can take weeks. Check what your destination asks for as soon as you have dates, and leave time for delays. Our visa team can tell you what you need."},
            {"h2": "3. Carry your yellow fever certificate", "id": "tip-3"},
            {"p": "Several countries in the region ask travellers to show a yellow fever vaccination certificate on arrival. Keep the original card with your passport, not in your checked bag."},
            {"h2": "4. Know your baggage allowance", "id": "tip-4"},
            {"p": "Cabin and checked bag limits differ by airline and by fare. Check your e-ticket, weigh your bags at home, and keep medicines, documents and valuables in your cabin bag."},
            {"h2": "5. Keep your documents together", "id": "tip-5"},
            {"p": "Put your passport, e-ticket, visa, hotel booking and any invitation letter in one folder, and keep copies on your phone. If something is lost, a copy makes it much easier to replace."},
            {"h2": "6. Get to the airport early", "id": "tip-6"},
            {"p": "Check-in and security can take time. For international flights, plan to arrive about three hours before departure, and check when check-in closes for your airline."},
            {"callout": "Booked with Jettofly?", "text": "If you booked online, pay in cash or by bank transfer before the deadline on your booking page. Our team issues your e-ticket once payment is received."},
            {"h2": "7. Carry a little cash for arrival", "id": "tip-7"},
            {"p": "Have some money in a currency you can use when you land, for transport or a SIM card, until you reach a cash machine or an exchange office."},
            {"h2": "8. Save our WhatsApp number", "id": "tip-8"},
            {"p": "If a flight changes or you have a question on the way, message our team on +211 929 467 747. Keep your booking reference handy so we can help quickly."},
            {"h2": "Have a safe trip", "id": "safe-trip"},
            {"p": "If you need help with any of this, from a visa to a hotel at your destination, our team is a message away."},
        ],
        "related": ["where-to-stay-in-juba", "visa-basics", "packing-for-the-beach"],
    },
    {
        "slug": "where-to-stay-in-juba",
        "topic": "Hotels",
        "title": "Where to stay in Juba: a visitor's guide to hotels",
        "summary": "What to look for in a Juba hotel, from location to airport pick-up, and how our team can book your stay.",
        "photo": "juba-hotel.jpg",
        "photo_alt": "Pyramid Continental Hotel in Juba at dusk",
        "date": "10 Dec 2026",
        "read_time": "6 min read",
    },
    {
        "slug": "first-trip-to-dubai",
        "topic": "Places to visit",
        "title": "A first trip to Dubai: what to see and do",
        "summary": "The sights, shopping and family days out that make a first trip to Dubai easy to plan.",
        "photo": "dubai-night.jpg",
        "photo_alt": "Dubai skyline at night",
        "date": "6 Dec 2026",
        "read_time": "7 min read",
    },
    {
        "slug": "weekend-in-nairobi",
        "topic": "Places to visit",
        "title": "A weekend in Nairobi",
        "summary": "Where to stay, what to see and how to get around on a short trip to Nairobi.",
        "photo": "nairobi.jpg",
        "photo_alt": "Nairobi city skyline",
        "date": "2 Dec 2026",
        "read_time": "5 min read",
    },
    {
        "slug": "packing-for-the-beach",
        "topic": "Trip tips",
        "title": "Packing for a beach holiday",
        "summary": "A simple packing list for sun, sea and a family break, with room left for souvenirs.",
        "photo": "beach.jpg",
        "photo_alt": "White sand beach with palm trees and a turquoise sea",
        "date": "28 Nov 2026",
        "read_time": "4 min read",
    },
    {
        "slug": "visa-basics",
        "topic": "Visas",
        "title": "Visa basics for travellers from South Sudan",
        "summary": "How visas work, what to prepare and how long to allow before you travel.",
        "photo": "passport.jpg",
        "photo_alt": "Smiling traveller in a Jettofly shirt holding up her passport",
        "photo_position": "right center",
        "date": "24 Nov 2026",
        "read_time": "6 min read",
    },
    {
        "slug": "three-days-in-kigali",
        "topic": "Places to visit",
        "title": "Three days in Kigali",
        "summary": "A clean, green city close to home, and an easy first trip abroad.",
        "photo": "kigali.jpg",
        "photo_alt": "Kigali Convention Centre lit up at night",
        "photo_position": "65% center",
        "date": "20 Nov 2026",
        "read_time": "5 min read",
    },
    {
        "slug": "hotels-in-addis-ababa",
        "topic": "Hotels",
        "title": "Choosing a hotel in Addis Ababa",
        "summary": "City centre or near the airport? What to think about before you book a stay in Addis.",
        "photo": "hotel-garden.jpg",
        "photo_alt": "Hotel garden and pool with city towers behind",
        "photo_position": "center 60%",
        "date": "15 Nov 2026",
        "read_time": "5 min read",
    },
    {
        "slug": "wildlife-trip-from-juba",
        "topic": "Places to visit",
        "title": "Planning a wildlife trip from Juba",
        "summary": "How to plan a wildlife holiday in the region, and what to ask before you book.",
        "photo": "cheetah.jpg",
        "photo_alt": "Cheetah resting on a mound in the savannah",
        "photo_position": "center 45%",
        "date": "10 Nov 2026",
        "read_time": "6 min read",
    },
]


def find_post(slug):
    for post in POSTS:
        if post["slug"] == slug:
            return post
    return None


def related_posts(post):
    """The posts listed under "More from the blog", or the newest others."""
    chosen = [find_post(slug) for slug in post.get("related", [])]
    chosen = [item for item in chosen if item]
    if not chosen:
        chosen = [item for item in POSTS if item["slug"] != post["slug"]][:3]
    return chosen


def contents(post):
    """The "In this article" list: every numbered heading in the body."""
    items = []
    for block in post.get("body", []):
        if "h2" in block and block["h2"][:1].isdigit():
            number, _, title = block["h2"].partition(". ")
            items.append({"id": block["id"], "number": number, "title": title})
    return items
