"""`scene3d paint` on imported models from outside: their own places and new ones, copies painted apart, look files, a folder moved, damage.
python toolkits/scene3d/paint/tests/models_command_test.py SCENE3D_EXE MODELS_TEST_EXE [KEEP_FOLDER]"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

EXE, MAKER = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])


def run(*args, code=0):
    done = subprocess.run([EXE, *args], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == code, (args, done.returncode, done.stdout, done.stderr)
    return done.stdout if code == 0 else done.stderr


def work(folder):
    made = os.path.join(folder, "models")
    subprocess.run([MAKER, "write", made], check=True)
    file = os.path.join(folder, "a.json")
    run("new", file)
    run("import", os.path.join(made, "two.glb"), file, "One", "--at", "-1.5,0,0")
    run("import", os.path.join(made, "two.glb"), file, "Two", "--at", "1.5,0,0")
    run("import", os.path.join(made, "round.glb"), file, "Round", "--at", "0,0,-2")
    run("add", file, "camera", "Eye", "--at", "0,1.6,5", "--aim", "0,0.5,0")
    run("add", file, "shot", "Shot", "--camera", "Eye")
    p = lambda *args, code=0: run("paint", file, *args, code=code)
    notes = lambda: {n["owner"]: n["text"] for n in json.load(open(file))["notes"] if n["name"] == "painting"}

    assert "no painting yet" in p("One", "layers", code=1)
    said = p("One", "unwrap", "--size", "512")
    assert "on the model's own places" in said and "on top of" not in said, said
    assert "The model's own colours" in p("One", "layers")
    # The mesh of its ears is used twice, and the ball has no places at all.
    before = open(file, "rb").read()
    assert "do not say where" in p("Round", "unwrap", "--by", "own", code=1)
    assert open(file, "rb").read() == before
    said = p("Round", "unwrap", "--size", "512")
    assert "its own places cannot be used" in said and "It got new ones" in said and "on top of" not in said, said

    # Two copies of one model, each with paint of its own.
    p("Two", "unwrap", "--size", "512")
    first = notes()
    assert len(first) == 3
    p("One", "brush", "Paint", "--at", "-0.5,0.5,0", "--radius", "0.2", "--color", "#ff0000")
    second = notes()
    assert len(set(first.items()) ^ set(second.items())) == 2, (first, second)
    p("Round", "brush", "Paint", "--at", "0,0.4,0.4;0.2,0.5,0.35", "--radius", "0.08", "--color", "#2060c0")
    p("One", "look", os.path.join(folder, "one.png"), "--from", "0,0,1")
    p("Two", "look", os.path.join(folder, "two.png"), "--from", "0,0,1")
    p("Round", "look", os.path.join(folder, "round.png"), "--from", "0.3,0.4,1")
    p("view", os.path.join(folder, "view.png"), "--high", "500")
    pictures = [open(os.path.join(folder, n + ".png"), "rb").read() for n in ("one", "two")]
    assert pictures[0] != pictures[1]

    # Another unwrapping and back: the layers stay.
    p("One", "unwrap", "--by", "found", "--size", "512")
    p("One", "unwrap", "--by", "own", "--size", "1024")
    assert "Paint" in p("One", "layers")

    # A person, painted on her clothes, walks with it.
    run("add", file, "actor", "Ana", "--height", "1.7", "--at", "0,0,0")
    run("set", file, "Ana", "--style", "Person")
    said = p("Ana", "unwrap", "--size", "1024")
    assert "pieces on 1024" in said and "on top of" not in said, said
    p("Ana", "add", "paint", "Paint")
    p("Ana", "brush", "Paint", "--at", "0.06,1.2,0.2;-0.06,1.3,0.2", "--radius", "0.03", "--color", "#ffe000")
    run("add", file, "walk", "Ana", "--start", "0", "--to", "0,2")
    p("Ana", "look", os.path.join(folder, "ana.png"), "--from", "0.3,0.2,1")
    p("view", os.path.join(folder, "walk0.png"), "--high", "900")
    p("view", os.path.join(folder, "walk1.png"), "--high", "900", "--time", "1.3")

    # The look file has a material for each.
    p("export-look", os.path.join(folder, "all.look.json"))
    look = json.load(open(os.path.join(folder, "all.look.json")))
    assert len(look["materials"]) == 4 and len(look["objects"]) == 4
    for one in look["materials"]:
        assert one["pictures_on"] == "paint" and os.path.isfile(os.path.join(folder, one["picture"])), one

    # The folder goes elsewhere with all that is in it.
    other = os.path.join(folder, "moved")
    os.mkdir(other)
    shutil.copy(file, other)
    for name in ("scene3d-assets", "scene3d-paint"):
        shutil.copytree(os.path.join(folder, name), os.path.join(other, name))
    assert "Paint" in run("paint", os.path.join(other, "a.json"), "One", "layers")
    # A model that is damaged is told, and the scene stays.
    for name in os.listdir(os.path.join(other, "scene3d-assets")):
        path = os.path.join(other, "scene3d-assets", name, "model.glb")
        data = bytearray(open(path, "rb").read())
        data[len(data) // 2] ^= 1
        open(path, "wb").write(data)
    assert "changed or damaged" in run("paint", os.path.join(other, "a.json"), "One", "layers", code=1)
    print("models_command_test: all passed")


if len(sys.argv) > 3:
    os.makedirs(sys.argv[3], exist_ok=True)
    work(os.path.abspath(sys.argv[3]))
else:
    with tempfile.TemporaryDirectory() as folder:
        work(folder)
