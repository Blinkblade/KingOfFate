"""Check the UBW visual layer independently of keyboard focus (IKEMEN training input)."""
from check_whiff import ROOT, run

LOG = ROOT / "logs/p6/ubw.csv"
PROBE = """[StateDef -2]
if roundState = 2 {
    if playerNo = 2 && p2StateNo = 3100 { assertSpecial{flag: autoGuard} }
    if playerNo = 1 {
        if gameTime = 155 { powerSet{value: 2000} }
        if gameTime = 160 { assertInput{flag: c; flag2: z} }
        printToConsole{
            text: "WHIFF,%d,%d,%d,%d,%d,%d,%d";
            params: gameTime, stateNo, time, numExplod(7320), numProj, p2Life, power
        }
    }
}
"""


def check():
    rows = [list(map(int, line.split(",")[1:])) for line in LOG.read_text(
        "utf8", errors="replace").splitlines() if line.startswith("WHIFF,")]
    cast = [row for row in rows if row[1] == 3100]
    if [row[2] for row in cast] != list(range(1, 199)):
        raise AssertionError("Missing or truncated cast")
    starts = list(range(27, 81, 9)) + list(range(81, 145, 3))
    for _, _, tick, visible, *_ in cast:
        expected = sum(start < tick <= start + 33 for start in starts)
        if visible != expected:
            raise AssertionError(f"t{tick}: expected {expected} distant swords, got {visible}")
    damage = rows[0][5] - rows[-1][5]
    peak = max(row[4] for row in cast)
    if damage != 402 or peak != 3 or rows[-1][3:5] != [0, 0]:
        raise AssertionError(f"damage={damage}, projectile peak={peak}, final={rows[-1]}")
    print(f"UBW: {len(cast)} ticks, {len(starts)} distant swords, "
          f"peak {max(row[3] for row in cast)} distant + {peak} projectiles, damage {damage}")


if __name__ == "__main__":
    run(PROBE, LOG)
    check()
