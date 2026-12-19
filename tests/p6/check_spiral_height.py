"""Exercise D against KFM's actual idle and crouching hurtboxes in IKEMEN."""
import shutil
import tempfile
from pathlib import Path
from typing import NamedTuple

from check_whiff import ENGINE, ROOT, run

LOG = ROOT / "logs/p6/spiral-height.csv"
CASES = [(228, 25, 0), (294, -74, 0), (360, 120, 0), (426, -74, 11)]


class Row(NamedTuple):
    tick: int
    state: int
    time: int
    enemy: int
    life: int
    facing: int
    distance: float
    gap: float
    projectile: int
    x: float
    y: float


def probe(p1, side):
    lines = ["[StateDef -2]", "ignoreHitPause if roundState = 2 {"]
    for t, x, pose in CASES:
        position = side * (-x if p1 else x)
        lines.append(f"    if gameTime = [{t-10},{t-5}] {{posSet{{x: {position}}}}}")
        if p1:
            lines.append(f"    if gameTime = {t-2} {{powerSet{{value: 2000}}}}")
            lines.append(f"    if gameTime = {t} {{assertInput{{flag: z}}}}")
        elif pose == 11:
            lines.append(f"    if gameTime >= {t-10} {{assertInput{{flag: D}}}}")
    if p1:
        lines.append("""
    printToConsole{
        text: "WHIFF,%d,%d,%d,%d,%d,%d,%.2f,%.2f,%d,%.2f,%.2f";
        params: gameTime,stateNo,time,p2StateNo,p2Life,facing,p2Dist x,p2BodyDist x,
                cond(numProjID(3001),projVar(3001,0,anim),0),
                cond(numProjID(3001),projVar(3001,0,pos x),0.0),
                cond(numProjID(3001),projVar(3001,0,pos y),0.0)
    }""")
    return "\n".join(lines) + "\n}\n"


def measure(side, log):
    # Staging ends before D. Never move a fighter during the measurement window.
    with tempfile.TemporaryDirectory(prefix="height_", dir=ENGINE/"chars") as tmp:
        folder = Path(tmp)
        shutil.copytree(ENGINE/"chars/kfm", folder, dirs_exist_ok=True)
        definition = (folder/"kfm.def").read_text("utf8")
        (folder/(folder.name+".def")).write_text(
            definition.replace("\nstcommon =", "\nst1 = pose.zss\nstcommon ="), "utf8")
        (folder/"pose.zss").write_text(probe(False, side), "utf8")
        run(probe(True, side), log, opponent=folder.name)


def check(side, log):
    rows = {}
    for line in log.read_text("utf8", errors="replace").splitlines():
        if line.startswith("WHIFF,"):
            fields = line.split(",")[1:]
            r = Row(*map(int, fields[:6]), *map(float, fields[6:8]),
                    int(fields[8]), *map(float, fields[9:]))
            rows[r.tick] = r
    for t, x, pose in CASES:
        start = rows[t+25]  # Last sample before the projectile's first update.
        label = f"facing {start.facing:+g}, gap {start.gap:g}, KFM state {pose}"
        if (start.state, start.time, start.enemy, start.facing, start.distance) != (
                3000, 24, pose, side * (1 if x > 0 else -1), 2*abs(x)):
            raise AssertionError(f"{label}: bad setup {start}")
        window = [rows[t+i] for i in range(25, 56)]
        losses = [int(a.life-b.life) for a,b in zip(window, window[1:]) if a.life != b.life]
        blast = [r for r in window if r.projectile == 3006]
        if losses != ([42, 42, 42] if pose == 0 else []):
            raise AssertionError(f"{label}: unexpected damage {losses}")
        if any(r.y != -79 for r in window if r.projectile in (3005, 3006)):
            raise AssertionError(f"{label}: sword or blast left the release axis")
        if bool(blast) != (pose == 0) or len({r.y for r in blast}) > 1:
            raise AssertionError(f"{label}: unexpected or drifting explosion")
        if pose == 11 and not any(r.projectile == 3005 and r.y == -79 and
                                  r.enemy == 11 and r.x * r.facing > abs(x) for r in window):
            raise AssertionError(f"{label}: no level flight past crouching KFM")
        print(label, losses)


if __name__ == "__main__":
    for side in (1, -1):
        path = LOG if side == 1 else LOG.with_name("spiral-height-reverse.csv")
        measure(side, path)
        check(side, path)
