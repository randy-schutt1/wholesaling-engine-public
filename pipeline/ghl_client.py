"""Thin GoHighLevel (GHL) v2 API client -- used ONLY to send the daily digest email
to the user's own inbox. Lead outreach (mail/SMS/email campaigns to sellers) is a
separate, not-yet-built concern (see STRATEGY.md §10) -- this module is scoped
narrowly to "send one summary email."

GHL v2 API basics (per GHL's public docs -- verify against a real token, since exact
payload requirements can shift):
- Base URL: https://services.leadconnectorhq.com
- Auth: `Authorization: Bearer <token>` (a GHL "Private Integration" token scoped to
  the target Location, or an OAuth access token)
- Required header: `Version: 2021-07-28`
- Sending an email via the Conversations API requires a `contactId` -- so this client
  first upserts a contact by email, then sends an Email-type message to it.

If GHL_API_KEY/GHL_LOCATION_ID aren't set, functions raise RuntimeError rather than
silently no-op -- a misconfigured digest send should be loud, not swallowed.
"""
from __future__ import annotations

import os

import requests

BASE_URL = "https://services.leadconnectorhq.com"
API_VERSION = "2021-07-28"


class GHLError(RuntimeError):
    def __init__(self, message: str, response: requests.Response | None = None):
        self.response = response
        detail = f" | status={response.status_code} body={response.text[:500]}" if response is not None else ""
        super().__init__(message + detail)


def _headers() -> dict:
    token = os.environ.get("GHL_API_KEY")
    if not token:
        raise RuntimeError("GHL_API_KEY is not set (see .env.example)")
    return {
        "Authorization": f"Bearer {token}",
        "Version": API_VERSION,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _location_id() -> str:
    loc = os.environ.get("GHL_LOCATION_ID")
    if not loc:
        raise RuntimeError("GHL_LOCATION_ID is not set (see .env.example)")
    return loc


def upsert_contact(email: str, name: str | None = None) -> str:
    """Create-or-update a GHL contact by email within the configured location.
    Returns the contact's GHL id."""
    payload = {"locationId": _location_id(), "email": email}
    if name:
        payload["name"] = name
    r = requests.post(f"{BASE_URL}/contacts/upsert", headers=_headers(), json=payload, timeout=30)
    if not r.ok:
        raise GHLError(f"upsert_contact failed for {email}", r)
    data = r.json()
    contact_id = (data.get("contact") or {}).get("id") or data.get("id")
    if not contact_id:
        raise GHLError(f"upsert_contact response missing contact id for {email}", r)
    return contact_id


def send_email(contact_id: str, subject: str, html: str) -> dict:
    """Send an Email-type conversation message to an existing GHL contact."""
    payload = {
        "type": "Email",
        "contactId": contact_id,
        "subject": subject,
        "html": html,
    }
    r = requests.post(f"{BASE_URL}/conversations/messages", headers=_headers(),
                      json=payload, timeout=30)
    if not r.ok:
        raise GHLError(f"send_email failed for contact {contact_id}", r)
    return r.json()


def send_digest_email(to_email: str, subject: str, html: str, name: str | None = None) -> dict:
    """High-level: upsert the recipient as a contact, then send them the digest."""
    contact_id = upsert_contact(to_email, name=name)
    return send_email(contact_id, subject, html)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Send a one-off test email via GHL.")
    ap.add_argument("--to", required=True)
    ap.add_argument("--subject", default="Wholesaling engine — test email")
    ap.add_argument("--body", default="<p>This is a test email from the wholesaling engine's GHL client.</p>")
    args = ap.parse_args()
    result = send_digest_email(args.to, args.subject, args.body)
    print("sent:", result)
