"""FBX in, against files written here in both forms and placed by a reckoning written here from the documented product of a placement; and,
where a folder of the same models as FBX and GLB from another program is given, against that program's own GLB.

  python fbx_test.py SCENE3D_EXE [FOLDER WITH "FBX format" AND "GLB format"]
"""
import json
import math
import random
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

from formats_test import SIDES, SPOTS, TRIANGLES, glb, kept, png, run, volume
from usd_test import Played, about, asset_of, eye, move, put, same_places, size, times

TICKS = 46186158000


# ---- a file as a list of (name, values, inner), written in either form
def L(v):
    """A whole number of eight bytes."""
    return ("L", v)


def binary(tree, version=7400, pressed=True):
    wide = version >= 7500
    form, empty = ("<3Q", 25) if wide else ("<3I", 13)

    def value(v):
        if isinstance(v, tuple):
            return b"L" + struct.pack("<q", v[1])
        if isinstance(v, bool):
            return b"C" + bytes([v])
        if isinstance(v, int):
            return b"I" + struct.pack("<i", v)
        if isinstance(v, float):
            return b"D" + struct.pack("<d", v)
        if isinstance(v, str):
            # "Model::Chair" of the text form is written the other way round here.
            if "::" in v:
                a, b = v.split("::", 1)
                v = b + "\0\1" + a
            return b"S" + struct.pack("<I", len(v.encode())) + v.encode()
        if isinstance(v, bytes):
            return b"R" + struct.pack("<I", len(v)) + v
        kind = "l" if any(isinstance(x, int) and abs(x) > 2 ** 31 for x in v) else "i" if all(isinstance(x, int) for x in v) else "d"
        raw = struct.pack(f"<{len(v)}{ {'l': 'q', 'i': 'i', 'd': 'd'}[kind]}", *v)
        packed = zlib.compress(raw) if pressed else raw
        return kind.encode() + struct.pack("<3I", len(v), int(pressed), len(packed)) + packed

    out = bytearray(b"Kaydara FBX Binary  \0\x1a\0" + struct.pack("<I", version))

    def write(node):
        name, values, inner = node
        at = len(out)
        out.extend(bytes(empty - 1) + bytes([len(name)]) + name.encode())
        body = b"".join(map(value, values))
        out.extend(body)
        for x in inner or []:
            write(x)
        if inner is not None:
            out.extend(bytes(empty))
        struct.pack_into(form, out, at, len(out), len(values), len(body))
    for x in tree:
        write(x)
    return bytes(out) + bytes(empty) + b"some footer nobody describes"


def words(tree, version=7400):
    out = [f"; FBX {version // 1000}.{version // 100 % 10}.0 project file", "; a remark: with a colon {"]

    def value(v):
        return str(v[1]) if isinstance(v, tuple) else ("T" if v else "F") if isinstance(v, bool) else '"' + v.replace('"', "&quot;") + '"' if isinstance(v, str) else repr(v)

    def write(node, tab):
        name, values, inner = node
        if values and isinstance(values[0], list):
            numbers = [repr(x) for x in values[0]]
            lines = [",".join(numbers[k:k + 7]) for k in range(0, len(numbers), 7)]
            out.append(f"{tab}{name}: *{len(numbers)} {{")
            out.append(f"{tab}\ta: " + ",\n".join(lines))
            out.append(tab + "} ")
            return
        out.append(f"{tab}{name}: " + ", ".join(map(value, values)) + (" {" if inner is not None else ""))
        if inner is not None:
            for x in inner:
                write(x, tab + "\t")
            out.append(tab + "}")
    for x in tree:
        write(x, "")
    return "\r\n".join(out).encode() + b"\r\n"


def props(**values):
    return ("Properties70", [], [("P", [k.replace("_", " "), "x", "", "A", *([v] if isinstance(v, tuple) and v[0] == "L" else [float(q) for q in v] if isinstance(v, (tuple, list)) else [v])], None) for k, v in values.items()])


def corners(faces):
    return [i for f in faces for i in (*f[:-1], -f[-1] - 1)]


