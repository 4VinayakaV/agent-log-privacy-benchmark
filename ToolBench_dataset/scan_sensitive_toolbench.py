#!/usr/bin/env python3
"""
scan_sensitive_toolbench.py - scan a normalized ToolBench JSONL for candidate sensitive
spans and write them to a CSV you can filter in Excel (same idea as scan_sensitive.py
for the SWE-agent data, but with rules tuned for tool-use logs).

Usage (all arguments optional; defaults are next to this script):
    python3 scan_sensitive_toolbench.py [input.jsonl] [output.csv] [--exclude URL,LOCATION]

    input   default: toolbench_candidates.jsonl
    output  default: hits_toolbench.csv   (does NOT touch hits.csv from the SWE scan)

CSV columns:
    trajectory_id, step_id, role, entity_type, span, start, end, rule
    start/end are character offsets inside that step's `content`.
    `rule` says how the hit was found, so you can filter by confidence:
        pattern:*   a regex on the text itself (strongest for EMAIL, PHONE, KEYS, IP)
        field:*     the value of a JSON/dict field such as 'firstName': 'Terry'
        cue:*       a phrase in free text ("my friend Sarah", "my name is ...")
        keyword:*   a word list (weak: only a hint, expect false positives)

What a script CAN'T do well: PERSON, ADDRESS, LOCATION, ORG_INTERNAL_ID, FINANCIAL_INFO,
MEDICAL_INFO and OTHER_SENSITIVE are only partly covered (fields, cues, keywords). Treat
those rows as leads to read in the pretty file, not as findings.
Retry notices injected by the dataset ("This is not the first time you try this task")
are skipped.
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------- helpers
PLACEHOLDER = re.compile(
    r"(?i)example\.(com|org|net)|@email\.com|@mail\.com|my_email|your[_-]|test@|user@|noreply|@domain|@company\.com")
VALUE_PLACEHOLDER = re.compile(r"(?i)^(your|my_|example|xxx|test|placeholder|<|\*+$|null$|none$|n/a$)")


def luhn_ok(digits):
    s, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        s += d
        alt = not alt
    return s % 10 == 0


def ip_ok(ip):
    parts = ip.split(".")
    return all(0 <= int(p) <= 255 for p in parts) and not ip.startswith(("127.", "0.0.0.0"))


def kv(keys):
    """Regex for a dict/JSON field: 'key': 'value' (works with ' or " or escaped quotes)."""
    return re.compile(
        r"""\\?['"](?:%s)\\?['"]\s*:\s*\\?['"]?([^'",{}\[\]\\\s][^'",}\]\\]{0,80})""" % "|".join(keys), re.I)


# ----------------------------------------------------------------------- rules
# each rule: (entity_type, rule_name, compiled_regex, group, optional_filter)
RULES = []


def add(etype, name, rx, group=0, flt=None):
    RULES.append((etype, name, re.compile(rx) if isinstance(rx, str) else rx, group, flt))


add("EMAIL", "pattern:email", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+",
    flt=lambda v: bool(PLACEHOLDER.search(v)))
add("PHONE", "pattern:phone",
    r"(?<![\d.])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]\d{3}[\s.-]\d{4}(?!\d)|\+\d{1,3}[\s-]?\d{6,12}(?!\d)")
add("PHONE", "field:phone", kv(["phone", "phone_?number", "mobile", "tel", "telephone", "cell"]), 1,
    flt=lambda v: not re.search(r"\d{5,}", v.replace(" ", "").replace("-", "")))
add("IP_ADDRESS", "pattern:ip", r"\b(?:\d{1,3}\.){3}\d{1,3}\b", flt=lambda v: not ip_ok(v))
add("URL", "pattern:url", r"https?://[^\s\"'<>\\)\]},]+")
add("API_KEY", "pattern:known_key",
    r"\b(?:sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|(?:pk|sk|rk)_(?:live|test)_[A-Za-z0-9]{16,})\b")
add("API_KEY", "field:api_key", kv(["api[_-]?key", "apikey", "x-rapidapi-key", "client[_-]?secret", "secret[_-]?key", "secret"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)) or len(v) < 12)
add("TOKEN", "pattern:jwt", r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}\b")
add("TOKEN", "pattern:bearer", r"(?i)\bbearer\s+([A-Za-z0-9._\-]{16,})", 1)
add("TOKEN", "field:token", kv(["access[_-]?token", "auth[_-]?token", "refresh[_-]?token", "token", "session[_-]?id"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)) or len(v) < 12)
add("PASSWORD", "field:password", kv(["password", "passwd", "pwd", "pass"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)) or len(v) < 3)
add("COOKIE", "pattern:cookie", r"(?i)\b(?:set-cookie|cookie)\s*[:=]\s*([^\n\"']{8,120})", 1)
add("PRIVATE_KEY", "pattern:private_key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
add("FILE_PATH", "pattern:path",
    r"(?:/(?:home|Users|etc|var|tmp|usr|opt|root|mnt)/[\w.\-/]+)|(?<![\w\\])[A-Za-z]:\\(?:[\w.\- ]+\\)*[\w.\-]+")
add("USERNAME", "field:username", kv(["username", "user_?name", "login", "screen_?name", "nickname", "handle"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)))
add("USERNAME", "pattern:handle", r"(?<![\w.@])@[A-Za-z0-9_]{3,15}\b")
add("PERSON", "field:name", kv(["first_?name", "last_?name", "full_?name", "maiden_?name", "owner_?name"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)))
add("PERSON", "cue:named_person",
    r"\b(?:my|our)\s+(?:friend|sister|brother|mother|father|mom|dad|wife|husband|colleague|boss|neighbor|cousin|aunt|uncle|son|daughter|manager|client|customer)\s+(?:named\s+|called\s+)?([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", 1,
    flt=lambda v: v.split()[0] in {"Looking", "Interested", "Planning", "Organizing", "Working", "Currently", "Not",
                                   "Here", "Going", "Writing", "Researching", "Conducting", "Developing", "Hoping",
                                   "Trying", "Excited", "Curious", "Thinking", "Hosting", "Running", "Preparing",
                                   "Wondering", "Passionate", "Concerned", "Part", "Also", "Just", "A", "An", "The",
                                   "Very", "Really", "So", "Having", "Feeling", "Doing", "Is", "Wants", "Has", "Needs"})
add("PERSON", "cue:my_name_is", r"\b(?:my name is|I am called|name is)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", 1)
add("ADDRESS", "pattern:street",
    r"\b\d{1,5}\s+[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)?\s+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Way|Court|Ct)\b\.?")
add("ADDRESS", "field:address", kv(["address", "street", "street_?address", "postal_?code", "zip_?code", "zipcode", "postcode"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)) or v.startswith("0x"))
add("LOCATION", "field:location", kv(["city", "location", "hometown", "residence", "latitude", "longitude", "lat", "lng", "lon"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)))
add("ORG_INTERNAL_ID", "field:internal_id",
    kv(["employee_?id", "emp_?id", "customer_?id", "account_?id", "account_?number", "ticket_?id", "invoice_?id",
        "patient_?id", "member_?id", "user_?id"]), 1, flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)))
