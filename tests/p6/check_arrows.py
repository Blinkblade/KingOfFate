"""Compare three arrows at three distances, in both directions and four target poses."""
import csv

from check_whiff import ROOT, run

OUT = ROOT / "logs/p6/arrows"
SHOTS = {1000: ("c", 1000, 47), 1150: ("Dc", 1150, 42), 265: ("By", 2650, 46)}
POSES = {"idle": 0, "crouch": 11, "extend": 200, "advance": 20}


def exercise(state, pose):
    buttons, proj, damage = SHOTS[state]
    flags = "; ".join(f"flag{'' if i == 0 else i+1}: {v}" for i, v in enumerate(buttons))
    probe = """[StateDef -2]
ignoreHitPause if roundState = 2 {
    if playerNo = 1 {
        printToConsole{
            text: "WHIFF,%d,%d,%d,%d,%d,%d,%.2f,%d,%.2f,%.2f";
            params: gameTime,stateNo,time,facing,p2StateNo,p2Life,p2BodyDist x,
                    numProjID(PROJ),cond(numProjID(PROJ),projVar(PROJ,0,pos x),0.0),
                    cond(numProjID(PROJ),projVar(PROJ,0,pos y),0.0)
        }
    }
""".replace("PROJ", str(proj))
    cases = []
    for i,x in enumerate([38, 78, 119, -38, -78, -119]):
        t = 164 + i*54
        cases.append((t,x))
        probe += f"""
    if gameTime = [{t-9},{t-6}] {{
        posSet{{x: cond(playerNo = 1, {-x}, {x}); y: 0}}
        velSet{{x: 0; y: 0}}
        changeState{{value: 0; ctrl: 1}}
    }}
    if playerNo = 1 && gameTime = {t} {{
        powerSet{{value: 2000}}
        assertInput{{{flags}}}
    }}
"""
        if pose == "crouch":
            probe += f"    if playerNo = 2 && gameTime = [{t-5},{t+41}] {{assertInput{{flag: D}}}}\n"
        if pose == "advance":
            probe += f"    if playerNo = 2 && gameTime = [{t},{t+32}] {{assertInput{{flag: F}}}}\n"
        if pose == "extend":
            # Isolate the target's extended attack without interrupting P1.
            at = t + {1000:0, 1150:6, 265:18}[state]
            probe += f"    if playerNo = 2 && gameTime = {at} {{assertInput{{flag: x}}}}\n"
            probe += f"    if playerNo = 1 && gameTime = [{t},{t+41}] {{notHitBy{{value: SCA; time: 1}}}}\n"
    log = OUT / f"{state}-{pose}.csv"
    run(probe+"}\n", log)
    rows = {int(f[1]): list(map(float, f[2:])) for f in
            (line.split(",") for line in log.read_text("utf8", errors="replace").splitlines())
            if f[0] == "WHIFF"}
    results = []
    for t,x in cases:
        w = [rows[t+j] for j in range(44)]
        facing = 1 if x > 0 else -1
        gap = 2*abs(x)-66
        label = state,pose,facing,gap
        if w[0][2] != facing or abs(w[0][5]-gap)>1 or not any(r[0]==state for r in w):
            raise AssertionError(f"Invalid setup {label}: {w[:3]}")
        if not any(r[3]==POSES[pose] for r in w):
            raise AssertionError(f"Missing target pose {label}")
        hits = [i for i in range(1,len(w)) if w[i-1][4] > w[i][4]]
        loss = int(w[0][4]-w[-1][4])
        flight = [i for i,r in enumerate(w) if r[6]]
        # High arrows clear a crouch. The 45-degree jump shot reaches the
        # ground short of a distant opponent unless they walk into its path.
        evaded = ((state == 1000 and pose == "crouch")
                  or (state == 265 and gap == 172 and pose != "advance"))
        if len(hits) != (0 if evaded else 1) or loss != (0 if evaded else damage) or (not flight and not hits):
            raise AssertionError(f"Invalid shot {label}: {hits}, {loss}")
        results.append((*label,loss,hits[0] if hits else "", flight[0] if flight else "",
                        flight[-1] if flight else ""))
    print(state,pose,[r[4] for r in results],flush=True)
    return results


if __name__ == "__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/"matrix.csv").open("w",encoding="utf8",newline="") as file:
        writer = csv.writer(file,lineterminator="\n")
        writer.writerow(("state","pose","facing","bodyGap","damage","hitTick","firstProj","lastProj"))
        for state in SHOTS:
            for pose in POSES:
                writer.writerows(exercise(state,pose))
                file.flush()
