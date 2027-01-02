# Jettofly booking

The flight booking website for Jettofly Travelling Agency, Juba.
Built by Junub Webbers Co. Ltd with Flask, Jinja and plain CSS and JavaScript.

Customers search live flights, pick one, enter passenger details and book.
Amadeus holds the seat until a payment deadline. The customer pays in cash
(at the office, or collected by staff) or by bank transfer in USD, and staff
issue the ticket once the payment is in.

## How a booking works

Think of it like reserving a table at a restaurant: you check what is free,
confirm the table is still free when you choose it, give your name, and the
table is kept for you until a set time.

| Step | Page | Amadeus API |
| --- | --- | --- |
| 1. Search | `/flights` | Flight Offers Search |
| 2. Check the price | `/book/...` (opening the page) | Flight Offers Price |
| 3. Hold the seat | `/book/...` (sending the form) | Flight Create Orders, with `DELAY_TO_CANCEL` |
| 4. Pay and ticket | Cash or bank transfer, then `/staff` | Staff confirm the payment, issue the ticket in Amadeus and record it in the dashboard |

`DELAY_TO_CANCEL` tells Amadeus to cancel the booking by itself if no ticket
is issued in time, so unpaid holds do not lead to airline debit memos.
The customer sees a payment deadline that falls before the airline's own
last ticketing date.

## What is in each file

