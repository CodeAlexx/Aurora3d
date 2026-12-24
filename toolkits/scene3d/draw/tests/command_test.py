"""`scene3d draw ...` as somebody uses it: python command_test.py SCENE3D_EXE

Works in a folder of its own and takes that away again.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

EXE = pathlib.Path(sys.argv[1]).resolve()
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
    run("add", film, "box", "Table", "--size", "2,0.8,1", "--at", "0,0.4,0")
    run("add", film, "camera", "A", "--at", "0,1.8,4", "--aim", "0,0.6,0")
    run("add", film, "shot", "One", "--camera", "A")
    check("scene3d draw" in run("draw", "help"), "help")
    check("no drawing" in run("draw", film, "list"), "an empty list")

    # A picture without a drawing, to hold others against.
    run("look", film, folder / "bare.png", "--count", "1")
    bare = (folder / "bare.png").read_bytes()

    said = run("draw", film, "line", "Chalk", "--points", "-0.8,0.803,0/0.8,0.803,0", "--flat", "yes", "--width", "0.1", "--color", "#c81e1e", "--on", "Table")
    check("1 line, only for you" in said, said)
    scene = json.loads(film.read_text("utf-8"))
    chalk = next(o for o in scene["objects"] if o["name"] == "Chalk")
    table = next(o for o in scene["objects"] if o["name"] == "Table")
    check(chalk["kind"] == "box" and chalk["parent"] == table["id"], "a box for programs that do not know drawings, on its table")
    check([n["name"] for n in scene["notes"] if n["owner"] == chalk["id"]] == ["draw.lines"], "its lines are a note")

    run("look", film, folder / "mine.png", "--count", "1")
    check((folder / "mine.png").read_bytes() == bare, "no picture of a clip has what is only for me")
    check("chalk" not in run("prompt", film, "One").lower(), "nor has the prompt")

    run("draw", film, "line", "Chalk", "--points", "0,1,0/0,1.5,0")
    run("draw", film, "line", "Chalk", "--points", "0.5,1,0", "--color", "blue")
    said = run("draw", film, "lines", "Chalk")
    check("3 lines" in said and "1: flat, #c81e1e, 0.1 m thick, 1.6 m long, 2 places" in said, said)
    check("2: round, #c81e1e, 0.02 m thick, 0.5 m long" in said and "3: round, #" in said and "0 m long, 1 place" in said, said)
    run("draw", film, "change", "Chalk", "2", "--width", "0.05", "--color", "#102030")
    check("2: round, #102030, 0.05 m thick" in run("draw", film, "lines", "Chalk"), "one line changed")
    run("draw", film, "rub", "Chalk", "--at", "0,1.25,0", "--radius", "0.05")
    check("4 lines" in run("draw", film, "list"), "a line rubbed through is two")
    check("nothing is there" in run("draw", film, "rub", "Chalk", "--at", "9,9,9", "--radius", "0.05"), "a rubber beside everything")
    run("draw", film, "out", "Chalk", "4")
    check("3 lines" in run("draw", film, "list"), "one taken out")

    check("say what it really is" in run("draw", film, "film", "Chalk"), "it asks what it is")
    check("nobody has said what it is" in run("check", film), "and check asks too")
    run("draw", film, "film", "Chalk", "a red chalk line on the table")
    check("nobody has said what it is" not in run("check", film), "then not any more")
    check("a red chalk line on the table" in run("prompt", film, "One"), "the prompt has it")
    run("look", film, folder / "film.png", "--count", "1")
    check((folder / "film.png").read_bytes() != bare, "and so have the pictures")
    check("draws itself from 1 to 3 s" in run("draw", film, "grow", "Chalk", "--start", "1", "--long", "2"), "bit by bit")
    check("appears bit by bit" in run("prompt", film, "One"), "the prompt says so")
    run("draw", film, "still", "Chalk")
    run("draw", film, "mine", "Chalk")
    run("look", film, folder / "again.png", "--count", "1")
    check((folder / "again.png").read_bytes() == bare, "only for me again")

    # What is refused leaves the file as it was, byte for byte, and says why.
    whole = film.read_bytes()
    for words, code, reason in [
        (("draw", film, "line", "Chalk"), 2, "--points says where"),
        (("draw", film, "line", "Chalk", "--points", "1,2"), 2, "is X,Y,Z"),
        (("draw", film, "line", "Chalk", "--points", "1,2,nan"), 2, "is X,Y,Z"),
        (("draw", film, "line", "Chalk", "--points", "0,0,0/99999,0,0"), 1, "ten kilometres"),
        (("draw", film, "line", "Chalk", "--points", "0,0,0", "--width", "0"), 1, "thick"),
        (("draw", film, "line", "Chalk", "--points", "0,0,0", "--on", "Table"), 2, "--on is for a new drawing"),
        (("draw", film, "line", "Table", "--points", "0,0,0"), 1, "is no drawing"),
        (("draw", film, "line", "New", "--points", "0,0,0", "--on", "A"), 1, "with a thing only"),
        (("draw", film, "out", "Chalk", "0"), 2, "numbered from 1"),
        (("draw", film, "out", "Chalk", "9"), 1, "there is no such line"),
        (("draw", film, "grow", "Chalk", "--long", "-1"), 1, "two numbers"),
        (("draw", film, "change", "Chalk", "--colr", "red"), 2, "does not know"),
        (("draw", film, "paint", "Chalk"), 2, "after the scene file comes"),
        (("draw", film, "lines", "Nobody"), 1, ""),
    ]:
        said = run(*words, code=code)
        check(reason in said, f"{words[2:]}: {said}")
        check(film.read_bytes() == whole, f"{words[2:]} changed the file")

    # Damaged lines: the scene opens, and check says what is wrong.
    scene = json.loads(film.read_text("utf-8"))
    for note in scene["notes"]:
        if note["name"] == "draw.lines":
            note["text"] = note["text"].replace("flat", "wobbly")
    film.write_text(json.dumps(scene), "utf-8")
    check("the drawing is damaged: row 3" in run("check", film), "check tells a damaged drawing")
    check("damaged" in run("draw", film, "list"), "so does the list")
    run("draw", film, "line", "Chalk", "--points", "0,0,0", code=1)

print(f"{checks} checks, {failed} failed")
sys.exit(1 if failed else 0)
