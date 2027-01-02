"""
The database: bookings, staff users and a log of everything staff do.

On your Mac the database is a single file (instance/jettofly.db).
On the server, set DATABASE_URL to a PostgreSQL database instead.
The tables are created automatically the first time the app starts.
"""
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text

db = SQLAlchemy()

JUBA = ZoneInfo("Africa/Juba")

STATUS_NAMES = {
    "held": "Awaiting payment",
    "paid": "Paid, ticket to issue",
    "ticketed": "Ticket issued",
    "cancelled": "Cancelled",
    "expired": "Expired, not paid",
}


def juba_now():
    """The time in Juba now, whatever time zone the server is in."""
    return datetime.now(JUBA).replace(tzinfo=None, microsecond=0)


def nice_time(moment):
    """A date and time such as "Thu, 31 Dec, 3:00 PM"."""
    if not moment:
        return ""
    return moment.strftime("%a, ") + str(moment.day) + moment.strftime(" %b, ") + moment.strftime("%I:%M %p").lstrip("0")


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(8), unique=True, nullable=False, index=True)
    airline_reference = db.Column(db.String(20))
    order_id = db.Column(db.String(200))
    status = db.Column(db.String(20), nullable=False, default="held", index=True)

    created_at = db.Column(db.DateTime, nullable=False, default=juba_now)
    deadline = db.Column(db.DateTime, nullable=False)
    travel_date = db.Column(db.Date, nullable=False)

    route = db.Column(db.String(120), nullable=False)
    total = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="USD")

    # Details kept as JSON text: the flight offer, the search summary,
    # the travellers and the extras the customer ticked.
    offer_json = db.Column(db.Text, nullable=False)
    summary_json = db.Column(db.Text, nullable=False)
    travellers_json = db.Column(db.Text, nullable=False)
    extras_json = db.Column(db.Text, nullable=False, default="[]")
    contact_email = db.Column(db.String(200))
    contact_phone = db.Column(db.String(30))

    # "cash" or "bank": what the customer chose when booking.
    payment_method = db.Column(db.String(10), default="cash")
    # How staff say it was paid, such as "Cash collected by Kur Marial".
    paid_by = db.Column(db.String(120))
    amount_paid = db.Column(db.Float)
    receipt_number = db.Column(db.String(60))
    paid_at = db.Column(db.DateTime)
    ticket_numbers = db.Column(db.Text)
    ticketed_at = db.Column(db.DateTime)
    cancelled_at = db.Column(db.DateTime)
    cancel_reason = db.Column(db.String(300))
    reminder_sent_at = db.Column(db.DateTime)
    personal_data_removed_at = db.Column(db.DateTime)

    # ---- Reading the JSON columns ----

    @property
    def offer(self):
        return json.loads(self.offer_json)

    @property
    def summary(self):
        return json.loads(self.summary_json)

    @property
    def travellers(self):
        return json.loads(self.travellers_json)

    @property
    def extras(self):
        return json.loads(self.extras_json)

    @property
    def contact(self):
        phone = self.contact_phone or ""
        code, _, number = phone.partition(" ")
        return {"email": self.contact_email or "", "country_code": code.lstrip("+"), "phone": number}

    @property
    def tickets(self):
        return [line for line in (self.ticket_numbers or "").split("\n") if line]

    # ---- Handy values for the pages ----

    @property
    def lead_name(self):
        if self.personal_data_removed_at or not self.travellers:
            return "(removed)"
        first = self.travellers[0]
        return first["first_name"] + " " + first["last_name"]

    @property
    def surnames(self):
        return [person.get("last_name", "").upper() for person in self.travellers]

    @property
    def deadline_text(self):
        return nice_time(self.deadline)

    @property
    def status_name(self):
        return STATUS_NAMES.get(self.status, self.status)

    @property
    def payment_name(self):
        return "Bank transfer" if self.payment_method == "bank" else "Cash"

    @property
    def price_text(self):
        return self.offer["price_text"]

    def hours_left(self):
        return (self.deadline - juba_now()).total_seconds() / 3600


class StaffUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    name = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    totp_secret = db.Column(db.String(64), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    failed_logins = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime)
    last_login_at = db.Column(db.DateTime)


class AuditEntry(db.Model):
    """One line in the log: who did what, and when."""
    id = db.Column(db.Integer, primary_key=True)
    at = db.Column(db.DateTime, nullable=False, default=juba_now, index=True)
    staff_id = db.Column(db.Integer, db.ForeignKey("staff_user.id"))
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), index=True)
    action = db.Column(db.String(60), nullable=False)
    detail = db.Column(db.String(500))

    staff = db.relationship("StaffUser")
    booking = db.relationship("Booking")


# Columns added after the first version. create_all() makes new tables but
# does not change tables that already exist, so these are added by hand.
NEW_COLUMNS = {
    "payment_method": "VARCHAR(10) DEFAULT 'cash'",
    "paid_by": "VARCHAR(120)",
}


def add_missing_columns():
    table = Booking.__table__.name
    existing = [column["name"] for column in inspect(db.engine).get_columns(table)]
    with db.engine.begin() as connection:
        for name, kind in NEW_COLUMNS.items():
            if name not in existing:
                connection.execute(text("ALTER TABLE " + table + " ADD COLUMN " + name + " " + kind))


def log(action, detail="", staff=None, booking=None):
    """Add a line to the log. Saved together with the next commit."""
    db.session.add(AuditEntry(action=action, detail=detail[:500], staff=staff, booking=booking))


def expire_overdue():
    """Mark held bookings whose payment deadline has passed as expired."""
    overdue = Booking.query.filter(Booking.status == "held", Booking.deadline < juba_now()).all()
    for booking in overdue:
        booking.status = "expired"
        log("Expired", "Payment deadline passed", booking=booking)
    if overdue:
        db.session.commit()
    return overdue


def remove_old_personal_data(days=90):
    """
    Remove names, dates of birth and contact details from bookings that
    travelled more than `days` ago. The reference, route, amounts and
    ticket numbers stay for the accounts.
    """
    cutoff = juba_now().date() - timedelta(days=days)
    old = Booking.query.filter(Booking.travel_date < cutoff, Booking.personal_data_removed_at.is_(None)).all()
    for booking in old:
        booking.travellers_json = json.dumps([{"kind": person.get("kind", "Adult")} for person in booking.travellers])
        booking.contact_email = None
        booking.contact_phone = None
        booking.personal_data_removed_at = juba_now()
        log("Personal data removed", "More than " + str(days) + " days after travel", booking=booking)
    if old:
        db.session.commit()
    return old
