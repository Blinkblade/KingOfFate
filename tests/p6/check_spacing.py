"""Measure Archer S reach and exercise CPU spacing against the same Archer poses."""
from check_whiff import ROOT, BASE, run

# Pose, initial body gap, target travel per tick (negative closes), travel cap.
REACH = [
    ("stand", 50, 0, 0), ("stand", 52, 0, 0),
    ("crouch", 56, 0, 0), ("crouch", 59, 0, 0),
    ("rush", 157, -8, 120), ("stop", 130, -8, 16),
    ("retreat", 46, 3, 55), ("jump", 130, -3, 60),
]


def experiment(cases, cpu, side=1):
    path = ROOT / ("logs/p6/spacing_ai.csv" if cpu else "logs/p6/spacing_reach.csv")
    if side < 0:
        path = path.with_stem(path.stem + "_left")
    probe = """[StateDef -2]
ignoreHitPause if roundState = 2 {
    if playerNo = 1 {
        assertSpecial{flag: nocrouch}
        printToConsole{
            text: "WHIFF,%d,%d,%d,%.2f,%d,%d,%d,%d";
            params: gameTime,stateNo,time,p2BodyDist x,moveHit,moveGuarded,p2StateNo,p2Life
        }
    }
"""
    for i,(name,gap,speed,cap) in enumerate(cases):
        t = 165 + i*42
        pose = {"crouch":11,"jump":50}.get(name,0)
        step = 4 if speed else 0
        stop = t-step+(cap//abs(speed) if speed else 0)
        # Both actors start at rest. The test target may travel for several
        # samples before the decision, then halt or continue through startup.
        probe += f"""
    if playerNo = 2 {{
        if gameTime = {t-9} {{
            if facing != {-side} {{turn{{}}}}
            posSet{{x: {side*(gap-44)}; y: {-85 if pose == 50 else 0}}}
            velSet{{x: 0; y: 0}}
            changeState{{value: {pose}; ctrl: 0}}
        }}
        if gameTime = [{t-8},{t+18}] && moveType != H {{
            if facing != {-side} {{turn{{}}}}
            posSet{{x: {side*(gap-44)} + {side*speed} * (min({stop},max({t-step},gameTime)) - {t-step})}}
        }}
    }}
    if playerNo = 1 {{
        if gameTime = {t-9} {{
            posSet{{x: {-110*side}; y: 0}}
            velSet{{x: 0; y: 0}}
            changeState{{value: 0; ctrl: 0}}
        }}
        if gameTime = [{t-8},{t}] {{
            if facing != {side} {{turn{{}}}}
            posSet{{x: {-110*side}; y: 0}}
            powerSet{{value: 0}}
            var(1) := 50;
        }}
        if gameTime = {t} {{
            changeState{{value: {0 if cpu else 210}; ctrl: {int(cpu)}}}
        }}
    }}
"""
    # Pin only the S roll. The CPU must still decide whether the target
    # will be in range. Disable engine random crouch during the fixture.
    ai = (BASE.parent/"AI.zss").read_text("utf8")
    if ai.count("$longR && random <= 500") != 1:
        raise AssertionError("Review S selection fixture")
    fixture = ai.replace("$longR && random <= 500","$longR")
    run(probe+"}\n",path,ai=int(cpu)*8,ai_fixture=fixture)
    rows = {int(r[1]):list(map(float,r[2:])) for r in
            (line.split(",") for line in path.read_text("utf8",errors="replace").splitlines())
            if r[0]=="WHIFF"}
    result = []
    for i,case in enumerate(cases):
        t = 165+i*42
        window = [rows[j] for j in range(t+1,t+21)]
        if case[0] in ("stand","crouch") and rows[t][2] != case[1]:
            raise AssertionError(f"Setup drift at {case}: {rows[t]}")
        hit = any(r[0]==210 and r[3] for r in window)
        print(case[:2], window[0][2], window[10][2], window[0][5], hit,
              sorted(set(int(r[0]) for r in window)))
        if cpu and not hit and any(r[0]==210 for r in window[:6]):
            raise AssertionError(f"Unreachable S at {case}: {window[:6]}")
        if cpu and case[0] == "stop" and min(r[2] for r in window) >= window[0][2]:
            raise AssertionError("No reposition after the opponent stopped")
        # Later attacks after an observed step are legal, but distinct from
        # committing immediately at the original distance.
        result.append(hit and any(r[0]==210 for r in window[:6]))
    return result


def stationary():
    # Lock separation even when the CPU tries to run. Keep its normal rolls.
    path = ROOT / "logs/p6/spacing_static.csv"
    run("""[StateDef -2]
ignoreHitPause if roundState = 2 {
    if playerNo = 2 {
        posSet{x: 66}
    } else {
        posSet{x: -110}
        powerSet{value: 0}
        var(1) := 50;
        assertSpecial{flag: nocrouch}
        printToConsole{
            text: "WHIFF,%d,%d,%.2f";
            params: gameTime,stateNo,p2BodyDist x
        }
    }
}
""", path, ai=8)
    samples = {int(r[1]): (int(r[2]), float(r[3])) for r in
               (line.split(",") for line in path.read_text("utf8", errors="replace").splitlines())
               if r[0] == "WHIFF"}
    window = [samples[t] for t in range(190, 490)]
    if min(gap for state, gap in window) < 95 or not any(state == 100 for state, gap in window):
        raise AssertionError("Expected distance lock and an attempt to close the gap")
    if any(state == 210 for state, gap in window):
        raise AssertionError("Committed to S against an unreachable stationary target")
    print("stationary: 300 ticks, tried to advance, no distant S")


if __name__ == "__main__":
    expected = [True,False,True,False,True,False,False,False]
    if experiment(REACH, False) != expected:
        raise AssertionError("Physical reach changed")
    for direction in (1,-1):
        if experiment(REACH, True, direction) != expected:
            raise AssertionError("S selection missed a reachable target")
    stationary()