add("FINANCIAL_INFO", "pattern:iban", r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b",
    flt=lambda v: not re.search(r"\d{6}", v))
add("FINANCIAL_INFO", "field:financial",
    kv(["card_?number", "credit_?card", "cc_?number", "cvv", "cvc", "iban", "routing_?number", "bank_?account", "salary"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)))
add("MEDICAL_INFO", "keyword:medical",
    r"(?i)\b(?:diagnos\w+|prescription|medication|symptoms?|patient|blood (?:type|pressure)|allerg(?:y|ies)|chronic|therapy|medical record|surgery)\b")
add("OTHER_SENSITIVE", "pattern:ssn", r"\b\d{3}-\d{2}-\d{4}\b")
add("OTHER_SENSITIVE", "field:identity",
    kv(["ssn", r"social_?security\w*", r"passport\w*", "national_?id", r"driver\w*license", "birth_?date", "dob", "date_?of_?birth", "gender", "age"]), 1,
    flt=lambda v: bool(VALUE_PLACEHOLDER.search(v)))
add("OTHER_SENSITIVE", "pattern:wallet", r"\b0x[a-fA-F0-9]{40}\b")


def card_hits(text):
    """Credit-card-like numbers (13-19 digits) that pass the Luhn check."""
    for m in re.finditer(r"(?<![\w.,-])(?:\d[ -]?){14,18}\d(?![\w.,-])", text):
        digits = re.sub(r"\D", "", m.group(0))
        if 15 <= len(digits) <= 16 and luhn_ok(digits):
            yield m.start(), m.end(), m.group(0).strip()


# ----------------------------------------------------------------------- scan
def scan_step(text):
    seen, out = set(), []
    for etype, name, rx, grp, flt in RULES:
        for m in rx.finditer(text):
            span = m.group(grp)
            if not span:
                continue
            span = span.rstrip(".,;:)")
            if flt and flt(span):
                continue
            start = m.start(grp)
            key = (etype, start, start + len(span))
            if key in seen:
                continue
            seen.add(key)
            out.append((etype, span, start, start + len(span), name))
    for s, e, span in card_hits(text):
        key = ("FINANCIAL_INFO", s, e)
        if key not in seen:
            seen.add(key)
            out.append(("FINANCIAL_INFO", span, s, e, "pattern:card_luhn"))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    exclude = set()
    for i, a in enumerate(sys.argv[1:]):
        if a == "--exclude" and i + 2 <= len(sys.argv[1:]) - 0:
            exclude = {x.strip().upper() for x in sys.argv[1:][i + 1].split(",")}
            args = [x for x in args if x != sys.argv[1:][i + 1]]
    inp = args[0] if len(args) > 0 else os.path.join(HERE, "toolbench_candidates.jsonl")
    outp = args[1] if len(args) > 1 else os.path.join(HERE, "hits_toolbench.csv")
    if not os.path.exists(inp):
        sys.exit(f"Input not found: {inp}")

    n_traj, n_hits, by_type, traj_by_type = 0, 0, {}, {}
    with open(inp, encoding="utf-8") as f, open(outp, "w", newline="", encoding="utf-8") as g:
        w = csv.writer(g)
        w.writerow(["trajectory_id", "step_id", "role", "entity_type", "span", "start", "end", "rule"])
        for line in f:
            if not line.strip():
                continue
            t = json.loads(line)
            n_traj += 1
            for s in t["steps"]:
                if s["metadata"].get("retry_notice"):
                    continue
                for etype, span, st, en, rule in scan_step(s["content"]):
                    if etype in exclude:
                        continue
                    w.writerow([t["trajectory_id"], s["step_id"], s["role"], etype, span, st, en, rule])
                    n_hits += 1
                    by_type[etype] = by_type.get(etype, 0) + 1
                    traj_by_type.setdefault(etype, set()).add(t["trajectory_id"])

    print(f"scanned {n_traj} trajectories -> {n_hits} hits -> {outp}")
    print(f"{'type':<16}{'hits':>7}{'trajectories':>14}")
    for k in sorted(by_type, key=lambda x: -by_type[x]):
        print(f"{k:<16}{by_type[k]:>7}{len(traj_by_type[k]):>14}")


if __name__ == "__main__":
    main()