def box(id_, *layers, z_up=False):
    return ("Geometry", [L(id_), "Geometry::box", "Mesh"], [("Vertices", [[float(x) for p in SPOTS for x in p]], None), ("PolygonVertexIndex", [corners(SIDES)], None), *layers])


def file(objects, links, settings=None):
    return [("FBXHeaderExtension", [], [("FBXHeaderVersion", [1003], None), ("FBXVersion", [7400], None)]),
            ("GlobalSettings", [], [("Version", [1000], None), props(**(settings or {"UnitScaleFactor": 100.0}))]),
            ("Objects", [], objects), ("Connections", [], [("C", [kind, L(a), L(b), *more], None) for kind, a, b, *more in links])]


def turned(degrees, order="XYZ"):
    m = eye()
    for axis in order:
        m = times(m, about("XYZ".index(axis), degrees["XYZ".index(axis)]))
    return m


def undo(m):
    r = [[m[j][i] for j in range(3)] + [0] for i in range(3)] + [[0, 0, 0, 1]]
    return times(move(-m[3][0], -m[3][1], -m[3][2]), r)


def main():
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        plain = [tuple(SPOTS[i] for i in t) for t in TRIANGLES]

        made_so_far = [0]

        def scene(f, tree, version=7400, **more):
            # A name of its own each time: a scene keeps what came in before.
            made_so_far[0] += 1
            f = f"{Path(f).stem}{made_so_far[0]}.fbx"
            (folder / f).write_bytes(words(tree) if f.startswith("w") else binary(tree, version, **more))
            return kept(folder, f)

        def where(made, m, by=1.0):
            same_places(made, [tuple(tuple(x * by for x in put(m, p)) for p in t) for t in plain])

        # Every form of the file, a placement with everything the documented product has, the six orders of turning.
        orders = ["XYZ", "XZY", "YZX", "YXZ", "ZXY", "ZYX"]
        for k, order in enumerate(orders):
            stand = dict(Lcl_Translation=(1, 2, 3), Lcl_Rotation=(30, 50, 70), Lcl_Scaling=(1, 2, 0.5), RotationOffset=(0.1, 0.2, 0.3), RotationPivot=(1, 0, 2), PreRotation=(10, 20, 30),
                         PostRotation=(5, 15, 25), ScalingOffset=(0.4, 0, 0.1), ScalingPivot=(0, 1, 1), RotationOrder=k, RotationActive=True)
            tree = file([box(10), ("Model", [L(1), "Model::Holder", "Null"], [props(Lcl_Translation=(0, 0, 10))]), ("Model", [L(2 ** 40 + 1), "Model::Box one", "Mesh"], [props(**stand)])],
                        [("OO", 1, 0), ("OO", 2 ** 40 + 1, 1), ("OO", 10, 2 ** 40 + 1)])
            m = eye()
            for step in (move(0, -1, -1), size(1, 2, 0.5), move(0, 1, 1), move(0.4, 0, 0.1), move(-1, 0, -2), undo(turned((5, 15, 25))), turned((30, 50, 70), order), turned((10, 20, 30)), move(1, 0, 2), move(0.1, 0.2, 0.3), move(1, 2, 3), move(0, 0, 10)):
                m = times(m, step)
            for f, version, more in (("words.fbx", 7400, {}), ("b74.fbx", 7400, {}), ("b77.fbx", 7700, {}), ("plain.fbx", 7500, {"pressed": False})):
                (made, doc), _, _ = scene(f, tree, version, **more)
                where(made, m)
                assert {"Holder", "Box one"} <= {n.get("name") for n in doc["nodes"]}, doc["nodes"]
        # Without RotationActive the pivots stay and the turns before and after do not count, nor the order.
        tree = file([box(10), ("Model", [L(1), "Model::B", "Mesh"], [props(Lcl_Rotation=(30, 50, 70), PreRotation=(10, 20, 30), RotationOrder=5)])], [("OO", 1, 0), ("OO", 10, 1)])
        where(scene("off.fbx", tree)[0][0], turned((30, 50, 70)))
        # Centimetres and Z up, and the surface's own placement, which a thing hung on it does not share.
        tree = file([box(10), ("Model", [L(1), "Model::B", "Mesh"], [props(GeometricTranslation=(0, 0, 5), GeometricRotation=(0, 0, 90), GeometricScaling=(2, 1, 1))]), ("Model", [L(2), "Model::C", "Mesh"], [props(Lcl_Translation=(0, 50, 0))])],
                    [("OO", 1, 0), ("OO", 2, 1), ("OO", 10, 1), ("OO", 10, 2)], dict(UnitScaleFactor=1.0, UpAxis=2, UpAxisSign=1, FrontAxis=1, FrontAxisSign=-1, CoordAxis=0, CoordAxisSign=1))
        (made, doc), _, _ = scene("up.fbx", tree)
        own = times(times(size(2, 1, 1), about(2, 90)), move(0, 0, 5))
        want = [tuple(tuple(x * 0.01 for x in put(times(m, about(0, -90)), p)) for p in t) for m in (own, move(0, 50, 0)) for t in plain]
        same_places(made, want)
        assert len(made) == 24 and len(doc["meshes"]) == 1

        # Lists spread in every way; two materials by their order; a picture beside the file, though the file names a folder of its maker's.
        png(folder / "tex.png", (10, 200, 30))
        uv = ("LayerElementUV", [0], [("MappingInformationType", ["ByPolygonVertex"], None), ("ReferenceInformationType", ["IndexToDirect"], None), ("UV", [[0.0, 0.0, 1.0, 0.25]], None), ("UVIndex", [[0, 1, 1, 0] * 6], None)])
        normal = ("LayerElementNormal", [0], [("MappingInformationType", ["ByPolygon"], None), ("ReferenceInformationType", ["Direct"], None), ("Normals", [[0.0, 0.0, -1.0, 0.0, 0.0, 1.0, 0.0, -1.0, 0.0, 0.0, 1.0, 0.0, -1.0, 0.0, 0.0, 1.0, 0.0, 0.0]], None)])
        stuff = ("LayerElementMaterial", [0], [("MappingInformationType", ["ByPolygon"], None), ("ReferenceInformationType", ["IndexToDirect"], None), ("Materials", [[0, 1, 1, 1, 1, 0]], None)])
        tone = ("LayerElementColor", [0], [("MappingInformationType", ["ByVertice"], None), ("ReferenceInformationType", ["Direct"], None), ("Colors", [[c for k in range(8) for c in (1.0 if k < 4 else 0.0, 1.0, 1.0, 1.0)]], None)])
        tree = file([box(10, normal, uv, stuff, tone), ("Model", [L(1), "Model::B", "Mesh"], [props()]),
                     ("Material", [L(20), "Material::Red", ""], [props(DiffuseColor=(1, 0, 0), TransparentColor=(1, 1, 1), TransparencyFactor=0.25, EmissiveColor=(0, 1, 0), EmissiveFactor=0.5)]),
                     ("Material", [L(21), "Material::Pictured", ""], [props(DiffuseColor=(0.2, 0.2, 0.2))]),
                     ("Texture", [L(30), "Texture::T", ""], [("RelativeFilename", ["..\\..\\somewhere\\tex.png"], None)])],
                    [("OO", 1, 0), ("OO", 10, 1), ("OO", 20, 1), ("OO", 21, 1), ("OP", 30, 21, "DiffuseColor")])
        for f in ("words.fbx", "looks.fbx"):
            (made, doc), thing, said = scene(f, tree)
            looks = {m["name"]: m for m in doc["materials"]}
            red, pictured = looks["Red"], looks["Pictured"]
            assert red["alphaMode"] == "BLEND" and abs(red["pbrMetallicRoughness"]["baseColorFactor"][3] - 0.75) < 1e-6 and red["pbrMetallicRoughness"]["baseColorFactor"][:3] == [1, 0, 0]
            assert red["emissiveFactor"][1] > 0.2 and "baseColorTexture" in pictured["pbrMetallicRoughness"] and len(doc["images"]) == 1, said
            p = Played(asset_of(folder, thing))
            for q in p.doc["meshes"][0]["primitives"]:
                a = {k: p.values(i) for k, i in q["attributes"].items()}
                assert {tuple(round(x, 3) for x in v) for v in a["TEXCOORD_0"]} == {(0, 1), (1, 0.75)}
                assert all(abs(c[0] - (1 if s[2] == 0 else 0)) < 1e-6 for c, s in zip(a["COLOR_0"], a["POSITION"]))
                assert all(sorted(abs(x) for x in n) == [0, 0, 1] for n in a["NORMAL"])
                triangles = len(p.values(q["indices"])) // 3
                assert triangles == (4 if p.doc["materials"][q["material"]]["name"] == "Red" else 8)

        # Movement: a place with keys, a whole turn, one number of three; the picture inside the file.
        def curve(id_, seconds, values, *more):
            return ("AnimationCurve", [L(id_), "AnimCurve::", ""], [("KeyTime", [[int(t * TICKS) for t in seconds]], None), ("KeyValueFloat", [[float(v) for v in values]], None), *more])

        def ways(flags, data, counts):
            return ("KeyAttrFlags", [flags], None), ("KeyAttrDataFloat", [[float(x) for x in data]], None), ("KeyAttrRefCount", [counts], None)
        usual = struct.unpack("<f", struct.pack("<I", 0x0D050D05))[0]
        # The second movement: x goes round from 0 to 4 with slopes, then holds, then goes straight.
        slopes = [6.0, -3.0, usual, 0.0]
        tree = file([box(10), ("Model", [L(1), "Model::B", "Mesh"], [props(Lcl_Translation=(7, 5, 0))]), ("AnimationStack", [L(40), "AnimStack::Take", ""], [props()]), ("AnimationLayer", [L(41), "AnimLayer::Base", ""], []),
                     ("AnimationStack", [L(44), "AnimStack::Second one", ""], [props(LocalStart=L(TICKS))]), ("AnimationLayer", [L(45), "AnimLayer::Base", ""], []), ("AnimationCurveNode", [L(46), "AnimCurveNode::T", ""], [props(**{"d|X": 0.0, "d|Y": 1.0, "d|Z": 2.0})]),
                     curve(52, (1, 2, 3, 4), (0, 4, 1, 9), *ways([50334728, 2, 4], slopes + [0.0] * 8, [1, 1, 2])),
                     ("AnimationCurveNode", [L(42), "AnimCurveNode::T", ""], [props(**{"d|X": 7.0, "d|Y": 5.0, "d|Z": 0.0})]), ("AnimationCurveNode", [L(43), "AnimCurveNode::R", ""], [props(**{"d|X": 0.0, "d|Y": 0.0, "d|Z": 0.0})]),
                     curve(50, (1, 2), (7, 17)), curve(51, (1, 3), (0, 360))],
                    [("OO", 1, 0), ("OO", 10, 1), ("OO", 41, 40), ("OO", 42, 41), ("OO", 43, 41), ("OP", 42, 1, "Lcl Translation"), ("OP", 43, 1, "Lcl Rotation"), ("OP", 50, 42, "d|X"), ("OP", 51, 43, "d|Y"),
                     ("OO", 45, 44), ("OO", 46, 45), ("OP", 46, 1, "Lcl Translation"), ("OP", 52, 46, "d|X")])
        for f in ("words.fbx", "moves.fbx"):
            (_, doc), thing, _ = scene(f, tree)
            assert [a["name"] for a in doc["animations"]] == ["Take", "Second one"]
            p = Played(asset_of(folder, thing))
            for t in (0, 1, 1.25, 1.5, 2, 2.6, 3):
                # The first begins at the beginning, though its first key is a second later.
                u = max(t - 1, 0)
                m = times(about(1, 180 * u), move(7 + 10 * min(u, 1), 5, 0))
                got, want = [q for s in p.at(t) for q in s], [put(m, q) for q in SPOTS]
                assert max(min(math.dist(a, b) for a in got) for b in want) < 1e-3, (f, t)
            p.doc["animations"] = p.doc["animations"][1:]
            for t in (0, 0.2, 0.5, 0.9, 1, 1.5, 1.99, 2, 2.5, 3):
                h = 6 * t * (1 - t) ** 2 + 4 * t * t * (3 - 2 * t) + 3 * t * t * (1 - t) if t < 1 else 4 if t < 2 else 1 + 8 * (t - 2)
                got = [q for s in p.at(t) for q in s]
                assert max(min(math.dist(a, put(move(h, 1, 2), b)) for a in got) for b in SPOTS) < 6e-3, (f, t, h, got[0])

        # What cannot be read is said in words.
        for data, said in ((b"hello", "no FBX file"), (binary(tree, 6100), "older than 2011"), (binary(tree)[:1200], "damaged"), (words(tree)[:-300], "cut short"), (binary(file([], [])), "nothing with a surface")):
            (folder / "x.fbx").write_bytes(data)
            assert said in run("inspect", folder / "x.fbx", code=1), said
        # Damaged in every way: an answer each time, never a crash.
        rest = random.Random(11)
        used, trials = 0, int(sys.argv[3]) if len(sys.argv) > 3 else 200
        sources = [next(folder.glob(f)) for f in ("looks*.fbx", "moves*.fbx", "words*.fbx", "plain*.fbx", "up*.fbx")]
        for trial in range(trials):
            source = sources[trial % len(sources)]
            data = bytearray(source.read_bytes())
            for _ in range(rest.randint(1, 5)):
                at = rest.randrange(len(data))
                how = rest.randrange(4)
                if how == 0:
                    data[at] = rest.randrange(256)
                elif how == 1:
                    del data[at:at + rest.randint(1, 30)]
                elif how == 2:
                    data[at:at] = rest.choice((b"-1", b"9999999999999", b"nan", b"1e999", b"{", b"}", b"\n", b'"', bytes(8), b"\xff" * 8))
                elif rest.random() < 0.3:
                    data = data[:at + 1]
            harmed = folder / "harmed.fbx"
            harmed.write_bytes(data)
            done = subprocess.run([sys.argv[1], "inspect", str(harmed)], capture_output=True, timeout=20)
            assert done.returncode in (0, 1), (trial, done.returncode, done.stderr[-300:])
            used += done.returncode == 0
        print(f"scene3d formats: FBX passed; {trials} damaged files, {used} used, {trials - used} refused")

        # The same models from another program in both formats: every corner with its place on the picture, and every normal.
        if len(sys.argv) > 2 and sys.argv[2] != "-":
            kit, worst, count = Path(sys.argv[2]), [0.0, 0.0, 0.0], 0
            scene_file = folder / "kit.json"
            run("new", scene_file, "--name", "kit")
            for f in sorted((kit / "FBX format").glob("*.fbx")):
                run("import", f, scene_file, f.stem)
                thing = next(o for o in json.loads(scene_file.read_text(encoding="utf8"))["objects"] if o["name"] == f.stem)
                sides = []
                for path in (asset_of(folder, thing), kit / "GLB format" / (f.stem + ".glb")):
                    p = Played(path)
                    flat = []
                    for places, (n, q) in zip(p.at(0), ((n, q) for n in p.doc["nodes"] if "mesh" in n for q in p.doc["meshes"][n["mesh"]]["primitives"])):
                        places_on = p.values(q["attributes"]["TEXCOORD_0"])
                        flat += [(*places[i], *places_on[i]) for (i,) in p.values(q["indices"])]
                    sides.append(flat)
                a, b = sides
                assert len(a) == len(b), (f.stem, len(a), len(b))
                grid = {}
                for v in b:
                    grid.setdefault(tuple(round(x, 2) for x in v[:3]), []).append(v)
                for v in a[::max(1, len(a) // 300)]:
                    near = [q for dx in (-.01, 0, .01) for dy in (-.01, 0, .01) for dz in (-.01, 0, .01) for q in grid.get((round(round(v[0], 2) + dx, 2), round(round(v[1], 2) + dy, 2), round(round(v[2], 2) + dz, 2)), [])]
                    assert near, (f.stem, v)
                    best = min(near, key=lambda q: math.dist(q, v))
                    worst[0] = max(worst[0], math.dist(best[:3], v[:3]))
                    worst[1] = max(worst[1], math.dist(best[3:], v[3:]))
                count += 1
            print(f"{count} models from another program: farthest corner {worst[0]:.6f} m, farthest place on a picture {worst[1]:.6f}")
            assert worst[0] < 1e-3 and worst[1] < 1e-3


if __name__ == "__main__":
    main()
