"""Exercise Archer resource gates on disposable IKEMEN characters."""
import re

from check_whiff import BASE, ROOT, run

LOG = ROOT / "logs/p6/anti_air.csv"
VALUES = (0, 56, 399, 400, 401)
TRACE = """
    printToConsole{
        text: "WHIFF,%d,%d,%d,%d,%d,%d,%.2f,%d";
        params: gameTime, stateNo, time, power, var(1), cond(p2StateType = A,1,0), p2BodyDist x, ctrl
    }
"""


def anti_air():
    probe = """[StateDef -2]
ignoreHitPause if roundState = 2 {
    if playerNo = 2 {
        notHitBy{value: SCA; time: 2}
        if gameTime > 150 {
            posSet{x: 70; y: -35}
            velSet{x: 0; y: -2}
            changeState{value: 50; ctrl: 0}
        }
    }
    if playerNo = 1 {
        assertSpecial{flag: nocrouch}
        ctrlSet{value: 0}
""" + TRACE
    for i, value in enumerate(VALUES):
        t = 168 + i*62
        probe += f"""
        if gameTime = [{t-5},{t}] {{
            posSet{{x: -20; y: 0}}
            velSet{{x: 0; y: 0}}
            powerSet{{value: {value}}}
            var(1) := 0;
            changeState{{value: 0; ctrl: gameTime = {t}}}
        }}
"""
    run(probe + "    }\n}\n", LOG, ai=8)

    rows = read_trace(LOG)
    for i, value in enumerate(VALUES):
        t = 168 + i*62
        setup = rows[t]
        samples = [rows[t+j] for j in range(1, 4)]
        # Check spacing before the AI decision. At <400 power a legal retreat
        # (105) can already have moved the fighter by the next sample.
        if (setup[2:5] != [value, 0, 1] or abs(setup[5]-32) > 1
                or not all(v[4] == 1 for v in samples)):
            raise AssertionError(f"Bad air fixture: {setup}, {samples}")
        cast = [v for v in samples if v[0] == 1100]
        if value < 400:
            if cast or any(v[3] == 120 for v in samples):
                raise AssertionError(f"Illegal AI anti-air at {value}: {samples}")
        elif not cast or cast[0][2:4] != [value-365,120]:
            raise AssertionError(f"AI failed at {value}: {samples}")
        print("anti-air", value, "cast" if cast else "no cast")


def read_trace(path):
    return {int(r[1]): list(map(float,r[2:])) for r in
            (line.split(",") for line in path.read_text("utf8",errors="replace").splitlines())
            if r[0] == "WHIFF"}


# State, command, cost, PowerAdd on entry.
MOVES = [(1000,"c",300,40), (1150,"Dc",300,0), (1100,"Fc",400,35),
         (1200,"Bc",400,0), (1300,"Fz",600,0), (1400,"Dz",600,0),
         (3000,"z",800,0), (3100,"cz",2000,0)]


def player(startup):
    log = LOG.with_name("startup.csv" if startup else "normal.csv")
    probe = """[StateDef -2]
ignoreHitPause if roundState = 2 {
    if playerNo = 2 {
        notHitBy{value: SCA; time: 2}
        posSet{x: 135}
    }
    if playerNo = 1 {
""" + TRACE
    cases = []
    for state, keys, cost, gain in MOVES:
        minimum = cost + 100*startup
        amounts = [n for n in (minimum-1,minimum,minimum+1) if n<=2000]
        if cost == 2000 and startup:
            amounts = [2000]
        if state in (1000,1100) and not startup:
            amounts.append(2000)
        for amount in amounts:
            t = 165 + 13*len(cases)
            cases.append((t,state,amount,minimum,gain))
            flags = "; ".join(f"flag{'' if i==0 else i+1}: {v}" for i,v in enumerate(keys))
            probe += f"""
        if gameTime = {t-4} {{
            posSet{{x: -100; y: 0}}
            velSet{{x: 0; y: 0}}
            changeState{{value: {210 if startup else 0}; ctrl: {0 if startup else 1}}}
        }}
        if gameTime = {t} {{
            powerSet{{value: {amount}}}
            assertInput{{{flags}}}
        }}
"""
    run(probe + "    }\n}\n", log)
    rows = read_trace(log)
    for t,state,amount,minimum,gain in cases:
        before, after = rows[t+1], rows[t+2]
        if before[2] != amount or (startup and before[:2] != [210,5]):
            raise AssertionError(f"Bad input fixture: {before}")
        if amount >= minimum:
            expected = min(2000, amount - 100*startup + gain) - (minimum - 100*startup)
            if after[:3] != [state,1,expected]:
                raise AssertionError(f"{state} at {amount}: expected {expected} left, got {after}")
        elif after[0] in {m[0] for m in MOVES} or after[2] != amount:
            raise AssertionError(f"Unintended fallback for {state} at {amount}: {after}")
    print("T3" if startup else "normal", len(cases), "cases")


def ground_ai():
    """Control only random rolls on a disposable CPU, retaining priority and power tests."""
    ai = (BASE.parent / "AI.zss").read_text("utf8")
    # One decision per case. Lock the dice for that decision only. var(56)
    # names the desired random branch, not the actual state to enter.
    pattern = (r"random <= [0-9]+(?= \{\s*(?:var\(4[23]\) := \d+;\s*)?"
               r"var\(1\) := [0-9]+;\s*changeState\{value: (\d+))")
    fixture, count = re.subn(pattern, r"var(56) = \1", ai)
    if count != 9 or "var(56) = 1200" not in fixture:
        raise AssertionError("Review the CPU entry points and probability fixtures")
    log = LOG.with_name("ground_ai.csv")
    probe = """[StateDef -2]
ignoreHitPause if roundState = 2 {
    if playerNo = 2 {
        notHitBy{value: SCA; time: 2}
        posSet{x: 70}
    }
    if playerNo = 1 {
""" + TRACE
    cases = []
    for state, _, cost, gain in MOVES:
        if state == 1100:
            continue  # Airborne target tested separately.
        gate = cost
        amounts = [cost-1,cost,cost+1]
        if state == 3000:
            amounts.extend([999,1000,1001])
        for amount in amounts:
            if amount > 2000:
                continue
            t = 158 + len(cases)*14
            cases.append((t,state,amount,gate,cost,gain))
            gap = {1400:55,1200:40}.get(state,110)
            probe += f"""
        if gameTime = [{t},{t+5}] {{
            var(56) := {state};
            var(42) := 0;
            var(43) := 0;
            posSet{{x: {12-gap}; y: 0}}
            velSet{{x: 0; y: 0}}
            powerSet{{value: {amount}}}
            var(1) := 0;
            changeState{{value: 0; ctrl: 1}}
        }}
"""
    run(probe + "    }\n}\n", log, ai=8, ai_fixture=fixture)
    rows = read_trace(log)
    for t,state,amount,gate,cost,gain in cases:
        trials = [rows[t+j] for j in range(1,7)]
        casts = [v for v in trials if v[0] == state]
        if bool(casts) != (amount >= gate) or any(
                v[2] != min(2000, amount+gain)-cost for v in casts):
            raise AssertionError(f"CPU {state} at {amount}: {trials}")
    print("CPU ground", len(cases), "cases")


if __name__ == "__main__":
    anti_air()
    ground_ai()
    player(False)
    player(True)
