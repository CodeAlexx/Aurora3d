"""Vehicles and animals in their detailed form in exported models: scenes with driving, steering, doors that open, towing and running animals,
each compared point by point with what the renderers draw (near_export.ai), and what the export says and does not say about them.

  python near_export_test.py SCENE3D_EXE NEAR_EXPORT_EXE
"""
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    tool, compare = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    folder = Path(tempfile.mkdtemp())
    wrong = 0

    def do(*words, fails=False):
        done = subprocess.run([str(tool), *map(str, words)], capture_output=True, text=True, encoding="utf8", cwd=folder)
        if (done.returncode != 0) != fails:
            raise SystemExit(f"{words}: {done.stdout}{done.stderr}")
        return done.stdout + done.stderr

    def scene(name, *steps):
        do("new", f"{name}.json")
        for step in steps:
            do(step[0], f"{name}.json", *step[1:])
        return f"{name}.json"

    # Model files bend a skin by mixing where each bone takes it; the renderers keep its volume in deep bends, so animals differ a little there.
    vehicles = [
        ("car", 0.01, 24, [("add", "car", "Red", "--at", "2,0,3"), ("detail", "Red"),
                           ("move", "Red", "ahead", "--start", 0, "--by", 6), ("move", "Red", "turn", "--start", 4, "--by", 40)]),
        ("still", 0.002, 24, [("add", "car", "Red", "--at", "1,0,1", "--yaw", -70), ("detail", "Red")]),
        ("bus", 0.01, 24, [("add", "bus", "Bus", "--at", "0,0,-3"), ("detail", "Bus"), ("move", "Bus", "ahead", "--by", 6, "--start", 0)]),
        ("motorbike", 0.01, 24, [("add", "motorbike", "Bike", "--at", "0,0,-3"), ("detail", "Bike"), ("move", "Bike", "ahead", "--by", 6, "--start", 0)]),
        ("doors", 0.01, 24, [("add", "car", "Red", "--at", "0,0,-3", "--yaw", 20), ("detail", "Red"),
                             ("open", "Red", "door", "--from", 0, "--to", 1, "--start", 1, "--duration", 2),
                             ("open", "Red", "door 4", "--from", 0, "--to", 0.5, "--start", 2, "--duration", 1),
                             ("move", "Red", "ahead", "--by", 5, "--start", 0)]),
        ("driver", 0.01, 24, [("add", "car", "Red", "--at", "0,0,-3"), ("detail", "Red"), ("add", "actor", "Ann", "--height", 1.7, "--at", "3,0,0"),
                              ("place", "Ann", "sit-on", "Red.seat"), ("move", "Red", "ahead", "--by", 5, "--start", 0)]),
        ("dog", 0.02, 24, [("add", "dog", "Rex", "--at", "0,0,-3"), ("detail", "Rex"), ("move", "Rex", "run", "--to", "5,-9", "--start", 0)]),
        ("horse", 0.02, 24, [("add", "horse", "Moss", "--at", "1,0,-3", "--yaw", 40), ("detail", "Moss"), ("move", "Moss", "walk", "--to", "3,-9", "--start", 0)]),
        ("bird", 0.03, 24, [("add", "bird", "Pip", "--at", "1,0,-3"), ("detail", "Pip"), ("move", "Pip", "fly", "--to", "3,3,-9", "--start", 0)]),
        ("person", 0.005, 24, [("add", "actor", "Ann", "--height", 1.7, "--at", "1,0,-2", "--yaw", 30), ("set", "Ann", "--style", "Person", "--person", "kind=woman; hair=long"),
                              ("add", "look", "Ann", "--start", 0, "--duration", 2, "--to", "3,1.6,4")]),
        ("ship", 0.01, 24, [("add", "shuttle", "Kite", "--at", "0,0,-9"), ("detail", "Kite"), ("move", "Kite", "take-off", "--start", 0)]),
    ]
    for name, most, rate, steps in vehicles:
        try:
            file = scene(name, *steps)
            done = subprocess.run([str(compare), str(folder / file), str(most), str(rate), *(["close"] if name == "person" else [])], capture_output=True, text=True, encoding="utf8")
            good = done.returncode == 0
            print(name, "passed" if good else "FAILED", "" if good else "\n" + done.stdout + done.stderr[-600:])
            said = do("export", file, f"{name}.glb")
            if "plain one" in said:
                good = False
                print("  still says it goes out plain:", said)
            wrong += not good
        except SystemExit as why:
            print(name, "FAILED", str(why)[:500])
            wrong += 1
    print(f"scene3d near export: {len(vehicles) - wrong} of {len(vehicles)} passed   {folder}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
