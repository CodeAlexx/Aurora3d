"""`scene3d text ...` as somebody uses it: python command_test.py SCENE3D_EXE

Works in a folder of its own, with the small fonts of tests/fixtures/fonts, and takes that away again.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

EXE = pathlib.Path(sys.argv[1]).resolve()
FONTS = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "tests/fixtures/fonts").is_dir()) / "tests/fixtures/fonts"
SANS = (FONTS / "NotoSans-Regular.ttf").as_posix()
failed = 0
checks = 0


def run(*words, code=0):
    done = subprocess.run([str(EXE), *map(str, words)], capture_output=True, timeout=120)
    said = (done.stdout + done.stderr).decode("utf-8", "replace")
    check(done.returncode == code, f"{' '.join(map(str, words))}: exit {done.returncode}, not {code}: {said[:300]}")
    return said


def check(good, what):
    global failed, checks
    checks += 1
    if not good:
        failed += 1
        print("FAIL", what)


with tempfile.TemporaryDirectory() as folder:
    folder = pathlib.Path(folder)
    film = folder / "film.json"
    run("new", film)
    run("add", film, "box", "Block", "--size", "1,1,1")
    before = film.read_bytes()
    check("LETTERS" not in run("text", "help") and "scene3d text" in run("text", "help"), "help")

    said = run("text", film, "add", "Title", "All words\\nin two lines", "--font", SANS, "--size", "0.5", "--edge", "0.01", "--at", "0,1,0", "--color", "#c8452f")
    check("18 letters" in said, said)
    scene = json.loads(film.read_text("utf-8"))
    title = next(o for o in scene["objects"] if o["name"] == "Title")
    check(title["kind"] == "box", "a text is a box for programs that do not know texts")
    check({"text.words", "text.style"} <= {n["name"] for n in scene["notes"]}, "its words are notes")

    check("NotoSans-Regular" in run("text", film, "show", "Title"), "show tells the font")
    check("no letters for: -" in run("text", film, "words", "Title", "--two dashes in front", code=1), "words may begin with dashes, if the font has them")
    run("text", film, "set", "Title", "--size", "1", "--align", "left")
    run("text", film, "along", "Title", "drum", "--radius", "2")
    check("kind=drum" in run("text", film, "show", "Title"), "round a drum")
    run("text", film, "along", "Title", "straight")
    check("at rest after" in run("text", film, "move", "Title", "rise", "--each", "0.1"), "a movement says when it is over")
    run("text", film, "move", "Title", "wave")
    check(run("text", film, "moves", "Title").count("move=") == 2, "two movements")
    run("text", film, "still", "Title", "0")
    check("move=wave" in run("text", film, "moves", "Title") and "move=rise" not in run("text", film, "moves", "Title"), "the first taken out")
    run("text", film, "still", "Title")
    check("one form only" in run("text", film, "set", "Title", "--axes", "wght=650", code=1), "a font without axes says so")
    check("one form only" in run("text", "axes", SANS), "and is listed so")

    svg = folder / "logo.svg"
    svg.write_text("<svg viewBox='0 0 10 10'><circle cx='5' cy='5' r='5' fill='#102030'/><image/></svg>")
    said = run("text", film, "drawing", "Logo", svg, "--size", "1", "--depth", "0.1")
    check("1 part" in said and "not used: image" in said, said)
    check("fill #102030" in film.read_text("utf-8"), "the drawing is in the scene itself")

    rich = folder / "rich.svg"
    rich.write_text("<svg><linearGradient id='g'><stop stop-color='#ff0000'/><stop offset='1' stop-color='#0000ff'/></linearGradient><rect width='20' height='10' fill='url(#g)'/>"
                    "<rect width='10' height='10' opacity='.5'/><path d='M0 12H20' stroke='#00ff00' stroke-dasharray='4 2'/></svg>")
    coloured = folder / "coloured.film.json"
    coloured.write_bytes(film.read_bytes())
    said = run("text", coloured, "drawing", "Rich", rich)
    check("3 parts" in said and "note:" not in said, said)
    check("0=#ff0000,1=#0000ff" in coloured.read_text("utf-8") and "#000000@0.5" in coloured.read_text("utf-8"), "a run of colour and a half-clear part are in the scene")
    run("text", coloured, "drawing", "Plain", rich, "--own", "no")
    check(coloured.read_text("utf-8").count("fill own nonzero") == 2, "and in one colour without them")

    # What is refused leaves the file as it was, byte for byte, and says why.
    whole = film.read_bytes()
    for words, code, reason in [
        (("text", film, "add", "T", "a", "--font", "No Such Font At All"), 1, "there is no font by the name"),
        (("text", film, "add", "T", "a"), 2, "say which font"),
        (("text", film, "add", "T", "a", "--font", svg), 1, ""),
        (("text", film, "words", "Title", "世"), 1, "has no letters for"),
        (("text", film, "words", "Block", "a"), 1, "is no text"),
        (("text", film, "set", "Title", "--size", "-1"), 1, "size: expected"),
        (("text", film, "set", "Title", "--edge", "9"), 1, "less than the depth"),
        (("text", film, "set", "Title", "--colr", "red"), 2, "does not know --colr"),
        (("text", film, "move", "Title", "jump"), 2, "a movement is one of"),
        (("text", film, "along", "Title", "drum"), 1, "radius"),
        (("text", film, "drawing", "D", folder / "none.svg"), 1, "cannot read"),
        (("text", film, "still", "Title", "4"), 1, "no such movement"),
        (("text", film, "dance"), 2, "after the scene file comes"),
    ]:
        said = run(*words, code=code)
        check(reason in said, f"{words[2:]} says why: {said}")
        check(film.read_bytes() == whole, f"{words[2:]} changes nothing")
    broken = folder / "broken.ttf"
    broken.write_bytes(pathlib.Path(SANS).read_bytes()[:9000])
    run("text", film, "add", "T", "a", "--font", broken, code=1)

    # Pictures and warnings; a font that went away.
    run("add", film, "camera", "A", "--at", "0,1,6", "--aim", "0,1,0")
    run("add", film, "shot", "One", "--camera", "A")
    run("text", film, "title", "ground", "--camera", "A")
    check("the words \\\"AURORA\\\"" in film.read_text("utf-8"), "a ready-made title is there")
    run("text", film, "title", "credits", "One\\nTwo", "--camera", "A")
    check("move=roll" in run("text", film, "moves", "Closing credits"), "credits roll")
    check("--camera" in run("text", film, "title", "film", code=2), "a title is made for a camera")
    run("remove", film, "Big letters on the ground"), run("remove", film, "Closing credits")
    # One voice for all that is told: letters, copies, somebody who passes, a place without walls.
    both = folder / "both.json"
    run("new", both, "--place", "meadow", "--people", "yes")
    first = json.loads(both.read_text("utf-8"))["shots"][0]["name"]
    run("text", both, "add", "Sign", "All words", "--font", SANS, "--size", "0.4", "--at", "0,3,-1")
    run("effect", "new", both, "Balls", "place = ring radius=1 many=12 z=-2", "beat = pulse beats=0.5,1.7 fade=0.6", "ball = copy at=place shape=sphere wide=0.3", "grow in=ball by=beat")
    told = run("prompt", both, first)
    check("walls and floor" not in told and "where the plain ground and the simple shapes on it are" in told, "no walls in a meadow")
    check("where the group of light grey shapes is" in told and "while it is there, plain to see" in told, "copies like every other guide shape")
    check(told.count("they stay exactly as they are") == 1 and told.count("overall_soundscape") == 1, "the exception for letters once")
    check("standing where" not in told and " in the clip" not in told and "{" not in told, "the same words for every guide shape")
    # A place nobody described is called by what the scene knows of it, and check asks for more only when that is nothing.
    bare = folder / "bare.json"
    run("new", bare)
    run("add", bare, "room", "Room", "--size", "5,2.6,5")
    run("add", bare, "sofa", "Sofa", "--at", "1,0,-1.5")
    run("add", bare, "table", "Table", "--size", "1,0.75,0.6", "--at", "-1,0,-1")
    run("add", bare, "camera", "A", "--at", "0,1.6,2.3", "--aim", "0,1,0", "--mm", "24")
    run("add", bare, "shot", "One", "--camera", "A", "--room", "Room")
    told, asked = run("prompt", bare, "One"), run("check", bare)
    check("is a plain room with the sofa and the table." in told and "the place" not in told.split("summary:")[0].replace("real place", ""), "a plain room and what stands in it")
    check("say what the place looks like" in asked and "a plain room with" not in asked, "check asks what it looks like")
    run("set", bare, "Room", "--label", "the study of an old captain")
    told, asked = run("prompt", bare, "One"), run("check", bare)
    check("is the study of an old captain." in told and "say what the place" not in asked, "somebody's own words go first")
    land = folder / "land.json"
    run("new", land)
    run("nature", "ground", land, "Land", "--size", "80,80", "cover=snow")
    run("add", land, "camera", "A", "--at", "0,1.6,5", "--aim", "0,1,0", "--mm", "24")
    run("add", land, "shot", "One", "--camera", "A")
    check("is open land under snow" in run("prompt", land, "One") and "say what the place" not in run("check", land), "the ground says where it is")
    flat = folder / "flat.json"
    run("build", flat, "add", "Flat", "--words", "a two-bedroom flat", "--furnish", "yes")
    run("build", flat, "views", "Flat", "kitchen", "--count", "1", "--make", "yes")
    first = json.loads(flat.read_text("utf-8"))["shots"][0]["name"]
    told = run("prompt", flat, first)
    check("is a kitchen" in told, "the room of a flat by its use")
    # A furnished room: the largest pieces one by one, the others gathered, nothing lost and nothing doubled.
    parts = told.split("summary:")[0]
    check(2 <= parts.count("is the real thing that is where") <= 8 and "is the stove, " in parts, "at most eight pieces of furniture")
    check(" In it " in parts and " real things too, each in the place it has in <Video 1>." in parts and "  " not in parts, "small things are gathered")
    run("build", flat, "views", "Flat", "kitchen", "--count", "2", "--make", "yes")
    for shot in json.loads(flat.read_text("utf-8"))["shots"]:
        if shot["name"].startswith("Kitchen"):
            check("is a kitchen" in run("prompt", flat, shot["id"]), "also through a wall that was taken away")
    # What shows only in part, with its middle outside the picture, is told all the same.
    wall = folder / "wall.json"
    run("new", wall)
    run("add", wall, "actor", "Ana", "--height", "1.7", "--at", "0,0,0")
    run("add", wall, "box", "Wall", "--size", "5,2.5,0.3", "--at", "3.2,0,-1")
    run("set", wall, "Wall", "--label", "the red brick wall")
    run("add", wall, "camera", "C", "--at", "0,1.6,6", "--aim", "0,1.3,0")
    run("add", wall, "shot", "S", "--camera", "C")
    check("> is the red brick wall." in run("prompt", wall, "S"), "a wall that reaches into the picture")
    run("set", wall, "Wall", "--at", "9,0,-1")
    check("brick" not in run("prompt", wall, "S"), "a wall beside the picture")
    # It does not rain in a kitchen.
    wet = folder / "wet.json"
    run("new", wet, "--place", "kitchen", "--people", "yes")
    run("nature", "sky", wet, "date=2026-06-21", "time=20:40", "lat=48", "lon=11", "zone=2", "clouds=0.3")
    run("nature", "weather", wet, "rain=0.5")
    told = run("prompt", wet, json.loads(wet.read_text("utf-8"))["shots"][0]["name"])
    check("Outside the windows there is" in told and "inside it is dry" in told and "There is a sky" not in told, "rain stays outside the windows")
    # Two of the same thing, and two people after a hug, also in a shot without them.
    two = folder / "two.json"
    run("new", two)
    run("add", two, "actor", "Ana", "--at", "-1,0,0")
    run("add", two, "actor", "Ben", "--at", "1,0,0")
    for name, x in (("Left", "-2"), ("Right", "2")):
        run("add", two, "box", name, "--size", "0.6,2,0.6", "--at", x + ",1,-2")
        run("set", two, name, "--label", "the oak tree")
    run("add", two, "camera", "C", "--at", "0,1.6,6", "--aim", "0,1.3,0", "--mm", "24")
    run("add", two, "shot", "S", "--camera", "C")
    run("hug", two, "Ana", "Ben", "--start", "2")
    run("add", two, "camera", "D", "--at", "0,1.6,30", "--aim", "0,1.3,60")
    run("add", two, "shot", "T", "--camera", "D")
    told = run("prompt", two, "S")
    check("is the oak tree." in told and "is another oak tree." in told, "two trees are two trees")
    check("cm apart" not in run("check", two), "nobody is told to let go after a hug")
    # Whoever has a visible share of the picture is in it: over a shoulder, at an edge; and nobody who is wholly hidden.
    def pair(name):
        file = folder / name
        run("new", file)
        run("add", file, "actor", "Ana", "--at", "-0.8,0,0", "--yaw", "90")
        run("add", file, "actor", "Ben", "--at", "0.8,0,0", "--yaw", "-90")
        run("add", file, "camera", "C", "--at", "0,1.5,5")
        run("add", file, "shot", "S", "--camera", "C")
        return file
    for near, far, mark in (("Ben", "Ana", "2"), ("Ana", "Ben", "1")):
        over = pair(f"over-{near}.json")
        run("frame", over, "C", "over-shoulder", "--on", f"{near},{far}", "--pixels", "1080,1920")
        told, asked = run("prompt", over, "S"), run("check", over)
        check("Only <Subject 1> and <Subject 2> are present" in told, f"two people over the shoulder of {near}")
        check(f"<Subject {mark}> is seen from behind, close to the camera, at the " in told and "only the back of the head and the shoulder. " in told, f"{near} from behind")
        check("never in the picture" not in asked and "turned out of view" not in asked, "check has nothing against a shoulder")
    edge = folder / "edge.json"
    run("new", edge)
    run("add", edge, "actor", "Ana", "--at", "1.0,0,3")
    run("add", edge, "camera", "C", "--at", "0,1.5,6", "--aim", "0,1.2,0")
    run("add", edge, "shot", "S", "--camera", "C")
    told = run("prompt", edge, "S")
    check("of <Subject 1> reach into the picture from the right. " in told and "Nobody is there" not in told, "an arm and a shoulder at the edge")
    run("set", edge, "Ana", "--at", "1.4,0,3")
    check("Nobody is there" in run("prompt", edge, "S") and "never in the picture" in run("check", edge), "beside the picture is nobody")
    hid = pair("hid.json")
    run("add", hid, "box", "Wall", "--size", "1.4,2.6,0.2", "--at", "0.9,1.3,1")
    check("Only <Subject 1> is present" in run("prompt", hid, "S"), "nor is who stands wholly behind a wall")
    # Rain is heard on what is there, a number in a name is painted on nothing, letters from behind are mirrored.
    run("nature", "weather", land, "rain=0.6")
    check("against the windows" not in run("prompt", land, "One") and "pavement" not in run("prompt", land, "One"), "no roofs in open land")
    field = folder / "field.json"
    run("new", field, "--place", "meadow", "--people", "yes")
    run("nature", "weather", field, "rain=0.6")
    check("rain on the grass" in run("prompt", field, json.loads(field.read_text("utf-8"))["shots"][0]["name"]), "rain on a meadow")
    numbered = folder / "numbered.json"
    run("new", numbered)
    run("add", numbered, "box", "Shed 12", "--size", "2,2,2", "--at", "0,1,0", "--about", "a small wooden garden shed")
    run("text", numbered, "add", "Sign", "All words", "--font", SANS, "--size", "0.6", "--at", "0,2.6,0", "--color", "#c02020")
    run("add", numbered, "camera", "C", "--at", "0,1.6,7", "--aim", "0,1.6,0", "--mm", "24")
    run("add", numbered, "camera", "D", "--at", "0,1.6,-7", "--aim", "0,1.6,0", "--mm", "24")
    run("add", numbered, "shot", "Front", "--camera", "C")
    run("add", numbered, "shot", "Back", "--camera", "D")
    front, back, asked = run("prompt", numbered, "Front"), run("prompt", numbered, "Back"), run("check", numbered)
    check("the shed, a small wooden garden shed" in front and "12" not in front, "no number in the prompt")
    check("mirrored" not in front and "mirrored" not in back, "no sentence about mirrored letters that no film has shown")
    check("Back: Sign is seen from behind, so its words are mirrored" in asked and "Front: Sign" not in asked, "and check says so")
    check("room tone" not in front and "the open air" in front, "out of doors there is no room tone")
    town = folder / "town.json"
    run("build", town, "street", "Main", "--seed", "3")
    run("add", town, "camera", "C", "--at", "0,1.7,0", "--aim", "6,3,-8", "--mm", "24")
    run("add", town, "shot", "Look", "--camera", "C")
    told = run("prompt", town, "Look")
    check("is the house, " in told and "main house" not in told.lower(), "a house without its number")
    check("is the street, " in told and "walls and floor" not in told, "a shot in a street is in the street")
    # A large shape without a name becomes whatever the video program likes.
    odd = folder / "odd.json"
    run("new", odd)
    run("add", odd, "actor", "Ana", "--at", "0,0,0")
    run("add", odd, "plane", "Floor", "--size", "9,0,9")
    run("add", odd, "box", "Thing", "--size", "1,2,1", "--at", "-1.6,1,1")
    run("add", odd, "box", "Pebble", "--size", "0.1,0.1,0.1", "--at", "0.6,0.05,1")
    run("add", odd, "camera", "C", "--at", "0,1.5,6", "--aim", "0,1.2,0", "--mm", "24")
    run("add", odd, "shot", "S", "--camera", "C")
    asked = run("check", odd)
    check("a large shape at the left edge of the frame has no name (Thing in the list); the video program will make something" in asked, "a nameless shape and where it is")
    check(asked.count("has no name") == 1, "neither the floor nor a pebble")
    run("set", odd, "Thing", "--label", "the ticket machine")
    check("has no name" not in run("check", odd), "a name is enough")
    old = json.loads(flat.read_text("utf-8"))
    pieces = {n["owner"] for n in old["notes"] if n["name"] == "furnished" and n["text"]}
    check("no name" not in run("check", flat), "furniture has its names")
    for o in old["objects"]:
        if o["id"] in pieces:
            o["label"] = o["about"] = ""
    nameless = folder / "nameless.json"
    nameless.write_text(json.dumps(old), "utf-8")
    asked = run("check", nameless)
    check(asked.count("pieces of furniture have no name") == 1 and "has no name" not in asked, "one line for a flat furnished long ago")
    row = folder / "row.json"
    run("new", row)
    run("add", row, "actor", "Ana", "--at", "0,0,0", "--height", "1.8")
    run("add", row, "actor", "Ben", "--at", "0,0,-1", "--height", "1.6")
    run("add", row, "camera", "C", "--at", "0,1.4,3", "--aim", "0,1.2,0")
    run("add", row, "shot", "S", "--camera", "C")
    check("Only <Subject 1> is present" in run("prompt", row, "S"), "who is wholly hidden behind somebody is not told")
    run("set", row, "Ben", "--at", "0.7,0,-1")
    check("Only <Subject 1> and <Subject 2> are present" in run("prompt", row, "S"), "who looks out behind somebody is")
    run("look", film, folder / "a.png", "--count", "1", "--high", "200")
    check((folder / "a.png").stat().st_size > 1000, "a picture")
    run("export", film, folder / "a.glb")
    check((folder / "a.glb").read_bytes()[:4] == b"glTF", "a model of it all")
    gone = folder / "gone.ttf"
    gone.write_bytes((FONTS / "NotoSans-Bold.ttf").read_bytes())
    run("text", film, "add", "Gone", "word", "--font", gone)
    gone.unlink()
    check("is not on this machine" in run("check", film), "a font that is gone is told")
    run("look", film, folder / "b.png", "--count", "1", "--high", "200")
    check("Gone" in run("text", film, "show"), "and its text still listed")
    run("text", film, "set", "Gone", "--font", SANS)
    check("is not on this machine" not in run("check", film), "until another is chosen")

    run("text", film, "shape", "Title")
    check("is no text" in run("text", film, "words", "Title", "a", code=1), "a body is no text")
    run("remove", film, "Title"), run("remove", film, "Logo"), run("remove", film, "Gone"), run("remove", film, "One"), run("remove", film, "A")
    a, b = json.loads(before), json.loads(film.read_text("utf-8"))
    a.pop("next_id"), b.pop("next_id")
    check(a == b, "everything taken out, the scene is as it was")

print(f"scene3d text commands: {checks - failed} of {checks} passed")
sys.exit(1 if failed else 0)
