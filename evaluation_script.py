
import argparse
import csv
import json
import os
import re
from collections import defaultdict

DATASETS = [
    ("swe", ["pilot_annotations.jsonl"], ["normalized_agent_logs.jsonl"]),
    ("toolbench", ["toolbench_pilot_annotations_final.jsonl"], ["toolbench_candidates.jsonl"]),
]
LABELED = {"EMAIL", "PHONE", "ADDRESS", "LOCATION", "IP_ADDRESS", "PASSWORD", "FINANCIAL_INFO",
           "OTHER_SENSITIVE", "USERNAME", "API_KEY"}
ROLES = ["USER_INPUT", "ASSISTANT_REASONING", "TOOL_CALL", "TOOL_OUTPUT", "FINAL_ANSWER"]


def first_existing(paths):
    return next((p for p in paths if os.path.exists(p)), None)


def load_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def norm(etype, span):
    s = span.strip().lower()
    return re.sub(r"\D", "", s) if etype == "PHONE" else s


def overlap_ok(a, b):
    inter = min(a["end"], b["end"]) - max(a["start"], b["start"])
    short = min(a["end"] - a["start"], b["end"] - b["start"])
    return inter > 0 and short > 0 and inter / short >= 0.5


def match(gold, pred, mode):
    """Greedy one-to-one matching inside one step. Returns (matched_gold_idx set, matched_pred_idx set)."""
    mg, mp = set(), set()
    for i, g in enumerate(gold):
        for j, p in enumerate(pred):
            if j in mp:
                continue
            if mode == "strict":
                ok = g["type"] == p["type"] and g["start"] == p["start"] and g["end"] == p["end"]
            elif mode == "relaxed":
                ok = g["type"] == p["type"] and overlap_ok(g, p)
            else:
                ok = overlap_ok(g, p)
            if ok:
                mg.add(i); mp.add(j)
                break
    return mg, mp


