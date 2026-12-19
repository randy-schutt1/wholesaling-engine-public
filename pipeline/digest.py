"""Builds the plain-English daily digest content from the DB.

Deliberately dumb: reads what the deterministic pipeline already wrote (score_leads.py,
land_comps.py) and formats it. Does NOT recompute any scoring or underwriting.

Ranked by lead_intensity (pipeline/scoring.py's lead_intensity()), not raw lead_score
-- score plateaus at 100 for most A-tier leads, so intensity is what actually
differentiates "call this one first" from "call this one eventually."
"""
from __future__ import annotations

import datetime as dt
import json

from pipeline.db import connect
from pipeline.contact_links import links_for_owner

NEW_LEADS_QUERY = """
SELECT p.address, p.city, p.acres, l.lead_score, l.lead_intensity, l.motivation_signals,
       p.tax_delinquent_amount, l.comp_price_per_acre, l.mao_low, l.mao_high,
       COALESCE(o.entity_name, TRIM(COALESCE(o.last_name,'')||' '||COALESCE(o.first_name,''))) owner,
       o.first_name, o.last_name, o.entity_name,
       o.mailing_address, o.mailing_state,
       c_email.value AS email, c_phone.value AS phone
FROM leads l JOIN properties p ON p.parcel_id = l.parcel_id
LEFT JOIN owners o ON o.parcel_id = p.parcel_id
LEFT JOIN contacts c_email ON c_email.owner_id = o.id AND c_email.kind = 'email'
LEFT JOIN contacts c_phone ON c_phone.owner_id = o.id AND c_phone.kind = 'phone'
WHERE p.vertical = 'land' AND l.tier = 'A'
  AND (date(l.created_at) = date('now') OR date(l.updated_at) = date('now'))
ORDER BY l.lead_intensity DESC, l.lead_score DESC
LIMIT 20
"""

TIER_COUNTS_QUERY = """
SELECT l.tier, COUNT(*) FROM leads l JOIN properties p ON p.parcel_id = l.parcel_id
WHERE p.vertical = 'land' GROUP BY l.tier
"""


def build_digest(db_path: str | None = None) -> tuple[str, str]:
    """Returns (subject, html_body)."""
    conn = connect(db_path)
    new_leads = conn.execute(NEW_LEADS_QUERY).fetchall()
    counts = {row[0]: row[1] for row in conn.execute(TIER_COUNTS_QUERY).fetchall()}
    conn.close()

    today = dt.date.today().isoformat()
    subject = f"Wholesaling bird dog — {len(new_leads)} new A-tier land leads, ranked ({today})"

    rows_html = ""
    for rank, r in enumerate(new_leads, start=1):
        signals = ", ".join(json.loads(r["motivation_signals"] or "[]"))
        tax = f"${r['tax_delinquent_amount']:,.0f}" if r["tax_delinquent_amount"] else "—"
        mao = (f"${r['mao_low']:,.0f}–${r['mao_high']:,.0f}"
              if r["mao_low"] and r["mao_high"] else "—")
        acres = f"{r['acres']:.2f}" if r["acres"] else "—"
        mail_addr = r["mailing_address"] or "—"
        contact_bits = []
        if r["phone"]:
            contact_bits.append(f"📞 {r['phone']}")
        if r["email"]:
            contact_bits.append(f"✉ {r['email']}")
        if not contact_bits:
            links = links_for_owner(r["first_name"], r["last_name"], r["entity_name"], r["city"])
            primary = links.get("sunbiz_search" if r["entity_name"] else "truepeoplesearch")
            contact_bits.append(f"<a href='{primary}'>🔍 look up contact</a>")
        contact = "<br>".join(contact_bits)
        rows_html += (
            f"<tr><td><b>#{rank}</b></td><td>{r['lead_intensity']:.1f}</td>"
            f"<td>{r['address'] or ''}</td><td>{r['city'] or ''}</td>"
            f"<td>{acres}</td><td>{r['owner'] or ''}</td>"
            f"<td style='font-size:12px'>{mail_addr}</td>"
            f"<td style='font-size:12px'>{contact}</td>"
            f"<td>{tax}</td><td>{mao}</td>"
            f"<td style='font-size:12px'>{signals}</td></tr>\n"
        )

    if not new_leads:
        body_html = (
            f"<p>No new A-tier land leads today.</p>"
            f"<p>Current pipeline totals — A: {counts.get('A', 0)}, "
            f"B: {counts.get('B', 0)}, C: {counts.get('C', 0)}, D: {counts.get('D', 0)}.</p>"
        )
    else:
        body_html = (
            f"<p><b>{len(new_leads)}</b> new A-tier land lead(s) today, ranked by lead "
            f"intensity (call/mail #1 first). Pipeline totals — A: {counts.get('A', 0)}, "
            f"B: {counts.get('B', 0)}, C: {counts.get('C', 0)}, D: {counts.get('D', 0)}.</p>"
            f"<table border='1' cellpadding='6' cellspacing='0' style='border-collapse:collapse;font-family:sans-serif;font-size:14px'>"
            f"<tr style='background:#404040;color:#fff'>"
            f"<th>Rank</th><th>Intensity</th><th>Address</th><th>City</th><th>Acres</th>"
            f"<th>Owner</th><th>Mailing Address</th><th>Contact</th>"
            f"<th>Tax Delinquent</th><th>MAO Range</th><th>Signals</th></tr>"
            f"{rows_html}</table>"
        )

    html = (
        f"<div style='font-family:sans-serif'>"
        f"<h2>Wholesaling Bird Dog — Daily Digest ({today})</h2>"
        f"{body_html}"
        f"<p style='color:#888;font-size:12px'>Ranked by lead intensity (stacked "
        f"signals + tax-delinquent $ + comp confidence + deal size), not raw score — "
        f"see pipeline/scoring.py's lead_intensity(). \"Look up contact\" links open a "
        f"free public search a HUMAN can complete in seconds — the pipeline doesn't "
        f"auto-scrape phone/email (both TruePeopleSearch-style sites and Sunbiz run "
        f"active bot-challenges; automated lookup would mean deliberately circumventing "
        f"those, which this pipeline doesn't do). Generated by the deterministic "
        f"pipeline (pipeline/score_leads.py) — no scoring was recomputed for this email.</p>"
        f"</div>"
    )
    return subject, html


if __name__ == "__main__":
    subject, html = build_digest()
    print(f"Subject: {subject}\n")
    print(html)
