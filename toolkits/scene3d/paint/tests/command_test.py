"""The `scene3d paint` command line from outside: the examples, wrong words, carrying paint over, files that are damaged, gone or left over.
python toolkits/scene3d/paint/tests/command_test.py SCENE3D_EXE [FONT.ttf]"""
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
import zlib

EXE = os.path.abspath(sys.argv[1])
HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "..", "examples", "paint")


def run(*args, code=0, cwd=None):
    done = subprocess.run([EXE, *args], capture_output=True, text=True, encoding="utf-8", cwd=cwd)
    assert done.returncode == code, (args, done.returncode, done.stdout, done.stderr)
    return done.stdout if code == 0 else done.stderr


def png(path):
    """Width, height, channels and rows of an 8 bit PNG, read without the toolkit."""
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    at, packed, head = 8, b"", None
    while at < len(data):
        size, name = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        assert struct.unpack(">I", data[at + 8 + size:at + 12 + size])[0] == zlib.crc32(name + body), name
        if name == b"IHDR":
            head = struct.unpack(">IIBB", body[:10])
        if name == b"IDAT":
            packed += body
        at += 12 + size
    wide, high, depth, kind = head
    each = {0: 1, 2: 3, 6: 4}[kind]
    raw, rows, last = zlib.decompress(packed), [], bytes(wide * each)
    assert depth == 8 and len(raw) == high * (wide * each + 1)
    for y in range(high):
        line = raw[y * (wide * each + 1):(y + 1) * (wide * each + 1)]
        row = bytes((a + b) & 255 for a, b in zip(line[1:], last)) if line[0] == 2 else line[1:]
        assert line[0] in (0, 2)
        rows.append(row)
        last = row
    return wide, high, each, rows