| File | What it does |
| --- | --- |
| `app.py` | The pages, the booking steps and the Terminal commands |
| `models.py` | The database: bookings, staff accounts and the activity log |
| `staff.py` | The staff dashboard at `/staff` |
| `mailer.py` | Sends booking emails, or saves them in `outbox/` on your Mac |
| `security.py` | Form tokens, rate limits, the robot check and security headers |
| `amadeus.py` | Talks to Amadeus: sign-in, search, price, hold |
| `payments.py` | Cash or bank transfer: when each is offered, and the bank details |
| `markup.py` | Jettofly's markup rules: ticket types, the 10% limit and the $10 minimum |
| `countries.py` | Every country and its two-letter code, for nationality and passports |
| `static/js/country-picker.js` | The country dropdown with flags and a search box |
| `static/flags/` | Flag pictures from [flag-icons](https://github.com/lipis/flag-icons) (MIT licence, see the LICENSE file there) |
| `offers.py` | Turns Amadeus replies into simple offers for the pages |
| `mock_amadeus.py` | Pretend Amadeus replies, for testing without keys |
| `airports.py` | Airport and airline names |
| `pages.py` | Words and photos for Hotels, Tours, Visa, About and Contact |
| `blog_posts.py` | Blog articles (samples for now) |
| `mock/` | Amadeus's official example replies, used by the tests |
| `templates/` | The HTML pages (`staff/` for the dashboard, `emails/` for emails) |
| `static/` | Styles, scripts and images |
| `static/icons/` | Google Material Symbols icons (Apache 2.0 licence), shown straight in the page |
| `tests/` | Automatic checks |
| `deploy/` and `DEPLOY.md` | Files and steps for putting the site on a server |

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

The first start makes the database file `instance/jettofly.db` by itself.
Git ignores it, so test bookings never go to GitHub.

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

## Markup (service fee)

The fee on each ticket follows Jettofly's "Airline markup guide":

| Ticket type | Markup | Sold |
| --- | --- | --- |
| Short regional economy (Juba, Addis Ababa, Nairobi, Entebbe only) | $10 | Online |
| Other Africa economy | $20 | Online |
| Badr Airlines economy | $20 | Online |
| Long-haul economy (outside Africa) | $30 | Online |
| Local airlines | $30 | With the team |
| Multi-city or peak season (also two airlines on one trip) | $40 | With the team |
| Business class | $50 | With the team |
| Urgent or same-day | $50 | With the team |
| Group or corporate | $50 | With the team |

If more than one type matches, the higher markup is used, never both. Each
ticket's markup is then limited to 10% of its airline fare, but is never
less than $10, as in the guide's Calculator sheet. Flights sold "with the
team" still show in the results, with a **Book with our team** button that
opens WhatsApp with the flight details typed in.

## Airline logos

Flight cards show an airline's logo when its file is in `static/airlines/`,
named by the airline's two-letter code. Airlines without a file show their
code in a circle instead.

| Airline | File name |
| --- | --- |
| Kenya Airways | `KQ.png` or `KQ.svg` |
| Ethiopian Airlines | `ET.png` |
| Uganda Airlines | `UR.png` |
| flydubai | `FZ.png` |
| EgyptAir | `MS.png` |
| Turkish Airlines | `TK.png` |
| RwandAir | `WB.png` |
| Badr Airlines | `J4.png` |

Use each airline's official logo, unchanged, from the airline itself: its
media or press page, its brand guidelines, or its sales office. Square
logos at least 96 by 96 pixels look best. New files show up straight away, with no restart.

## Paying for a booking

There is no card payment yet. At **Book now** the customer chooses:

| Method | When it is offered | What happens |
| --- | --- | --- |
| Cash | Always | Staff agree with the customer on WhatsApp whether they pay at the office or staff collect the cash |
| Bank transfer (USD) | Trips at least 7 days away, when the airline allows at least 2 days before ticketing | The page and email show Jettofly's account details, with the booking reference as the payment reference. The sender pays transfer fees |

Staff issue the ticket only once the payment is in. For a bank transfer,
that means once the money reaches the account. The rules and the bank
details are settings in `.env`, so Jettofly can change them without a
developer. The code for them is in `payments.py`.

## The staff dashboard

Staff open `/staff` to see bookings and move them along:

| Status | What it means | What staff do next |
| --- | --- | --- |
| Awaiting payment | The seat is held, waiting for the customer | Press **Send payment details on WhatsApp**. When the money is in, choose how it was paid, enter the amount and the receipt or transfer reference, and press **Mark as paid** |
| Paid, ticket to issue | Paid, ticket not yet issued | Issue the ticket in Amadeus, then type the ticket numbers and press **Save and email the customer** |
| Ticket issued | Done | Nothing |
| Cancelled | Cancelled by staff | If the customer had paid, arrange the refund |
| Expired | Not paid before the deadline | Nothing. Amadeus cancels it by itself |

Each change is saved in the activity log with the staff member's name.
Staff can also add notes, such as "Customer called, will pay on Monday".

**Make a staff account** (in Terminal, in the project folder):

```
flask --app app create-staff
```

It asks for a username, a name and a password, then shows a setup key. The
staff member adds the key in Google Authenticator or Microsoft
Authenticator. Signing in then needs the password and the 6-digit code
from the phone. After 5 wrong tries the account is locked for 15 minutes.

If a phone is lost: `flask --app app staff-new-code USERNAME`

## Booking emails

| When | Who gets it |
| --- | --- |
| A seat is held | The customer, and `STAFF_ALERT_EMAIL` if it is set |
| A few hours before the deadline (`REMINDER_HOURS`) | The customer |
| Staff add the ticket numbers | The customer |
| Staff cancel the booking | The customer |

On your Mac, leave `MAIL_SERVER` empty. Emails are then saved as `.eml`
files in `outbox/`, and you can double-click one to open it in Mail.

Reminders go out when this command runs. On the server, cron runs it every
15 minutes (see `deploy/crontab.txt`):

```
flask --app app send-reminders
```

## Protection

- Every form has a hidden token, so other websites cannot send forms in a
  visitor's name.
- A booking page opens only in the browser that made it. Anyone else needs
  the reference and the surname in Manage booking.
- Searches, holds, Manage booking and staff sign-in are limited per
  connection, so one person or bot cannot run up the Amadeus bill.
- Cloudflare Turnstile (the "not a robot" check) appears on the booking and
  Manage booking forms when its two keys are in `.env`.
- Security headers stop other sites showing the pages in a frame, and stop
  search engines listing booking and staff pages.
- Names, dates of birth and contact details are removed 90 days after the
  travel date: `flask --app app remove-old-data`

## Settings to confirm with Jettofly

| Setting | Now | Question for Jettofly |
| --- | --- | --- |
| `PEAK_SEASON` | Empty (no peak season) | Which dates are peak season? |
| `URGENT_DAYS` | 1 (today or tomorrow) | What counts as urgent? |
| Infants on a lap | No markup | Should infant tickets carry a markup too? |
| `HOLD_DAYS` | 1 | How long may an unpaid seat be held for cash? |
| `BANK_HOLD_DAYS` | 3 | How long for a bank transfer? Testing with Amadeus will show what airlines allow |
| Bank details (`BANK_*`) | Ecobank USD account, in `.env` only | Confirm the correspondent account number with Ecobank |
| Travel insurance | "Ask us" | Price, if it should show online |
| Office hours (`pages.py`) | Saturday only | Weekday and Sunday hours |
| Home page "from" fares (`pages.py`, `HOME`) | Sample fares from the design | Jettofly's real starting fares |
| Photos | From the approved design | Does Jettofly have the rights to use each photo? |
| Blog articles (`blog_posts.py`) | 1 full sample, 8 summaries | The team writes the real posts |
| Terms and Privacy (`templates/terms.html`, `privacy.html`) | Updated for online booking, cash and bank transfer | Jettofly to read and approve before going live |
| `STAFF_ALERT_EMAIL` | Empty | Which inbox should hear about new bookings? |
| Email account | None yet | An account that can send from bookings@jettoflytravels.com |
| Staff accounts | None yet | Who needs a dashboard account? |

## Run the tests

```
python3 -m pytest
```

The tests read Amadeus's official example replies in `mock/`, walk
through a full booking in mock mode, and check the staff dashboard, emails,
reminders and clean-up. They use their own temporary database and email
folder, and they never call Amadeus or send real emails.

## Enquiry forms

The forms on Hotels, Tours, Visa, About and Contact store nothing. The
buttons open WhatsApp or the visitor's email app with the details filled
in, and the visitor presses send.

## Putting it online

See [DEPLOY.md](DEPLOY.md). It covers the server, PostgreSQL, https,
staff accounts, timed jobs and backups.

## Waiting on

- Amadeus keys and approval to go live
- Hosting, and the decision on `booking.jettoflytravels.com`
- An email account for booking emails
- Jettofly's answers in "Settings to confirm" above
- WhatsApp or SMS alerts (Premium package)
