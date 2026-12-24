"""OBJ, STL and PLY from the command line, against files written here and small readers written here, so that no mistake can hide by being
made twice: sizes, which way is up, colours, materials, pictures, polygons with a bay, text and bytes in both orders, damaged files, exports.

  python formats_test.py SCENE3D_EXE
"""
import json
import random
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path


def run(*words, code=0):
    done = subprocess.run([sys.argv[1], *map(str, words)], capture_output=True, text=True, encoding="utf8")
    assert done.returncode == code, (words, done.returncode, done.stdout, done.stderr)
    return done.stdout + done.stderr


def png(path, rgb):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\0" + bytes(rgb))) + chunk(b"IEND", b""))


# A box 1 wide (x), 2 deep (y), 3 high (z), Z up, its faces seen from outside.
SPOTS = [(x, y, z) for z in (0, 3) for y in (0, 2) for x in (0, 1)]
SIDES = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
TRIANGLES = [t for a, b, c, d in SIDES for t in ((a, b, c), (a, c, d))]


def cross(a, b, c):
    u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def volume(corners):
    return sum(sum(p[i] * q for i, q in enumerate(cross((0, 0, 0), a, b))) and sum(c[i] * q for i, q in enumerate(cross((0, 0, 0), a, b))) / 6 for a, b, c in corners for p in [c])


def glb(path):
    """The triangles of a .glb in the world, with a colour each (factor times vertex colour), by a reader of its own."""
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    doc, blob = json.loads(data[20:20 + size]), data[28 + size:]

    def values(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        kind = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[a["componentType"]]
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        flat = struct.unpack_from(f"<{a['count'] * width}{kind}", blob, at)
        return [flat[k:k + width] for k in range(0, len(flat), width)]

    out = []

    def walk(i, chain):
        n = doc["nodes"][i]
        chain = chain + [n]
        for p in doc["meshes"][n["mesh"]]["primitives"] if "mesh" in n else []:
            spots = values(p["attributes"]["POSITION"])
            tones = values(p["attributes"]["COLOR_0"]) if "COLOR_0" in p["attributes"] else None
            factor = doc["materials"][p["material"]].get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])
            index = [k[0] for k in values(p["indices"])]
            for k in range(0, len(index), 3):
                corners = []
                for j in index[k:k + 3]:
                    v = spots[j]
                    for m in reversed(chain):
                        if "matrix" in m:
                            e = m["matrix"]
                            v = [e[q] * v[0] + e[4 + q] * v[1] + e[8 + q] * v[2] + e[12 + q] for q in range(3)]
                            continue
                        s = m.get("scale", [1, 1, 1])
                        v = [v[q] * s[q] for q in range(3)]
                        x, y, z, w = m.get("rotation", [0, 0, 0, 1])
                        t = [2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])]
                        v = [v[0] + w * t[0] + y * t[2] - z * t[1], v[1] + w * t[1] + z * t[0] - x * t[2], v[2] + w * t[2] + x * t[1] - y * t[0]]
                        v = [v[q] + m.get("translation", [0, 0, 0])[q] for q in range(3)]
                    corners.append(tuple(v))
                tone = [factor[q] * (tones[index[k]][q] if tones else 1) for q in range(3)]
                out.append((corners, tone))
        for c in n.get("children", []):
            walk(c, chain)
    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(i, [])
    return out, doc


def size_of(triangles):
    every = [p for t in triangles for p in t]
    return [round(max(p[i] for p in every) - min(p[i] for p in every), 4) for i in range(3)]


def light(byte):
    v = byte / 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def kept(folder, name):
    """Bring a file into a scene and give the .glb that is kept of it."""
    scene = folder / f"{name}.scene.json"
    said = run("import", folder / name, scene, "It")
    thing = next(o for o in json.loads(scene.read_text(encoding="utf8"))["objects"] if o["name"] == "It")
    return glb(folder / "scene3d-assets" / thing["asset"] / "model.glb"), thing, said


