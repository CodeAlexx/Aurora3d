"""Every kind and build of person in a jacket and in a coat (tests/wear_grid.ai). It takes a quarter of an hour.

  python wear_grid.py WEAR_GRID_EXE [SEED]
"""
import concurrent.futures
import subprocess
import sys
from pathlib import Path

TALL = {"man": 1.8, "woman": 1.67, "boy": 1.3, "girl": 1.2, "old man": 1.7, "old woman": 1.6}
BUILDS = (-1, -0.5, 0, 0.25, 0.4, 0.5, 0.6, 0.7, 1)
exe = str(Path(sys.argv[1]).resolve())
seed = sys.argv[2] if len(sys.argv) > 2 else "5"


def walk(job):
    cut, kind, build = job
    look = f"kind={kind}; build={build}; top=fitted; bottom=fitted; hair=bald; seed={seed}"
    done = subprocess.run([exe, look, str(TALL[kind]), cut], capture_output=True, text=True)
    told = [line for line in done.stdout.splitlines() if "deepest" in line]
    return done.returncode, told[0] if told else look + " " + cut + ": " + done.stdout[-300:] + done.stderr[-300:]


jobs = [(cut, kind, build) for cut in ("jacket", "coat") for kind in TALL for build in BUILDS]
bad = 0
with concurrent.futures.ThreadPoolExecutor(8) as pool:
    for code, line in pool.map(walk, jobs):
        bad += code != 0
        print("WRONG " if code else "      ", line, sep="", flush=True)
print(f"{len(jobs)} walks, {bad} wrong")
sys.exit(bad != 0)
