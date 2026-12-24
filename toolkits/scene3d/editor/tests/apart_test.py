"""Fire and smoke worked out in a process of its own: whole, stopped and taken up, ended once, ended every time, and the window closed meanwhile.
All that end well give the same file, also the command line, which does it in one process. Needs the card.

  python apart_test.py DRIVE_EXE SCENE3D_FLUID_EXE NEW_FOLDER
"""
import hashlib
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
drive, tool, root = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
bad = 0


def play(name, script, kills):
    """Plays a script in a new folder; ends the other process `kills` times, a moment after it has begun."""
    global bad
    folder = root / name
    (folder / "t").mkdir(parents=True)
    shutil.copy(HERE / script, folder)
    seen, over = [], threading.Event()

    def watch():
        while not over.is_set() and len(seen) < kills:
            for file in (folder / "t" / "home" / "beside").glob("*/pid"):
                try:
                    pid = int(file.read_text())
                except (OSError, ValueError):
                    continue
                if pid not in seen and pid != os.getpid() and "fluids.bake" in (file.parent / "head").read_text():
                    time.sleep(4)
                    os.kill(pid, signal.SIGTERM)
                    seen.append(pid)
            time.sleep(0.05)

    helper = threading.Thread(target=watch)
    helper.start()
    began = time.monotonic()
    done = subprocess.run([str(drive), script, "--home", "t/home", "--packages", "t/pk", "--size", "1280", "720"], cwd=folder, capture_output=True, text=True)
    took = time.monotonic() - began
    over.set()
    helper.join()
    if not (folder / "t" / "fa").exists():
        sys.exit(f"{name}: the program did not begin, exit {done.returncode}: {(done.stdout + done.stderr)[-800:]}")
    made = [p for p in (folder / "t" / "fa").iterdir() if p.suffix not in (".json", ".png") and ".new" not in p.name]
    print_ = hashlib.sha256(made[0].read_bytes()).hexdigest()[:16] if made else "none"
    left = [p.name for p in (folder / "t" / "home" / "beside").glob("*")] if (folder / "t" / "home" / "beside").exists() else []
    if done.returncode or len(seen) != kills:
        bad += 1
    print(f"{name}: exit {done.returncode}, ended {len(seen)} of {kills}, {took:.0f} s, file {print_}, left beside {left}", flush=True)
    for line in done.stdout.splitlines():
        if "WRONG" in line or "checks" in line or "longest" in line:
            print("   ", line, flush=True)
    return print_


whole = play("whole", "fire_apart.txt", 0)
same = {"stopped": play("stopped", "fire_stop.txt", 0), "ended_once": play("ended_once", "fire_apart.txt", 1)}
play("ended_twice", "fire_twice.txt", 2)
play("closed", "fire_closed.txt", 0)
scene = root / "tool" / "camp.json"
scene.parent.mkdir()
shutil.copy(root / "whole" / "t" / "fa" / "camp.json", scene)
subprocess.run([str(tool), "bake", str(scene)], check=True, capture_output=True)
made = [p for p in scene.parent.iterdir() if p.suffix != ".json"]
same["command line"] = hashlib.sha256(made[0].read_bytes()).hexdigest()[:16]
for name, print_ in same.items():
    if print_ != whole:
        bad += 1
        print("WRONG:", name, "gave another file:", print_, "and not", whole)
print("apart:", "passed" if bad == 0 else f"{bad} wrong")
sys.exit(bad != 0)
