"""python rig_tool.py SCENE3D_EXE : `scene3d rig` on real files in a temporary folder."""
import json, os, subprocess, sys, tempfile

exe = os.path.abspath(sys.argv[1])
failed = 0


def run(*words, code=0, has=None):
    global failed
    done = subprocess.run([exe, "rig", *words], capture_output=True, text=True, encoding="utf-8", errors="replace")
    said = done.stdout + done.stderr
    if done.returncode != code or (has is not None and has not in said):
        failed += 1
        print("FAIL", words, "exit", done.returncode, "expected", code, has or "", "\n ", said[:600])
    return said


def bone(said, name):
    return next(b for b in json.loads(said)["bones"] if b["name"] == name)


with tempfile.TemporaryDirectory() as folder:
    os.chdir(folder)
    run("help", has="scene3d rig COMMAND")
    run("new", "ana.json", "--height", "1.68", "--fine", "0.4")
    run("info", "ana.json", has="left_forearm")
    run("check", "ana.json", has="Sound.")
    run("move", "ana.json", "walk")
    run("move", "ana.json", "wave")
    run("play", "ana.json", "walk", "--travels", "yes")
    run("play", "ana.json", "wave", "--start", "0.5", "--over", "yes", "--under", "right_upper_arm", "--fade", "0.2,0.2", "--end", "2.5")
    said = run("dump", "ana.json", "--time", "2")
    if not 1.5 < bone(said, "hips")["from"][2] < 3.5:
        failed += 1
        print("FAIL the walk does not go forward", bone(said, "hips"))
    run("reach", "ana.json", "left_hand", "--to", "0.4,1.2,2.6", "--pole", "0.3,-1,-0.3")
    run("export", "ana.json", "ana.glb", "--bake", "0,2,24", has="Written")
    run("export", "ana.json", "walk.bvh", "--clip", "walk")
    run("import", "ana.glb", "again.json")
    run("info", "again.json", has="baked")
    run("new", "ben.json", "--kind", "child", "--fine", "0.4")
    run("learn", "ben.json", "walk.bvh", has="Learnt")
    run("learn", "ben.json", "ana.glb", "--clip", "wave", has="Learnt")
    run("clean", "ben.json", "motion", "--smooth", "0.03", "--reduce", "0.5,0.002", has="not needed")
    run("play", "ben.json", "motion", "--loops", "yes", "--travels", "yes")
    # A bare shape gets bones, weights and a walk.
    run("fit", "again.json")
    run("move", "again.json", "walk")
    run("info", "again.json", has="walk")
    run("pose", "ana.json", "salute", "--set", "right_upper_arm=-90,-20,0;right_forearm=-120,0,0")
    run("pose", "ana.json", "other", "--mirror", "salute")
    run("bone", "ana.json", "left_forearm", "--roll", "20", "--low", "-140,0,-80", "--high", "5,0,80", "--stretch", "1,1.1")
    run("add-bone", "ana.json", "tail", "--from", "0,0.9,-0.1", "--to", "0,0.7,-0.3", "--parent", "hips")
    run("weigh", "ana.json", "--fine", "96")
    run("smooth", "ana.json", "top")
    run("mirror", "ana.json", "top", "--from", "left")
    run("volume", "ana.json", "1")
    run("remove", "ana.json", "tail")
    run("remove", "ana.json", "salute")
    run("check", "ana.json", has="Sound.")
    before = open("ana.json", "rb").read()
    # Refusals name the trouble and change nothing.
    run("bone", "ana.json", "nobody", "--roll", "3", code=1, has="nobody")
    run("bone", "ana.json", "head", "--low", "10,0,0", "--high", "0,0,0", code=1, has="limit")
    run("bone", "ana.json", "head", "--at", "nan,0,0", code=2)
    run("play", "ana.json", "walk", "--spede", "2", code=2, has="--spede")
    run("volume", "ana.json", "7", code=1)
    run("dance", "ana.json", code=2)
    run("info", "missing.json", code=1)
    run("learn", "ana.json", "ana.json", "--clip", "tango", code=1)
    run("fit", "ana.json", "--guides", "nose=0,1,0", code=2, has="nose")
    open("bad.bvh", "w").write("HIERARCHY\nROOT a\n{\nOFFSET 0 0 zero\n")
    run("learn", "ana.json", "bad.bvh", code=1, has="Line 4")
    open("bad.json", "w").write("{]")
    run("info", "bad.json", code=1)
    if open("ana.json", "rb").read() != before:
        failed += 1
        print("FAIL a refused command changed the file")
    left = [n for n in os.listdir(".") if n.endswith(".new")]
    if left:
        failed += 1
        print("FAIL left over:", left)
    os.chdir(os.path.dirname(exe))
print("rig tool:", "all well" if failed == 0 else f"{failed} failed")
sys.exit(1 if failed else 0)
