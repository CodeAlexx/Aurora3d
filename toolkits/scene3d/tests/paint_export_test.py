"""What was painted on things, in exported models: the pictures are looked up here at known places of the surface, by a reading of the file
of its own, so that places, sides and channels all have to be right.

  python paint_export_test.py SCENE3D_EXE
"""
import json
import math
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

TOOL = Path(sys.argv[1]).resolve()


def run(*words, code=0, cwd=None):
    done = subprocess.run([str(TOOL), *words], capture_output=True, text=True, encoding="utf8", cwd=cwd)
    assert done.returncode == code, (words, done.returncode, done.stdout, done.stderr)
    return done.stdout + done.stderr


def png(path):
    """Width, height, channels and rows of an 8 bit PNG."""
    data, at, packed = path.read_bytes(), 8, b""
    while at < len(data):
        size, name = struct.unpack(">I4s", data[at:at + 8])
        if name == b"IHDR":
            wide, high, depth, kind = struct.unpack(">IIBB", data[at + 8:at + 18])
        if name == b"IDAT":
            packed += data[at + 8:at + 8 + size]
        at += 12 + size
    each, raw, rows, last = {0: 1, 2: 3, 6: 4}[kind], zlib.decompress(packed), [], None
    long = wide * each
    for y in range(high):
        how, line = raw[y * (long + 1)], bytearray(raw[y * (long + 1) + 1:(y + 1) * (long + 1)])
        if how == 2:
            line = bytearray((a + b) & 255 for a, b in zip(line, last)) if last else line
        for i in range(long if how not in (0, 2) else 0):
            left, up, both = line[i - each] if i >= each else 0, last[i] if last else 0, last[i - each] if last and i >= each else 0
            guess = left + up - both
            near = min((abs(guess - left), 0, left), (abs(guess - up), 1, up), (abs(guess - both), 2, both))[2]
            line[i] = (line[i] + (0, left, up, (left + up) // 2, near)[how]) & 255
        rows.append(bytes(line))
        last = line
    return wide, high, each, rows


class Glb:
    def __init__(self, path, folder):
        data = path.read_bytes()
        size = struct.unpack_from("<I", data, 12)[0]
        self.doc, self.bin = json.loads(data[20:20 + size]), data[28 + size:]
        self.pictures = []
        for i, image in enumerate(self.doc.get("images", [])):
            view = self.doc["bufferViews"][image["bufferView"]]
            file = folder / f"{path.stem}-{i}.png"
            file.write_bytes(self.bin[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]])
            self.pictures.append(png(file))

    def numbers(self, which):
        a = self.doc["accessors"][which]
        view = self.doc["bufferViews"][a["bufferView"]]
        code, each = {5126: ("f", 4), 5125: ("I", 4), 5123: ("H", 2), 5121: ("B", 1)}[a["componentType"]]
        wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        step = view.get("byteStride", each * wide)
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return [struct.unpack_from(f"<{wide}{code}", self.bin, start + i * step) for i in range(a["count"])]

    def world(self, name):
        """The chain of places of the node of this name and what is under it, as functions of a point, with their meshes."""
        nodes = self.doc["nodes"]
        above = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
        for i, n in enumerate(nodes):
            chain, at = [], i
            while at is not None:
                chain.append(at)
                at = above.get(at)
            if "mesh" in n and any(nodes[c].get("name") == name for c in chain):
                yield n["mesh"], lambda p, chain=tuple(chain): self.through(chain, p)

    def through(self, chain, p):
        for i in chain:
            n = self.doc["nodes"][i]
            assert "matrix" not in n
            p = [a * b for a, b in zip(p, n.get("scale", [1, 1, 1]))]
            x, y, z, w = n.get("rotation", [0, 0, 0, 1])
            t = [2 * (y * p[2] - z * p[1]), 2 * (z * p[0] - x * p[2]), 2 * (x * p[1] - y * p[0])]
            p = [p[0] + w * t[0] + y * t[2] - z * t[1], p[1] + w * t[1] + z * t[0] - x * t[2], p[2] + w * t[2] + x * t[1] - y * t[0]]
            p = [a + b for a, b in zip(p, n.get("translation", [0, 0, 0]))]
        return p

    def at(self, name, point):
        """The material and the place on its pictures at a point of the surface in the world."""
        best = (1e9, None, None)
        for mesh, place in self.world(name):
            for part in self.doc["meshes"][mesh]["primitives"]:
                points = [place(p) for p in self.numbers(part["attributes"]["POSITION"])]
                spots = self.numbers(part["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in part["attributes"] else None
                order = [i[0] for i in self.numbers(part["indices"])]
                for i in range(0, len(order), 3):
                    a, b, c = (points[k] for k in order[i:i + 3])
                    u, v, w = [y - x for x, y in zip(a, b)], [y - x for x, y in zip(a, c)], [y - x for x, y in zip(a, point)]
                    uu, uv, vv, wu, wv = (sum(x * y for x, y in zip(*q)) for q in ((u, u), (u, v), (v, v), (w, u), (w, v)))
                    d = uu * vv - uv * uv
                    if d < 1e-14:
                        continue
                    s, t = (vv * wu - uv * wv) / d, (uu * wv - uv * wu) / d
                    if s < -1e-6 or t < -1e-6 or s + t > 1 + 1e-6:
                        continue
                    far = math.dist(point, [a[k] + s * u[k] + t * v[k] for k in range(3)])
                    if far < best[0]:
                        spot = None if spots is None else [spots[order[i]][k] * (1 - s - t) + spots[order[i + 1]][k] * s + spots[order[i + 2]][k] * t for k in range(2)]
                        best = (far, self.doc["materials"][part["material"]], spot)
        assert best[0] < 1e-3, ("no surface at", point, best[0])
        return best[1], best[2]

    def ink(self, material, kind, spot):
        look = {**material, **material.get("pbrMetallicRoughness", {})}
        wide, high, each, rows = self.pictures[self.doc["textures"][look[kind]["index"]]["source"]]
        assert look[kind].get("texCoord", 0) == 0
        x, y = min(wide - 1, int(spot[0] * wide)), min(high - 1, int(spot[1] * high))
        return tuple(rows[y][x * each:x * each + each])


def discs(wide, high, each, rows):
    """How many squares of 8 dots are black all over, as a pupil is; lashes are thin and this hair is blue."""
    black = [[max(r[x * each:x * each + 3]) < 45 and r[x * each + 2] - r[x * each] < 10 for x in range(wide)] for r in rows]
    return sum(all(all(black[y + k][x:x + 8]) for k in range(8)) for y in range(high // 5, high * 4 // 5 - 8) for x in range(4, wide - 12))


def skin(folder, do):
    """The picture of the skin of somebody seen from close by, looked up where a face has its parts; the eyes have colours of their own."""
    file = folder / "who.json"
    do("new", file)
    do("add", file, "actor", "Ann", "--height", 1.7, "--at", "0,0,0")
    do("set", file, "Ann", "--style", "Person", "--person", "kind=woman; hair=short; hair_colour=#101040; skin=0.1; freckles=0; moles=0")
    said = do("export", file, folder / "who.glb", "--close", "yes", "--still", "yes")
    assert (folder / "who.glb").stat().st_size < 25 * 2 ** 20, said
    m = Glb(folder / "who.glb", folder)
    assert len(m.pictures) == 3, len(m.pictures)
    parts = [(p, m.doc["materials"][p["material"]]) for mesh in m.doc["meshes"] for p in mesh["primitives"]]
    held = [(p, look) for p, look in parts if look["name"] == "Ann skin"]
    assert len(held) == 2, [look["name"] for _, look in parts]
    seen = []
    for p, look in held:
        points, spots = m.numbers(p["attributes"]["POSITION"]), m.numbers(p["attributes"]["TEXCOORD_0"])
        assert len(points) == len(spots) == len(m.numbers(p["attributes"]["JOINTS_0"])) and all(0 <= k <= 1 for s in spots for k in s)
        seen.append([(q, *(m.ink(look, kind, s) for kind in ("baseColorTexture", "metallicRoughnessTexture", "normalTexture"))) for q, s in zip(points, spots)])
    seen.sort(key=len)
    lips, face = seen
    mean = lambda rows, k=1: [sum(r[k][i] for r in rows) / len(rows) for i in range(3)]
    middle = [q for q, *_ in lips]
    mouth = sum(q[1] for q in middle) / len(middle)
    front = max(q[2] for q in middle)
    brow = [r for r in face if abs(r[0][0]) < 0.03 and mouth + 0.10 < r[0][1] < mouth + 0.125 and r[0][2] > front - 0.05]
    crown = max(q[1] for q, *_ in face)
    top = [r for r in face if r[0][1] > crown - 0.02]
    assert len(brow) > 10 and len(top) > 10, (len(brow), len(top))
    a, b, c = mean(brow), mean(lips), mean(top)
    assert a[0] > 170 and a[0] > a[1] > a[2], ("the brow is no light skin", a)
    assert b[0] - b[1] > a[0] - a[1] + 10, ("the lips are not redder", a, b)
    # The skin under the hair is painted with half of its colour.
    assert c[0] < a[0] - 50 and c[2] - c[0] > a[2] - a[0] + 10, ("no dark blue at the roots of the hair", a, c)
    assert all(r[2][2] == 0 for r in face) and 60 < mean(brow, 2)[1] < 220, "metal, or no roughness"
    n = mean(face, 3)
    assert abs(n[0] - 128) < 3 and abs(n[1] - 128) < 3 and n[2] > 240 and max(abs(r[3][1] - 128) for r in face) > 5, n
    # A white ball with a coloured ring; what lies before it is all but clear.
    inks = {look["name"]: m.numbers(p["attributes"]["COLOR_0"]) for p, look in parts if "COLOR_0" in p["attributes"]}
    ball, ring = (sum(sum(c[:3]) for c in inks[k]) / len(inks[k]) / 3 for k in ("eyes", "irises"))
    assert ball > 0.4 and ring < 0.6 * ball, (ball, ring)
    clear = next(look for _, look in parts if look["name"] == "cornea")
    assert clear["alphaMode"] == "BLEND" and clear["pbrMetallicRoughness"]["baseColorFactor"][3] < 0.1
    # Our own block picture must not have it before the eye.
    do("import", folder / "who.glb", folder / "back.json", "Ann", "--at", "0,0,0")
    do("add", folder / "back.json", "camera", "Cam", "--at", f"0,{mouth + 0.06},0.8", "--aim", f"0,{mouth + 0.06},0", "--mm", 135)
    do("add", folder / "back.json", "shot", "One", "--camera", "Cam")
    do("look", folder / "back.json", folder / "eyes.png", "--count", 1, "--high", 540)
    wide, high, each, rows = png(folder / "eyes.png")
    assert discs(wide, high, each, rows) > 0, "no pupils"
    # Every strand of the hair on demand: four times as many ribbons, a third as broad, on the same head.
    do("export", file, folder / "fine.glb", "--close", "yes", "--still", "yes", "--fine-hair", "yes")
    fine = Glb(folder / "fine.glb", folder)

    def hairs(g):
        """Corners, what the ribbons cover in square metres, and the box they fill."""
        found = [], 0.0
        names = [m["name"] for m in g.doc["meshes"] if m["name"].endswith((" hair", " strands"))]
        assert len(names) == 2, names
        points, area = [], 0.0
        for mesh in g.doc["meshes"]:
            if mesh["name"] in names:
                for p in mesh["primitives"]:
                    at = g.numbers(p["attributes"]["POSITION"])
                    order = [i[0] for i in g.numbers(p["indices"])]
                    assert max(order) < len(at) and len(g.numbers(p["attributes"]["JOINTS_0"])) == len(at) == len(g.numbers(p["attributes"]["NORMAL"]))
                    for i in range(0, len(order), 3):
                        a, b, c = (at[k] for k in order[i:i + 3])
                        u, v = [y - x for x, y in zip(a, b)], [y - x for x, y in zip(a, c)]
                        area += 0.5 * math.sqrt(sum((u[(k + 1) % 3] * v[(k + 2) % 3] - u[(k + 2) % 3] * v[(k + 1) % 3]) ** 2 for k in range(3)))
                    points += at
        return len(points), area, [min(p[k] for p in points) for k in range(3)] + [max(p[k] for p in points) for k in range(3)]

    few, all_ = hairs(m), hairs(fine)
    print(f"   hair: {few[0]} of {all_[0]} corners cover {few[1] / all_[1]:.0%}")
    assert few[0] < 0.25 * all_[0] and 0.65 < few[1] / all_[1] < 0.9, (few, all_)
    assert max(abs(a - b) for a, b in zip(few[2], all_[2])) < 0.012, (few, all_)
    # As before without --close.
    do("export", file, folder / "far.glb", "--still", "yes")
    assert not Glb(folder / "far.glb", folder).pictures


def main():
    folder = Path(tempfile.mkdtemp())
    file = folder / "a.json"
    do = lambda *words, code=0: run(*map(str, words), code=code, cwd=folder)
    do("new", file)
    do("model", file, "new", "Box", "box", "--size", "1,1,1", "--rows", "2,2,2", "--color", "#808080")
    do("model", file, "new", "Other", "box", "--size", "0.5,0.5,0.5", "--color", "#204060")
    paint = lambda *words: do("paint", file, "Box", *words)
    paint("unwrap", "--size", 512)
    paint("ground", "--bump", 0.08)
    paint("add", "paint", "Dots")
    paint("brush", "Dots", "--at", "0.25,0.5,0.3", "--radius", 0.1, "--color", "#ff0000", "--soft", 0)
    paint("brush", "Dots", "--at", "-0.2,0.1,0.5", "--radius", 0.1, "--color", "#0000ff", "--rough", 0.2, "--metal", 1, "--soft", 0)
    paint("brush", "Dots", "--at", "0.5,-0.3,0.2", "--radius", 0.1, "--glow", "#00ff00", "--soft", 0)
    paint("brush", "Dots", "--at", "-0.5,0.2,-0.2", "--radius", 0.15, "--height", 0.03, "--soft", 1)
    doc = json.loads(file.read_text("utf8"))
    box = next(e for e in doc["objects"] if e["name"] == "Box")
    at, turn = [3.0, 1.0, -2.0], [0.0, math.sin(0.4), 0.0, math.cos(0.4)]
    box["at"], box["turn"] = at, turn
    file.write_text(json.dumps(doc), "utf8")

    def there(p):
        c, s = math.cos(0.8), math.sin(0.8)
        return [at[0] + c * p[0] + s * p[2], at[1] + p[1], at[2] - s * p[0] + c * p[2]]

    said = do("export", file, folder / "a.glb")
    assert "painted" not in said, said
    m = Glb(folder / "a.glb", folder)
    assert len(m.pictures) == 4, len(m.pictures)
    checks = 0
    for kind, point, wanted in (
        ("baseColorTexture", [0.25, 0.5, 0.3], (255, 0, 0)), ("baseColorTexture", [0.3, 0.5, 0.25], (255, 0, 0)),
        ("baseColorTexture", [-0.25, 0.5, -0.3], (128, 128, 128)), ("baseColorTexture", [0.25, -0.5, 0.3], (128, 128, 128)),
        ("baseColorTexture", [0.25, 0.5, -0.3], (128, 128, 128)), ("baseColorTexture", [0.3, 0.5, 0.06], (128, 128, 128)),
        ("baseColorTexture", [-0.2, 0.1, 0.5], (0, 0, 255)), ("baseColorTexture", [0.2, 0.1, 0.5], (128, 128, 128)),
        ("baseColorTexture", [-0.2, -0.1, 0.5], (128, 128, 128)), ("baseColorTexture", [-0.2, 0.1, -0.5], (128, 128, 128)),
        ("metallicRoughnessTexture", [-0.2, 0.1, 0.5], (None, 51, 255)), ("metallicRoughnessTexture", [0.2, 0.1, 0.5], (None, None, 0)),
        ("emissiveTexture", [0.5, -0.3, 0.2], (0, 255, 0)), ("emissiveTexture", [0.5, -0.3, -0.2], (0, 0, 0)), ("emissiveTexture", [0.5, 0.3, 0.2], (0, 0, 0)),
        ("normalTexture", [0.25, 0.5, 0.3], (128, 128, 255)),
    ):
        look, spot = m.at("Box", there(point))
        ink = m.ink(look, kind, spot)
        assert all(w is None or abs(a - w) <= 1 for a, w in zip(ink, wanted)), (kind, point, ink, wanted)
        checks += 1
    assert look["pbrMetallicRoughness"].get("baseColorFactor", [1, 1, 1, 1])[:3] == [1, 1, 1] and look["emissiveFactor"] == [1, 1, 1], look
    # On a bump the normals lean away from its top, whichever way the picture lies there: red along u, green up the picture.
    for x, y in ((0, 0.08), (0, -0.08), (0.08, 0), (-0.08, 0)):
        here = [-0.5, 0.2 + y, -0.2 + x]
        look, spot = m.at("Box", there(here))
        ink = m.ink(look, "normalTexture", spot)
        lean = 0
        for k, axis in ((1, y), (2, x)):
            if axis:
                step = list(here)
                step[k] += 0.01 if axis > 0 else -0.01
                other = m.at("Box", there(step))[1]
                along = [other[0] - spot[0], -(other[1] - spot[1])]
                lean = sum((c / 127.5 - 1) * d for c, d in zip(ink, along)) / math.hypot(*along)
        assert 0.1 < lean < 0.7, (x, y, ink, lean)
    # The other thing has none of it.
    look, _ = m.at("Other", [0.25, 0.1, 0.1])
    assert "baseColorTexture" not in look["pbrMetallicRoughness"]

    # Only what goes out brings its pictures.
    said = do("export", file, folder / "b.glb", "--only", "Other")
    assert not Glb(folder / "b.glb", folder).pictures and "painted" not in said, said
    # Copies share them.
    number = do("copy", file, "Box", "--by", "0,0,5").strip()
    twin = next(e["name"] for e in json.loads(file.read_text("utf8"))["objects"] if str(e["id"]) == number)
    do("export", file, folder / "c.glb")
    twins = Glb(folder / "c.glb", folder)
    assert len(twins.pictures) == 4, len(twins.pictures)
    place = there([0.25, 0.5, 0.3])
    look, spot = twins.at(twin, [place[0], place[1], place[2] + 5])
    assert twins.ink(look, "baseColorTexture", spot) == (255, 0, 0)
    # In USD as well, and back in from there.
    do("export", file, folder / "c.usdz")
    with zipfile.ZipFile(folder / "c.usdz") as z:
        assert sum(name.endswith(".png") for name in z.namelist()) == 4, z.namelist()
    do("import", folder / "c.usdz", folder / "d.json")
    do("export", folder / "d.json", folder / "d.glb")
    back = Glb(folder / "d.glb", folder)
    look, spot = back.at("Box", there([0.25, 0.5, 0.3]))
    assert back.ink(look, "baseColorTexture", spot) == (255, 0, 0)
    # A painting that is gone is told by the name of the thing, and the rest goes out.
    for one in (folder / "scene3d-paint").glob("*.painting"):
        one.rename(one.with_suffix(".gone"))
    said = do("export", file, folder / "e.glb")
    assert "What was painted on Box is not in the file." in said, said
    skin(folder, do)
    print(f"scene3d paint export passed, {checks} places   {folder}")


if __name__ == "__main__":
    main()
