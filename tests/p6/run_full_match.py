"""Unattended first-to-two match. Only the temporary Archer emits telemetry."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from check_whiff import BASE, ENGINE, ROOT

FIELDS = ("tick round phase player state time hp enemy_hp power enemy_state "
          "x y gap anim ctrl projectiles facing perfect_guard cooldown hit blocked "
          "enemy_x enemy_y enemy_power enemy_projectiles enemy_facing "
          "reserve standing enemy_grounded guard_threat enemy_crouching "
          "room retreat_cd contact pause active throw_forward enemy_attack").split()
PROBE = """[StateDef -2]
ignoreHitPause if roundState >= 1 {
    printToConsole{
        text: "MATCH,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%.2f,%.2f,%.2f,%d,%d,%d,%d,%d,%d,%d,%d,%.2f,%.2f,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d";
        params: gameTime, roundNo, roundState, playerNo, stateNo, time, life, p2Life,
                power, p2StateNo, pos x, pos y, p2BodyDist x, anim, ctrl,
                numProj, facing, numExplod(7191), var(1), cond(moveHit,1,0),
                cond(moveGuarded,1,0), (enemyNear, pos x), (enemyNear, pos y),
                (enemyNear, power), (enemyNear, numProj), (enemyNear, facing),
                var(42), cond(stateType = S,1,0), cond(p2StateType = S || p2StateType = C,1,0),
                cond(p2MoveType = A && inGuardDist,1,0), cond(p2StateType = C,1,0),
                backEdgeBodyDist, var(43), moveContact, hitPauseTime, var(4), var(2),
                cond(p2MoveType = A,1,0)
    }
}
"""


def summarize(out, side):
    score = (out / "score.txt").read_text("utf8")
    wins = re.search(r'"Wins".*?\[1\] => (\d+)\s+\[2\] => (\d+)', score, re.S)
    timers = list(map(int, re.findall(r'"Timer"\] => (\d+)', score)))
    if not wins or max(map(int, wins.groups())) != 2 or len(timers) < 2:
        raise ValueError("Incomplete match result")
    rounds = {}
    settled_power = {}
    with (out / "trace.csv").open("w", newline="") as dest:
        writer = csv.writer(dest)
        writer.writerow(FIELDS)
        for line in (out / "play.log").read_text("utf8", errors="replace").splitlines():
            if not line.startswith("MATCH,"):
                continue
            values = line.split(",")[1:]
            if len(values) != len(FIELDS) or int(values[3]) != side:
                raise ValueError("Unexpected probe identity or columns")
            writer.writerow(values)
            # The KO hit can award power *after* the last fighting sample.
            if values[2] == "4":
                settled_power[int(values[1])] = int(values[8])
            if values[2] != "2":
                continue
            row = dict(zip(FIELDS, map(float, values)))
            rounds.setdefault(int(row["round"]), []).append(row)
    if sorted(rounds) != list(range(1, len(timers)+1)):
        raise ValueError("Missing round telemetry")
    report = []
    costs = {1000:300, 1150:300, 1100:400, 1200:400, 1300:600, 1400:600, 3000:800, 3100:2000}
    for n, rows in rounds.items():
        # SuperPause can suspend character probes while gameTime advances.
        if len(rows) < timers[n-1]-5 and rows[-1]["tick"]-rows[0]["tick"] < timers[n-1]-5:
            raise ValueError("Truncated combat trace")
        if n > 1 and rows[0]["power"] != settled_power.get(n-1):
            raise ValueError(f"Round {n}: missing or inconsistent power carryover")
        entries = [(a,b) for a,b in zip(rows,rows[1:])
                   if a["state"] != b["state"] and b["state"] in costs]
        for a,b in entries:
            if b["tick"] != a["tick"]+1 or a["power"] < costs[b["state"]]:
                raise ValueError(f"Check resource gate at tick {b['tick']}: {a} -> {b}")
        report.append(dict(timer=timers[n-1], samples=len(rows), peak=max(r["power"] for r in rows),
                           first=rows[0]["power"], last=rows[-1]["power"],
                           settled=settled_power.get(n), paid_moves=len(entries),
                           anti_air_before=[a["power"] for a,b in entries if b["state"] == 1100]))
    return dict(wins=list(map(int, wins.groups())), rounds=report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--side", type=int, choices=(1, 2), default=1)
    parser.add_argument("--opponent", choices=("kfm","archer","test_fighter_a"), default="kfm")
    args = parser.parse_args()
    parent = ROOT / "logs/p6/matches"
    parent.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix=f"{args.opponent}-p{args.side}-", dir=parent))
    print(out, flush=True)
    meta = dict(side=args.side, opponent=args.opponent, status="BLOCKED",
                head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                ai_sha256=hashlib.sha256((BASE.parent/"AI.zss").read_bytes()).hexdigest())
    summary = out/"summary.json"
    summary.write_text(json.dumps(meta), "utf8")
    with tempfile.TemporaryDirectory(prefix="match_", dir=ENGINE/"chars") as tmp:
        folder = Path(tmp)
        for src in BASE.parent.iterdir():
            if src.is_file():
                if src.read_bytes() != (ENGINE/"chars/archer"/src.name).read_bytes():
                    raise ValueError(f"Sync Archer before testing: {src.name}")
                shutil.copyfile(src, folder/src.name)
        definition = BASE.with_suffix(".def").read_text("utf8")
        (folder/(folder.name+".def")).write_text(
            definition.replace("\nstcommon =", "\nst5 = watch.zss\nstcommon ="), "utf8")
        (folder/"watch.zss").write_text(PROBE,"utf8")
        pair = [folder.name, args.opponent]
        if args.side == 2:
            pair.reverse()
        cmd = [str(ENGINE/"Ikemen_GO.exe"), "-p1", pair[0], "-p2", pair[1],
               "-p1.ai", "8", "-p2.ai", "8", "-s", "stage0", "-windowed",
               "-rounds", "2", "-time", "60", "-log", (out/"score.txt").as_posix()]
        env = os.environ.copy()
        env["PATH"] = str(Path(env.get("MSYS2_ROOT", "D:/msys64"))/"mingw64/bin") + os.pathsep + env["PATH"]
        with (out/"play.log").open("wb") as log:
            subprocess.run(cmd, cwd=ENGINE, env=env, stdout=log, stderr=subprocess.STDOUT,
                           timeout=330, check=True)
    meta.update(summarize(out,args.side), status="COMPLETE")
    summary.write_text(json.dumps(meta,indent=2),"utf8")
    print(meta)


if __name__ == "__main__":
    main()
