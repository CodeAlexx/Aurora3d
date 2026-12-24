"""The `scene3d build` command line from outside.   python toolkits/scene3d/buildings/tests/command_test.py SCENE3D_EXE"""
import json
import os
import subprocess
import sys
import tempfile

EXE = sys.argv[1]


def run(*args, code=0):
    done = subprocess.run([EXE, *args], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == code, (args, done.returncode, done.stdout, done.stderr)
    return done.stdout if code == 0 else done.stderr


def main():
    with tempfile.TemporaryDirectory() as folder:
        at = lambda name: os.path.join(folder, name)
        b = lambda *args, code=0: run("build", *args, code=code)
        assert "scene3d build ..." in b("help") and "scene3d build" in run("help")
        words = "a two-bedroom flat with an open kitchen, windows to the south"
        text = b("plan", words)
        assert text == b("plan", words, "--seed", "1") != b("plan", words, "--seed", "2")
        assert "open living kitchen" in text and "window bed1 south" in text and "roof flat" in text
        with open(at("plan.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        assert "m2" in b("check", at("plan.txt"))

        # From the words and from the printed plan comes the same building.
        one, two = at("one.json"), at("two.json")
        b(one, "add", "Home", "--words", words)
        b(two, "add", "Home", "--plan", at("plan.txt"))
        assert open(one).read() == open(two).read()
        run("check", one)
        assert "things" in b(one, "furnish", "--style", "cosy", "--seed", "4")
        ids = lambda path: {o["name"]: o["id"] for o in json.load(open(path))["objects"]}
        before = ids(one)
        said = b(one, "change", "high 0 2.9")
        assert "new" in said and "gone" in said, said
        after = ids(one)
        assert before == after, "a higher ceiling changes no name and no id"
        assert "0 new" in b(one, "form", "plain")
        full = b(one, "form", "full")
        assert not full.startswith("0 new")
        b(one, "form", "plain")
        assert {k for k in ids(one) if "-" not in k} == {k for k in before if "-" not in k}, "groups and things are the same after full and back"

        # What it draws and writes.
        b(one, "map", at("map.png"))
        assert open(at("map.png"), "rb").read(4) == b"\x89PNG"
        said = b(one, "views", "living", "--make", "yes", "--pixels", "320,180", "--count", "3")
        assert said.count("--aim") >= 2 and "through the wall" in said and "clear into" in said, said
        shots = json.load(open(one))["shots"]
        assert len(shots) >= 2 and shots[0]["width"] == 320
        assert "left out" in b(one, "wild", shots[-1]["name"], "--hide", "yes")
        assert json.load(open(one))["shots"][-1]["hide"]
        b(one, "wild", shots[-1]["name"], "--off", "yes")
        assert not json.load(open(one))["shots"][-1]["hide"]
        run("look", one, at("look.png"), "--count", "1")
        b(one, "look")
        assert json.load(open(at("one.look.json")))["schema"] == "air.studio.look"
        run("open", one, next(k for k in after if k.startswith("Door ") and "-" not in k), "door", "--to", "1")
        # A window opens outward by a quarter turn, and stays open when the plan changes.
        pane = next(k for k in after if k.startswith("Window ") and "-" not in k)
        run("open", one, pane, "window", "--to", "1")
        wing = lambda: next(o["turn"] for o in json.load(open(one))["objects"] if o["name"] == pane + "-window")
        turned = wing()
        assert abs(abs(turned[1] if isinstance(turned, list) else turned["y"]) - 0.7071) < 0.001, turned
        b(one, "change", "roof hip")
        assert wing() == turned

        # A garden goes along when the house changes, and goes when it is told to.
        assert "things" in b(one, "garden", "--style", "cottage", "--wide", "7")
        grown = lambda: [x for x in json.load(open(one))["notes"] if x["name"] == "nature.plant"]
        assert len(grown()) > 8
        b(one, "change", "roof gable")
        assert len(grown()) > 8 and "nothing wrong" in run("nature", "check", one)
        b(one, "look")
        look = json.load(open(at("one.look.json")))
        assert sum(1 for u in look["objects"] if u.get("pattern_from")) > 10
        b(one, "garden", "--off", "yes")
        assert not grown()

        # A sign with letters, a street, a town.
        b(at("shop.json"), "add", "--words", 'a bakery, sign "ROSA"', "--form", "full")
        shop = json.load(open(at("shop.json")))
        assert any('ROSA' in o["label"] for o in shop["objects"])
        assert "blocks and groups" in b(at("street.json"), "street", "--long", "40", "--mood", "old town")
        b(at("town.json"), "town", "--blocks", "1,1", "--seed", "3")
        names = lambda: [x["name"] for x in json.load(open(at("town.json")))["objects"] if x["name"].startswith("Town house ") and x["name"].count(" ") == 2 and "-" not in x["name"]]
        houses = names()
        b(at("town.json"), "house", houses[1], "--style", "brick", "--storeys", "4")
        run("remove", at("town.json"), houses[2])
        assert "1 house you had changed stayed" in b(at("town.json"), "retown", "--mood", "old town", "--tall", "3", "--cars", "0")
        assert len(names()) == len(houses) - 1, names()
        assert "brick" in b(at("town.json"), "show", houses[1])
        assert "a mood is one of" in b(at("town.json"), "retown", "--mood", "sleepy", code=1)
        run("check", at("street.json"))
        run("check", at("town.json"))

        # Rooms by their corners: a tower and a round wall from words and lines, back to rectangles, a person through a door in a round wall.
        round_ = at("round.json")
        b(round_, "add", "Villa", "--words", "a house with a round tower and a bay window", "--furnish", "yes")
        text = b(round_, "show")
        assert "room tower room corners" in text and " far " in text and " round " in text, text
        run("check", round_)
        with open(at("two.txt"), "w", encoding="utf-8") as f:
            f.write("plan Two\nstorey 2.6\nroom a living 0,0 6x5\nroom b bedroom 6,0 4x5\ndoor a b key d\nroof hip\n")
        two = at("bent.json")
        b(two, "add", "Two", "--plan", at("two.txt"))
        square = open(two).read()
        said = b(two, "change", "round a east 6")
        assert "0 gone" not in said or "changed" in said, said
        assert "corners 0,0 6,0 round 6 6,5 0,5" in b(two, "show")
        run("add", two, "actor", "Ana", "--at", "-2,0,0")
        run("open", two, "Door Living room to Bedroom", "door", "--to", "1")
        run("add", two, "walk", "Ana", "--start", "0", "--to", "3.5,0")
        run("check", two)
        b(two, "map", at("round.png"))
        assert "one point" in b(at("six.json"), "add", "--words", "a hexagonal pavilion") or "corners" in b(at("six.json"), "show")
        assert "cross" in b(two, "change", "corner a north-west 12,2", code=1)
        assert "at least" in b(two, "change", "round a south 1", code=1)
        b(two, "change", "round a east 0")
        assert "room a living 0,0 6x5" in b(two, "show") and square

        # Mistakes are told, nothing is written.
        held = open(one).read()
        assert "line 1" in b(one, "change", "door nowhere", code=1)
        assert "metres wide" in b(one, "change", "window living south wide 30", code=1)
        assert "form" in b(one, "form", "round", code=2)
        assert "--nonsense" in b(one, "furnish", "--nonsense", "1", code=2)
        assert "style" in b(one, "furnish", "--style", "baroque", "--again", "yes", code=1)
        assert "no scene file" in b(at("empty.json"), "furnish", code=1)
        run("new", at("empty.json"))
        assert "no building" in b(at("empty.json"), "furnish", code=1)
        assert "no room" in b(one, "views", "cellar", code=1)
        assert open(one).read() == held
        assert "needs a value" in b(one, "furnish", "--seed", code=2)
        assert "at most" in b("plan", "a house with 99 bedrooms", code=1)
        assert "moat" in b("plan", "a house with a moat")

        # On the way to the stairs somebody opens the shut door they go through, before they are there, and no other.
        walk = at("walk.json")
        run("new", walk)
        b(walk, "add", "House", "--words", "a house with 2 bedrooms, gabled")
        empty = open(walk).read()
        for place, door in ((" -2,0,-2", None), (" 2,0,-2", "Door Kitchen to Hall-door"), (" 2,0,2", "Door Hall to Living room-door")):
            open(walk, "w").write(empty)
            run("add", walk, "actor", "Ana", "--height", "1.68", "--at", place)
            assert "there at" in b(walk, "climb", "Ana", "--start", "1")
            made = json.load(open(walk))
            names = {o["id"]: o["name"] for o in made["objects"]}
            opened = [(names[t["target"]], t["keys"][-1]["time"]) for t in made["tracks"]]
            assert [n for n, _ in opened] == ([door] if door else []), (place, opened)
            first = made["walks"][0]
            assert all(1 <= time <= first["start"] + first["duration"] for _, time in opened), (place, opened)
    print("scene3d build command line: passed")


main()
