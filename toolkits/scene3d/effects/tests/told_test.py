"""What a prompt, `who` and `check` say about the copies of an effect, and what happens to an effect whose thing is taken away or copied.

  python told_test.py SCENE3D_EXE
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run(*words, code=0):
    done = subprocess.run([sys.argv[1], *words], capture_output=True, text=True, encoding="utf8")
    if code is not None:
        assert done.returncode == code, (words, done.returncode, done.stdout, done.stderr)
    return done.stdout + done.stderr


wrong = 0


def check(good, what, said=""):
    global wrong
    if not good:
        wrong += 1
        print("WRONG:", what, "|", str(said)[:700])


def start(folder, name):
    scene = str(Path(folder) / name)
    run("new", scene, "--name", "Told")
    run("add", scene, "actor", "Ana", "--label", "a young woman", "--height", "1.7", "--at", "0,0,0")
    run("add", scene, "camera", "A", "--at", "0,1.6,7", "--aim", "0,0.9,0", "--mm", "24")
    run("add", scene, "shot", "One", "--camera", "A", "--duration", "5")
    return scene


def ids(scene):
    return {o["name"]: o["id"] for o in json.loads(Path(scene).read_text(encoding="utf8"))["objects"]}


def graph(scene, name):
    world = json.loads(Path(scene).read_text(encoding="utf8"))
    owner = [o["id"] for o in world["objects"] if o["name"] == name][0]
    return [n["text"] for n in world["notes"] if n["owner"] == owner and n["name"] == "effects.graph"][0]


with tempfile.TemporaryDirectory() as folder:
    # Balls that pop up round somebody on beats.
    a = start(folder, "balls.json")
    plain = run("prompt", a, "One")
    run("effect", "new", a, "Balls", "place = ring radius=1.6 many=12", "beat = pulse beats=0.5,1.7,2.9 fade=0.6",
        "ball = copy at=place shape=sphere wide=0.3", "grow in=ball by=beat")
    said = run("prompt", a, "One")
    check(said != plain and "a ring of twelve balls" in said, "the prompt names the copies", said)
    check("pops up out of nothing" in said and "on each beat, at 0.5, 1.7 and 2.9 seconds" in said, "and says when", said)
    check("around <Subject 1>" in said, "and round whom", said)
    check("twelve balls" in run("who", a, "One"), "who speaks of them", run("who", a, "One"))
    check("Balls: the guide clip shows its copies" in run("check", a), "check warns without a label", run("check", a))
    run("effect", "tell", a, "Balls", "label", "twelve glowing balls", code=None)
    said = run("prompt", a, "One")
    check("twelve glowing balls" in said and "a ring of twelve" not in said, "a label goes first", said)
    check("guide clip shows its copies" not in run("check", a), "a label ends the warning", run("check", a))
    run("effect", "tell", a, "Balls", "does", "burst into sparks", code=None)
    said = run("prompt", a, "One")
    check("burst into sparks, on each beat, at 0.5" in said and "out of nothing" not in said, "own words for what they do", said)
    run("effect", "tell", a, "Balls", "guide", "out", code=None)
    check(run("prompt", a, "One") == plain, "left out of guide clips, the prompt is as it was", run("prompt", a, "One"))
    check(run("effect", "count", a, "Balls", "--time", "0.5").startswith("12 "), "they are still made everywhere else")

    # Time without beats; the words follow what is measured.
    b = start(folder, "row.json")
    run("effect", "new", b, "Posts", "way = line through=-3,-1;3,-1 every=1", "late = order to=2", "up = ease after=late start=0.5 over=0.5",
        "post = copy at=way shape=box wide=0.2 high=1.5 deep=0.2", "grow in=post by=up")
    said = run("prompt", b, "One")
    check("a row of seven boxes" in said and "appears out of nothing, one after another" in said, "a row that grows", said)
    run("effect", "new", b, "Dust", "at = grid across=3 along=3 gap=0.5 z=1", "gone = ease start=1 over=2", "bit = copy at=at shape=sphere wide=0.2", "dissolve in=bit by=gone")
    said = run("prompt", b, "One")
    check("breaks up, drifts away and vanishes" in said, "copies that dissolve", said)
    # Out of the picture there is nothing to say.
    run("effect", "new", b, "Behind", "at = ring z=40 radius=1", "copy at=at shape=capsule")
    said = run("prompt", b, "One")
    check("rounded posts" not in said, "copies behind the camera are not told", said)

    # Copied words are words: called so, and as letters whose shape stays.
    e = start(folder, "words.json")
    run("add", e, "box", "Title", "--size", "1,0.3,0.1", "--at", "0,1,-30", "--label", 'the words "AURORA, 3D"')
    run("effect", "new", e, "Ring", "at = ring radius=2 many=5 y=1", "copy at=at of=" + str(ids(e)["Title"]))
    said = run("prompt", e, "One")
    check('a ring of the words "AURORA, 3D", five times' in said, "a ring of words, five times", said)
    check("Ring: the guide clip" not in run("check", e), "copied words need no other words", run("check", e))
    check("letters in <Video 1> are retained" in said and "Words and signs in it" in said, "and their shape stays", said)

    # A thing an effect speaks of.
    c = start(folder, "house.json")
    run("add", c, "box", "House", "--size", "1,1,1", "--at", "3,0.5,-2")
    house = str(ids(c)["House"])
    run("effect", "new", c, "Lamps", "at = ring radius=3", "far = near of=" + house + " reach=4", "one = copy at=at shape=sphere wide=0.2", "grow in=one by=far")
    said = run("remove", c, "House", code=None)
    check("House" in ids(c) and "Lamps" in said, "a thing that is used stays, and it says why", said)
    broken = str(Path(folder) / "broken.json")
    Path(broken).write_text(Path(c).read_text(encoding="utf8").replace("near of=" + house, "near of=9999"), encoding="utf8")
    said = run("effect", "check", broken, code=None)
    check("Lamps" in said and "9999" in said, "near without its thing is an error", said)
    said = run("check", broken, code=None)
    check("Lamps: this effect makes no copies" in said, "and scene3d check says so", said)
    gone = str(Path(folder) / "gone.json")
    run("effect", "new", c, "Houses", "at = ring radius=6", "copy at=at of=" + house)
    Path(gone).write_text(Path(c).read_text(encoding="utf8").replace("at=at of=" + house, "at=at of=9999"), encoding="utf8")
    check("Houses: this effect makes no copies" in run("check", gone, code=None), "the same for a copy of nothing", run("check", gone, code=None))

    # A group with an effect and the thing it copies, copied as a whole.
    d = start(folder, "group.json")
    run("add", d, "group", "Corner")
    run("add", d, "box", "Pot", "--size", "0.3,0.4,0.3", "--at", "0,0.2,0", "--parent", "Corner")
    pot = str(ids(d)["Pot"])
    run("effect", "new", d, "Pots", "at = ring radius=1", "copy at=at of=" + pot)
    world = json.loads(Path(d).read_text(encoding="utf8"))
    corner = [o["id"] for o in world["objects"] if o["name"] == "Corner"][0]
    for o in world["objects"]:
        if o["name"] == "Pots":
            o["parent"] = corner
    Path(d).write_text(json.dumps(world), encoding="utf8")
    run("copy", d, "Corner", "--by", "3,0,0")
    world = json.loads(Path(d).read_text(encoding="utf8"))
    notes = [n["text"] for n in world["notes"] if n["name"] == "effects.graph"]
    pots = [str(o["id"]) for o in world["objects"] if o["name"].startswith("Pot") and not o["name"].startswith("Pots")]
    check(len(notes) == 2 and len(pots) == 2 and "of=" + pots[0] + '"' in notes[0] and "of=" + pots[1] + '"' in notes[1], "the copy copies its own pot", (pots, notes))
print("effects in words:", "all right" if wrong == 0 else f"{wrong} wrong")
sys.exit(1 if wrong else 0)
