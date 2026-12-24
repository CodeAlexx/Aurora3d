"""The command line: descriptions and pictures of props, and the ready-made things and places.

  python tool_test.py SCENE3D_EXE
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def run(*words, code=0):
    done = subprocess.run([sys.argv[1], *words], capture_output=True, text=True)
    assert done.returncode == code, (words, done.returncode, done.stdout, done.stderr)
    return done.stdout + done.stderr


with tempfile.TemporaryDirectory() as folder:
    scene = str(Path(folder) / "s.json")
    run("new", scene, "--name", "Props")
    run("add", scene, "actor", "Ana", "--height", "1.7", "--at", "-0.6,0,0")
    run("add", scene, "table", "Table", "--at", "0.5,0,0")
    run("add", scene, "camera", "A", "--at", "0,1.4,4", "--aim", "0,0.8,0", "--mm", "30")
    run("add", scene, "shot", "One", "--camera", "A")
    before = Path(scene).read_text(encoding="utf8")
    assert "about" not in before
    run("set", scene, "Table", "--about", "round, of dark oak", "--picture", "C:/pictures/table.png")
    table = next(o for o in json.loads(Path(scene).read_text(encoding="utf8"))["objects"] if o["name"] == "Table")
    assert table["about"] == "round, of dark oak" and table["picture"] == "C:/pictures/table.png", table
    words = run("prompt", scene, "One")
    assert "round, of dark oak" in words and "<Picture 1> supplies the shape" in words, words
    run("set", scene, "Table", "--about", "", "--picture", "")
    assert Path(scene).read_text(encoding="utf8") == before, "taking them away gives the file from before"
    run("set", scene, "A", "--about", "a camera has none", code=2)
    text = run("help")
    assert "--about" in text and "--picture" in text
    print("scene3d command line: props with descriptions and pictures passed")

    # The library.
    everything = json.loads(run("library", "--json", "yes"))
    names = [x["name"] for x in everything["things"]]
    places = [x["name"] for x in everything["places"]]
    assert len(names) >= 60 and len(set(names)) == len(names) and len(places) >= 15, (len(names), len(places))
    listing = run("library")
    assert all(f"  {name} " in listing for name in names + places)
    assert "sofa" in run("library", "couch") and "cafe " in run("library", "coffee shop")
    assert "bicycle" not in run("library", "--kind", "kitchen")
    run("library", "zzzz", code=1)

    def read(path):
        return json.loads(Path(path).read_text(encoding="utf8"))

    # Every thing goes in, the file loads, and check has nothing against it.
    one = str(Path(folder) / "things.json")
    run("new", one)
    for i, name in enumerate(names):
        run("add", one, name, f"Thing {i}", "--at", f"{i * 30},0,0", "--yaw", str(i * 7 % 360))
    run("list", one)
    # The kinds the command line had before are as they were.
    run("add", one, "chair", "Old chair", "--at", "0,0,50")
    made = read(one)
    from_library = {n["owner"] for n in made["notes"] if n["name"] == "library"}
    sofa, chair = (next(o["id"] for o in made["objects"] if o["name"] == n) for n in ("Thing 0", "Old chair"))
    assert sofa in from_library and chair not in from_library

    # A sofa: seats, sizes, refusals.
    two = str(Path(folder) / "sofa.json")
    run("new", two)
    run("add", two, "sofa", "Sofa", "--at", "1,0,2", "--yaw", "90")
    run("add", two, "actor", "Ana", "--height", "1.7")
    run("add", two, "actor", "Ben", "--height", "1.85")
    assert "seat 2" in run("spots", two, "Sofa")
    run("place", two, "Ana", "sit-on", "Sofa")
    run("place", two, "Ben", "sit-on", "Sofa.seat 2")
    ana, ben = read(two)["actors"]
    assert ana["pose"] == ben["pose"] == "sit" and abs(ana["at"][2] - ben["at"][2]) > 0.4, (ana, ben)
    before = read(two)
    run("set", two, "Sofa", "--size", "3,0.8,0.95")
    after = read(two)
    ids = lambda s: next(o["id"] for o in s["objects"] if o["name"] == "Sofa")
    assert ids(before) == ids(after) and before["objects"] != after["objects"]
    kept = Path(two).read_text(encoding="utf8")
    run("set", two, "Sofa", "--size", "90,0.8,0.95", code=1)
    run("add", two, "sofa", "Bad", "--size", "nan,1,1", code=2)
    run("add", two, "no-such-thing", "Bad", code=2)
    run("place", two, "Ana", "sit-on", "Sofa.seat 9", code=1)
    assert Path(two).read_text(encoding="utf8") == kept, "a refusal leaves the file alone"

    # Things that open, drive and are carried.
    three = str(Path(folder) / "moves.json")
    run("new", three)
    run("add", three, "door", "Door")
    run("add", three, "car", "Car", "--at", "5,0,0")
    run("add", three, "handbag", "Bag", "--at", "-3,0,0")
    run("add", three, "actor", "Ana", "--height", "1.7", "--at", "-3,0,1")
    assert "door" in run("spots", three, "Door") and "when it drives" in run("spots", three, "Car")
    run("open", three, "Door", "door", "--to", "0.5")
    run("open", three, "Door", "door", "--to", "1", "--from", "0.5", "--start", "0", "--duration", "2")
    run("drive", three, "Car", "--by", "4", "--start", "0", "--duration", "3")
    run("grab", three, "Bag", "Ana", "--start", "0", "--duration", "2")
    assert sum(len(t["keys"]) for t in read(three)["tracks"]) > 12
    kept = Path(three).read_text(encoding="utf8")
    run("open", three, "Door", "door", "--to", "7", code=1)
    run("open", three, "Door", "lid", "--to", "1", code=1)
    run("drive", three, "Car", "--by", "4", "--start", "0", "--duration", "0", code=1)
    assert Path(three).read_text(encoding="utf8") == kept

    # Every command the help names is known, and so are the camera's; a word that is none is not.
    commands = {line.split()[0] for line in run("help").splitlines() if re.match(r"  [a-z]", line)}
    for line in run("help").splitlines():
        for more in re.findall(r"\| ([a-z-]+) FILE", line) if re.match(r"  [a-z]", line) else []:
            commands.add(more)
    assert {"storyboard", "camera", "stars", "asteroids", "model", "rig", "sim", "look", "add"} <= commands and len(commands) >= 45, sorted(commands)
    for name in sorted(commands):
        done = subprocess.run([sys.argv[1], name], capture_output=True, text=True, encoding="utf8")
        assert "is no command" not in done.stdout + done.stderr, f"the help names {name}, the program does not know it"
    assert "is no command" in subprocess.run([sys.argv[1], "dance"], capture_output=True, text=True, encoding="utf8").stderr

    # Every place, with people, has nothing to warn about.
    for place in places:
        there = str(Path(folder) / f"{place}.json")
        empty = place == "deep-space"  # nobody stands in open space
        run("new", there, "--place", place, "--people", "yes")
        made = read(there)
        assert 2 <= len(made["cameras"]) <= 4 and len(made["actors"]) == (0 if empty else 2), place
        assert run("check", there) == "Nothing to warn about.\n", place
    run("add", there, "place", "Cafe", "--place", "cafe")
    # Seeing without a graphics card, and lists one can read.
    sheet, plan = Path(folder) / "sheet.png", Path(folder) / "plan.png"
    run("look", there, str(sheet), "--count", "3", "--high", "64")
    run("map", there, str(plan), "--size", "200")
    assert sheet.read_bytes()[:4] == plan.read_bytes()[:4] == b"\x89PNG"
    run("look", there, str(sheet), "--count", "0", code=1)
    run("look", there, str(sheet), "--count", "-1", code=2)
    run("look", there, str(sheet), "--shots", "nobody", code=1)
    run("map", there, str(plan), "--size", "9999999", code=2)
    short, long = run("list", there), run("list", there, "--all", "yes")
    assert len(short.splitlines()) * 4 < len(long.splitlines()) and ", at " in short

    # Acts: what they print, what they refuse, and that a refusal leaves the file alone.
    act = str(Path(folder) / "act.json")
    run("new", act, "--place", "kitchen", "--shots", "no")
    assert not read(act)["shots"] and read(act)["cameras"]
    run("add", act, "actor", "Ana", "--height", "1.7")
    run("add", act, "actor", "Ben", "--height", "1.8", "--color", "#c85020", "--at", "0,0,1.7")
    run("place", act, "Ana", "stand-at", "Kitchen.mark 1", "--gap", "0")
    said = run("add", act, "walk", "Ana", "--start", "0", "--to", "Kitchen.mark 2")
    assert " until " in said, said
    ends = float(said.split()[-1])
    kept = Path(act).read_bytes()
    assert "in the way" in run("add", act, "walk", "Ben", "--start", "0", "--to", "-3.6,1.5", code=1)
    assert "still walking until" in run("take", act, "Pot", "Ana", "--start", str(ends - 0.5), code=1)
    assert "cm short" in run("take", act, "Mug", "Ana", "--start", str(ends + 9), code=1)
    assert "is the earliest" in run("hug", act, "Ben", "Ana", "--start", "0.5", code=1)
    run("does", act, "Ana", "winks at {Nobody}", "--start", "1", code=1)
    run("does", act, "Ana", "winks at {Ben", "--start", "1", code=2)
    run("add", act, "pose", "Ana", "--start", "1", "--pose", "fly", code=1)
    run("add", act, "walk", "Ana", "--start", "9", "--to", "0,1.7", "--pace", "hop", code=2)
    run("say", act, "Ana", "Hello", "--start", "nan", code=2)
    run("say", act, "Ana", " ", "--start", "1", code=2)
    run("hug", act, "Ana", "Ben", code=2)
    assert Path(act).read_bytes() == kept, "a refusal leaves the file alone"
    run("does", act, "Ana", "winks at {Ben}", "--start", "1", "--duration", "0.5")
    run("say", act, "Ben", "Who, me?", "--start", "2")
    # A camera and a shot may have one name.
    run("add", act, "camera", "One")
    run("add", act, "shot", "One", "--camera", "One", "--room", "Kitchen")
    run("frame", act, "One", "two-shot", "--on", "Ana,Ben")
    text = run("prompt", act, "One")
    assert "winks at <Subject 2>" in text and 'says: "Who, me?"' in text and '?".' not in text, text
    print("scene3d command line: pictures and acts passed")
    run("new", str(Path(folder) / "none.json"), "--place", "moon", code=1)
    assert not (Path(folder) / "none.json").exists()
    print(f"scene3d command line: {len(names)} things and {len(places)} places passed")
