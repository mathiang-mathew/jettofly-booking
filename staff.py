"""
The staff dashboard at /staff.

Staff sign in with a username, a password and a 6-digit code from an
authenticator app (Google Authenticator or Microsoft Authenticator).
Accounts are made in Terminal with:  flask --app app create-staff

What staff can do with a booking:
    held      -> message the customer, mark as paid, or cancel
    paid      -> add ticket numbers (the booking becomes "ticketed"), or cancel
Every action is written to the log with the staff member's name.
"""
import re
import time
from datetime import timedelta
from functools import wraps
from urllib.parse import quote

import pyotp
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

import amadeus
from mailer import send_email
from payments import PAID_OPTIONS
from models import AuditEntry, Booking, StaffUser, db, expire_overdue, juba_now, log
from security import STAFF_LOGIN_LIMIT, check_csrf, limiter

staff = Blueprint("staff", __name__, url_prefix="/staff")

SESSION_HOURS = 8
MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15
FILTERS = [("held", "Held"), ("paid", "Paid"), ("ticketed", "Ticketed"), ("cancelled", "Cancelled"), ("expired", "Expired"), ("all", "All")]


def login_required(view):
    """Send anyone who is not signed in to the login page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        staff_id = session.get("staff_id")
        signed_in_at = session.get("staff_since", 0)
        user = db.session.get(StaffUser, staff_id) if staff_id else None
        if not user or not user.is_active or time.time() - signed_in_at > SESSION_HOURS * 3600:
            session.pop("staff_id", None)
            return redirect(url_for("staff.login"))
        g.staff = user
        return view(*args, **kwargs)
    return wrapped


@staff.route("/login", methods=["GET", "POST"])
@limiter.limit(STAFF_LOGIN_LIMIT, methods=["POST"])
def login():
    if request.method == "GET":
        return render_template("staff/login.html", error=None)

    check_csrf()
    username = request.form.get("username", "").strip().lower()
    password = request.form.get("password", "")
    code = re.sub(r"\D", "", request.form.get("code", ""))
    user = StaffUser.query.filter_by(username=username).first()
    error = "Wrong username, password or code."

    if user and user.locked_until and user.locked_until > juba_now():
        error = "Too many failed attempts. Try again in a few minutes."
    elif user and user.is_active and check_password_hash(user.password_hash, password) and pyotp.TOTP(user.totp_secret).verify(code, valid_window=1):
        # Start a fresh session so nothing from before the login carries over.
        session.clear()
        session["staff_id"] = user.id
        session["staff_since"] = time.time()
        user.failed_logins = 0
        user.locked_until = None
        user.last_login_at = juba_now()
        log("Signed in", staff=user)
        db.session.commit()
        return redirect(url_for("staff.bookings"))
    elif user:
        user.failed_logins += 1
        if user.failed_logins >= MAX_FAILED_LOGINS:
            user.locked_until = juba_now() + timedelta(minutes=LOCK_MINUTES)
            user.failed_logins = 0
            log("Locked out", "Too many failed sign-in attempts", staff=user)
        db.session.commit()

    return render_template("staff/login.html", error=error), 401


@staff.route("/logout", methods=["POST"])
@login_required
def logout():
    check_csrf()
    log("Signed out", staff=g.staff)
    db.session.commit()
    session.clear()
    return redirect(url_for("staff.login"))


@staff.route("/")
@login_required
def bookings():
    expire_overdue()
    chosen = request.args.get("status", "held")
    if chosen not in [key for key, label in FILTERS]:
        chosen = "held"
    search = request.args.get("q", "").strip()

    query = Booking.query
    if search:
        # A reference, or a surname anywhere in the travellers.
        like = "%" + search.upper() + "%"
        query = query.filter(db.or_(Booking.reference.ilike(like), Booking.travellers_json.ilike(like)))
    elif chosen != "all":
        query = query.filter(Booking.status == chosen)

    if chosen == "held" and not search:
        query = query.order_by(Booking.deadline.asc())
    else:
        query = query.order_by(Booking.created_at.desc())

    counts = {key: Booking.query.filter_by(status=key).count() for key, label in FILTERS if key != "all"}
    counts["all"] = Booking.query.count()
    return render_template(
        "staff/bookings.html",
        rows=query.limit(200).all(),
        chosen=chosen,
        search=search,
        filters=FILTERS,
        counts=counts,
    )


def find_or_404(reference):
    return Booking.query.filter_by(reference=reference.upper()).first_or_404()


def whatsapp_link(found):
    """A WhatsApp link that opens a chat with the customer, with the message typed."""
    number = re.sub(r"\D", "", found.contact_phone or "")
    if not found.travellers:
        return "https://wa.me/" + number
    text = "Hello " + found.travellers[0]["first_name"] + ", this is Jettofly Travelling Agency about your booking " + found.reference + " (" + found.route + "). "
    text += "The total is " + found.price_text + ", to be paid before " + found.deadline_text + ". "
    if found.payment_method == "bank":
        text += "Our bank details are in your booking email. Please use " + found.reference + " as the payment reference, and send us your transfer receipt here once you have paid."
    else:
        text += "You can pay in cash at our office at D&L Building, UNMISS Road, or we can arrange to collect it. Which do you prefer?"
    return "https://wa.me/" + number + "?text=" + quote(text)


@staff.route("/booking/<reference>")
@login_required
def booking(reference):
    expire_overdue()
    found = find_or_404(reference)
    history = AuditEntry.query.filter_by(booking_id=found.id).order_by(AuditEntry.at.desc()).all()
    return render_template(
        "staff/booking.html",
        booking=found,
        history=history,
        whatsapp=whatsapp_link(found),
        paid_options=PAID_OPTIONS,
    )


@staff.route("/booking/<reference>/paid", methods=["POST"])
@login_required
def mark_paid(reference):
    check_csrf()
    found = find_or_404(reference)
    if found.status != "held":
        flash("Only a held booking can be marked as paid.", "error")
        return redirect(url_for("staff.booking", reference=found.reference))

    receipt = request.form.get("receipt", "").strip()
    how = request.form.get("paid_how", "")
    try:
        amount = float(request.form.get("amount", ""))
    except ValueError:
        amount = -1
    if amount <= 0 or not receipt or how not in [key for key, label in PAID_OPTIONS]:
        flash("Choose how it was paid, and enter the amount received and the receipt or transfer reference.", "error")
        return redirect(url_for("staff.booking", reference=found.reference))

    if how == "bank":
        paid_by = "Bank transfer"
    elif how == "office":
        paid_by = "Cash at the office"
    else:
        paid_by = "Cash collected by " + g.staff.name

    found.status = "paid"
    found.amount_paid = amount
    found.receipt_number = receipt[:60]
    found.paid_by = paid_by[:120]
    found.paid_at = juba_now()
    log("Marked as paid", "{}, {:,.2f} {}, reference {}".format(paid_by, amount, found.currency, receipt), staff=g.staff, booking=found)
    db.session.commit()
    flash("Payment recorded. Issue the ticket in Amadeus, then add the ticket numbers here.", "ok")
    return redirect(url_for("staff.booking", reference=found.reference))


@staff.route("/booking/<reference>/ticketed", methods=["POST"])
@login_required
def add_tickets(reference):
    check_csrf()
    found = find_or_404(reference)
    if found.status != "paid":
        flash("Mark the booking as paid before adding ticket numbers.", "error")
        return redirect(url_for("staff.booking", reference=found.reference))

    # A ticket number has 13 digits, often written like 706-1234567890.
    numbers = []
    for line in request.form.get("tickets", "").splitlines():
        digits = re.sub(r"\D", "", line)
        if digits:
            numbers.append(digits)
    if len(numbers) != len(found.travellers) or any(len(number) != 13 for number in numbers):
        flash("Enter one 13-digit ticket number per traveller (" + str(len(found.travellers)) + " in total), one per line.", "error")
        return redirect(url_for("staff.booking", reference=found.reference))

    found.status = "ticketed"
    found.ticket_numbers = "\n".join(numbers)
    found.ticketed_at = juba_now()
    log("Ticket issued", ", ".join(numbers), staff=g.staff, booking=found)
    db.session.commit()
    if send_email(found.contact_email, "Your ticket is issued: booking " + found.reference, "ticketed", booking=found):
        flash("Ticket numbers saved and the customer emailed.", "ok")
    else:
        flash("Ticket numbers saved, but the email to the customer did not send.", "error")
    return redirect(url_for("staff.booking", reference=found.reference))


@staff.route("/booking/<reference>/cancel", methods=["POST"])
@login_required
def cancel(reference):
    check_csrf()
    found = find_or_404(reference)
    if found.status not in ("held", "paid"):
        flash("This booking cannot be cancelled here.", "error")
        return redirect(url_for("staff.booking", reference=found.reference))

    reason = request.form.get("reason", "").strip()[:300]
    if amadeus.live() and found.order_id:
        try:
            amadeus.cancel_order(found.order_id)
        except amadeus.AmadeusError as error:
            flash("Amadeus did not cancel the booking: " + str(error) + " Cancel it in Amadeus first.", "error")
            return redirect(url_for("staff.booking", reference=found.reference))

    was_paid = found.status == "paid"
    found.status = "cancelled"
    found.cancelled_at = juba_now()
    found.cancel_reason = reason
    log("Cancelled", reason or "No reason given", staff=g.staff, booking=found)
    db.session.commit()
    send_email(found.contact_email, "Booking " + found.reference + " is cancelled", "cancelled", booking=found)
    message = "Booking cancelled and the customer emailed."
    if was_paid:
        message += " The customer had paid, so arrange the refund."
    flash(message, "ok")
    return redirect(url_for("staff.booking", reference=found.reference))


@staff.route("/booking/<reference>/note", methods=["POST"])
@login_required
def add_note(reference):
    check_csrf()
    found = find_or_404(reference)
    note = request.form.get("note", "").strip()
    if note:
        log("Note", note, staff=g.staff, booking=found)
        db.session.commit()
    return redirect(url_for("staff.booking", reference=found.reference))


@staff.route("/log")
@login_required
def activity():
    entries = AuditEntry.query.order_by(AuditEntry.at.desc()).limit(300).all()
    return render_template("staff/log.html", entries=entries)
