"""Deterministic Archer CPU decisions in IKEMEN. No input or permanent AI changes."""
import re

from check_power import BASE, LOG, read_trace, run

# Power, reserve before decrement, cooldown, allow D/UBW rolls, life, expected
# state (None = no spend), power after, remaining reserve and cooldown.
CASES = [
    (299, 0, 0, 0, 1000, None, 299, 0, 0),
    (300, 0, 0, 0, 1000, 1150, 0, 1680, 160),
    (300, 2, 0, 0, 1000, None, 300, 1, 0),
    (300, 1, 0, 0, 1000, 1150, 0, 1680, 160),
    (600, 90, 0, 1, 1000, None, 600, 89, 0),
    (799, 90, 0, 1, 1000, None, 799, 89, 0),
    (800, 90, 0, 1, 1000, 3000, 0, 0, 200),
    (999, 0, 0, 1, 1000, 3000, 199, 0, 200),
    (1000, 0, 0, 1, 1000, 3000, 200, 0, 200),
    (800, 90, 2, 1, 1000, None, 800, 89, 1),
    (800, 90, 1, 1, 1000, 3000, 0, 0, 200),
    (800, 90, 0, 0, 1000, None, 800, 89, 0),
    (1999, 90, 0, 1, 1000, 3000, 1199, 0, 200),
    (300, 90, 0, 0, 250, 1150, 0, 1680, 160),
    (2000, 90, 0, 1, 1000, 3100, 0, 0, 240),
]


def check(side):
    # Both expensive moves win their rolls together. Keep the actual ordering,
    # resource, distance and cooldown checks. Lower-cost rolls always succeed.
    ai = (BASE.parent / "AI.zss").read_text("utf8")
    ai, count = re.subn(r"random <= \d+(?= \{\s*var\(42\) := 0;)", "var(56) = 1", ai)
    if count != 2:
        raise AssertionError("Check D and UBW roll fixtures")
    ai = re.sub(r"random <= \d+", "1", ai)
    path = LOG.with_name(f"reserve_{side}.csv")
    probe = f"""[StateDef -2]
ignoreHitPause if roundState = 2 {{
    if playerNo = 2 {{
        if facing != {-side} {{turn{{}}}}
        notHitBy{{value: SCA; time: 2}}
        posSet{{x: {66*side}; y: 0}}
        velSet{{x: 0; y: 0}}
        changeState{{value: 0; ctrl: 0}}
    }} else {{
        assertSpecial{{flag: nocrouch}}
        printToConsole{{
            text: "WHIFF,%d,%d,%d,%d,%d,%.2f,%d";
            params: gameTime,stateNo,power,var(42),var(1),p2BodyDist x,facing
        }}
"""
    for i,(power,reserve,cd,roll,hp,*_) in enumerate(CASES):
        t = 165 + i*19
        probe += f"""
        if gameTime = [{t-5},{t}] {{
            if facing != {side} {{turn{{}}}}
            posSet{{x: {-110*side}; y: 0}}
            velSet{{x: 0; y: 0}}
            lifeSet{{value: {hp}}}
            powerSet{{value: {power}}}
            var(42) := {reserve};
            var(1) := {cd};
            var(56) := {roll};
            changeState{{value: 0; ctrl: gameTime = {t}}}
        }}
"""
    run(probe + "    }\n}\n", path, ai=8, ai_fixture=ai)
    rows = read_trace(path)
    for i,case in enumerate(CASES):
        state,power,reserve,cd = case[5:]
        row = rows[166 + i*19]
        if (row[1:] != [power,reserve,cd,110,side] or
                (row[0] >= 1000 if state is None else row[0] != state)):
            raise AssertionError(f"side={side} case={case} got {row}")
    print("reserve", side, len(CASES), "cases")


def anti_air(side, cpu):
    """Compare an unconditional rising slash with real CPU responses."""
    path = LOG.with_name(f"air_spend_{side}_{int(cpu)}.csv")
    cases = [(32,0), (48,0), (80,0), (80,-5), (32,4)]
    probe = """[StateDef -2]
ignoreHitPause if roundState = 2 {
    if playerNo = 1 {
        assertSpecial{flag: nocrouch}
        # No free combat between fixtures. A stray hit can otherwise leave
        # the next case in hitpause even after resetting both states.
        ctrlSet{value: 0}
        printToConsole{
            text: "WHIFF,%d,%d,%d,%d,%.2f,%d,%d";
            params: gameTime,stateNo,power,var(1),p2BodyDist x,moveHit,p2StateNo
        }
    }
"""
    for i,(gap,speed) in enumerate(cases):
        t = 175 + i*60
        probe += f"""
    if gameTime = [{t-9},{t+14}] {{
        if playerNo = 2 {{
            if facing != {-side} {{turn{{}}}}
            if gameTime = {t-9} || moveType != H {{
                posSet{{x: {side*(gap-22)} + {side*speed} * (gameTime - {t-1}); y: -35}}
                velSet{{x: 0; y: 0}}
                changeState{{value: 50; ctrl: 0}}
            }}
        }} else if gameTime <= {t} {{
            if facing != {side} {{turn{{}}}}
            posSet{{x: {-80*side}; y: 0}}
            velSet{{x: 0; y: 0}}
            powerSet{{value: 400}}
            var(1) := 0;
            var(42) := 100;
            if gameTime = {t} {{
                changeState{{value: {0 if cpu else 1100}; ctrl: {int(cpu)}}}
            }} else {{
                changeState{{value: 0; ctrl: 0}}
            }}
        }}
    }}
"""
    run(probe + "}\n", path, ai=8 if cpu else 0)
    rows = read_trace(path)
    outcomes = []
    for i,case in enumerate(cases):
        t = 175 + i*60
        window = [rows[t+j] for j in range(1,15)]
        hit = any(r[0] == 1100 and r[4] and r[5] >= 5000 for r in window)
        cast = any(r[0] == 1100 for r in window)
        if rows[t][3] != case[0] or rows[t][5] != 50:
            raise AssertionError(f"Unexpected airborne fixture {case}: {rows[t]}")
        if cpu and cast and window[0][:3] != [1100,35,120]:
            raise AssertionError(f"Wrong cost, cooldown or timing: {window[0]}")
        if cpu and not cast and any(r[2] or r[1] < 400 for r in window):
            raise AssertionError(f"Failed intercept still spent resources: {window}")
        print(side, cpu, case, rows[t][3], window[9][3], cast, hit)
        outcomes.append((cast, hit))
    return outcomes


if __name__ == "__main__":
    expected = [True, False, False, True, False]
    if anti_air(1, False) != [(True, hit) for hit in expected]:
        raise AssertionError("Physical rising slash reach changed")
    for direction in (1, -1):
        check(direction)
        if anti_air(direction, True) != [(hit, hit) for hit in expected]:
            raise AssertionError("CPU rising slash choice does not match reach")
