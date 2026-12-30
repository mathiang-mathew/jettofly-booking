# Jettofly booking

The flight booking website for Jettofly Travelling Agency, Juba.
Built by Junub Webbers Co. Ltd with Flask, Jinja and plain CSS and JavaScript.

Customers search live flights, pick one, enter passenger details and hold
the seat. They then pay at the Jettofly office in Juba, and staff issue the
ticket in Amadeus.

## How a booking works

Think of it like reserving a table at a restaurant: you check what is free,
confirm the table is still free when you choose it, give your name, and the
table is kept for you until a set time.

| Step | Page | Amadeus API |
| --- | --- | --- |
| 1. Search | `/flights` | Flight Offers Search |
| 2. Check the price | `/book/...` (opening the page) | Flight Offers Price |
| 3. Hold the seat | `/book/...` (sending the form) | Flight Create Orders, with `DELAY_TO_CANCEL` |
| 4. Pay and ticket | At the Juba office | Staff issue the ticket in Amadeus |

`DELAY_TO_CANCEL` tells Amadeus to cancel the booking by itself if no ticket
is issued in time, so unpaid holds do not lead to airline debit memos.
The customer sees a payment deadline that falls before the airline's own
last ticketing date.

## What is in each file

| File | What it does |
| --- | --- |
| `app.py` | The pages and the booking steps |
| `amadeus.py` | Talks to Amadeus: sign-in, search, price, hold |
| `offers.py` | Turns Amadeus replies into simple offers for the pages |
| `mock_amadeus.py` | Pretend Amadeus replies, for testing without keys |
| `airports.py` | Airport and airline names |
| `pages.py` | Words and photos for Hotels, Tours, Visa, About and Contact |
| `blog_posts.py` | Blog articles (samples for now) |
| `mock/` | Amadeus's official example replies, used by the tests |
| `templates/` | The HTML pages |
| `static/` | Styles, scripts and images |
| `static/icons/` | Google Material Symbols icons (Apache 2.0 licence), shown straight in the page |
| `tests/` | Automatic checks |

## Run it on your Mac

1. **Open Terminal** and go to the folder you want the project in, for example:
   ```
   cd ~/Projects
   ```
2. **Download the code:**
   ```
   git clone https://github.com/mathiang-mathew/jettofly-booking.git
   cd jettofly-booking
   ```
3. **Make a virtual environment.** This is a private box for the project's
   Python packages, so they do not mix with others on your Mac.
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```
   You will see `(venv)` at the start of the line. Run the `source` line
   again each time you open a new Terminal window.
4. **Install the packages:**
   ```
   pip install -r requirements.txt
   ```
5. **Make your settings file:**
   ```
   cp .env.example .env
   ```
   Open `.env` in VS Code and set `FLASK_SECRET_KEY` to any long random
   text. Leave `FLIGHT_DATA=mock` for now.
6. **Start the website:**
   ```
   python3 app.py
   ```
7. **Open** http://127.0.0.1:5050 in your browser. Press `Ctrl + C` in
   Terminal to stop it.

The site uses port 5050 because macOS uses 5000 for AirPlay.

## Mock mode and Amadeus mode

`FLIGHT_DATA` in `.env` decides where flights come from.

- `mock`: pretend replies in Amadeus's exact format, for any route and
  date. A banner at the top says the data is not real.
- `amadeus`: the real Amadeus API.

To switch to Amadeus when the keys arrive:

1. Put the keys in `.env` only, never in the code and never in a chat:
   `AMADEUS_CLIENT_ID` and `AMADEUS_CLIENT_SECRET`.
2. If Amadeus gives a different address (for Enterprise or Quick-Connect),
   set `AMADEUS_BASE_URL`.
3. Set `FLIGHT_DATA=amadeus` and restart the website.
4. Search Juba routes, for example Juba to Nairobi and Juba to Entebbe.
   With `AMADEUS_SAVE_REPLIES=1`, each reply is saved in `replies/`.
   Compare those files with `offers.py`. If Amadeus's format for Jettofly
   differs from the public specs, only `amadeus.py` and `offers.py` change.

## Settings to confirm with Jettofly

| Setting | Now | Question for Jettofly |
| --- | --- | --- |
| `SERVICE_FEE_USD` | 20 | Service fee per traveller? |
| `HOLD_DAYS` | 1 | How long may an unpaid seat be held? |
| Travel insurance | "Ask us" | Price, if it should show online |
| Office hours (`pages.py`) | Saturday only | Weekday and Sunday hours |
| Home page "from" fares (`pages.py`, `HOME`) | Sample fares from the design | Jettofly's real starting fares |
| Photos | From the approved design | Does Jettofly have the rights to use each photo? |
| Blog articles (`blog_posts.py`) | 1 full sample, 8 summaries | The team writes the real posts |
| Terms and Privacy links | Point to jettoflytravels.com | Move the legal pages into this app? |

## Run the tests

```
python3 -m pytest
```

The tests read Amadeus's official example replies in `mock/` and walk
through a full booking in mock mode. They never call Amadeus.

## Enquiry forms

The forms on Hotels, Tours, Visa, About and Contact store nothing. The
buttons open WhatsApp or the visitor's email app with the details filled
in, and the visitor presses send.

## Not built yet

- Booking emails and WhatsApp or SMS messages
- A database (bookings are kept in memory and vanish on restart)
- The staff dashboard (see held bookings, mark as paid, issue tickets)
- Rate limiting and Cloudflare Turnstile on the search form
- Hosting setup for booking.jettoflytravels.com
