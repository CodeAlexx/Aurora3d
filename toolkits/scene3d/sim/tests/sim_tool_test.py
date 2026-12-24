"""`scene3d sim` from the command line: set, refuse, list, bake, stop, go on, inspect, and a changed scene.

  python sim_tool_test.py SCENE3D_EXE
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run(*words, code=0):
    done = subprocess.run([sys.argv[1], *map(str, words)], capture_output=True, text=True)
    assert done.returncode == code, (words, done.returncode, done.stdout, done.stderr)
    return done.stdout + done.stderr


with tempfile.TemporaryDirectory() as folder:
    scene = str(Path(folder) / "s.json")
    bake = Path(folder) / "s.sim"
    run("new", scene)
    run("add", scene, "box", "Ground", "--size", "6,0.2,6", "--at", "0,-0.1,0")
    run("add", scene, "box", "Crate", "--size", "0.3,0.3,0.3", "--at", "0,1,0")
    run("add", scene, "plane", "Sheet", "--size", "0.6,0,0.6", "--at", "1.5,1,0")
    run("add", scene, "sphere", "Head", "--size", "0.2,0.2,0.2", "--at", "-1.5,1,0")
    plain = Path(scene).read_text(encoding="utf8")

    # Refusals change nothing and say what is wrong.
    assert "friction" in run("sim", "body", scene, "Crate", "--friction", "-1", code=1)
    assert "role" in run("sim", "body", scene, "Crate", "--role", "heavy", code=1)
    assert "cotton|silk" in run("sim", "cloth", scene, "Sheet", "--fabric", "cobweb", code=1)
    assert "plane" in run("sim", "cloth", scene, "Crate", "--high", "0.1", code=1)
    assert "both" in run("sim", "cloth", scene, "Sheet", "--high", "0.1", "--sides", "0.1", code=1)
    assert "means nothing here" in run("sim", "body", scene, "Crate", "--colour", "red", code=2)
    assert "no command" in run("sim", "dance", scene, "Crate", code=2)
    assert Path(scene).read_text(encoding="utf8") == plain

    run("sim", "world", scene, "--length", "1")
    run("sim", "body", scene, "Crate", "--density", "500")
    run("sim", "cloth", scene, "Sheet", "--spacing", "0.06")
    run("sim", "pin", scene, "Sheet", "corners")
    run("sim", "hair", scene, "Head", "--guides", "10", "--hairs", "50", "--points", "8", "--length", "0.2")
    run("sim", "joint", scene, "Hook", "ball", "--a", "Crate", "--at", "0,1.5,0")
    run("sim", "rope", scene, "Cord", "--from", "2,2,1", "--to", "3,2,1", "--length", "1.3")
    listed = run("sim", "list", scene)
    for word in ("Crate", "Sheet", "Head", "Hook", "Cord", "not baked"):
        assert word in listed, (word, listed)
    assert "not baked" in run("sim", "inspect", scene)

    # In one go, and stopped and gone on with: the same file.
    assert "baked 25 frames" in run("sim", "bake", scene)
    whole = hashlib.sha256(bake.read_bytes()).hexdigest()
    other = Path(folder) / "o.sim"
    assert "stopped after 9 frames" in run("sim", "bake", scene, "--out", other, "--until", 9)
    assert "stopped after 9 frames" in run("sim", "inspect", scene, "--out", other)
    assert "baked 25 frames" in run("sim", "bake", scene, "--out", other, "--again", "yes")
    assert hashlib.sha256(other.read_bytes()).hexdigest() == whole
    seen = run("sim", "inspect", scene, "--frame", 24)
    assert "ready" in seen and "body Crate" in seen and "cloth Sheet" in seen and "hair Head" in seen and "rope Cord" in seen, seen
    assert "mass 13.5" in seen, seen

    # A changed scene: out of date, and nothing of the old bake is shown.
    run("set", scene, "Crate", "--at", "0,1.1,0")
    seen = run("sim", "inspect", scene)
    assert "out of date" in seen and "Crate" not in seen, seen

    # Clothes: refused for nobody and in an unknown cut; accepted for a person, listed, and cleared again.
    run("add", scene, "actor", "Ana", "--at", "3,0,0")
    assert "skirt|jacket|coat" in run("sim", "wear", scene, "Skirt", "toga", "--on", "Ana", code=1)
    run("sim", "wear", scene, "Skirt", "skirt", "--on", "Ana", "--length", "0.5")
    assert "Skirt" in run("sim", "list", scene)
    # Ana is a block figure: the bake says who can wear them.
    assert "style Person" in run("sim", "bake", scene, code=1)
    run("remove", scene, "Skirt")
    run("remove", scene, "Ana")

    # Clearing everything gives the scene back, but for the groups that held the joint and the rope.
    for name in ("Crate", "Sheet", "Head"):
        run("sim", "clear", scene, name)
    run("sim", "clear", scene, "scene")
    run("remove", scene, "Hook")
    run("remove", scene, "Cord")
    run("set", scene, "Crate", "--at", "0,1,0")
    now = json.loads(Path(scene).read_text(encoding="utf8"))
    was = json.loads(plain)
    now.pop("next_id"), was.pop("next_id")
    assert now == was
    print("scene3d sim command line: passed")
