"""
Booking emails.

If MAIL_SERVER is set in .env, emails go out through that server (any
email service that offers SMTP, such as Brevo, Mailgun or Amazon SES).
If it is not set, each email is saved as a file in outbox/ instead, so
you can read it while testing and nobody gets a real email.
"""
import os
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from flask import current_app, render_template


def setting(name, default=""):
    return os.environ.get(name, default).strip()


def outbox_folder():
    folder = setting("MAIL_OUTBOX") or os.path.join(current_app.root_path, "outbox")
    os.makedirs(folder, exist_ok=True)
    return folder


def send_email(to, subject, template, **values):
    """
    Send one email built from templates/emails/<template>.txt and .html.
    Returns True if it was sent (or saved to the outbox), False if not.
    A failed email never stops a booking; the error is written to the log.
    """
    if not to:
        return False

    values["site_url"] = setting("SITE_URL", "http://127.0.0.1:5050").rstrip("/")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr(("Jettofly Travelling Agency", setting("MAIL_FROM", "bookings@jettoflytravels.com")))
    message["To"] = to
    message["Message-ID"] = make_msgid(domain="jettoflytravels.com")
    reply_to = setting("MAIL_REPLY_TO", "info@jettoflytravels.com")
    if reply_to:
        message["Reply-To"] = reply_to
    message.set_content(render_template("emails/" + template + ".txt", **values))
    message.add_alternative(render_template("emails/" + template + ".html", **values), subtype="html")

    try:
        if not setting("MAIL_SERVER"):
            name = datetime.now().strftime("%Y%m%d-%H%M%S-") + template + ".eml"
            with open(os.path.join(outbox_folder(), name), "wb") as file:
                file.write(bytes(message))
            current_app.logger.info("Email saved to outbox: %s to %s", subject, to)
            return True

        port = int(setting("MAIL_PORT", "587"))
        context = ssl.create_default_context()
        if port == 465:
            server = smtplib.SMTP_SSL(setting("MAIL_SERVER"), port, context=context, timeout=20)
        else:
            server = smtplib.SMTP(setting("MAIL_SERVER"), port, timeout=20)
            server.starttls(context=context)
        with server:
            if setting("MAIL_USERNAME"):
                server.login(setting("MAIL_USERNAME"), setting("MAIL_PASSWORD"))
            server.send_message(message)
        return True
    except (OSError, smtplib.SMTPException) as error:
        current_app.logger.warning("Email to %s failed: %s", to, error)
        return False
