"""Audit Archer move entries and summarize B3 matches by observed side."""
import argparse
from collections import Counter
import csv
from itertools import groupby
import json
from pathlib import Path
import sys

from spacing_report import measure as spacing

OPENERS = {250:200, 251:210, 252:230, 253:240}
TRACKED = (*OPENERS, 265, 1200, 110, 115, 117, 810, 1100, 1300, 1400, 3000, 3100)


def measure(folder):
    summary = spacing(folder)  # requires a complete match and score
    meta = json.loads((folder/"summary.json").read_text("utf8"))
    counts = Counter()
    with (folder/"trace.csv").open() as file:
        rows = [{k:float(v) for k,v in row.items()} for row in csv.DictReader(file)
                if row["phase"] == "2"]
    for _,group in groupby(rows,key=lambda r:r["round"]):
        combat = list(group)
        prior = None
        for state,run in groupby(combat,key=lambda r:int(r["state"])):
            seq = list(run)
            first = seq[0]
            counts[state] += 1
            if state in OPENERS:
                if (not prior or prior["state"] != OPENERS[state] or
                        not (prior["hit"] or prior["blocked"]) or
                        not prior["standing"] or prior["ctrl"] or
                        not prior["active"] or prior["pause"] or prior["contact"] != 1 or prior["time"] > 18 or
                        first["tick"]-prior["tick"] != 1):
                    raise ValueError(f"{folder} unconfirmed T1 at {first['tick']}")
                if any(r["hit"] for r in seq):
                    counts["follow_hit"] += 1
                elif any(r["blocked"] for r in seq):
                    counts["follow_guard"] += 1
                else:
                    counts["follow_miss"] += 1
            if state in (265,3000) and any(r["projectiles"] for r in seq):
                counts[f"flight{state}"] += 1
            if state in (265,1200) and (not prior or not prior["ctrl"] or prior["room"] < 78
                                         or prior["retreat_cd"] > 1):
                raise ValueError(f"{folder} retreat at {first['tick']}")
            if state == 1200 and (prior["power"] < 400 or prior["cooldown"] > 1):
                raise ValueError(f"{folder} sword cost at {first['tick']}")
            if state == 800 or (state == 810 and prior and prior["state"] != 800):
                # A successful point-blank throw can enter 810 in the same tick.
                limit = 3 if first["throw_forward"] else 5
                if (not prior or not prior["ctrl"] or not prior["standing"] or
                        not prior["enemy_grounded"] or not 0 <= prior["gap"] < limit):
                    raise ValueError(f"{folder} throw reach at {first['tick']}")
                counts["throw_attempts"] += 1
            if state in (3000,3100) and prior and "enemy_attack" in prior:
                if prior["enemy_attack"] or prior["enemy_projectiles"]:
                    raise ValueError(f"{folder} unsafe super at {first['tick']}")
            prior = seq[-1]
    return dict(ai=summary["ai"],opponent=summary["opponent"],side=summary["side"],ticks=summary["ticks"],
                peak=int(max(r["peak"] for r in meta["rounds"])),
                **{f"s{n}":counts[n] for n in TRACKED},
                follow_hit=counts["follow_hit"],follow_guard=counts["follow_guard"],
                follow_miss=counts["follow_miss"],throw_attempts=counts["throw_attempts"],
                bow_flight=counts["flight265"],d_flight=counts["flight3000"],
                attacks=summary["attacks"],far_no_contact=summary["far"]-summary["far_contact"],
                lull=summary["lull"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    data = [measure(folder) for folder in parser.parse_args().folders]
    writer = csv.DictWriter(sys.stdout,fieldnames=list(data[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
