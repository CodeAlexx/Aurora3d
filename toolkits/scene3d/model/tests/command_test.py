"""The `scene3d model` command line from outside: example scripts, wrong words, undoing nothing, files that are damaged or gone.
python toolkits/scene3d/model/tests/command_test.py SCENE3D_EXE"""
import json
import os
import re
import subprocess
import sys
import tempfile

EXE = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "..", "examples", "model")


def run(*args, code=0):
    done = subprocess.run([EXE, *args], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == code, (args, done.returncode, done.stdout, done.stderr)
    return done.stdout if code == 0 else done.stderr


def counts(said):
    return tuple(int(x) for x in re.search(r"(\d+) vertices, (\d+) edges, (\d+) faces", said).groups())


def main():
    with tempfile.TemporaryDirectory() as folder:
        file = os.path.join(folder, "a.json")
        run("new", file)
        m = lambda *args, code=0: run("model", file, *args, code=code)

        # Every example does what its last line says: a closed body.
        for name in ("mug", "chair", "stairs", "car"):
            one = os.path.join(folder, name + ".json")
            run("new", one)
            said = run("model", one, "run", os.path.join(EXAMPLES, name + ".txt"))
            assert "closed" in said and "open" not in said, said
            assert run("check", one)
            assert "2 (a newer" not in run("list", one)

        m("new", "Block", "box", "--size", "1,1,1", "--at", "2,0.5,0", "--color", "#336699")
        assert counts(m("Block", "about")) == (8, 12, 6)
        m("Block", "choose", "faces", "facing", "up")
        m("Block", "extrude", "--by", "0,1,0")
        assert counts(m("Block", "about")) == (12, 20, 10)
        entry = json.load(open(file))["objects"][0]
        assert entry["size"] == [1, 2, 1] and entry["at"] == [2, 1, 0], entry
        assert re.fullmatch("[0-9a-f]{32}", entry["body"]) and entry["kind"] == "box"

        # A refusal says why and changes nothing.
        before = open(file, "rb").read()
        assert "less than 0.5" in m("Block", "inset", "--by", "0.7", code=1)
        assert "nothing there to choose" in m("Block", "choose", "faces", "sides", "9", code=1)
        for wrong, part in (
            (("Block", "extrude"), "--out is needed"),
            (("Block", "frobnicate"), "is no command"),
            (("Block", "extrude", "--by", "1,2"), "takes 3 numbers"),
            (("Block", "extrude", "--by", "0,0,1", "--by", "1,1,1"), "given twice"),
            (("Block", "extrude", "--by", "0,0,1", "--speed", "4"), "--speed means nothing"),
            (("Block", "choose", "faces", "facing", "sideways"), "up, down"),
            (("Block", "choose", "corners", "all"), "none of faces, edges, verts"),
            (("Block", "flip", "now"), "one word too many"),
            (("Block", "modify", "smooth levels=9"), None),
            (("Block", "modify", "combine with=Nobody"), None),
            (("new", "X", "box"), "--size is needed"),
            (("new", "X", "box", "--size", "0,1,1"), "more than 0"),
            (("new", "X", "box", "--size", "nan,1,1"), None),
            (("new", "X", "box", "--size", "1,1,1", "--rows", "1e9,1,1"), None),
            (("new", "X", "ball", "--width", "1", "--around", "2"), "from 3"),
            (("Nobody", "about"), None),
        ):
            done = subprocess.run([EXE, "model", file, *wrong], capture_output=True, text=True)
            assert done.returncode in (1, 2) and (part is None or part in done.stderr), (wrong, done)
        assert open(file, "rb").read() == before, "a refused command changed the scene"

        # A script stops at the first line that cannot be done, says which, and saves nothing.
        script = os.path.join(folder, "s.txt")
        open(script, "w").write('# two steps\nBlock choose faces all\n\nBlock inset --by 9 --each yes # too much\n')
        assert "line 4: " in m("run", script, code=1)
        open(script, "w").write('Block choose faces "all\n')
        assert "line 1: a quote is not closed" in m("run", script, code=2)
        assert open(file, "rb").read() == before

        # What hangs on an object or moves it stays where it is when the object grows.
        run("add", file, "box", "Hat", "--size", "0.2,0.2,0.2", "--at", "0,1.1,0", "--parent", "Block")
        m("Block", "choose", "faces", "facing", "down")
        m("Block", "extrude", "--by", "0,-1,0")
        objects = {o["name"]: o for o in json.load(open(file))["objects"]}
        assert objects["Block"]["at"] == [2, 1, 0] and objects["Hat"]["at"] == [0, 1.1, 0]
        assert objects["Block"]["size"][1] == 4  # evenly about its middle
        m("Block", "about")

        # Shapes of the scene can be worked on, cut each other, and be taken apart.
        run("add", file, "cylinder", "Post", "--size", "0.5,6,0.5", "--at", "2,1,0")
        m("Block", "modify", "combine how=difference with=Post; shade")
        said = m("Block", "about")
        assert "closed" in said.split("with them")[1], said
        assert "no other object is combined with" in run("remove", file, "Post", code=1)
        m("Block", "modify-apply")
        run("remove", file, "Post")
        run("add", file, "sphere", "Dome", "--size", "1,1,1", "--at", "0,0,3")
        m("Dome", "choose", "faces", "box", "-1,0.01,-1", "1,1,1")
        m("Dome", "separate", "Lid")
        assert "open" in m("Dome", "about") and "open" in m("Lid", "about")
        m("Dome", "join", "Lid")
        assert "vertices merged" in m("Dome", "merge", "--within", "0.001")
        assert "closed" in m("Dome", "about")
        run("copy", file, "Dome", "--by", "1,0,0")
        assert len({o["body"] for o in json.load(open(file))["objects"] if o["name"] == "Dome"}) == 1

        # Modifiers one at a time.
        m("Dome", "modify", "") if len([o for o in json.load(open(file))["objects"] if o["name"] == "Dome"]) == 1 else None
        m("new", "Bar", "box", "--size", "1,0.1,0.1")
        m("Bar", "modify-add", "bevel width=0.01")
        m("Bar", "modify-add", "smooth levels=1; twist along=x")
        m("Bar", "modify-remove", "2")
        assert [o["modifiers"] for o in json.load(open(file))["objects"] if o["name"] == "Bar"] == ["bevel; twist along=x"]
        m("Bar", "modify-apply", "1")
        assert "goes from 1 to 1" in m("Bar", "modify-remove", "5", code=1)
        for word in ("mirror", "combine", "remesh"):
            assert word in m("modifiers")

        # In a glTF file a body is itself, not its box: brought in again it is as large.
        glb = os.path.join(folder, "mug.glb")
        assert "1 mesh" in run("export", os.path.join(folder, "mug.json"), glb)
        assert os.path.getsize(glb) > 30000
        back = os.path.join(folder, "back.json")
        run("new", back)
        run("import", glb, back)
        sizes = [o["size"] for o in json.load(open(back))["objects"] if o.get("asset")]
        mug = json.load(open(os.path.join(folder, "mug.json")))["objects"][0]["size"]
        assert max(abs(a - b) for a, b in zip(sizes[0], mug)) < 1e-5, (sizes, mug)

        # Damage: a body file that was changed or is gone is an error with its name, never a crash; the scene can still be listed.
        bar = [o["body"] for o in json.load(open(file))["objects"] if o["name"] == "Bar"][0]
        path = os.path.join(folder, "scene3d-models", bar + ".body")
        data = open(path, "rb").read()
        open(path, "wb").write(data[:60] + bytes([data[60] ^ 255]) + data[61:])
        assert "damaged" in m("Bar", "about", code=1)
        assert "damaged" in run("check", file)
        os.remove(path)
        assert "Bar" in m("Bar", "about", code=1)
        assert "Bar" in run("list", file)
        open(path, "wb").write(data)
        m("Bar", "about")
        # Sculpting: a stroke raises by what it says, both sides alike; refusals say why.
        clay = os.path.join(folder, "clay.json")
        run("new", clay)
        c = lambda *words, code=0: run("model", clay, *words, code=code)
        c("new", "Clay", "sheet", "--size", "2,2", "--rows", "60,60")
        c("Clay", "sculpt", "draw", "--at", "0.5,0,0;0.5,0,0.4", "--by", "0.1", "--radius", "0.2", "--mirror", "x")
        rows = [line.split() for line in c("Clay", "elements", "verts").splitlines()]
        places = [tuple(float(x) for x in next(w for w in r if w.count(",") == 2).split(",")) for r in rows if any(w.count(",") == 2 for w in r)]
        assert len(places) == 61 * 61 and abs(max(p[1] for p in places) - 0.1) < 0.01, (len(places), max(p[1] for p in places))
        high = {(round(p[0], 6), round(p[2], 6)): p[1] for p in places if p[1] > 0.02}
        assert high and all(abs(high.get((-x, z), 9) - y) < 1e-6 for (x, z), y in high.items())
        c("Clay", "mask-all", "fill")
        assert "masked" in c("Clay", "sculpt", "smooth", "--at", "0,0,0", "--radius", "0.3", code=1)
        c("Clay", "mask-all", "clear")
        c("Clay", "sculpt", "grab", "--at", "0,0,0", "--by", "0,0.5,0", "--radius", "0.3")
        assert "no brush" in c("Clay", "sculpt", "poke", "--at", "0,0,0", "--radius", "0.3", code=2)
        assert "--by" in c("Clay", "sculpt", "draw", "--at", "0,0,0", "--radius", "0.3", code=2)
        assert "means nothing" in c("Clay", "sculpt", "smooth", "--at", "0,0,0", "--radius", "0.3", "--by", "1", code=2)

        # Body files nothing uses: only those go, and never one that any file round the scene still names.
        home = os.path.join(folder, "tidy")
        os.makedirs(os.path.join(home, "backups", "deep"))
        scene_file = os.path.join(home, "scene.json")
        bodies = os.path.join(home, "scene3d-models")
        run("new", scene_file)
        d = lambda *words, code=0: run("model", scene_file, *words, code=code)
        name_now = lambda: json.load(open(scene_file))["objects"][0]["body"]
        d("new", "Cup", "cylinder", "--width", "1", "--height", "1")
        names = [name_now()]
        copies = [("copy.json", "utf-8"), ("scene.json.bak", "utf-8"), ("backups/deep/old scene.txt", "utf-8"), ("broken.json", "utf-8"), ("wide.json", "utf-16")]
        for i, (copy, letters) in enumerate(copies):
            source = open(scene_file, encoding="utf-8").read()
            source = source[:source.index(names[-1]) + 40] if "broken" in copy else source
            open(os.path.join(home, copy), "w", encoding=letters).write(source)
            d("Cup", "scale", "--by", "1.1") if False else d("Cup", "choose", "verts", "all")
            d("Cup", "scale", "--by", "1.%d" % (i + 1))
            names.append(name_now())
        for i in range(3):
            d("Cup", "scale", "--by", "1.2")
            names.append(name_now())
        every = lambda: {f[:-5] for f in os.listdir(bodies) if f.endswith(".body")}
        kept = {names[0], names[-1]} | set()
        saved = set()
        for copy, letters in copies:
            saved |= set(re.findall("[0-9a-f]{32}", open(os.path.join(home, copy), encoding=letters).read()))
        kept |= saved
        assert len(saved) >= 5, saved
        before = every()
        assert len(before) > len(kept)
        # Young ones stay.
        assert " 0 removed" in " " + d("tidy", "--remove", "yes")
        assert every() == before
        for f in os.listdir(bodies):
            os.utime(os.path.join(bodies, f), (1e9, 1e9))
        stranger = os.path.join(bodies, "notes.body")
        open(stranger, "w").write("mine")
        # Only said, not done.
        said = d("tidy")
        assert every() == before | {"notes"} and str(len(before - kept)) + " could go" in said, said
        # A file that cannot be looked into stops everything: here a folder too deep.
        deep = os.path.join(home, *["d"] * 14)
        os.makedirs(deep)
        assert "nothing was removed" in d("tidy", "--remove", "yes", code=1)
        assert every() == before | {"notes"}
        for i in range(14, 0, -1):
            os.rmdir(os.path.join(home, *["d"] * i))
        # A run that was cut short had set one aside that is in use.
        os.rename(os.path.join(bodies, names[0] + ".body"), os.path.join(bodies, names[0] + ".body.old"))
        said = d("tidy", "--remove", "yes")
        assert every() == kept | {"notes"}, (every() - kept, kept - every())
        assert sorted(os.listdir(bodies)) == sorted([k + ".body" for k in kept] + ["notes.body"])
        assert str(len(before - kept)) + " removed" in said, said
        # Every scene that could be opened before can be opened still.
        for one in ("scene.json", "copy.json", "scene.json.bak"):
            assert "closed" in run("model", os.path.join(home, one), "Cup", "about")
        assert " 0 removed" in " " + d("tidy", "--remove", "yes")
        assert "nothing else" in d("tidy", "--force", "yes", code=2)
        # A hull through sections, its plates, and a thing cleared for another form.
        hull = os.path.join(folder, "hull.json")
        run("new", hull)
        h = lambda *words, code=0: run("model", hull, *words, code=code)
        h("new", "Hull", "loft", "--each", "0.5", "--sections", "-2,0.5,1,0.5,0,0.5,1,1.5; 2,0.5,1,0.5,0,0.5,1,1.5; 3,0,0,0,0.7,0.7,0.7,0.7")
        about = h("Hull", "about")
        # Two squares cut to eight sides: 2 x 1.5 less four corners of 0.5 x 0.5 / 2 is 2.5; a point 1 m on adds a third of that.
        volume = float(re.search(r"([\d.]+) cubic", about).group(1))
        assert "closed" in about and abs(volume - (4 * 2.5 + 2.5 / 3)) < 1e-4, about
        before = int(re.search(r"(\d+) faces", about).group(1))
        h("Hull", "panels", "--gap", "0.01", "--high", "0.02", "--color", "#b0b0a8")
        about = h("Hull", "about")
        assert "closed" in about and int(re.search(r"(\d+) faces", about).group(1)) > before * 4, about
        assert "forward" in h("new", "Bad", "loft", "--each", "1", "--sections", "1,1,1,1,0,0,1,1; 0,1,1,1,0,0,1,1", code=1)
        run("add", hull, "spaceship", "Ship")
        h("Ship", "strip")
        left = [o for o in json.load(open(hull))["objects"] if o["name"].startswith("Ship")]
        assert left and all(o["kind"] == "group" for o in left) and {"Ship-pod", "Ship-ramp", "Ship-gun"} <= {o["name"] for o in left}
        h("new", "Plate", "box", "--size", "1,1,1", "--parent", "Ship-ramp")
        run("open", hull, "Ship", "ramp", "--to", "1")
        # Warnings look at the surface of a body: under an arch a person is seen and goes through nothing; behind a wall not.
        arch = os.path.join(folder, "arch.json")
        run("new", arch, "--place", "crew-room", "--people", "yes")
        assert run("check", arch) == "Nothing to warn about.\n"
        run("model", arch, "new", "Arch", "tube", "--flat", "0.1,0.1", "--up", "0,0,1", "--path", "1.9,0,0.1; 1.9,2.25,0.1; -1.9,2.25,0.1; -1.9,0,0.1")
        run("model", arch, "Arch", "modify", "repeat count=2 z=1.5")
        assert run("check", arch) == "Nothing to warn about.\n"
        run("model", arch, "new", "Screen", "sheet", "--size", "3.8,2.2", "--at", "0,1.1,1.2")
        run("model", arch, "Screen", "choose", "verts", "all")
        run("model", arch, "Screen", "turn", "--axis", "x", "--degrees", "90")
        said = run("check", arch)
        assert "hidden behind Screen" in said and len(said.splitlines()) == len(set(said.splitlines())), said
        # The whole ship in detail: the crew finds its way from room to room, round what is really there, and the tour goes through it.
        ship = os.path.join(folder, "ship.json")
        run("new", ship, "--place", "ship-inside", "--people", "yes")
        run("model", ship, "run", os.path.join(EXAMPLES, "ship", "inside.txt"))
        things = len(json.load(open(ship))["objects"])
        for who, start, goal in (("Actor A", "0", "Spaceship cockpit.door"), ("Actor A", "10", "Cargo hold.behind 2"), ("Actor B", "0", "Crew room.bunks"), ("Actor B", "12", "Engine room.controls")):
            said = run("add", ship, "walk", who, "--start", start, "--to", goal)
            world = json.load(open(ship))
            walk = world["walks"][-1]
            assert said.startswith("%d until " % walk["id"]) and len(world["objects"]) == things, said
            assert world["next_id"] == walk["id"] + 1
        assert "goes through" not in run("check", ship)
        run("open", ship, "Corridor", "near door", "--to", "0")
        assert "in the way" in run("add", ship, "walk", "Actor A", "--start", "40", "--to", "Spaceship cockpit.door", code=1)
        tour = int(run("add", ship, "tour", "Tour", "--in", "Inside the ship"))
        shot = [s for s in json.load(open(ship))["shots"] if s["id"] == tour][0]
        assert shot["duration"] > 40
        run("add", ship, "tour", "Tour", "--in", "Corridor", code=1)
        # Damaged scene entries.
        scene = json.load(open(file))
        for change in ({"body": "../../secret"}, {"body_high": [-1, -1, -1]}, {"modifiers": "explode"}, {"kind": "sphere"}, {"modifiers": "combine with=99999"}):
            bad = json.loads(json.dumps(scene))
            [o for o in bad["objects"] if o["name"] == "Bar"][0].update(change)
            other = os.path.join(folder, "bad.json")
            json.dump(bad, open(other, "w"))
            run("list", other, code=1)
    print("scene3d model command line: passed")


main()
