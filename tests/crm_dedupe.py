"""The dedupe rule from copilot/skills/crm-import-file/references/dedupe.md.

Test-only: the skill tells the agent the rule in prose, this file proves the
rule on fixtures. It ships nothing.
"""
import re

SUFFIXES = {"inc", "llc", "co"}
USPS = {"street": "st", "avenue": "ave", "road": "rd", "boulevard": "blvd",
        "drive": "dr", "lane": "ln", "court": "ct", "suite": "ste",
        "north": "n", "south": "s", "east": "e", "west": "w"}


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
    return next((row[k] for k in keys if row.get(k)), "")


def _keys(row: dict):
    """(domain, name, address) keys of a VOYGR row or a HubSpot/Salesforce export row."""
    return (normalize_domain(_get(row, "website", "Company domain name", "Website")),
            normalize_name(_get(row, "name", "Company name", "Account Name")),
            normalize_address(_get(row, "address", "Street address", "Billing Street"),
                              _get(row, "zip", "Postal code", "Billing Zip/Postal Code")))


def find_duplicates(voygr_rows: list[dict], crm_rows: list[dict]) -> list[int]:
    crm = [_keys(r) for r in crm_rows]
    domains = {d for d, _, _ in crm if d}
    places = {(n, a) for _, n, a in crm if n and a}
    out = []
    for i, row in enumerate(voygr_rows):
        d, n, a = _keys(row)
        if (d and d in domains) or (n and a and (n, a) in places):
            out.append(i)
    return out
