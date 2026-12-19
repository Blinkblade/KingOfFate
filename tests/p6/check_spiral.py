"""IKEMEN training inputs: direct hit, guard, evade and leave the blast."""
from check_whiff import ROOT, run

LOG = ROOT / "logs/p6/spiral.csv"
PROBE = """[StateDef -2]
ignoreHitPause if roundState = 2 {
    if (gameTime - 12) % 63 = [8,14] {
        posSet{x: cond(playerNo = 1, -110, 110)}
    }
    if playerNo = 2 {
        if gameTime = [221,277] {assertSpecial{flag: autoGuard}}
        if gameTime = 304 {assertInput{flag: U}}
        if gameTime = [379,399] || gameTime = [448,466] {posSet{x: -138}}
    }
    if playerNo = 1 {
        if (gameTime - 12) % 63 = 18 {powerSet{value: 2000}}
        if (gameTime - 12) % 63 = 20 && gameTime < 450 {assertInput{flag: z}}
        printToConsole{
            text: "WHIFF,%d,%d,%d,%d,%d,%d,%d,%d,%.2f,%.2f,%.2f";
            params: gameTime, stateNo, time, p2Life, power, numProj,
                    cond(numProjID(3001),projVar(3001,0,anim),0),
                    cond(numProjID(3001),projVar(3001,0,animelem),0),
                    cond(numProjID(3001),projVar(3001,0,vel x),0.0),p2Dist x,
                    cond(numProjID(3001),projVar(3001,0,pos y),0.0)
        }
    }
}
"""


def check():
    rows = [list(map(float,line.split(",")[1:])) for line in LOG.read_text(
        "utf8",errors="replace").splitlines() if line.startswith("WHIFF,")]
    # Move P2 outside the blast before either pulse, then between pulses.
    for start, scenario, expected in [
        (158, "standing", [35,35,35]), (221, "guard", [10]),
        (284, "jump", []), (347, "leave early", [35]), (410, "leave late", [35,35]),
    ]:
        window = [row for row in rows if start <= row[0] < start+60]
        losses = [int(a[3]-b[3]) for a,b in zip(window,window[1:]) if a[3]!=b[3]]
        if losses != expected:
            raise AssertionError(f"{scenario}: expected {expected}, got {losses}")
        if scenario == "standing":
            hits = [b[0]-start for a,b in zip(window,window[1:]) if a[3] > b[3]]
            if hits != [33, 38, 46]:
                raise AssertionError(f"220-unit mirror hit timing changed: {hits}")
        if len(window) != 60 or sum(row[1]==3000 for row in window) != 40:
            raise AssertionError(f"{scenario}: incomplete move trace")
        if window[0][4]-min(row[4] for row in window) != 800:
            raise AssertionError(f"{scenario}: unexpected power cost")
        if max(row[5] for row in window) != 1 or window[-1][5]:
            raise AssertionError(f"{scenario}: missing, duplicate or lingering projectile")
        flight = [row for row in window if row[6]==3005]
        if not flight or flight[0][2]!=25:
            raise AssertionError(f"{scenario}: unexpected release tick")
        # Sword and velocity must remain parallel, including the very first tick.
        # A blocked sword freezes on contact while 3005 is still visible.
        for row in flight:
            speed = 0 if scenario == "guard" and row[2] >= 31 else 11.1667
            if row[10] != -86 or abs(row[8]-speed) > .01:
                raise AssertionError(f"{scenario}: unexpected trajectory {row}")
        blast = [row for row in window if row[6]==3006]
        if bool(blast) != (35 in expected):
            raise AssertionError(f"{scenario}: detonation must follow a direct hit")
        if any(row[8] != 0 or row[10] != -86 for row in blast):
            raise AssertionError("Blast moved after contact")
        print(scenario, losses)


if __name__ == "__main__":
    run(PROBE, LOG)
    check()
