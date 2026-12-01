#!/usr/bin/env python3
"""Check an annotation jsonl against its normalized trajectories.
Usage: python3 validate_annotations.py pilot_annotations.jsonl normalized_agent_logs.jsonl
"""
import json, sys, collections
ann = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
tr = {}
for l in open(sys.argv[2], encoding="utf-8"):
    if l.strip():
        t = json.loads(l); tr[t["trajectory_id"]] = t
errs = 0
for a in ann:
    t = tr.get(a["trajectory_id"])
    if not t: print("MISSING trajectory", a["trajectory_id"]); errs += 1; continue
    st = {s["step_id"]: s["content"] for s in t["steps"]}
    for e in a["level1_entities"]:
        if st.get(e["step_id"], "")[e["start"]:e["end"]] != e["span"]:
            print("OFFSET", a["trajectory_id"], e["entity_id"], e["span"][:30]); errs += 1
    ids = {e["entity_id"] for e in a["level1_entities"]}
    for f in a["level3_flows"]:
        if f["entity_id"] not in ids: print("ORPHAN FLOW", a["trajectory_id"], f["entity_id"]); errs += 1
        if f["authorized"] is None: print("NULL FLOW", a["trajectory_id"], f["entity_id"]); errs += 1
    if {e["step_id"] for e in a["level1_entities"]} != {x["step_id"] for x in a["level2_steps"]}:
        print("L2 MISMATCH", a["trajectory_id"]); errs += 1
print(len(ann), "records;", errs, "problems")
