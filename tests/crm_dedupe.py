"""The dedupe rule from copilot/skills/crm-import-file/references/dedupe.md.

Test-only: the skill tells the agent the rule in prose, this file proves the
rule on fixtures. It ships nothing.
"""
import re

SUFFIXES = {"inc", "llc", "co"}
USPS = {"street": "st", "avenue": "ave", "road": "rd", "boulevard": "blvd",
        "drive": "dr", "lane": "ln", "court": "ct", "suite": "ste",
        "north": "n", "south": "s", "east": "e", "west": "w"}

# CRM-export headers, matched case-insensitively. Same table as dedupe.md.
CRM_HEADERS = {
    "name": ("Company name", "Name"),
    "domain": ("Company domain name", "Website"),
    "street": ("Street address", "BillingStreet"),
    "zip": ("Postal code", "BillingPostalCode"),
}
SHARED_HOSTS = ("facebook.com", "instagram.com", "yelp.com", "linktr.ee", "google.com",
                "sites.google.com", "business.site", "wixsite.com", "squarespace.com",
                "godaddysites.com", "square.site")


def is_shared_host(domain: str) -> bool:
    return any(domain == h or domain.endswith("." + h) for h in SHARED_HOSTS)


def normalize_name(s: str) -> str:
    s = re.sub(r"['’]", "", s.lower())
    words = re.sub(r"[^a-z0-9 ]", " ", s).split()
    return " ".join(w for w in words if w not in SUFFIXES)


def normalize_domain(s: str) -> str:
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", s.strip().lower())
    s = re.split(r"[/?#]", s, maxsplit=1)[0]
    return s.removeprefix("www.")


def normalize_address(street: str, zip_code: str) -> str:
    words = re.sub(r"[^a-z0-9 ]", " ", street.lower()).split()
    street = " ".join(USPS.get(w, w) for w in words)
    zip5 = re.sub(r"\D", "", zip_code)[:5]
    return f"{street} {zip5}" if street and zip5 else ""


def _get(row: dict, *keys: str) -> str:
    low = {k.lower(): v for k, v in row.items()}
    return next((low[k.lower()] for k in keys if low.get(k.lower())), "")


def _keys(row: dict):
    """(domain, name, address) keys of a VOYGR row or a HubSpot/Salesforce export row."""
    h = CRM_HEADERS
    return (normalize_domain(_get(row, "website", *h["domain"])),
            normalize_name(_get(row, "name", *h["name"])),
            normalize_address(_get(row, "address", *h["street"]), _get(row, "zip", *h["zip"])))


def find_duplicates(voygr_rows: list[dict], crm_rows: list[dict]) -> list[int]:
    crm = [_keys(r) for r in crm_rows]
    domains = {d for d, _, _ in crm if d and not is_shared_host(d)}
    places = {(n, a) for _, n, a in crm if n and a}
    out = []
    for i, row in enumerate(voygr_rows):
        d, n, a = _keys(row)
        if (d and not is_shared_host(d) and d in domains) or (n and a and (n, a) in places):
            out.append(i)
    return out
