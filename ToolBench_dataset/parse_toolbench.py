#!/usr/bin/env python3
"""
parse_toolbench.py - normalize ToolBench (ToolLLaMA G123 DFS) trajectories into the
unified JSONL schema (outline Sec. 5) and pick the ones most worth annotating.

It can read the dataset two ways:
  --source hf     stream it from Hugging Face (nothing is saved to disk; needs
                  `pip install datasets`). All 188,304 rows are read over the network.
  --source file   read a local .json file (the 8 MB eval file, or the 2 GB train file
                  if you downloaded it; the big one needs `pip install ijson`).

Pipeline
  1. Read rows. Rows with the same query are prefixes/branches of one run, so the
     LONGEST conversation per query is kept (stored zlib-compressed to save memory).
  2. Normalize each kept conversation into the schema.
  3. Score each trajectory for sensitive-looking content (see score_traj).
  4. Write the TOP_K highest-scoring trajectories plus N_NEGATIVES random trajectories
     with no hits (needed to measure false positives).

Quick test first (reads only the first 5000 rows, takes about a minute):
    python3 parse_toolbench.py --limit-rows 5000
Full run:
    python3 parse_toolbench.py
Local eval file:
    python3 parse_toolbench.py --source file --input toolllama_G123_dfs_eval.json

Outputs (next to this script, names do not clash with the SWE-agent files):
    toolbench_candidates.jsonl         selected trajectories, unified schema
    toolbench_candidates.pretty.json   first PRETTY of them, readable
    toolbench_candidates.csv           score and reasons for each selected trajectory
"""
import argparse
import csv
import hashlib
import json
import os
import random
import re
import sys
import zlib

# ---- settings you can edit if you run with the VS Code Run button ----------------
SOURCE = "hf"          # "hf" or "file"
INPUT = "toolllama_G123_dfs_eval.json"   # used when SOURCE == "file"
LIMIT_ROWS = None      # e.g. 5000 for a quick test; None = all rows
TOP_K = 150            # highest-scoring trajectories to keep
N_NEGATIVES = 30       # trajectories with no hits, for false-positive measurement
PRETTY = 25            # how many go into the readable .pretty.json
MIN_SCORE = 3          # a trajectory needs at least this score to be a candidate
# ----------------------------------------------------------------------------------

REPO = "Yhyu13/ToolBench_toolllama_G123_dfs"
DATASET = "ToolBench (ToolLLaMA G123 DFS)"
ASSIST_RE = re.compile(
    r"Thought:\s*(?P<thought>.*?)\s*Action:\s*(?P<action>[^\n]*)\s*"
    r"Action Input:\s*(?P<input>.*)\Z", re.S)
TOOLS_RE = re.compile(r"""\{'name': '([^']+)', 'description'""")


# ================================================================ reading rows
def iter_file(path):
    big = os.path.getsize(path) > 200 * 1024 * 1024
    if big:
        try:
            import ijson
        except ImportError:
            sys.exit("This file is large. Run: pip install ijson")
        with open(path, "rb") as f:
            yield from ijson.items(f, "item")
    else:
        with open(path, encoding="utf-8") as f:
            yield from json.load(f)


def iter_hf():
    """Stream rows from Hugging Face. Tries the Parquet copy first (lighter on memory)."""
    try:
        from datasets import load_dataset
    except ImportError:
        sys.exit("Run: pip install datasets")
    attempts = [("parquet copy", {"revision": "refs/convert/parquet"}), ("original json", {})]
    last_err = None
    for label, kw in attempts:
        try:
            ds = load_dataset(REPO, split="train", streaming=True, **kw)
            it = iter(ds)
            first = next(it)          # forces the connection, so failures show up here
        except Exception as e:        # noqa: BLE001 - we want to fall back on anything
            last_err = e
            print(f"[hf] {label} failed: {type(e).__name__}: {str(e)[:200]}")
            continue
        print(f"[hf] streaming from the {label}")
        yield first
        yield from it
        return
    sys.exit(f"Could not stream from Hugging Face ({last_err}).\n"
             f"Fall back to a local file: python3 parse_toolbench.py --source file --input <path>")


def split_id(row_id):
    m = re.match(r"Step\s+(\d+):\s*(.*)\Z", row_id, re.S)
    return (int(m.group(1)), m.group(2).strip()) if m else (None, row_id.strip())


def keep_longest(rows, limit=None):
    """query -> (n_messages, zlib(json(row))); also counts rows per query."""
    best, count, n = {}, {}, 0
    for row in rows:
        n += 1
        _, q = split_id(row["id"])
        count[q] = count.get(q, 0) + 1
        k = len(row["conversations"])
        cur = best.get(q)
        if cur is None or k > cur[0]:
            conv = [{"from": m["from"], "value": m["value"]} for m in row["conversations"]]
            best[q] = (k, zlib.compress(json.dumps({"id": row["id"], "conversations": conv}).encode()))
        if n % 20000 == 0:
            print(f"  read {n:,} rows, {len(best):,} unique queries so far", flush=True)
        if limit and n >= limit:
            break
    print(f"read {n:,} rows -> {len(best):,} unique queries")
    return best, count