def main():
    with tempfile.TemporaryDirectory() as folder:
        file = os.path.join(folder, "a.json")
        run("new", file)
        run("model", file, "new", "Box", "box", "--size", "1,1,1", "--rows", "2,2,2", "--color", "#808080")
        p = lambda *args, code=0: run("paint", file, *args, code=code)
        assert "no painting yet" in p("Box", "layers", code=1)
        assert "6 pieces on 256" in p("Box", "unwrap", "--size", "256")
        note = lambda: [n["text"] for n in json.load(open(file))["notes"] if n["name"] == "painting"][0]
        first = note()
        p("Box", "add", "fill", "Red", "--color", "#ff0000", "--rough", "0.25")
        assert note() != first

        # Every refusal says why and changes nothing.
        before = open(file, "rb").read()
        for wrong, part, code in (
            (("Box", "add", "fill", "Red", "--color", "#00ff00"), "of this name already", 1),
            (("Box", "add", "fill", "X", "--color", "red"), "#rrggbb", 2),
            (("Box", "add", "fill", "X", "--colour", "#ff0000"), "means nothing here", 2),
            (("Box", "add", "oil", "X"), "paint, fill, pattern or picture", 1),
            (("Box", "add", "pattern", "X", "--color", "#ff0000"), "needs a recipe", 1),
            (("Box", "add", "fill", "X", "--mask", "edges with=3"), "has no with", 1),
            (("Box", "add", "fill", "X", "--height", "1"), "a height goes from", 1),
            (("Box", "brush", "Red", "--at", "0,0.5,0", "--radius", "0.1", "--color", "#ffffff"), "only a paint layer", 1),
            (("Box", "brush", "Blue", "--at", "0,0.5,0", "--radius", "0.1", "--color", "#ffffff"), "no layer Blue", 1),
            (("Box", "brush", "Red", "--at", "0,0.5", "--radius", "0.1", "--on-mask", "0"), "x,y,z", 2),
            (("Box", "brush", "Red", "--at", "0,0.5,0", "--radius", "-1", "--on-mask", "0"), "radius goes from", 1),
            (("Box", "brush", "Red", "--at", "90,0,0", "--radius", "0.1", "--on-mask", "0"), "far away", 1),
            (("Box", "unwrap", "--size", "1000"), "texels wide", 1),
            (("Box", "unwrap", "--by", "magic"), "--by is", 2),
            (("Box", "unwrap", "--by", "marked", "--seams", "chosen"), "no edge is chosen", 1),
            (("Box", "polish"), "is no command", 2),
            (("Bin", "layers"), "Bin", 1),
            (("run", "nowhere.txt"), "cannot read the script", 1),
        ):
            said = p(*wrong, code=code)
            assert part in said, (wrong, said)
            assert open(file, "rb").read() == before, wrong

        # Pictures hold what was painted.
        said = p("Box", "export", "--to", os.path.join(folder, "out"))
        assert "color.png" in said and "roughness.png" in said and "metal.png" not in said and "normal.png" not in said, said
        wide, high, each, rows = png(os.path.join(folder, "out", "color.png"))
        assert (wide, high, each) == (256, 256, 3)
        colours = {rows[y][x * 3:x * 3 + 3] for y in range(256) for x in range(256)}
        assert colours == {b"\xff\x00\x00", b"\x80\x80\x80"} or colours == {b"\xff\x00\x00"}, colours
        wide, high, each, rows = png(os.path.join(folder, "out", "roughness.png"))
        assert each == 1 and 64 in {v for row in rows for v in row}
        p("Box", "glb", os.path.join(folder, "box.glb"))
        data = open(os.path.join(folder, "box.glb"), "rb").read()
        model = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
        assert len(model["images"]) == 2 and "TEXCOORD_0" in model["meshes"][0]["primitives"][0]["attributes"], model
        assert run("inspect", os.path.join(folder, "box.glb"))

        # A script is all or nothing, and tells the line.
        script = os.path.join(folder, "s.txt")
        open(script, "w").write('Box add paint Spots   # a remark\nBox brush Spots --at 0,0.5,0 --radius 0.2 --color #0000ff\n\nBox brush Spots --at 0,0.5,0 --radius\n')
        before = open(file, "rb").read()
        assert "line 4" in p("run", script, code=2)
        assert open(file, "rb").read() == before
        open(script, "w").write('Box add paint Spots\nBox brush Spots --at 0,0.5,0 --radius 0.2 --color #0000ff\n')
        p("run", script)

        # The body gets other faces: it says so, and unwrapping again carries the paint over.
        run("model", file, "Box", "choose", "faces", "all")
        run("model", file, "Box", "subdivide")
        assert "carries the paint over" in p("Box", "layers", code=1)
        p("Box", "unwrap", "--size", "512")
        assert "Spots" in p("Box", "layers")
        p("Box", "map", os.path.join(folder, "m.png"), "--wide", "64")

        # Left-over files go only when no scene names them, and not while they are young.
        beside = os.path.join(folder, "scene3d-paint")
        assert p("tidy").startswith("0 files")
        old = time.time() - 7200
        for one in os.listdir(beside):
            os.utime(os.path.join(beside, one), (old, old))
        said = p("tidy")
        assert not said.startswith("0 files") and "1 paintings in use" in said, said
        p("tidy", "--remove", "yes")
        assert "Spots" in p("Box", "layers") and p("tidy").startswith("0 files")

        # Damage is told by the name of the file.
        tiles = [n for n in os.listdir(beside) if n.endswith(".tiles")][0]
        whole = open(os.path.join(beside, tiles), "rb").read()
        open(os.path.join(beside, tiles), "wb").write(whole[:len(whole) // 2])
        assert tiles in p("Box", "layers", code=1)
        os.remove(os.path.join(beside, tiles))
        assert "cannot read" in p("Box", "layers", code=1)
        open(os.path.join(beside, tiles), "wb").write(whole)
        assert "Spots" in p("Box", "layers")

        # The examples run by themselves, with nothing but the repository.
        for name, thing in (("toolbox", "Toolbox"), ("crate", "Crate"), ("check", "Box")):
            one = os.path.join(folder, name + ".json")
            run("new", one)
            run("model", one, "run", os.path.join(EXAMPLES, name + "-body.txt"))
            run("paint", one, "run", os.path.join(EXAMPLES, name + "-paint.txt"), cwd=folder)
            assert "on top of" not in run("paint", one, thing, "about")
        assert "no block letter" in p("words", "\u00e4", os.path.join(folder, "w.png"), code=1)
        if len(sys.argv) > 2:
            assert "pixels" in p("words", "Fragile", os.path.join(folder, "w.png"), "--font", sys.argv[2])
    print("command_test: all passed")


main()
