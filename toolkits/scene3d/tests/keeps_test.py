"""Nobody's work gets lost: files that must not be written over, commands that run at the same time, damaged files that are replaced,
and files that come from people who write in other scripts.

  python keeps_test.py SCENE3D_EXE
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def start(*words):
    return subprocess.run([sys.argv[1], *map(str, words)], capture_output=True, text=True, encoding="utf8")


def run(*words, code=0, has=""):
    done = start(*words)
    assert done.returncode == code and has in done.stdout + done.stderr, (words, done.returncode, done.stdout[-300:], done.stderr)
    return done.stdout


with tempfile.TemporaryDirectory() as name:
    folder = Path(name)
    film = folder / "film.json"
    run("new", film, "--place", "cafe", "--people", "yes")
    good = film.read_bytes()
    shot = json.loads(good)["shots"][0]["id"]

    # What only looks never writes over a scene, and says what was wrong before it writes anything.
    run("look", film, film, code=2, has=".png")
    run("map", film, film, code=2, has=".png")
    run("dump", film, shot, film, "--every", "100", code=1, has="not written over")
    run("look", film, folder / "a.png", "--cuont", "3", code=2, has="--cuont")
    run("map", film, folder / "a.png", "--sise", "300", code=2, has="--sise")
    run("dump", film, shot, folder / "a.txt", "--evry", "9", code=2, has="--evry")
    assert not (folder / "a.png").exists() and not (folder / "a.txt").exists(), "a command that was not understood writes nothing"
    assert film.read_bytes() == good
    run("dump", film, shot, folder / "a.txt", "--every", "100")
    run("dump", film, shot, folder / "a.txt", "--every", "100")
    print("scene3d keeps: nothing is written over")

    # Many programs at once: every change that was said to be made is there.
    together = folder / "together.json"
    run("new", together)
    with ThreadPoolExecutor(12) as pool:
        done = list(pool.map(lambda i: start("add", together, "box", f"b{i}", "--size", "1,1,1"), range(60)))
    assert all(d.returncode == 0 for d in done), [d.stderr for d in done if d.returncode][:3]
    made = json.loads(together.read_text(encoding="utf8"))
    assert sorted(o["name"] for o in made["objects"]) == sorted(f"b{i}" for i in range(60)), len(made["objects"])
    # Across the parts of the tool as well.
    with ThreadPoolExecutor(8) as pool:
        words = [("sim", "body", together, f"b{i}", "--density", "500") for i in range(10)]
        words += [("model", together, "new", f"m{i}", "ball", "--width", "0.1") for i in range(10)]
        words += [("note", together, "scene", f"n{i}", "x") for i in range(10)]
        done = list(pool.map(lambda w: start(*w), words))
    assert all(d.returncode == 0 for d in done), [d.stderr for d in done if d.returncode][:3]
    made = json.loads(together.read_text(encoding="utf8"))
    assert len(made["objects"]) == 70 and len(made["notes"]) == 20, (len(made["objects"]), len(made["notes"]))
    left = [p.name for p in folder.iterdir() if ".lock" in p.name or ".new" in p.name]
    assert not left, left
    print("scene3d keeps: many programs at once")

    # A body file that was cut short is written anew when the same body is made again, never taken for a good one.
    cup = folder / "cup.json"
    run("new", cup)
    run("model", cup, "new", "Cup", "cylinder", "--width", "0.08", "--height", "0.1")
    body = next((folder / "scene3d-models").glob(json.loads(cup.read_text(encoding="utf8"))["objects"][0]["body"] + ".body"))
    whole = body.read_bytes()
    for hurt in (b"", whole[: len(whole) // 2], whole[:-1] + bytes([whole[-1] ^ 255]), b"AIRBODY\0"):
        body.write_bytes(hurt)
        again = folder / "again.json"
        again.unlink(missing_ok=True)
        run("new", again)
        run("model", again, "new", "Cup", "cylinder", "--width", "0.08", "--height", "0.1")
        assert body.read_bytes() == whole, "a damaged body file is replaced"
    # The same for an imported model.
    glb = folder / "cup.glb"
    run("export", cup, glb)
    scene = folder / "models.json"
    run("import", glb, scene, "One")
    kept = next((folder / "scene3d-assets").glob("*/model.glb"))
    good_model = kept.read_bytes()
    for hurt in (b"", good_model[:100], good_model[:-1] + b"x"):
        kept.write_bytes(hurt)
        assert "Nothing to warn" not in run("check", scene), "a damaged model is noticed"
        run("import", glb, scene, "Again")
        assert kept.read_bytes() == good_model, "a damaged model is replaced when it is imported again"
    print("scene3d keeps: damaged bodies and models")

    # Labels of a profile in any script; counts no clip can have are refused when the profile is read.
    profile = json.loads(run("profiles", "MiniMax H3 reference"))
    own = folder / "profile.json"
    for label in ("<图片 #>", "Référence #", "№#№#", "", "#"):
        profile["picture_label"] = label
        own.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf8")
        run("set", film, next(a["id"] for a in json.loads(good)["actors"]), "--picture", "ana.png")
        said = run("prompt", film, shot, "--profile", own)
        assert label.replace("#", "1") in said, (label, said)
    for field in ("frames", "min_frames", "max_frames", "frame_step", "frame_offset"):
        wrong = dict(profile, **{field: 2**64 - 1})
        own.write_text(json.dumps(wrong), encoding="utf8")
        run("check", film, "--profile", own, code=1, has="/" + field)
    print("scene3d keeps: profiles")

    # Words in other scripts, and files that begin with a mark some editors write.
    run("model", cup, "Cup", "sculpt", "draw", "--at", "0,0.1,0", "--radius", "0.02", "--by", "0.001", "--mirror", "xé", code=2, has="--mirror")
    for name_ in ("küche 厨房.json", "é.json"):
        there = folder / name_
        there.write_bytes(b"\xef\xbb\xbf" + good)
        run("list", there)
        run("note", there, "scene", "größe", "über")
        run("look", there, folder / "é.png", "--count", "1", "--high", "32")
    # What was meant is understood, and what was not is said in plain words.
    run("set", film, next(a["id"] for a in json.loads(good)["actors"]), "--colour", "Navy Blue")
    assert next(a["color"] for a in json.loads(film.read_text(encoding="utf8"))["actors"]) == [30, 40, 96]
    run("set", film, next(a["id"] for a in json.loads(good)["actors"]), "--color", "bleu", code=2, has="olive green")
    run("lits", film, code=2, has="lits is no command")
    run("lits", code=2, has="lits is no command")
    run("--help", has="scene3d COMMAND")
    said = run("set", film, "Nobody", "--yaw", "1", code=1, has="Nobody")
    assert "root" not in start("set", film, "Nobody", "--yaw", "1").stderr
    run("sim", "saw", together, "b1", "2,1e300,2", code=1, has="2000 pieces")
    print("scene3d keeps: words")

    # A hall as large as it says rooms may be, and a refused one leaves nothing behind.
    hall = folder / "hall.json"
    run("new", hall)
    for size in (99, 120, 1000):
        run("add", hall, "room", f"Hall {size}", "--size", f"{size},5,{size}")
    floors = [o["checker"] for o in json.loads(hall.read_text(encoding="utf8"))["objects"] if o["name"].endswith("-floor")]
    assert floors[0] == 0.5 and floors[1] == 1 and floors[2] <= 8, floors
    run("add", hall, "room", "Vast", "--size", "1001,5,5", code=1, has="1000")
    print("scene3d keeps: halls")
print("scene3d keeps: passed")
