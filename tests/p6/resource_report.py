"""Summarize complete Archer matches. Optionally export each controlled tick."""
import argparse
from collections import Counter
import csv
from itertools import groupby
import json
from pathlib import Path
import sys

MOVES = (1000, 1150, 1100, 1200, 1300, 1400, 3000, 3100)


def d_window(row, next_state):
    """Observable filters, not a reconstruction of RNG or a guarantee of a hit."""
    if row["power"] < 800:
        return "low"
    if "standing" not in row:
        return "unknown"
    if not row["standing"] or not row["enemy_grounded"]:
        return "pose"
    if row["guard_threat"]:
        return "defense"
    if row["cooldown"] > 1:  # decremented in -1, after this -2 sample
        return "cooldown"
    if not 100 <= row["gap"] <= 320:
        return "range"
    if next_state == 3000:
        return "cast"
    if next_state in (110, 115, 3100):
        return "priority"
    return "other"  # includes intercept prediction and probability


def measure(folder, details=False):
    info = json.loads((folder/"summary.json").read_text("utf8"))
    if info["status"] != "COMPLETE":
        raise ValueError(f"{folder}: no final score")
    with (folder/"trace.csv").open() as file:
        rows = [{k:float(v) for k,v in r.items()} for r in csv.DictReader(file)
                if r["phase"] == "2"]
    counts = Counter()
    decisions = []
    for _, combat in groupby(rows, key=lambda r:r["round"]):
        seq = list(combat)
        source = 0
        for state, run in groupby(seq, key=lambda r:int(r["state"])):
            frames = list(run)
            if state in MOVES:
                counts[state] += 1
                if state == 1100 and not any(r["hit"] or r["blocked"] for r in frames):
                    counts["air_miss"] += 1
                if state == 3000 and any(r["projectiles"] for r in frames):
                    counts["d_flight"] += 1
        for a,b in zip(seq,seq[1:]):
            if b["cooldown"] > a["cooldown"]:
                source = int(b["state"])
            if not a["ctrl"]:
                continue
            state = int(b["state"]) if b["tick"] == a["tick"]+1 else None
            reason = d_window(a,state)
            counts[reason] += 1
            counts["ctrl"] += 1
            counts["guard"] += 120 <= a["enemy_state"] <= 155
            for cost in (300,400,600,800,1000,2000):
                counts[f"p{cost}"] += a["power"] >= cost
            if reason == "cooldown" and source in (110,115) and 100 <= a["gap"] <= 320:
                counts["dodge_cd_in_range"] += 1
            if details:
                decisions.append(dict(a,next_state=state,d_window=reason,
                                      cooldown_source=source if a["cooldown"] > 1 else None))
    if details and decisions:
        with (folder/"decisions.csv").open("w", newline="") as file:
            writer = csv.DictWriter(file,fieldnames=list(decisions[0]))
            writer.writeheader()
            writer.writerows(decisions)
    if sum(counts[m] for m in MOVES) != sum(r["paid_moves"] for r in info["rounds"]):
        raise ValueError(f"{folder}: inconsistent paid entries")
    fields = ("ctrl guard p300 p400 p600 p800 p1000 p2000 unknown pose defense "
              "cooldown dodge_cd_in_range range priority other cast d_flight air_miss").split()
    return dict(ai=info["ai_sha256"][:12], side=info["side"],
                ticks=sum(r["timer"] for r in info["rounds"]),
                peak=int(max(r["power"] for r in rows)),
                **{k:counts[k] for k in fields}, **{f"s{m}":counts[m] for m in MOVES})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--details", action="store_true", help="write decisions.csv next to each trace")
    args = parser.parse_args()
    data = [measure(folder,args.details) for folder in args.folders]
    writer = csv.DictWriter(sys.stdout,fieldnames=list(data[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
