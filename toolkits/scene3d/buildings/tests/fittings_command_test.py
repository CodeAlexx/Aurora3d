"""Curtains, radiators, sockets and cables from the command line.   python toolkits/scene3d/buildings/tests/fittings_command_test.py SCENE3D_EXE [EXE_BEFORE]
EXE_BEFORE: a build from before there were any; then buildings without them must come out the same, letter for letter."""
import json
import os
import subprocess
import sys
import tempfile


def run(exe, *args, code=0):
    done = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == code, (args, done.returncode, done.stdout, done.stderr)
    return done.stdout if code == 0 else done.stderr


def same_as_before(old, new, folder):
    for i, words in enumerate(["a two-bedroom flat with an open kitchen, windows to the south", "a brick house with 4 bedrooms, a garage and a balcony, 140 m2", "a bakery", "an office for 20 people"]):
        made = []
        for exe in (old, new):
            path = os.path.join(folder, "same%d.json" % i)
            for left in (path, path.replace(".json", ".look.json")):
                if os.path.exists(left):
                    os.remove(left)
            plan = run(exe, "build", "plan", words, "--seed", str(i + 1))
            said = run(exe, "build", path, "add", "Home", "--words", words, "--seed", str(i + 1), "--furnish", "yes", "--form", "full" if i % 2 else "plain", "--ground", "6")
            said += run(exe, "build", path, "change", "high 0 2.9")
            said += run(exe, "build", path, "show", "--json", "yes")
            run(exe, "build", path, "look")
            if i < 2:
                said += run(exe, "build", path, "views", "living", "--make", "yes")
                shot = json.load(open(path, encoding="utf-8"))["shots"][0]["name"]
                said += run(exe, "prompt", path, shot)
            made.append((plan, said, open(path, encoding="utf-8").read(), open(path.replace(".json", ".look.json"), encoding="utf-8").read()))
        for part, a, b in zip(("the plan", "what is said", "the scene", "the look"), *made):
            assert a == b, (words, part, "is not what it was")
    print("four buildings are what they were")


def main():
    exe = sys.argv[1]
    with tempfile.TemporaryDirectory() as folder:
        if len(sys.argv) > 2:
            same_as_before(sys.argv[2], exe, folder)
        at = lambda name: os.path.join(folder, name)
        b = lambda *args, code=0: run(exe, "build", *args, code=code)
        assert "curtains house|ROOM|WINDOW" in b("help")
        one = at("one.json")
        said = b(one, "add", "Home", "--words", "a two-bedroom flat with heavy closed curtains, ribbed radiators and sockets", "--seed", "2", "--furnish", "yes")
        assert "not understood" not in said, said
        text = b(one, "show")
        assert "curtains house open 0\n" in text and "radiators house ribbed\n" in text and "sockets house\n" in text, text
        names = lambda: [o["name"] for o in json.load(open(one, encoding="utf-8"))["objects"]]
        assert "Light switch Kitchen" in names(), "a door without a hand of wall beside it has its switch round the corner"
        assert "Curtains Living room" in names() and "Radiator Living room" in names() and "Light switch Living room" in names()
        spots = lambda: {o["name"]: o["at"] for o in json.load(open(one, encoding="utf-8"))["objects"]}

        # One leaf by the usual command, a room at once, and over time.
        run(exe, "open", one, "Curtains Living room", "curtain", "--to", "1")
        before = spots()
        assert "window" in b(one, "draw", "--of", "living", "--to", "0.5")
        moved = {k for k, v in spots().items() if v != before.get(k)}
        assert moved and all(k.startswith("Curtains Living room") for k in moved), moved
        b(one, "draw", "--to", "0", "--start", "1", "--seconds", "2")
        assert any(t["channel"] == "position" for t in json.load(open(one, encoding="utf-8"))["tracks"])
        assert "keyframes" in b(one, "draw", "--to", "1", code=1)
        assert "0 (shut)" in b(one, "draw", "--to", "3", code=1)
        assert "--to" in b(one, "draw", code=1)
        assert "attic" in b(one, "draw", "--of", "attic", "--to", "1", "--seconds", "1", code=1)

        # Cables.
        said = b(one, "cable", "all")
        assert "cable" in said, said
        cables = [n for n in names() if n.endswith(" cable")]
        assert cables
        lamp = cables[0][:-6]
        b(one, "cable", lamp, "--extra", "0.5")
        assert len([n for n in names() if n.endswith(" cable")]) == len(cables)
        assert "1 cable gone" in b(one, "cable", lamp, "--off", "yes")
        assert "nothing called" in b(one, "cable", "Moon", code=1)
        assert "does not know --colour" in b(one, "cable", lamp, "--colour", "red", code=2)

        # Out to a model file: as cloth, not as a box of 24 corners.
        run(exe, "export", one, at("one.glb"), "--only", "Curtains Living room")
        raw = open(at("one.glb"), "rb").read()
        head = json.loads(raw[20:20 + int.from_bytes(raw[12:16], "little")])
        assert max(a["count"] for a in head["accessors"]) > 200, "folds go out"

        # A person's own mistakes, told by line.
        assert "striped" in b(one, "change", "curtains living striped", code=1)
        assert "way through" in b(one, "change", "curtains door:living|hall", code=1)
        b(one, "change", "curtains house none; radiators bed1 none")
        assert "Curtains Living room" not in names()
        run(exe, "check", one)
        b(one, "look", at("one.look.json"))

        # Poles in an empty scene, and a wire of one's own.
        street = at("street.json")
        assert "3 poles" in b(street, "poles", "--from", "-30,0,0", "--to", "30,0,0", "--sag", "0.8")
        b(street, "cable", "Pole.wire 1", "--to", "Pole 3.wire 3", "--sag", "1")
        assert "at least a metre" in b(street, "poles", "--from", "0,0,0", "--to", "0,0,0", code=1)
        assert "say where" in b(street, "poles", "--from", "0,0,0", code=1)
        run(exe, "check", street)
        run(exe, "map", street, at("street.png"))
    print("fittings from the command line: all right")


main()
