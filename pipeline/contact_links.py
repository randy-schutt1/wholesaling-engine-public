"""Generates one-click research links for HUMAN contact verification.

Why links, not automated lookups: verified live in this build that the two obvious
free automation targets are both behind deliberate anti-bot controls, not just
JS/complexity --
  - eCaseView (PBC court records): reCAPTCHA challenge after guest login.
  - Sunbiz (FL corporate registry): active Cloudflare bot-challenge on the search app
    (`cf-mitigated: challenge` header, confirmed via a live probe).
People-search sites (TruePeopleSearch etc.) are also Cloudflare-walled per
data-sources/palm-beach-county.md's earlier research. Defeating any of these --
even with a headless browser -- crosses from "scraping a public site" into
"circumventing a control the site owner deliberately built to stop exactly this,"
which this pipeline does not do.

A HUMAN clicking these same URLs in their own browser hits no obstacle at all --
challenge systems exist specifically to distinguish humans from bots. So: generate
the links, let a person do the 10-second verification on the leads that matter
(top-ranked A-tier), never automate the click. This is also the correct legal
posture independent of the technical blocker -- STRATEGY.md's mail-first design
already avoids texting/calling unverified scraped numbers (FTSA risk); a human who
looks a name up and decides to text/call is exercising judgment an automated
pipeline shouldn't.
"""
from __future__ import annotations

import re
from urllib.parse import quote

# County-data artifacts appended to first_name by upstream parsing -- not part of
# the real name, so must be stripped before building a search query or the search
# would look for "Henry F EST Green" instead of "Henry F Green".
_NAME_NOISE_RE = re.compile(r"\s*(&|EST\.?)\s*$", re.I)


def _clean_name_part(s: str | None) -> str:
    s = (s or "").strip()
    # Strip repeatedly in case of e.g. "JOHN & EST" (both markers stacked).
    prev = None
    while prev != s:
        prev = s
        s = _NAME_NOISE_RE.sub("", s).strip()
    return s


def _q(s: str | None) -> str:
    return quote((s or "").strip())


def individual_links(first_name: str | None, last_name: str | None, city: str | None) -> dict:
    """Search links for an individual owner. `first_name`/`last_name` are as parsed
    by the scrapers (PBC's LASTNAME FIRSTNAME convention) -- may carry a trailing
    '&' (joint owner) or 'EST' (estate) marker, stripped here since those aren't
    part of the real name and would hurt search-site match quality."""
    full = f"{_clean_name_part(first_name)} {_clean_name_part(last_name)}".strip()
    city_fl = f"{city}, FL" if city else "FL"
    google_query = f'"{full}" "{city or ""}" FL'
    return {
        "truepeoplesearch": f"https://www.truepeoplesearch.com/results?name={_q(full)}&citystatezip={_q(city_fl)}",
        "fastpeoplesearch": f"https://www.fastpeoplesearch.com/name/{_q(full.replace(' ', '-'))}_{_q((city or '').replace(' ', '-'))}-fl",
        "google": f"https://www.google.com/search?q={_q(google_query)}",
    }


def entity_links(entity_name: str | None) -> dict:
    """Search links for an LLC/corp/church owner. Sunbiz's search app itself is
    Cloudflare-challenge-gated (see module docstring), so this points to the search
    LANDING page (a human types the name in) rather than guessing query-string
    params for a site we can't verify live -- a wrong guessed param would silently
    produce a broken/misleading link, worse than an honest manual-search starting
    point."""
    google_query = f'"{entity_name or ""}" Florida Sunbiz'
    return {
        "sunbiz_search": "https://search.sunbiz.org/Inquiry/CorporationSearch/ByName",
        "google": f"https://www.google.com/search?q={_q(google_query)}",
    }


def links_for_owner(first_name: str | None, last_name: str | None,
                    entity_name: str | None, city: str | None) -> dict:
    """Dispatches to individual_links() or entity_links() based on which owner
    fields are populated."""
    if entity_name:
        return entity_links(entity_name)
    return individual_links(first_name, last_name, city)