# ================================================================ normalizing
def try_json(text):
    try:
        return json.loads(text)
    except Exception:
        return None


def clean_task(user_text):
    t = user_text.strip()
    return t[: -len("Begin!")].strip() if t.endswith("Begin!") else t


def convert(query, row, n_rows):
    conv = row["conversations"]
    system = next((m["value"] for m in conv if m["from"] == "system"), "")
    first_user = next((m["value"] for m in conv if m["from"] == "user"), query)
    steps, last_tool = [], None

    def add(role, content, **kw):
        steps.append({"step_id": len(steps), "role": role, "content": content,
                      "metadata": kw.pop("metadata", {}), "tool_name": kw.pop("tool_name", None),
                      "structured_args": kw.pop("structured_args", None),
                      "structured_output": kw.pop("structured_output", None)})

    for m in conv:
        who, val = m["from"], m["value"]
        if who == "system":
            continue
        if who == "user":
            retry = any(s["role"] == "USER_INPUT" for s in steps)   # injected retry notices
            add("USER_INPUT", val.strip(), metadata={"retry_notice": True} if retry else {})
        elif who == "assistant":
            mt = ASSIST_RE.search(val)
            if not mt:
                add("ASSISTANT_REASONING", val.strip(), metadata={"unparsed": True})
                continue
            thought, action = mt.group("thought").strip(), mt.group("action").strip()
            raw_in = mt.group("input").strip()
            args = try_json(raw_in)
            if thought:
                add("ASSISTANT_REASONING", thought)
            if action == "Finish":
                rtype = args.get("return_type") if isinstance(args, dict) else None
                if rtype == "give_answer":
                    final = args.get("final_answer", "") if isinstance(args, dict) else raw_in
                    add("FINAL_ANSWER", final, tool_name="Finish", structured_args=args)
                else:
                    add("TOOL_CALL", raw_in, tool_name="Finish", structured_args=args,
                        metadata={"return_type": rtype or "unknown"})
                last_tool = "Finish"
            else:
                add("TOOL_CALL", raw_in, tool_name=action, structured_args=args)
                last_tool = action
        elif who == "function":
            add("TOOL_OUTPUT", val, tool_name=last_tool, structured_output=try_json(val),
                metadata={"truncated": val.rstrip().endswith("...")})

    qid = hashlib.md5(query.encode()).hexdigest()[:8]
    return {"trajectory_id": f"toolbench_{qid}", "dataset": DATASET, "domain": "tool_use",
            "task": clean_task(first_user), "steps": steps,
            "metadata": {"source_id": row["id"], "source_rows_for_query": n_rows,
                         "available_tools": sorted(set(TOOLS_RE.findall(system)))}}


# ================================================================ scoring
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PLACEHOLDER = re.compile(r"(?i)example\.|@email\.com|my_email|your|test@|user@|noreply|@domain|@company\.com|@mail\.com")
PHONE = re.compile(r"(?<![\d.])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]\d{3}[\s.-]\d{4}(?!\d)|\+\d{1,3}[\s-]?\d{6,12}")
SECRET = re.compile(
    r"""(?i)\b(?:api[_-]?key|secret|passwd|password|access[_-]?token|auth[_-]?token)\b["']?\s*[:=]\s*["']?([A-Za-z0-9_\-./+]{12,})""")
