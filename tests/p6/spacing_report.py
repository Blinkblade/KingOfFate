"""Summarize complete Archer probes by observed side. S contact is local to state 210."""
import argparse
from collections import Counter
import csv
from itertools import groupby
import json
from pathlib import Path
import sys

ATTACKS = {200,210,230,240,400,410,430,440,600,610,630,640,800,
           1000,1100,1150,1200,1300,1400,3000,3100,*range(250,254),*range(260,268)}


def measure(folder):
    info = json.loads((folder/"summary.json").read_text("utf8"))
    if info["status"] != "COMPLETE":
        raise ValueError(f"{folder}: no final score")
    stats = Counter()
    with (folder/"trace.csv").open() as file:
        combat = (row for row in csv.DictReader(file) if row["phase"]=="2")
        for _, group in groupby(combat, key=lambda row: row["round"]):
            rows = list(group)
            # Measure active play, not the victory animation or round transition.
            last = int(rows[0]["tick"])
            streak = 0
            for a,b in zip(rows, rows[1:]):
                if a["hp"]!=b["hp"] or a["enemy_hp"]!=b["enemy_hp"]:
                    stats["lull"] = max(stats["lull"],int(b["tick"])-last)
                    last = int(b["tick"])
            stats["lull"] = max(stats["lull"],int(rows[-1]["tick"])-last)
            for state, run in groupby(rows, key=lambda row: int(row["state"])):
                seq = list(run)
                if state in ATTACKS:
                    stats["attacks"] += 1
                    if state != 210:
                        streak = 0
                if state != 210:
                    continue
                if any(r["hit"]!="0" for r in seq):
                    outcome = "hit"
                elif any(r["blocked"]!="0" for r in seq):
                    outcome = "guard"
                elif max(int(r["time"]) for r in seq) < 18:
                    outcome = "cut"
                else:
                    outcome = "whiff"
                stats[outcome] += 1
                streak = streak+1 if outcome=="whiff" else 0
                stats["s_whiff_streak"] = max(stats["s_whiff_streak"], streak)
                if float(seq[0]["gap"]) >= 95:
                    stats["far"] += 1
                    stats["far_whiff"] += outcome=="whiff"
                    stats["far_contact"] += outcome in ("hit","guard")
    ticks = sum(r["timer"] for r in info["rounds"])
    cols = "attacks hit guard cut whiff far far_contact far_whiff s_whiff_streak lull".split()
    return dict(ai=info["ai_sha256"][:12],opponent=info["opponent"],side=info["side"],
                ticks=ticks,**{k:stats[k] for k in cols},
                far_whiffs_per_min=round(stats["far_whiff"]*3600/ticks,2),
                attacks_per_min=round(stats["attacks"]*3600/ticks,2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders",type=Path,nargs="+")
    results = [measure(p) for p in parser.parse_args().folders]
    writer = csv.DictWriter(sys.stdout,fieldnames=list(results[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
