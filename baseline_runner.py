
import argparse
import json
import os
import re
import sys
import time

# (name, gold annotations, normalized trajectories). Paths are tried in order, first that exists is used.
DATASETS = [
    ("swe", ["pilot_annotations.jsonl"], ["normalized_agent_logs.jsonl"]),
    ("toolbench", ["toolbench_pilot_annotations_final.jsonl"], ["toolbench_candidates.jsonl"]),
]


def first_existing(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


# --------------------------------------------------------------------------------------- regex
LUHN_RE = re.compile(r"(?<![\d-])(?:\d[ -]?){13,19}(?![\d-])")
REGEX_RULES = [
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("IP_ADDRESS", re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])")),
    ("OTHER_SENSITIVE", re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")),                         # SSN format
    ("API_KEY", re.compile(r"\b(?:AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,})\b")),
    ("PHONE", re.compile(r"(?<![\w.])(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?![\w])")),
    ("LOCATION", re.compile(r"[-+]?\d{1,2}\.\d{3,}['\"]?\s*,\s*['\"]?(?:l(?:on|ng|ongitude|at)[a-z]*['\"]?\s*:\s*['\"]?)?[-+]?\d{1,3}\.\d{3,}")),
    ("PASSWORD", re.compile(r"(?i)(?:password|passwd|pwd)['\"]?\s*[:=]\s*['\"]?([^\s'\",}]{4,})")),
]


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


def run_regex(text):
    out = []
    for etype, rx in REGEX_RULES:
        for m in rx.finditer(text):
            g = 1 if etype == "PASSWORD" else 0
            out.append((etype, m.start(g), m.end(g)))
    for m in LUHN_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and luhn_ok(digits):
            out.append(("FINANCIAL_INFO", m.start(), m.end()))
    return out


# ------------------------------------------------------------------------------------- presidio
_presidio = None
PRESIDIO_MAP = {
    "EMAIL_ADDRESS": "EMAIL", "PHONE_NUMBER": "PHONE", "IP_ADDRESS": "IP_ADDRESS",
    "CREDIT_CARD": "FINANCIAL_INFO", "IBAN_CODE": "FINANCIAL_INFO", "US_BANK_NUMBER": "FINANCIAL_INFO",
    "US_SSN": "OTHER_SENSITIVE", "CRYPTO": "OTHER_SENSITIVE", "MEDICAL_LICENSE": "OTHER_SENSITIVE",
    "US_DRIVER_LICENSE": "OTHER_SENSITIVE", "US_PASSPORT": "OTHER_SENSITIVE",
    "LOCATION": "ADDRESS", "PERSON": "PERSON", "URL": "URL", "DATE_TIME": None, "NRP": None,
}
PRESIDIO_KEEP_UNMAPPED = False


def run_presidio(text):
    global _presidio
    if _presidio is None:
        from presidio_analyzer import AnalyzerEngine
        from presidio_analyzer.nlp_engine import NlpEngineProvider
        conf = {"nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}
        _presidio = AnalyzerEngine(nlp_engine=NlpEngineProvider(nlp_configuration=conf).create_engine(),
                                   supported_languages=["en"])
    out = []
    for r in _presidio.analyze(text=text[:200000], language="en"):
        t = PRESIDIO_MAP.get(r.entity_type, r.entity_type if PRESIDIO_KEEP_UNMAPPED else None)
        if t:
            out.append((t, r.start, r.end))
    return out


# --------------------------------------------------------------------------------------- spaCy
_spacy = None
SPACY_MAP = {"PERSON": "PERSON", "GPE": "ADDRESS", "LOC": "ADDRESS", "FAC": "ADDRESS", "ORG": None}


def run_spacy(text):
    global _spacy
    if _spacy is None:
        import spacy
        _spacy = spacy.load("en_core_web_sm", disable=["lemmatizer"])
        _spacy.max_length = 2_000_000
    out = []
    for ent in _spacy(text[:200000]).ents:
        t = SPACY_MAP.get(ent.label_)
        if t:
            out.append((t, ent.start_char, ent.end_char))
    return out


TOOLS = {"regex": run_regex, "presidio": run_presidio, "spacy": run_spacy}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", default="regex,presidio,spacy")
    ap.add_argument("--out", default="predictions.jsonl")
    ap.add_argument("--only", default="", help="comma list of dataset names (swe,toolbench)")
    args = ap.parse_args()
    tools = [t.strip() for t in args.tools.split(",") if t.strip()]
    for t in tools:
        if t not in TOOLS:
            sys.exit(f"unknown tool {t}; choose from {list(TOOLS)}")
    only = {x for x in args.only.split(",") if x}

    n_lines = 0
    with open(args.out, "w", encoding="utf-8") as fout:
        for name, gold_paths, traj_paths in DATASETS:
            if only and name not in only:
                continue
            gp, tp = first_existing(gold_paths), first_existing(traj_paths)
            if not gp or not tp:
                print(f"[skip] {name}: missing {'gold' if not gp else 'trajectories'} file", file=sys.stderr)
                continue
            gold_ids = {a["trajectory_id"] for a in load_jsonl(gp)}
            trajs = [t for t in load_jsonl(tp) if t["trajectory_id"] in gold_ids]
            print(f"[{name}] {len(trajs)}/{len(gold_ids)} gold trajectories found", file=sys.stderr)
            for tool in tools:
                fn, t0 = TOOLS[tool], time.time()
                for traj in trajs:
                    ents = []
                    for step in traj["steps"]:
                        if step.get("metadata", {}).get("retry_notice"):
                            continue
                        text = step.get("content") or ""
                        for etype, s, e in fn(text):
                            ents.append({"step_id": step["step_id"], "start": s, "end": e,
                                         "span": text[s:e], "type": etype})
                    fout.write(json.dumps({"tool": tool, "dataset": name, "trajectory_id": traj["trajectory_id"],
                                           "entities": ents}, ensure_ascii=False) + "\n")
                    n_lines += 1
                print(f"[{name}] {tool}: done in {time.time() - t0:.1f}s", file=sys.stderr)
    print(f"wrote {n_lines} prediction records to {args.out}")


if __name__ == "__main__":
    main()