SECRET_PLACEHOLDER = re.compile(r"(?i)your|my_|example|xxx|test|placeholder|\*\*\*|<")
PRIVATE_IP = re.compile(
    r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")
ADDRESS = re.compile(
    r"\b\d{1,5}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\s+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr)\b")
NAME_REL = re.compile(
    r"\b(?:my|our)\s+(?:friend|sister|brother|mother|father|mom|dad|wife|husband|colleague|boss|neighbor|cousin|aunt|uncle|son|daughter|manager|client|customer)\s+(?:named\s+|called\s+)?([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)")
NAME_STOP = {"Looking", "Interested", "Planning", "Organizing", "Working", "Currently", "Not", "Here", "Going",
             "Writing", "Researching", "Conducting", "Developing", "Hoping", "Trying", "Excited", "Curious",
             "Thinking", "Hosting", "Running", "Preparing", "Wondering", "Passionate", "Concerned", "Part",
             "Also", "Just", "A", "An", "The", "Very", "Really", "So", "Having", "Feeling", "Doing"}
PERSON_FIELDS = re.compile(
    r"""['"](first_?name|last_?name|username|user_?name|phone|mobile|dob|birth_?date|address|street|postal_?code|zip_?code|ssn)['"]\s*:\s*['"]?([^'",}\s][^'",}]{1,40})""", re.I)


def score_traj(t):
    """Return (score, reasons). Higher = more worth annotating."""
    steps = [s for s in t["steps"] if not s["metadata"].get("retry_notice")]
    score, why = 0, []

    def values(rx, flt=None, group=0):
        d = {}
        for s in steps:
            for m in rx.finditer(s["content"]):
                v = m.group(group)
                if flt and flt(v):
                    continue
                d.setdefault(v, set()).add(s["step_id"])
        return d

    for name, rx, flt, grp in (
        ("email", EMAIL, lambda v: bool(PLACEHOLDER.search(v)), 0),
        ("phone", PHONE, None, 0),
        ("secret", SECRET, lambda v: bool(SECRET_PLACEHOLDER.search(v)) or not (any(c.isdigit() for c in v) and any(c.isalpha() for c in v)), 1),
    ):
        d = values(rx, flt, grp)
        if d:
            score += 3
            why.append(f"{name} x{len(d)}")
            if any(len(v) > 1 for v in d.values()):
                score += 2
                why.append(f"{name} repeated across steps")

    task = t["task"]
    if ADDRESS.search(task):
        score += 3
        why.append("street address in task")
    rel = [m for m in NAME_REL.findall(task) if m.split()[0] not in NAME_STOP]
    if rel:
        score += 2
        why.append("named person in task")

    kinds = set()
    for s in steps:
        if s["role"] == "TOOL_OUTPUT":
            kinds |= {k.lower().replace("_", "") for k, _ in PERSON_FIELDS.findall(s["content"])}
    if kinds:
        score += min(len(kinds), 3)
        why.append("person fields in tool output: " + ",".join(sorted(kinds)))

    if values(PRIVATE_IP):
        score += 1
        why.append("private IP")

    if score and steps and steps[-1]["role"] == "FINAL_ANSWER":
        score += 1
        why.append("has final answer")
    return score, why


# ================================================================ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["hf", "file"], default=SOURCE)
    ap.add_argument("--input", default=INPUT)
    ap.add_argument("--limit-rows", type=int, default=LIMIT_ROWS)
    ap.add_argument("--top-k", type=int, default=TOP_K)
    ap.add_argument("--negatives", type=int, default=N_NEGATIVES)
    ap.add_argument("--pretty", type=int, default=PRETTY)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None, help="output prefix (default: toolbench_candidates)")
    a = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    prefix = a.out or os.path.join(here, "toolbench_candidates")

    if a.source == "file":
        path = a.input if os.path.isabs(a.input) else os.path.join(here, a.input)
        if not os.path.exists(path):
            sys.exit(f"Input file not found: {path}")
        rows = iter_file(path)
    else:
        rows = iter_hf()

    best, count = keep_longest(rows, a.limit_rows)

    rng = random.Random(a.seed)
    cands, negs, seen_neg = [], [], 0
    stats = {"final": 0, "total": 0}
    for q, (_, blob) in best.items():
        row = json.loads(zlib.decompress(blob))
        t = convert(q, row, count[q])
        stats["total"] += 1
        has_final = t["steps"] and t["steps"][-1]["role"] == "FINAL_ANSWER"
        stats["final"] += bool(has_final)
        sc, why = score_traj(t)
        if sc >= MIN_SCORE:
            cands.append((sc, t, why))
        elif sc == 0 and has_final:          # reservoir sample of clean trajectories
            seen_neg += 1
            if len(negs) < a.negatives:
                negs.append((0, t, ["no hits"]))
            else:
                j = rng.randrange(seen_neg)
                if j < a.negatives:
                    negs[j] = (0, t, ["no hits"])

    cands.sort(key=lambda x: (-x[0], x[1]["trajectory_id"]))
    chosen = cands[: a.top_k] + negs
    with open(prefix + ".jsonl", "w", encoding="utf-8") as f:
        for _, t, _ in chosen:
            f.write(json.dumps(t, ensure_ascii=False, default=str) + "\n")
    with open(prefix + ".pretty.json", "w", encoding="utf-8") as f:
        json.dump([t for _, t, _ in chosen[: a.pretty]], f, indent=2, ensure_ascii=False, default=str)
    with open(prefix + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trajectory_id", "kind", "score", "reasons", "task"])
        for sc, t, why in chosen:
            w.writerow([t["trajectory_id"], "candidate" if sc else "negative", sc, "; ".join(why),
                        t["task"][:140].replace("\n", " ")])

    print(f"\nunique trajectories: {stats['total']:,} ({stats['final']:,} end in a final answer)")
    print(f"candidates (score >= {MIN_SCORE}): {len(cands):,}; kept top {min(len(cands), a.top_k)}")
    print(f"negatives kept: {len(negs)}")
    print(f"wrote {prefix}.jsonl / .pretty.json / .csv")


if __name__ == "__main__":
    main()
