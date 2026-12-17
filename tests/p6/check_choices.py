"""Exercise Archer CPU decisions with disposable IKEMEN opponents, facing both ways."""
import re
from typing import NamedTuple

from check_power import BASE, LOG, run


class Case(NamedTuple):
    move: int
    gap: int
    power: int = 0
    x: int = -35
    opener: int = 0
    target: int = 0
    cooldown: int = 0
    save: int = 0
    approach: int = 0
    counter: int = 0


class Frame(NamedTuple):
    state: int
    time: int
    power: int
    cd: int
    gap: float
    room: float
    x: float
    y: float
    enemy: int
    hp: int
    enemy_hp: int
    proj: int
    contact: int
    pause: int
    active: int
    facing: int
    fired: int
    forward: int


def exercise(label, cases, side=1, fixture=None):
    assert len(cases) <= 5
    path = LOG.with_name(f"choices_{label}_{side}.csv")
    probe = """[StateDef -2]
ignoreHitPause if roundState = 2 {
    if playerNo = 1 {
        assertSpecial{flag: nocrouch}
        # Let the CPU sustain guard through the incoming attack. Other
        # scenarios get exactly one decision, then no further free attacks.
        if var(56) != 120 || p2MoveType != A {ctrlSet{value: 0}}
        printToConsole{
            text: "WHIFF,%d,%d,%d,%d,%d,%.2f,%d,%.2f,%.2f,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d";
            params: gameTime,stateNo,time,power,var(1),p2BodyDist x,backEdgeBodyDist,
                    pos x,pos y,p2StateNo,life,p2Life,numProj,moveContact,hitPauseTime,var(4),facing,var(10),var(2)
        }
    }
"""
    for i,c in enumerate(cases):
        t = 165 + i*67
        probe += f"""
    if gameTime = [{t-8},{t}] {{
        velSet{{x: 0; y: 0}}
        if playerNo = 2 {{
            if facing != {-side} {{turn{{}}}}
            posSet{{x: {(c.x+66+c.gap)*side} + {side*c.approach} * ({t-1} - gameTime); y: {-35 if c.target == 50 else 0}}}
            if gameTime = {t} && {c.counter} = 600 {{
                posSet{{y: -35}}
                changeState{{value: 600; ctrl: 0}}
            }}
            if gameTime <= {t-3 if c.move == 120 else t} {{
                changeState{{value: {c.target}; ctrl: 0}}
            }}
        }} else {{
            if facing != {side} {{turn{{}}}}
            posSet{{x: {c.x*side}; y: 0}}
            powerSet{{value: {c.power}}}
            var(1) := {c.cooldown};
            var(42) := {c.save};
            var(43) := 0;
            var(56) := {c.move};
            if gameTime = {t} {{
                changeState{{value: {c.opener}; ctrl: {int(not c.opener)}}}
            }} else {{
                changeState{{value: 0; ctrl: 0}}
            }}
        }}
    }}
"""
        if c.counter == 200:
            # Strike during the eight vulnerable ticks at the end of a dodge.
            probe += f"""
    if playerNo = 2 && gameTime = {t+9} {{
        changeState{{value: 200; ctrl: 0}}
    }}
"""
    run(probe+"}\n",path,ai=8 if fixture else 0,ai_fixture=fixture)
    rows = {}
    for line in path.read_text("utf8",errors="replace").splitlines():
        if line.startswith("WHIFF,"):
            fields = line.split(",")
            rows[int(fields[1])] = Frame(*(float(v) if "." in v else int(v) for v in fields[2:]))
    result = []
    for i,c in enumerate(cases):
        start = 165 + i*67
        before = rows[start]
        seq = [rows[j] for j in range(start+1,start+58)]
        print(label, side, c.move, before.gap, before.room, list(dict.fromkeys(r.state for r in seq)),
              before.enemy_hp-seq[-1].enemy_hp, max(r.proj for r in seq), flush=True)
        result.append((before,seq))
    return result


def rolls():
    # Lock only the named random roll. Leave every eligibility check intact.
    ai = (BASE.parent/"AI.zss").read_text("utf8")
    ai = ai.replace("random < cond(moveHit, 680, 280)", "var(56) = 250")
    ai = ai.replace("random < cond($corner, 520, 270)", "var(56) = 800")
    pattern = (r"random <= \d+(?= \{\s*(?:var\(\d+\) := \d+;\s*)*"
               r"changeState\{value: (\d+)\})")
    ai = re.sub(pattern, r"var(56) = \1", ai)
    for n in (117, 200, 250, 265, 800, 1200, 3000, 3100):
        if f"var(56) = {n} " not in ai:
            raise AssertionError(f"Check probability fixture for {n}")
    return ai


