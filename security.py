"""
Protection for the website:
- rate limits, so one visitor or bot cannot run hundreds of searches
  (every search counts against Jettofly's Amadeus look-to-book ratio)
- Cloudflare Turnstile, an optional "are you human" check on the booking
  and Manage booking forms (on only when its two keys are in .env)
- security headers sent with every page
"""
import os
import secrets

import requests
from flask import abort, request, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Counts are kept in memory. That is fine with one app process (see DEPLOY.md).
limiter = Limiter(key_func=get_remote_address, storage_uri="memory://")

SEARCH_LIMIT = "30 per minute;300 per day"
BOOKING_LIMIT = "10 per hour"
MANAGE_LIMIT = "20 per hour"
STAFF_LOGIN_LIMIT = "10 per minute"


def setting(name):
    return os.environ.get(name, "").strip()


def csrf_token():
    """A secret per visitor, put in every form, so other sites cannot post our forms."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def check_csrf():
    sent = request.form.get("csrf", "")
    if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
        abort(400)


def turnstile_site_key():
    """The public Turnstile key, or "" when Turnstile is off."""
    if setting("TURNSTILE_SITE_KEY") and setting("TURNSTILE_SECRET_KEY"):
        return setting("TURNSTILE_SITE_KEY")
    return ""


def turnstile_passed(form):
    """Ask Cloudflare whether the visitor passed the check. Always True when Turnstile is off."""
    if not turnstile_site_key():
        return True
    token = form.get("cf-turnstile-response", "")
    if not token:
        return False
    try:
        reply = requests.post(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data={"secret": setting("TURNSTILE_SECRET_KEY"), "response": token, "remoteip": request.remote_addr},
            timeout=10,
        )
        return bool(reply.json().get("success"))
    except (requests.RequestException, ValueError):
        return False


CONTENT_SECURITY_POLICY = "; ".join([
    "default-src 'self'",
    "img-src 'self' data:",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src https://fonts.gstatic.com",
    "script-src 'self' https://challenges.cloudflare.com",
    "frame-src https://challenges.cloudflare.com",
    "connect-src 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
])

PRIVATE_PAGES = ("/staff", "/book/", "/booking/", "/manage")


def add_security_headers(response):
    response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if setting("SECURE_COOKIES") == "1":
        # Tell browsers to always use https for this site.
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.path.startswith(PRIVATE_PAGES):
        # Keep booking and staff pages out of search engines and shared caches.
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        response.headers["Cache-Control"] = "no-store"
    return response