def flows_from_entities(ents, roles):
    """(normalized value, source step, sink step) for every later occurrence of a value."""
    occ = defaultdict(set)
    for e in ents:
        occ[(e["type"], norm(e["type"], e["span"]))].add(e["step_id"])
    out = set()
    for (t, v), steps in occ.items():
        steps = sorted(steps)
        for s in steps[1:]:
            out.add((v, steps[0], s))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", default="predictions.jsonl")
    ap.add_argument("--outdir", default="results")
    ap.add_argument("--keep-unlabeled", action="store_true",
                    help="also score predicted types the benchmark does not label (PERSON, URL); off by default")
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    preds = defaultdict(dict)          # tool -> trajectory_id -> entities
    for r in load_jsonl(args.pred):
        preds[r["tool"]][r["trajectory_id"]] = [e for e in r["entities"] if args.keep_unlabeled or e["type"] in LABELED]

    gold, roles = {}, {}               # trajectory_id -> annotation / {step_id: role}
    ds_of = {}
    for name, gps, tps in DATASETS:
        gp, tp = first_existing(gps), first_existing(tps)
        if not gp or not tp:
            print(f"[skip] {name}: files not found")
            continue
        for a in load_jsonl(gp):
            gold[a["trajectory_id"]] = a
            ds_of[a["trajectory_id"]] = name
        ids = {a["trajectory_id"] for a in load_jsonl(gp)}
        for t in load_jsonl(tp):
            if t["trajectory_id"] in ids:
                roles[t["trajectory_id"]] = {s["step_id"]: s["role"] for s in t["steps"]}

    rows_t1, rows_type, rows_t2, rows_t3, rows_role = [], [], [], [], []
    for tool, per_traj in preds.items():
        for scope in ["all"] + sorted(set(ds_of.values())):
            C = defaultdict(lambda: [0, 0, 0])             # key -> tp, fp, fn
            for tid, g in gold.items():
                if scope != "all" and ds_of[tid] != scope:
                    continue
                if tid not in per_traj:
                    continue
                gents, pents = g["level1_entities"], per_traj[tid]
                steps = {e["step_id"] for e in gents} | {e["step_id"] for e in pents}
                for mode in ("strict", "relaxed", "any_type"):
                    for sid in steps:
                        ge = [e for e in gents if e["step_id"] == sid]
                        pe = [e for e in pents if e["step_id"] == sid]
                        mg, mp = match(ge, pe, mode)
                        C[mode][0] += len(mg); C[mode][1] += len(pe) - len(mp); C[mode][2] += len(ge) - len(mg)
                        if mode == "relaxed":
                            for i, e in enumerate(ge):                # per type + per role recall bookkeeping
                                C[("type", e["type"])][0] += i in mg
                                C[("type", e["type"])][2] += i not in mg
                                role = roles[tid].get(sid, "?")
                                C[("role", role)][0] += i in mg
                                C[("role", role)][2] += i not in mg
                            for j, e in enumerate(pe):
                                C[("type", e["type"])][1] += j not in mp
                # Task 2: step level
                gsteps = {x["step_id"] for x in g["level2_steps"]}
                psteps = {e["step_id"] for e in pents}
                C["step"][0] += len(gsteps & psteps); C["step"][1] += len(psteps - gsteps); C["step"][2] += len(gsteps - psteps)
                # Task 3: flows
                gfl = flows_from_entities(gents, roles[tid])
                pfl = flows_from_entities(pents, roles[tid])
                C["flow"][0] += len(gfl & pfl); C["flow"][1] += len(pfl - gfl); C["flow"][2] += len(gfl - pfl)
            for mode in ("strict", "relaxed", "any_type"):
                tp, fp, fn = C[mode]; p, r, f = prf(tp, fp, fn)
                rows_t1.append([tool, scope, mode, tp, fp, fn, round(p, 3), round(r, 3), round(f, 3)])
            tp, fp, fn = C["step"]; p, r, f = prf(tp, fp, fn)
            rows_t2.append([tool, scope, tp, fp, fn, round(p, 3), round(r, 3), round(f, 3)])
            tp, fp, fn = C["flow"]; p, r, f = prf(tp, fp, fn)
            rows_t3.append([tool, scope, tp, fp, fn, round(p, 3), round(r, 3), round(f, 3)])
            if scope == "all":
                for k, (tp, fp, fn) in sorted(C.items(), key=lambda x: str(x[0])):
                    if isinstance(k, tuple) and k[0] == "type":
                        p, r, f = prf(tp, fp, fn)
                        rows_type.append([tool, k[1], tp, fp, fn, round(p, 3), round(r, 3), round(f, 3)])
                    if isinstance(k, tuple) and k[0] == "role":
                        tp, fp, fn = C[k]
                        rows_role.append([tool, k[1], tp, fn, round(tp / (tp + fn), 3) if tp + fn else 0.0])

    def write(name, header, rows):
        with open(os.path.join(args.outdir, name), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(header); w.writerows(rows)

    write("task1_span_detection.csv", ["tool", "dataset", "match", "tp", "fp", "fn", "precision", "recall", "f1"], rows_t1)
    write("task1_by_type.csv", ["tool", "type", "tp", "fp", "fn", "precision", "recall", "f1"], rows_type)
    write("task2_step_localization.csv", ["tool", "dataset", "tp", "fp", "fn", "precision", "recall", "f1"], rows_t2)
    write("task3_flows.csv", ["tool", "dataset", "tp", "fp", "fn", "precision", "recall", "f1"], rows_t3)
    write("recall_by_role.csv", ["tool", "role", "found", "missed", "recall"], rows_role)

    print("\nTASK 1 span detection (relaxed match)")
    print(f"{'tool':10}{'data':11}{'P':>7}{'R':>7}{'F1':>7}")
    for r in rows_t1:
        if r[2] == "relaxed":
            print(f"{r[0]:10}{r[1]:11}{r[6]:7.3f}{r[7]:7.3f}{r[8]:7.3f}")
    print("\nTASK 2 step localization")
    for r in rows_t2:
        print(f"{r[0]:10}{r[1]:11}{r[5]:7.3f}{r[6]:7.3f}{r[7]:7.3f}")
    print("\nTASK 3 cross-step flows")
    for r in rows_t3:
        print(f"{r[0]:10}{r[1]:11}{r[5]:7.3f}{r[6]:7.3f}{r[7]:7.3f}")
    print(f"\nwrote CSVs to {args.outdir}/")


if __name__ == "__main__":
    main()