def check(side):
    ai = rolls()
    starters = (200,210,230,240)
    cases = [Case(250,8,opener=n) for n in starters] + [Case(250,85,opener=200)]
    combos = exercise("tap",cases,side,ai)
    for i,(before,seq) in enumerate(combos):
        follow = [j for j,r in enumerate(seq) if 250 <= r.state <= 253]
        if i == 4:
            assert not follow and not any(r.contact for r in seq)
            continue
        first = follow[0]
        prior = seq[first-1]
        assert first in range(1,36) and prior.state == starters[i] and prior.active == 1
        assert prior.contact == 1 and prior.pause == 0 and seq[first].state == 250+i
        assert all(seq[j].state == 250+i for j in follow)
        assert any(seq[j].contact for j in follow)

    cases = [Case(265,28), Case(1200,28,400), Case(1200,28,399),
             Case(1200,28,550,save=90), Case(265,28,550,save=90)]
    for i,(before,seq) in enumerate(exercise("retreat",cases,side,ai)):
        assert before.gap == 28 and before.room >= 78 and before.facing == side
        if i in (2,3):
            assert seq[0].state != 1200 and seq[0].power == cases[i].power
            continue
        # A sword can hit and disappear within one tick at close range.
        assert seq[0].state == cases[i].move and seq[0].fired == 0
        assert any(r.state == cases[i].move and r.fired == 1 for r in seq)
        assert seq[-1].enemy_hp < before.enemy_hp
        assert (before.x - seq[-1].x)*side >= 70
        if i == 1:
            assert seq[0].power == 0 and seq[0].cd == 150
        else:
            assert min(r.y for r in seq) < -40 and seq[0].cd == 0

    wall = [Case(265,28,x=-145), Case(1200,28,400,-145), Case(200,20,x=-145,target=50),
            Case(117,20,x=-145,target=200), Case(120,20,x=-145,target=200)]
    for c,(before,seq) in zip(wall,exercise("wall",wall,side,ai)):
        assert before.room < 30 and before.facing == side
        if c.move in (265,1200):
            assert seq[0].state not in (265,1200,115,105)
        elif c.move == 120:
            # Accept standing and crouching guard reactions, not just guard startup.
            assert any(150 <= r.state <= 153 for r in seq)
            assert not any(r.state >= 5000 for r in seq)
        else:
            assert seq[0].state == c.move, (c,seq[0])
            assert seq[0].cd == (150 if c.move == 117 else 0)
            if c.move == 200:
                assert any(r.contact and r.enemy >= 5000 for r in seq)
            else:
                assert seq[-1].hp == before.hp

    check_throws(side,ai)


def check_throws(side,ai):
    grabs = [Case(800,d) for d in (2,3,4,5)] + [Case(800,2,x=-145)]
    for i,(before,seq) in enumerate(exercise("throw",grabs,side,ai)):
        assert before.gap == grabs[i].gap and before.facing == side
        if i == 3:
            assert not any(r.state in (800,810) for r in seq)
        else:
            assert any(r.state == 810 and r.enemy == 820 for r in seq)
            release = next(r for r in seq if r.enemy == 821)
            assert release.forward == int(i == 0) and release.facing == (-side if i == 0 else side), release
            if i == 4:
                assert release.room > before.room


def check_pressure(side):
    cases = [Case(800,2,counter=600), Case(117,20,x=-145,target=200,counter=200),
             Case(1200,36,450,save=90,approach=3), Case(1200,36,650,save=90,approach=3),
             Case(3000,153,874,x=-106,target=1150,save=90)]
    throw,dodge,rush,hold,shot = exercise("pressure",cases,side,rolls())
    for (before,seq),move in ((throw,800),(dodge,117)):
        assert before.facing == side and seq[0].state == move
        assert not any(r.state == 810 for r in seq)
        assert any(r.state >= 5000 and r.hp < before.hp for r in seq)
    assert all(r.hp == dodge[0].hp for r in dodge[1][:12])
    assert rush[0].gap == 36 and rush[1][0].state == 1200 and rush[1][0].power == 50
    assert hold[0].gap == 36 and hold[1][0].state != 1200 and hold[1][0].power >= 650
    assert shot[0].enemy == 1150 and 100 <= shot[0].gap <= 320
    assert shot[1][0].state != 3000 and shot[1][0].power >= 874


if __name__ == "__main__":
    for direction in (1,-1):
        check(direction)
        check_pressure(direction)
