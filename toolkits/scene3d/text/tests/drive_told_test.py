"""The prompt of a drive through a built street says what happens: a swerve round a van in its parts, the people by their sides, the parked cars once.
It looks for facts, not for a wording. Everything is built here from commands; only the camera's keyframes are written into the file.

  python drive_told_test.py SCENE3D_EXE
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

wrong = done = 0


def run(*words):
    said = subprocess.run([sys.argv[1], *map(str, words)], capture_output=True, text=True, encoding="utf-8")
    assert said.returncode == 0, (words, said.stdout, said.stderr)
    return said.stdout


def check(good, what, text=""):
    global wrong, done
    done += 1
    if not good:
        wrong += 1
        print("WRONG:", what, "|", text[:1500])


with tempfile.TemporaryDirectory() as folder:
    f = pathlib.Path(folder) / "swerve.json"
    run("new", f, "--name", "Swerve")
    run("build", f, "street", "Street", "--mood", "old town", "--seed", "3", "--long", "160", "--cars", "0.75")
    run("add", f, "sports-car", "Car", "--at", "-60,-0.12,1.63", "--yaw", "90")
    run("set", f, "Car", "--color", "16,16,18")
    run("add", f, "actor", "Woman", "--height", "1.68", "--at", "0,0,9", "--color", "150,80,40", "--label", "a woman in a leather jacket")
    run("add", f, "actor", "Man", "--height", "1.8", "--at", "2,0,9", "--color", "60,110,150", "--label", "a man in a grey sweater")
    run("place", f, "Woman", "sit-on", "Car.seat")
    run("place", f, "Man", "sit-on", "Car.seat 2")
    run("add", f, "van", "Van", "--at", "-14,-0.12,1.75", "--yaw", "90")
    run("move", f, "Car", "go", "--start", "0", "--to", "55,1.63", "--speed", "11", "--swerve", "yes")
    run("nature", "sky", f, "date=2026-10-10", "time=18:40", "lat=48", "lon=11", "zone=2", "clouds=0.6")
    run("nature", "weather", f, "wet=1")
    world = json.loads(f.read_text("utf-8"))
    street = [o["id"] for o in world["objects"] if o["name"] == "Street"][0]
    car = [o["id"] for o in world["objects"] if o["name"] == "Car"][0]
    keys = [t for t in world["tracks"] if t["target"] == car and t["channel"] == "position"][0]["keys"]

    def along(time):
        for a, b in zip(keys, keys[1:]):
            if a["time"] <= time <= b["time"]:
                u = (time - a["time"]) / (b["time"] - a["time"])
                return a["value"][0] + (b["value"][0] - a["value"][0]) * u
        return keys[-1]["value"][0]

    # The shot is the five seconds round the van; the camera goes backward ahead of the car.
    start = next(k["time"] for k in keys if k["value"][0] > -14) - 2.6
    run("add", f, "camera", "Ahead", "--at", f"{along(start) + 6.5},1.25,1.2", "--aim", f"{along(start)},0.7,1.6", "--mm", "32")
    run("add", f, "shot", "Swerve", "--camera", "Ahead", "--room", "Street", "--start", start, "--frames", "124", "--pixels", "832,480")
    world = json.loads(f.read_text("utf-8"))
    camera = [c["id"] for c in world["cameras"] if c["name"] == "Ahead"][0]
    for name, far, high, side in (("position", 6.5, 1.25, 1.2), ("aim", 0.0, 0.7, 1.6)):
        world["tracks"].append({"id": world["next_id"], "target": camera, "channel": name, "keys": [
            {"time": start + 5.2 * i / 20, "ease": "linear", "value": [along(start + 5.2 * i / 20) + far, high, side]} for i in range(21)]})
        world["next_id"] += 1
    f.write_text(json.dumps(world), "utf-8")
    told = run("prompt", f, "Swerve")
    shot = told.split("[Shot 1] ")[-1].split("\n")[0]
    sound = told.split("overall_soundscape:")[1]
    names = dict((what, mark) for mark, what in re.findall(r"^(<Subject \d+>) is the ([a-z ]+)", told, re.M))
    van, sports = names.get("van", "?"), names.get("sports car", names.get("car", "?"))
    check(van != "?" and sports != "?", "the car and the van have their lines", told)
    check("rain on" not in sound and "rain against" not in sound, "no rain falls on a road that is only wet", sound)
    check("window" not in shot and "inside it is dry" not in told, "a street is out of doors", shot)
    parts = [(float(a), float(b), words) for a, b, words in re.findall(r"From ([\d.]+) to ([\d.]+) seconds " + re.escape(sports) + r" (.*?)\. ", shot)]
    check(len(parts) >= 4 and all(a[1] <= b[0] + 0.05 for a, b in zip(parts, parts[1:])), "the drive in its parts, one after the other", str(parts))
    out = [p for p in parts if "pulls out" in p[2]]
    back = [p for p in parts if "back" in p[2] and "swings" in p[2]]
    check(len(out) == 1 and len(back) == 1 and out[0][1] <= back[0][0], "out and back", str(parts))
    if out and back:
        sides = [("right" if "right of the frame" in p[2] else "left") for p in (out[0], back[0])]
        check(sides[0] != sides[1], "back to the other side", str(sides))
    check(any(van in p[2] and "stands still" in p[2] for p in parts), "the van stands still", str(parts))
    check(told.count("arked cars") >= 1 and told.count("ordinary cars, empty, standing still") == 1, "the parked cars once", told)
    woman, man = "<Subject 1>", "<Subject 2>"
    one = re.search(re.escape(woman) + r" is [^.]*to the (left|right) of " + re.escape(man), shot)
    two = re.search(re.escape(man) + r" is [^.]*to the (left|right) of " + re.escape(woman), shot)
    check(one and two and one[1] != two[1], "each of the two by their side", shot)
    check(re.search(r"The camera stays in front of " + re.escape(sports) + r" and moves backward with it", shot) and "pulls back" not in shot, "the camera stays ahead of the car", shot)
    check("{" not in told and "  " not in told, "no loose ends", told)
    asked = run("check", f)
    check("runs out of the picture" not in asked, "nothing against a van the camera only passes", asked)
    # Drawn in detail, a car keeps its outline.
    run("detail", f, "Car")
    told = run("prompt", f, "Swerve")
    check("where the black car shape is in <Video 1>, and has exactly its outline" in told and "the outline of " + sports + " stays" in told, "the outline of a car drawn in detail", told)
    check("movement and the outline carry over from the black car shape" in told, "also where it says what is kept", told)
    # Copied without its folder: one line for all the files that are not there.
    alone = pathlib.Path(folder) / "alone" / "swerve.json"
    alone.parent.mkdir()
    alone.write_bytes(f.read_bytes())
    asked = run("check", alone)
    check(asked.count("missing") == 1 and "model files of this scene are missing; they belong in the folder scene3d-models beside it" in asked and "there is no file" not in asked, "one line for missing files", asked)
print(f"a drive in words: {done - wrong} of {done} passed")
sys.exit(1 if wrong else 0)
