"""Exercise Archer whiffs with IKEMEN training inputs in a temporary character.

Run after syncing content. No desktop input, key remapping, or changes to archer.def.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from check_motion import ACTIONS, BASE, ROOT

ENGINE = ROOT / "engine/ikemen-go"
LOG = ROOT / "logs/p6/whiff.csv"
PROBE = """[StateDef -2]
if roundState = 2 && playerNo = 1 {
    if gameTime - 180 = 20 { assertInput{flag: x} }
    if gameTime - 180 = 65 { assertInput{flag: a} }
    if gameTime - 180 = [105,120] || gameTime - 180 = [150,165] { assertInput{flag: D} }
    if gameTime - 180 = 112 { assertInput{flag: x} }
    if gameTime - 180 = 157 { assertInput{flag: a} }
    if gameTime - 180 = 195 || gameTime - 180 = 255 { assertInput{flag: U} }
    if gameTime - 180 = 205 { assertInput{flag: x} }
    if gameTime - 180 = 265 { assertInput{flag: a} }
    printToConsole{
        text: "WHIFF,%d,%d,%d,%d,%d,%d,%d";
        params: gameTime, stateNo, time, anim, animElemNo(0), p2Life, moveContact
    }
}
"""


def run(probe=PROBE, log=LOG, *, ai=0, ai_fixture=None, opponent=None):
    log.parent.mkdir(exist_ok=True, parents=True)
    env = os.environ.copy()
    dll = Path("D:/msys64/mingw64/bin")
    if dll.is_dir():
        env["PATH"] = str(dll) + os.pathsep + env["PATH"]
    with tempfile.TemporaryDirectory(prefix="whiff_", dir=ENGINE/"chars") as tmp:
        folder = Path(tmp)
        for src in BASE.parent.iterdir():
            if src.is_file():
                shutil.copyfile(src, folder/src.name)
        if ai_fixture is not None:
            (folder/"AI.zss").write_text(ai_fixture, "utf8")
        definition = BASE.with_suffix(".def").read_text("utf8")
        (folder/(folder.name+".def")).write_text(
            definition.replace("\nstcommon =", "\nst5 = whiff.zss\nstcommon ="), "utf8")
        (folder/"whiff.zss").write_text(probe, "utf8")
        cmd = [str(ENGINE/"Ikemen_GO.exe"), "-p1", folder.name, "-p2", opponent or folder.name,
               "-s", "stage0", "-rounds", "1", "-time", "-1", "-windowed",
               "-p1.ai", str(ai), "-p2.ai", "0"]
        with log.open("wb") as out:
            proc = subprocess.Popen(cmd, cwd=ENGINE, env=env, stdout=out, stderr=subprocess.STDOUT)
            try:
                for _ in range(300):
                    time.sleep(.1)
                    if b"WHIFF,490," in log.read_bytes():
                        break
                    if proc.poll() is not None:
                        raise RuntimeError(f"Engine exited early, see {log}")
                else:
                    raise TimeoutError(f"No complete trace, see {log}")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=10)


def check():
    rows = [list(map(int, line.split(",")[1:])) for line in LOG.read_text(
        "utf8", errors="replace").splitlines() if line.startswith("WHIFF,")]
    if len({row[5] for row in rows}) != 1:
        raise AssertionError("Expected an untouched opponent")
    for n in (200, 230, 400, 430, 600, 630):
        ticks = [i for i, f in enumerate(ACTIONS.action(n).elements, 1) for _ in range(f.time)]
        # State -2 samples before the new state's first update, so tick 0 can be absent.
        actual = [(t, anim, elem, contact) for _, state, t, anim, elem, _, contact in rows if state == n]
        print(n, len(actual), "samples")
        if not actual or actual[0][0] not in (0, 1):
            raise AssertionError(f"{n} missing startup")
        expected = [(i, n, ticks[i], 0) for i in range(actual[0][0], len(ticks))]
        # The ground exit tick is observed before the common state takes over.
        # Air attacks stay in the same state until landing and must not restart.
        if n >= 600:
            if len(actual) <= len(expected):
                raise AssertionError(f"{n} landed before the follow-through was tested")
            expected.extend((i, n, ticks[-1], 0) for i in range(len(ticks), actual[-1][0]+1))
        else:
            actual = [row for row in actual if row[0] < len(ticks)]
        if actual != expected:
            raise AssertionError(f"{n} unexpected animation or contact")


if __name__ == "__main__":
    run()
    check()