def stl_bytes(corners):
    return b"solid but not a text".ljust(80, b" ") + struct.pack("<I", len(corners)) + b"".join(struct.pack("<12fH", 0, 0, 0, *[x for p in t for x in p], 0) for t in corners)


def ply(end, colours=True):
    head = f"ply\nformat {'ascii' if end is None else 'binary_little_endian' if end == '<' else 'binary_big_endian'} 1.0\ncomment made here\nelement vertex 8\n"
    head += "property double x\nproperty float y\nproperty short z\nproperty uchar quality\n" + ("property uchar red\nproperty uchar green\nproperty uchar blue\n" if colours else "")
    head += "element face 6\nproperty uchar flags\nproperty list uchar int vertex_indices\nelement edge 1\nproperty int a\nproperty int b\nend_header\n"
    out = head.encode()
    tone = (200, 100, 0) if colours else ()
    if end is None:
        out += "".join(f"{x} {y}.0 {z} 7 {' '.join(map(str, tone))}\n" for x, y, z in SPOTS).encode()
        return out + "".join(f"1 4 {a} {b} {c} {d}\n" for a, b, c, d in SIDES).encode() + b"0 1\n"
    for x, y, z in SPOTS:
        out += struct.pack(end + "dfhB" + "B" * len(tone), x, y, z, 7, *tone)
    for s in SIDES:
        out += struct.pack(end + "BB4i", 1, 4, *s)
    return out + struct.pack(end + "2i", 0, 1)


OBJ = """# a box, Y up here\r
mtllib my looks.mtl
o Box one
""" + "".join(f"v {x} {z} {-y}\n" for x, y, z in SPOTS) + """vt 0 0
vt 1 0
vt 1 1
vt 0 1
usemtl red one
""" + "".join("f " + " ".join(f"{k + 1}/{j + 1}" for j, k in enumerate(s)) + "\n" for s in SIDES[:3]) + """g second \\
part
usemtl blue
s 1
""" + "".join("f " + " ".join(f"{k - 8}" for k in s) + "\n" for s in SIDES[3:]) + "l 1 2\nf 1 2 99\n"
MTL = "newmtl red one\nKd 1 0 0\nNs 200\nmap_Kd -s 1 1 1 -o 0 0 my picture.png\nnewmtl blue\nKd 0 0 0.5\nd 0.4\nPm 1\nPr 0.25\nKe 0.1 0.2 0.3\n"


def main():
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        box = [tuple(SPOTS[i] for i in t) for t in TRIANGLES]
        # Bytes, bytes that begin like a text, and a text; the same box in all.
        (folder / "a.stl").write_bytes(stl_bytes(box))
        (folder / "b.stl").write_text("solid x\n" + "".join("facet normal 0 0 0\n outer loop\n" + "".join("  vertex %g %.3e %g\n" % p for p in t) + " endloop\nendfacet\n" for t in box) + "endsolid x\n")
        for end, f in ((None, "text.ply"), ("<", "small.ply"), (">", "large.ply")):
            (folder / f).write_bytes(ply(end))
        (folder / "plain.ply").write_bytes(ply("<", False))
        (folder / "box.obj").write_text(OBJ, newline="")
        (folder / "my looks.mtl").write_text(MTL)
        png(folder / "my picture.png", (10, 200, 30))
        for f in ("a.stl", "b.stl", "text.ply", "small.ply", "large.ply", "plain.ply", "box.obj"):
            (made, doc), thing, said = kept(folder, f)
            corners = [t for t, _ in made]
            # 1 wide, 3 high, 2 deep once it stands as we have it; outside is outside, so its volume is above 0.
            assert len(made) == 12 and size_of(corners) == [1, 3, 2], (f, len(made), size_of(corners))
            assert abs(volume(corners) - 6) < 1e-4, (f, volume(corners))
            assert [round(x, 4) for x in thing["size"]] == [1, 3, 2], (f, thing["size"])
            if f in ("text.ply", "small.ply", "large.ply"):
                assert all(abs(a - light(b)) < 1e-3 for _, tone in made for a, b in zip(tone, (200, 100, 0))), (f, made[0][1])
            if f != "box.obj":
                assert "unit" in said, said
        # Which way is up can be said.
        run("import", folder / "a.stl", folder / "up.json", "It", "--up", "y")
        thing = next(o for o in json.loads((folder / "up.json").read_text())["objects"] if o["name"] == "It")
        assert [round(x, 4) for x in thing["size"]] == [1, 2, 3]
        run("import", folder / "a.stl", folder / "up.json", "Other", "--up", "x", code=2)
        # The materials of the OBJ, by name, with picture, glow, metal and see-through; what was left out is told.
        (made, doc), thing, said = kept(folder, "box.obj")
        looks = {m["name"]: m for m in doc["materials"]}
        red, blue = looks["red one"], looks["blue"]
        assert red["pbrMetallicRoughness"]["baseColorFactor"][:3] == [1, 0, 0] and "baseColorTexture" in red["pbrMetallicRoughness"]
        assert abs(red["pbrMetallicRoughness"]["roughnessFactor"] - (2 / 202) ** 0.5) < 1e-3 and red["pbrMetallicRoughness"]["metallicFactor"] == 0
        assert blue["alphaMode"] == "BLEND" and abs(blue["pbrMetallicRoughness"]["baseColorFactor"][3] - 0.4) < 1e-6
        assert abs(blue["pbrMetallicRoughness"]["baseColorFactor"][2] - light(127.5)) < 1e-3 and abs(blue["emissiveFactor"][2] - light(76.5)) < 1e-3
        assert len(doc["images"]) == 1 and {n.get("name") for n in doc["nodes"]} >= {"Box one", "second part"}, doc["nodes"]
        assert "corners that are not there" in said and "Lines and points" in said, said
        # Nothing outside the folder is opened; what is missing is told and the model comes all the same.
        (folder / "in").mkdir()
        (folder / "in" / "out.obj").write_text(OBJ.replace("my looks.mtl", "../my looks.mtl"))
        assert "outside its own folder" in run("inspect", folder / "in" / "out.obj", code=1)
        (folder / "in" / "lost.obj").write_text(OBJ)
        assert "not beside it" in run("inspect", folder / "in" / "lost.obj")
        # A polygon with a bay: its surface is 3, not 4, and no triangle lies outside.
        ell = [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)]
        for turn in range(6):
            points = ell[turn:] + ell[:turn]
            (folder / "ell.obj").write_text("".join(f"v {x} {y} 0\n" for x, y in points) + "f 1 2 3 4 5 6\n")
            (made, _), _, _ = kept(folder, "ell.obj")
            area = [cross(*t)[2] / 2 for t, _ in made]
            assert len(area) == 4 and min(area) > 0 and abs(sum(area) - 3) < 1e-6, (turn, area)
        # Out again and in again: every kind, with colours, against the readers here.
        scene = folder / "out.json"
        run("new", scene, "--name", "out")
        run("add", scene, "box", "Red", "--size", "1,2,3", "--at", "0,1,0", "--color", "#c80000")
        run("add", scene, "cylinder", "Post", "--size", "0.5,1,0.5", "--at", "3,0.5,0")
        run("import", folder / "box.obj", scene, "Model", "--at", "-3,0,0")
        run("export", scene, folder / "all.glb", "--still", "yes")
        want = [t for t, _ in glb(folder / "all.glb")[0]]
        for f in ("all.stl", "all.ply", "all.obj"):
            said = run("export", scene, folder / f)
            assert f"{len(want)} triangles" in said, (said, len(want))
            assert "already" in run("export", scene, folder / f, code=1)
            run("export", scene, folder / f, "--replace", "yes")
        data = (folder / "all.stl").read_bytes()
        got = [[(v[3], v[5], -v[4]), (v[6], v[8], -v[7]), (v[9], v[11], -v[10])] for v in struct.iter_unpack("<12fH", data[84:])]
        assert len(data) == 84 + 50 * len(want) and size_of(got) == size_of(want) and abs(volume(got) - volume(want)) < 1e-3
        data = (folder / "all.ply").read_bytes()
        head, body = data.split(b"end_header\n", 1)
        row = "<6f3B2f" if b"property float s" in head else "<6f3B"
        count = int(head.split(b"element vertex ")[1].split()[0])
        spots = list(struct.iter_unpack(row, body[:count * struct.calcsize(row)]))
        got = [[(p[0], p[2], -p[1]) for p in spots[k:k + 3]] for k in range(0, count, 3)]
        assert size_of(got) == size_of(want) and abs(volume(got) - volume(want)) < 1e-3
        assert any(p[6:9] == (200, 0, 0) for p in spots), {p[6:9] for p in spots}
        lines = (folder / "all.obj").read_text(encoding="utf8").splitlines()
        spots = [tuple(map(float, l.split()[1:4])) for l in lines if l.startswith("v ")]
        got = [[spots[int(c.split("/")[0]) - 1] for c in l.split()[1:]] for l in lines if l.startswith("f ")]
        assert size_of(got) == size_of(want) and abs(volume(got) - volume(want)) < 1e-3
        looks = (folder / "all.mtl").read_text(encoding="utf8")
        assert "Kd 0.7843" in looks and "map_Kd all-1.png" in looks and (folder / "all-1.png").read_bytes() == (folder / "my picture.png").read_bytes()
        assert {l[2:] for l in lines if l.startswith("o ")} >= {"Red", "Post"}, [l for l in lines if l.startswith("o ")]
        for f in ("all.stl", "all.ply", "all.obj"):
            (made, _), _, _ = kept(folder, f)
            corners = [t for t, _ in made]
            assert size_of(corners) == size_of(want) and abs(volume(corners) - volume(want)) < 2e-3, f
        # What is no model is refused in words, and nothing is written.
        for f, data in (("x.stl", b"hello"), ("x.ply", b"ply\nformat ascii 1.0\n"), ("x.obj", b"hello"), ("p.obj", b"v 0 0 0\nv 1 1 1\n"), ("p.ply", ply("<").replace(b"element face 6", b"element fern 6")), ("n.stl", stl_bytes([((0, 0, float("nan")), (1, 0, 0), (0, 1, 0))])), ("e.obj", b"")):
            (folder / f).write_bytes(data)
            said = run("inspect", folder / f, code=1)
            assert said.startswith("scene3d: ") and len(said) < 300, said
        # Damaged in every way: an answer each time, never a crash.
        sources = [folder / f for f in ("a.stl", "b.stl", "text.ply", "small.ply", "large.ply", "box.obj")]
        rest = random.Random(5)
        used = 0
        for trial in range(120):
            source = sources[trial % len(sources)]
            data = bytearray(source.read_bytes())
            for _ in range(rest.randint(1, 6)):
                at = rest.randrange(len(data))
                how = rest.randrange(4)
                if how == 0:
                    data[at] = rest.randrange(256)
                elif how == 1:
                    del data[at:at + rest.randint(1, 40)]
                elif how == 2:
                    data[at:at] = rest.choice((b"-1", b"99999999999", b"nan", b"1e999", b"\n", b"/", b"\\\n", bytes(8), b"\xff" * 8))
                else:
                    data = data[:at + 1]
            harmed = folder / ("harmed" + source.suffix)
            harmed.write_bytes(data)
            done = subprocess.run([sys.argv[1], "inspect", str(harmed)], capture_output=True, timeout=20)
            assert done.returncode in (0, 1), (trial, done.returncode, done.stderr[-300:])
            used += done.returncode == 0
        assert used > 20
    print("scene3d formats: OBJ, STL and PLY passed")


if __name__ == "__main__":
    main()
