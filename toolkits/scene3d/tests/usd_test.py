"""The text form of USD from the command line, against files written here and placed by a reckoning written here from the public documents:
units, which way is up, placements in every order, turned round and undone, surfaces with every way to spread normals, colours and places
on pictures, groups of faces, simple shapes, materials through an interface, turned pictures, cameras, movement, packages, lights, copies set by
points, bodies with a skeleton and shapes, damaged files.

  python usd_test.py SCENE3D_EXE
"""
import json
import math
import random
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from formats_test import SIDES, SPOTS, TRIANGLES, glb, kept, png, run, size_of, volume


# Four by four, points as rows: point x matrix, as USD writes it.
def times(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def eye():
    return [[float(i == j) for j in range(4)] for i in range(4)]


def move(x, y, z):
    m = eye()
    m[3][:3] = [x, y, z]
    return m


def size(x, y, z):
    m = eye()
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


def about(axis, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    m, a, b = eye(), (axis + 1) % 3, (axis + 2) % 3
    m[a][a], m[a][b], m[b][a], m[b][b] = c, s, -s, c
    return m


def put(m, p):
    v = [*p, 1]
    return [sum(v[k] * m[k][j] for k in range(4)) for j in range(3)]


HEAD = '#usda 1.0\n(\n    defaultPrim = "World"\n    metersPerUnit = %g\n    upAxis = "%s"\n    timeCodesPerSecond = 10\n    startTimeCode = %g\n)\n'
BOX = """    int[] faceVertexCounts = [4, 4, 4, 4, 4, 4]
    int[] faceVertexIndices = [%s]
    point3f[] points = [%s]
""" % (", ".join(str(i) for s in SIDES for i in s), ", ".join("(%g, %g, %g)" % p for p in SPOTS))


def near(a, b, by=1e-3):
    return all(abs(x - y) < by for x, y in zip(a, b))


def places(made):
    return sorted(tuple(round(x, 2) + 0.0 for x in p) for t, _ in made for p in t)


def same_places(made, want):
    """Every corner of the one lies at one of the other, both ways, and the triangles are seen from the same side."""
    got = [t for t, _ in made]
    a, b = [p for t in got for p in t], [p for t in want for p in t]
    worst = max(max(min(math.dist(p, q) for q in b) for p in a), max(min(math.dist(p, q) for q in a) for p in b))
    assert worst < 2e-3 and abs(volume(got) - volume(want)) < 1e-2, (worst, volume(got), volume(want), a[:4], b[:4])


class Played:
    """A .glb at a moment, by a reckoning of its own: every surface in the world, with its joints and its shapes."""
    def __init__(self, path):
        data = path.read_bytes()
        long = struct.unpack_from("<I", data, 12)[0]
        self.doc, self.blob = json.loads(data[20:20 + long]), data[28 + long:]

    def values(self, i):
        a = self.doc["accessors"][i]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        out = [[0.0] * width for _ in range(a["count"])]

        def take(view, at, kind, count, width):
            v = self.doc["bufferViews"][view]
            letter = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[kind]
            step = v.get("byteStride", struct.calcsize("<" + letter) * width)
            return [list(struct.unpack_from(f"<{width}{letter}", self.blob, v.get("byteOffset", 0) + at + k * step)) for k in range(count)]
        if "bufferView" in a:
            out = take(a["bufferView"], a.get("byteOffset", 0), a["componentType"], a["count"], width)
        if "sparse" in a:
            e = a["sparse"]
            spots = take(e["indices"]["bufferView"], e["indices"].get("byteOffset", 0), e["indices"]["componentType"], e["count"], 1)
            for (k,), v in zip(spots, take(e["values"]["bufferView"], e["values"].get("byteOffset", 0), a["componentType"], e["count"], width)):
                out[k] = v
        return out

    def at(self, t):
        nodes = [{"T": n.get("translation", [0, 0, 0]), "R": n.get("rotation", [0, 0, 0, 1]), "S": n.get("scale", [1, 1, 1]), "W": n.get("weights")} for n in self.doc["nodes"]]
        for a in self.doc.get("animations", [])[:1]:
            for c in a["channels"]:
                e = a["samplers"][c["sampler"]]
                clock, v = [x[0] for x in self.values(e["input"])], self.values(e["output"])
                way = c["target"]["path"]
                if way == "weights":
                    flat = [x[0] for x in v]
                    many = len(flat) // len(clock)
                    v = [flat[k:k + many] for k in range(0, len(flat), many)]
                k = max((i for i, x in enumerate(clock) if x <= t), default=0)
                j = min(k + 1, len(clock) - 1)
                f = 0 if j == k or t < clock[k] else (t - clock[k]) / (clock[j] - clock[k])
                a_, b_ = v[k], v[j]
                if way == "rotation" and sum(x * y for x, y in zip(a_, b_)) < 0:
                    b_ = [-x for x in b_]
                r = [x + (y - x) * f for x, y in zip(a_, b_)]
                if way == "rotation":
                    # Turns go round evenly.
                    angle = math.acos(min(1, sum(x * y for x, y in zip(a_, b_))))
                    if angle > 1e-4:
                        r = [(x * math.sin(angle * (1 - f)) + y * math.sin(angle * f)) / math.sin(angle) for x, y in zip(a_, b_)]
                nodes[c["target"]["node"]][{"translation": "T", "rotation": "R", "scale": "S", "weights": "W"}[way]] = r
        world, out = {}, []

        def turn(q):
            x, y, z, w = q
            return [[1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 0], [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 0], [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0], [0, 0, 0, 1]]

        def walk(i, m):
            n, d = nodes[i], self.doc["nodes"][i]
            own = [d["matrix"][k:k + 4] for k in range(0, 16, 4)] if "matrix" in d else times(times(size(*n["S"]), turn(n["R"])), move(*n["T"]))
            world[i] = times(own, m)
            for c in d.get("children", []):
                walk(c, world[i])
        for i in self.doc["scenes"][self.doc.get("scene", 0)]["nodes"]:
            walk(i, eye())
        for i, m in sorted(world.items()):
            d = self.doc["nodes"][i]
            if "mesh" not in d:
                continue
            mesh = self.doc["meshes"][d["mesh"]]
            for q in mesh["primitives"]:
                points = [list(v) for v in self.values(q["attributes"]["POSITION"])]
                for amount, target in zip(nodes[i]["W"] or mesh.get("weights", []), q.get("targets", [])):
                    for v, by in zip(points, self.values(target["POSITION"])):
                        for k in range(3):
                            v[k] += amount * by[k]
                if "skin" in d:
                    skin = self.doc["skins"][d["skin"]]
                    grips = [times([e[k:k + 4] for k in range(0, 16, 4)], world[j]) for e, j in zip(self.values(skin["inverseBindMatrices"]), skin["joints"])]
                    sets = len([k for k in q["attributes"] if k.startswith("JOINTS_")])
                    joints = [self.values(q["attributes"][f"JOINTS_{k}"]) for k in range(sets)]
                    weights = [self.values(q["attributes"][f"WEIGHTS_{k}"]) for k in range(sets)]
                    done = []
                    for v, p in enumerate(points):
                        sum_ = [0.0] * 3
                        for k in range(sets):
                            for j, w in zip(joints[k][v], weights[k][v]):
                                if w:
                                    sum_ = [x + w * y for x, y in zip(sum_, put(grips[j], p))]
                        done.append(sum_)
                    out.append(done)
                else:
                    out.append([put(m, p) for p in points])
        return out


def rows(m):
    return "( " + ", ".join("(" + ", ".join("%.9g" % x for x in r) + ")" for r in m) + " )"


def undo(m):
    """The way back of a turn and a move."""
    r = [[m[j][i] for j in range(3)] + [0] for i in range(3)] + [[0, 0, 0, 1]]
    return times(move(-m[3][0], -m[3][1], -m[3][2]), r)


def asset_of(folder, thing):
    return folder / "scene3d-assets" / thing["asset"] / "model.glb"


def lights(scene):
    body = """def DistantLight "Sun" { float inputs:angle = 1.06\n bool inputs:normalize = 1\n float inputs:intensity = 3\n color3f inputs:color = (1, 0.5, 0) }
def DistantLight "Bare" { }
def SphereLight "Ball" { float inputs:radius = 0.2\n float inputs:intensity = 100\n float inputs:exposure = 2 }
def SphereLight "Even" { float inputs:radius = 0.2\n float inputs:intensity = 100\n bool inputs:normalize = 1 }
def SphereLight "Spot" ( prepend apiSchemas = ["ShapingAPI"] ) { float inputs:intensity = 10\n float inputs:shaping:cone:angle = 40\n float inputs:shaping:cone:softness = 0.25 }
def RectLight "Sheet" { float inputs:width = 2\n float inputs:height = 3\n float intensity = 5 }
def DiskLight "Plate" { float inputs:radius = 0.3\n float inputs:intensity = 7 }
def DiskLight "PlateEven" { float inputs:radius = 0.3\n float inputs:intensity = 7\n bool inputs:normalize = 1 }
def CylinderLight "Tube" { float inputs:radius = 0.1\n float inputs:length = 2\n float inputs:intensity = 9 }
def CylinderLight "TubeEven" { float inputs:radius = 0.1\n float inputs:length = 2\n float inputs:intensity = 9\n bool inputs:normalize = 1 }
def SphereLight "Warm" { bool inputs:enableColorTemperature = 1\n float inputs:colorTemperature = 3000 }
def DomeLight "Sky" { float inputs:intensity = 1 }
def Mesh "Box" {
"""
    (_, doc), _, said = scene("lights.usda", body + BOX + "}\n")
    lamps = {e["name"]: e for e in doc["extensions"]["KHR_lights_punctual"]["lights"]}
    pi = math.pi
    want = {"Sun": ("directional", 3), "Bare": ("directional", 50000 * pi * math.sin(math.radians(0.265)) ** 2), "Ball": ("point", 400 * pi * 0.04), "Even": ("point", 25),
            "Spot": ("spot", 10 * pi * 0.25), "Sheet": ("spot", 30),
            # A plate shows its circle to the front; a tube its length times its thickness to the side, and has two ends besides its round.
            "Plate": ("spot", 7 * pi * 0.09), "PlateEven": ("spot", 7), "Tube": ("point", 9 * 0.4), "TubeEven": ("point", 9 * 0.4 / (2 * pi * 0.1 * 2 + 2 * pi * 0.01))}
    for k, (kind, strength) in want.items():
        assert lamps[k]["type"] == kind and abs(lamps[k]["intensity"] / strength - 1) < 1e-4, (k, lamps[k], strength)
    assert near(lamps["Sun"]["color"], (1, 0.5, 0))
    cone = lamps["Spot"]["spot"]
    assert abs(math.degrees(cone["outerConeAngle"]) - 40) < 1e-3 and abs(math.degrees(cone["innerConeAngle"]) - 30) < 0.02
    # The light of a lamp of 3000 K is orange; the tables have it at about 1 to 0.49 to 0.15.
    assert near(lamps["Warm"]["color"], (1, 0.49, 0.15), 0.03), lamps["Warm"]
    assert "whole sky" in said and "Sky" not in lamps


def outdoors(folder):
    """What grows, the ground and the water go out as they stand in the picture, each surface once, and a file that is large is announced."""
    for place in ("meadow", "lake"):
        scene = folder / f"{place}.json"
        run("new", scene, "--place", place)
        run("export", scene, folder / f"{place}.glb")
        made, doc = glb(folder / f"{place}.glb")
        used = [n["mesh"] for n in doc["nodes"] if "mesh" in n]
        assert len(used) > 200 and len(doc["meshes"]) < 30, (len(used), len(doc["meshes"]))
        got = [t for t, _ in made]
        # The ground is as wide as the scene says, and everything that stands on it stands in it.
        low, high = min(p[0] for t in got for p in t), max(p[0] for t in got for p in t)
        ground = max(o["size"][0] for o in json.loads(scene.read_text(encoding="utf8"))["objects"])
        assert abs(high - low - ground) < ground * 0.1, (place, low, high, ground)
        # The text form of USD says the same with one list of copies, small beside what it would be written out.
        said = run("export", scene, folder / f"{place}.usda")
        text = (folder / f"{place}.usda").read_text(encoding="utf8")
        assert "PointInstancer" in text and "DomeLight" in text and (folder / f"{place}-sky.png").stat().st_size > 10000
        assert f"({len(made)} with all copies)" in said, (said, len(made))
        (back, _), _, _ = kept(folder, f"{place}.usda")
        assert len(back) == len(made)
        assert all(abs(a - b) < 0.01 for a, b in zip(size_of([t for t, _ in back]), size_of(got)))
        spots = lambda list_: sorted(tuple(round(sum(p[i] for p in t) / 3, 1) + 0.0 for i in range(3)) for t, _ in list_)
        a, b = spots(made), spots(back)
        assert sum(x != y for x, y in zip(a, b)) < len(a) * 0.05 or max(math.dist(x, y) for x, y in zip(a, b)) < 0.3
    # The copies of an effect, each where the line has it: eleven posts, three metres apart.
    posts = folder / "posts.json"
    run("new", posts, "--name", "posts")
    run("effect", "new", posts, "Posts", "--at", "2,0,5", "way = line through=0,0;30,0 every=3", "post = copy at=way shape=box wide=0.3 high=4 deep=0.3")
    for f in ("posts.glb", "posts.usda"):
        run("export", posts, folder / f)
        made, doc = glb(folder / f) if f.endswith("glb") else kept(folder, f)[0]
        middles = sorted({tuple(round(sum(p[i] for t, _ in made[k:k + 12] for p in t) / 36, 1) + 0.0 for i in range(3)) for k in range(0, len(made), 12)})
        assert middles == [(2 + 3.0 * k, 2.0, 5.0) for k in range(11)] and len(doc["meshes"]) == 1, (f, middles)
    said = run("export", folder / "lake.json", folder / "lake.obj", code=1)
    assert "Nothing was written yet" in said and "MB" in said and "in sight" in said and not (folder / "lake.obj").exists(), said


def copies(folder, scene):
    # A pattern with a place of its own, in a hidden scope below; another that is itself set by points.
    q = (0.5, 0.5, 0.5, 0.5)
    body = 'def PointInstancer "Trees" {\n double3 xformOp:translate = (0, 0, 5)\n uniform token[] xformOpOrder = ["xformOp:translate"]\n int[] protoIndices = [0, 1, 0, 0]\n point3f[] positions = [(10, 0, 0), (0, 20, 0), (0, 0, 30), (7, 7, 7)]\n quath[] orientations = [(1, 0, 0, 0), (1, 0, 0, 0), (0.5, 0.5, 0.5, 0.5), (1, 0, 0, 0)]\n float3[] scales = [(1, 1, 1), (1, 1, 1), (1, 2, 3), (1, 1, 1)]\n int64[] ids = [11, 12, 13, 14]\n int64[] invisibleIds = [14]\n rel prototypes = [</Trees/Kinds/One>, </Trees/Kinds/Two>]\n def Scope "Kinds" {\n  def Mesh "One" {\n double3 xformOp:translate = (1, 0, 0)\n uniform token[] xformOpOrder = ["xformOp:translate"]\n' + BOX + '  }\n  def PointInstancer "Two" {\n int[] protoIndices = [0, 0]\n point3f[] positions = [(0, 0, 0), (0, 0, 9)]\n rel prototypes = </Trees/Kinds/One>\n  }\n }\n}\n'
    (made, doc), _, _ = scene("copies.usda", body)
    round_ = [[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1]]
    steps = [[move(10, 0, 0)], [move(0, 20, 0)], [move(0, 0, 9), move(0, 20, 0)], [size(1, 2, 3), round_, move(0, 0, 30)]]
    want = []
    for each in steps:
        m = move(1, 0, 0)
        for e in each + [move(0, 0, 5)]:
            m = times(m, e)
        want += [tuple(put(m, SPOTS[i]) for i in t) for t in TRIANGLES]
    assert len(made) == len(want) == 48, len(made)
    same_places(made, want)
    assert len(doc["meshes"]) == 1, "a pattern is one surface however often it stands"
    # A pattern that has itself in it, and more copies than there is room for.
    (folder / "x.usda").write_text(HEAD % (1, "Y", 0) + 'def PointInstancer "A" { int[] protoIndices = [0]\n point3f[] positions = [(0, 0, 0)]\n rel prototypes = </A> }\n')
    assert "copies in copies" in run("inspect", folder / "x.usda", code=1)
    (folder / "x.usda").write_text(HEAD % (1, "Y", 0) + 'def PointInstancer "A" { int[] protoIndices = [' + ", ".join(["0"] * 60000) + "]\n point3f[] positions = [" + ", ".join(["(0, 0, 0)"] * 60000) + ']\n rel prototypes = </A/B>\n def Mesh "B" {\n' + BOX + "} }\n")
    assert "more things" in run("inspect", folder / "x.usda", code=1)


def bodies(folder, scene):
    # An arm of three joints in centimetres with Z up. Everything the public equation has is something here: the body has a place of
    # its own when it is bound, the skeleton stands somewhere, one joint only rests, the body names two joints in another order.
    unit = 0.01
    bind = [times(about(0, 20), move(0, 0, 5)), times(about(1, 30), move(0, 0, 15)), times(about(2, 10), move(3, 0, 25))]
    rest = [bind[0], times(bind[1], undo(bind[0])), times(times(about(0, 45), move(3, 0, 10)), eye())]
    body_bind = times(about(1, 90), move(1, 2, 3))
    skeleton_at = times(about(2, 90), move(100, 0, 0))
    points = [(x * 2.0, y * 3.0, z * 5.0) for x in (0, 1) for y in (0, 1) for z in range(5)]
    # The body holds "a/b/c" as 0 and "a" as 1 and "a/b" as 2; two joints a point, weights that do not add up to 1.
    order = ["a/b/c", "a", "a/b"]
    hold = [((1, 2), (4 - k % 5, k % 5)) for k in range(20)]
    hold[4] = ((0, 2), (0.5, 1.5))
    faces = [(0, 5, 15, 10), (1, 6, 16, 11), (2, 7, 17, 12), (4, 9, 19, 14), (0, 10, 14, 4), (5, 9, 19, 15)]

    def quat(degrees):
        a = math.radians(degrees) / 2
        return "(%.9g, 0, %.9g, 0)" % (math.cos(a), math.sin(a))
    text = f"""def SkelRoot "Body" {{
 def Skeleton "Bones" ( prepend apiSchemas = ["SkelBindingAPI"] ) {{
  uniform token[] joints = ["a", "a/b", "a/b/c"]
  uniform matrix4d[] bindTransforms = [{", ".join(map(rows, bind))}]
  uniform matrix4d[] restTransforms = [{", ".join(map(rows, rest))}]
  matrix4d xformOp:transform = {rows(skeleton_at)}
  uniform token[] xformOpOrder = ["xformOp:transform"]
 }}
 rel skel:animationSource = </Body/Wave>
 rel skel:skeleton = </Body/Bones>
 def SkelAnimation "Wave" {{
  uniform token[] joints = ["a/b", "a"]
  float3[] translations.timeSamples = {{ 0: [(0, 0, 10), (0, 0, 5)], 10: [(0, 2, 12), (6, 0, 5)] }}
  quatf[] rotations.timeSamples = {{ 0: [(1, 0, 0, 0), {quat(20)}], 10: [{quat(90)}, {quat(20)}] }}
  half3[] scales = [(1, 1, 1), (1, 1, 2)]
  uniform token[] blendShapes = ["other", "thick"]
  float[] blendShapeWeights.timeSamples = {{ 0: [9, 0], 10: [9, 1] }}
 }}
 def Mesh "Skin" ( prepend apiSchemas = ["SkelBindingAPI"] ) {{
  uniform token subdivisionScheme = "none"
  int[] faceVertexCounts = [{", ".join("4" for _ in faces)}]
  int[] faceVertexIndices = [{", ".join(str(i) for f in faces for i in f)}]
  point3f[] points = [{", ".join("(%g, %g, %g)" % p for p in points)}]
  uniform token[] skel:joints = [{", ".join('"%s"' % j for j in order)}]
  int[] primvars:skel:jointIndices = [{", ".join("%d, %d" % j for j, _ in hold)}] ( elementSize = 2
   interpolation = "vertex" )
  float[] primvars:skel:jointWeights = [{", ".join("%g, %g" % k for _, k in hold)}] ( elementSize = 2
   interpolation = "vertex" )
  matrix4d primvars:skel:geomBindTransform = {rows(body_bind)}
  uniform token[] skel:blendShapes = ["thick"]
  rel skel:blendShapeTargets = </Body/Skin/Thick>
  def BlendShape "Thick" {{ uniform vector3f[] offsets = [(1, 0, 0), (0, 5, 0)]
   uniform int[] pointIndices = [19, 4] }}
  double3 xformOp:translate = (500, 500, 500)
  uniform token[] xformOpOrder = ["xformOp:translate"]
 }}
 def Mesh "Watch" ( prepend apiSchemas = ["SkelBindingAPI"] ) {{
  uniform token subdivisionScheme = "none"
{BOX}
  int[] primvars:skel:jointIndices = [1] ( interpolation = "constant" )
  float[] primvars:skel:jointWeights = [1] ( interpolation = "constant" )
 }}
}}
"""
    (_, doc), thing, said = scene("arm.usda", text, unit, "Z")
    played = Played(asset_of(folder, thing))
    names = ["a", "a/b", "a/b/c"]

    def wanted(f):
        """The points of both surfaces at a part of the movement, straight from the documents: joint in its parent, body in its bind."""
        a_ = times(times(size(1, 1, 2), about(1, 20)), move(6 * f, 0, 5))
        b_ = times(times(about(1, 90 * f), move(0, 2 * f, 10 + 2 * f)), a_)
        now = {"a": a_, "a/b": b_, "a/b/c": times(rest[2], b_)}
        out = []
        for spots, held, at_bind, listed in ((points, hold, body_bind, order), (SPOTS, [((1,), (1,))] * 8, eye(), names)):
            done = []
            for k, p in enumerate(spots):
                if spots is points and k in (19, 4):
                    p = (p[0] + f, p[1], p[2]) if k == 19 else (p[0], p[1] + 5 * f, p[2])
                sum_ = [0.0] * 3
                for j, w in zip(*held[k]):
                    name = listed[j]
                    m = times(times(at_bind, undo(bind[names.index(name)])), now[name])
                    sum_ = [x + y * w / sum(held[k][1]) for x, y in zip(sum_, put(m, p))]
                v = put(skeleton_at, sum_)
                done.append((v[0] * unit, v[2] * unit, -v[1] * unit))
            out.append(done)
        return out
    for f in (0, 0.2, 0.5, 1):
        got, want = played.at(f), wanted(f)
        assert len(got) == 2
        for a, b in zip(got, want):
            used = b if len(b) == 8 else [b[i] for i in sorted({i for q in faces for i in q})]
            worst = max(max(min(math.dist(p, q) for q in used) for p in a), max(min(math.dist(p, q) for q in a) for p in used))
            assert worst < 2e-5, (f, worst)
    # A person of ours with a skin, out and in again, stands at every moment where the .glb of the same scene has him.
    out = folder / "person.json"
    run("new", out, "--name", "person")
    run("add", out, "actor", "Anna", "--height", "1.7", "--at", "1,0,0")
    run("add", out, "walk", "Anna", "--start", "0", "--duration", "2", "--path", "1,0,1,3")
    run("import", folder / "arm.usda", out, "Arm", "--at", "-2,0,0", "--clip", "Movement")
    run("export", out, folder / "person.glb", "--skin", "yes")
    mine = Played(folder / "person.glb")
    assert len(mine.doc["skins"]) >= 1
    for f in ("person.usda", "person.usdz"):
        run("export", out, folder / f, "--skin", "yes")
        (_, doc), thing, _ = kept(folder, f)
        back = Played(asset_of(folder, thing))
        assert len(doc["skins"]) >= len(mine.doc["skins"]) and len(doc["extensions"]["KHR_lights_punctual"]["lights"]) == 1, (len(doc["skins"]), [s["name"] for s in mine.doc["skins"]], doc.get("extensions"), run("inspect", folder / f))
        for t in (0, 0.5, 1.25, 2):
            a, b = [p for m in back.at(t) for p in m], [p for m in mine.at(t) for p in m]
            step = max(1, len(a) // 400)
            worst = max(max(min(math.dist(p, q) for q in b) for p in a[::step]), max(min(math.dist(p, q) for q in a) for p in b[::step]))
            assert worst < 1e-3, (f, t, worst)
    # A skeleton that is not there, joints that are not there: the body stands at rest and the file says so.
    for a, b, words in (("rel skel:skeleton = </Body/Bones>", "rel skel:skeleton = </Body/Gone>", "stands at rest"), ('"a/b/c", "a", "a/b"]\n  int', '"a/b/c", "a", "gone"]\n  int', "not in its skeleton")):
        assert a in text, a
        _, _, said = scene("odd.usda", text.replace(a, b), unit, "Z")
        assert words in said, said


def main():
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        box = [tuple(SPOTS[i] for i in t) for t in TRIANGLES]

        def scene(f, body, unit=1.0, up="Y", start=0):
            (folder / f).write_text(HEAD % (unit, up, start) + body, encoding="utf8")
            return kept(folder, f)

        # Centimetres, Z up: 1 wide, 3 high, 2 deep in hundredths.
        (made, doc), thing, _ = scene("up.usda", 'def Mesh "Box" {\n' + BOX + "}\n", 0.01, "Z")
        assert size_of([t for t, _ in made]) == [0.01, 0.03, 0.02] and volume([t for t, _ in made]) > 0
        # Placements, in the order the file gives, against the reckoning here.
        ops = {
            "a": ('double3 xformOp:translate = (1, 2, 3)\nfloat3 xformOp:rotateXYZ = (30, 60, 90)\nfloat3 xformOp:scale = (1, 2, 0.5)\nuniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ", "xformOp:scale"]',
                  [size(1, 2, 0.5), about(0, 30), about(1, 60), about(2, 90), move(1, 2, 3)]),
            "b": ('float3 xformOp:rotateZXY = (10, 20, 30)\ndouble3 xformOp:translate:pivot = (1, 1, 0)\ndouble xformOp:rotateX = 40\nuniform token[] xformOpOrder = ["xformOp:translate:pivot", "xformOp:rotateX", "xformOp:rotateZXY", "!invert!xformOp:translate:pivot"]',
                  [move(-1, -1, 0), about(2, 30), about(0, 10), about(1, 20), about(0, 40), move(1, 1, 0)]),
            # A slant, which is no place, turn and size: kept as it is.
            "c": ('float3 xformOp:scale = (3, 1, 1)\nfloat xformOp:rotateZ = 30\nuniform token[] xformOpOrder = ["xformOp:scale", "xformOp:rotateZ"]', [about(2, 30), size(3, 1, 1)]),
            "d": ("matrix4d xformOp:transform = ( (0, 2, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (5, 6, 7, 1) )\nuniform token[] xformOpOrder = [\"xformOp:transform\"]", [[[0, 2, 0, 0], [-1, 0, 0, 0], [0, 0, 1, 0], [5, 6, 7, 1]]]),
            "e": ('quatf xformOp:orient = (0.5, 0.5, 0.5, 0.5)\nuniform token[] xformOpOrder = ["xformOp:orient"]', [[[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1]]]),
            # What the order does not name does nothing.
            "f": ("double3 xformOp:translate = (9, 9, 9)", [eye()]),
            # From here on nothing above counts.
            "g": ('double3 xformOp:translate = (1, 0, 0)\nuniform token[] xformOpOrder = ["!resetXformStack!", "xformOp:translate"]', None),
        }
        for k, (words, steps) in ops.items():
            (made, _), _, _ = scene(k + ".usda", 'def Xform "World" {\n double3 xformOp:translate = (0, 10, 0)\n uniform token[] xformOpOrder = ["xformOp:translate"]\n def Mesh "Box" {\n' + BOX + words + "\n }\n}\n")
            m = eye()
            for step in steps + [move(0, 10, 0)] if steps else [move(1, 0, 0)]:
                m = times(m, step)
            # The thing is put on the floor's middle when it comes in, so both are taken relative to their lowest corner.
            want = [tuple(put(m, p) for p in t) for t in box]
            low = [min(p[i] for t in want for p in t) - min(p[i] for t, _ in made for p in t) for i in range(3)]
            same_places(made, [tuple([p[i] - low[i] for i in range(3)] for p in t) for t in want])
            assert k in "g" or near(low, (0, 0, 0)), (k, low)

        # Spread: colours by face, places by corner through a list, normals by face; from the left; a group of faces with its own look.
        png(folder / "tex ture.png", (10, 200, 30))
        looks = """
def Scope "Looks" {
  def Material "Red" (
    displayName = "A \\"red\\" one"
  ) {
    color3f inputs:tone = (0.8, 0.1, 0)
    asset inputs:picture = @./tex ture.png@
    token outputs:surface.connect = </Looks/Red/Kit.outputs:out>
    def NodeGraph "Kit" {
      token outputs:out.connect = </Looks/Red/Kit/Surface.outputs:surface>
      def Shader "Surface" {
        uniform token info:id = "UsdPreviewSurface"
        color3f inputs:diffuseColor.connect = </Looks/Red.inputs:tone>
        float inputs:roughness = 0.25
        float inputs:metallic = 1
        color3f inputs:emissiveColor = (0, 4, 2)
        float inputs:opacity = 0.5
        token outputs:surface
      }
    }
  }
  def Material "Pictured" {
    token outputs:surface.connect = </Looks/Pictured/Surface.outputs:surface>
    def Shader "Surface" {
      uniform token info:id = "UsdPreviewSurface"
      color3f inputs:diffuseColor.connect = </Looks/Pictured/Tex.outputs:rgb>
      float inputs:opacity.connect = </Looks/Pictured/Tex.outputs:a>
      float inputs:opacityThreshold = 0.3
      token outputs:surface
    }
    def Shader "Tex" {
      uniform token info:id = "UsdUVTexture"
      asset inputs:file.connect = </Looks/Red.inputs:picture>
      float4 inputs:scale = (0.5, 1, 1, 1)
      token inputs:wrapS = "mirror"
      token inputs:wrapT = "repeat"
      float2 inputs:st.connect = </Looks/Pictured/Turn.outputs:result>
      float3 outputs:rgb
      float outputs:a
    }
    def Shader "Turn" {
      uniform token info:id = "UsdTransform2d"
      float2 inputs:in.connect = </Looks/Pictured/Read.outputs:result>
      float inputs:rotation = 30
      float2 inputs:scale = (2, 3)
      float2 inputs:translation = (0.25, 0.5)
      float2 outputs:result
    }
    def Shader "Read" {
      uniform token info:id = "UsdPrimvarReader_float2"
      string inputs:varname = "other"
      float2 outputs:result
    }
  }
}
"""
        # The same box from the other side, marked as left-handed.
        turned = BOX.replace(", ".join(str(i) for s in SIDES for i in s), ", ".join(str(i) for s in SIDES for i in reversed(s)))
        st = [(0, 0), (1, 0), (1, 1), (0, 1)]
        body = 'def Mesh "Left" (\n prepend apiSchemas = ["MaterialBindingAPI"]\n) {\n uniform token orientation = "leftHanded"\n uniform token subdivisionScheme = "none"\n' + turned + """
 texCoord2f[] primvars:other = [%s] ( interpolation = "faceVarying" )
 int[] primvars:other:indices = [%s]
 texCoord2f[] primvars:st = [(9, 9)] ( interpolation = "constant" )
 rel material:binding = </Looks/Pictured>
 def GeomSubset "top" ( prepend apiSchemas = ["MaterialBindingAPI"] ) {
   uniform token elementType = "face"
   uniform token familyName = "materialBind"
   int[] indices = [1, 2]
   rel material:binding = </Looks/Red>
 }
}
def Mesh "Tones" {
 uniform token subdivisionScheme = "none"
""" % (", ".join("(%g, %g)" % p for p in st), ", ".join(["3, 2, 1, 0"] * 6)) + BOX + ' color3f[] primvars:displayColor = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (0.5, 0.5, 0.5), (0, 0, 0), (1, 1, 1)] ( interpolation = "uniform" )\n double3 xformOp:translate = (5, 0, 0)\n uniform token[] xformOpOrder = ["xformOp:translate"]\n}\n'
        (made, doc), _, said = scene("looks.usda", looks + body)
        assert len(made) == 24 and abs(volume([t for t, _ in made]) - 12) < 1e-3, volume([t for t, _ in made])
        named = {m.get("name"): m for m in doc["materials"]}
        red, pictured = named['A "red" one'], named["Pictured"]
        assert near(red["pbrMetallicRoughness"]["baseColorFactor"], (0.8, 0.1, 0, 0.5)) and red["alphaMode"] == "BLEND"
        assert red["pbrMetallicRoughness"]["roughnessFactor"] == 0.25 and red["pbrMetallicRoughness"].get("metallicFactor", 1) == 1
        assert near(red["emissiveFactor"], (0, 1, 0.5)) and red["extensions"]["KHR_materials_emissive_strength"]["emissiveStrength"] == 4
        assert pictured["alphaMode"] == "MASK" and abs(pictured["alphaCutoff"] - 0.3) < 1e-6
        assert near(pictured["pbrMetallicRoughness"]["baseColorFactor"], (0.5, 1, 1)) and doc["samplers"][0]["wrapS"] == 33648
        # Where a place of the mesh lands in the picture: the reckoning of the USD document, and that of the glTF one.
        t = pictured["pbrMetallicRoughness"]["baseColorTexture"]["extensions"]["KHR_texture_transform"]
        c, s = math.cos(t.get("rotation", 0)), math.sin(t.get("rotation", 0))
        for u, v in st:
            x, y = u * 2, v * 3
            a = math.radians(30)
            want = (x * math.cos(a) - y * math.sin(a) + 0.25, 1 - (x * math.sin(a) + y * math.cos(a) + 0.5))
            x, y = u * t["scale"][0], (1 - v) * t["scale"][1]
            assert near((c * x + s * y + t["offset"][0], -s * x + c * y + t["offset"][1]), want), (u, v)
        counts = {}
        for tone in (tuple(round(x, 3) for x in tone) for _, tone in made[12:]):
            counts[tone] = counts.get(tone, 0) + 1
        assert counts == {(1, 0, 0): 2, (0, 1, 0): 2, (0, 0, 1): 2, (0.5, 0.5, 0.5): 2, (0, 0, 0): 2, (1, 1, 1): 2}, counts
        with_red = [p for m in doc["meshes"] for p in m["primitives"] if doc["materials"][p["material"]].get("name") == 'A "red" one']
        assert len(with_red) == 1 and doc["accessors"][with_red[0]["indices"]]["count"] == 12

        # The simple shapes, by what they hold.
        shapes = {'Cube': ("", 8), 'Sphere': ("double radius = 2", 4 / 3 * math.pi * 8), 'Cylinder': ('uniform token axis = "Y"\ndouble height = 3', 3 * math.pi),
                  'Cone': ('uniform token axis = "X"', 2 / 3 * math.pi), 'Capsule': ("", 0.25 * math.pi + 4 / 3 * math.pi * 0.125)}
        for kind, (words, want) in shapes.items():
            (made, _), thing, _ = scene(kind + ".usda", f'def {kind} "It" {{\n{words}\n}}\n')
            assert want * 0.98 < volume([t for t, _ in made]) <= want * 1.0001, (kind, volume([t for t, _ in made]), want)
        assert size_of([t for t, _ in scene("Cylinder.usda", 'def Cylinder "It" { uniform token axis = "Y"\n double height = 3 }\n')[0][0]]) == [2, 3, 2]

        # Movement: a place between two samples, a whole turn, a start that is not 0; a camera and its angle.
        body = 'def Xform "World" {\n def Mesh "Box" {\n' + BOX + ' double3 xformOp:translate.timeSamples = { 5: (0, 0, 0), 15: (10, 0, 0), }\n float xformOp:rotateY.timeSamples = { 5: 0, 25: 360 }\n uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateY"]\n }\n def Camera "Eye" { float focalLength = 24\n float verticalAperture = 24\n float horizontalAperture = 36\n float2 clippingRange = (0.5, 80) }\n}\n'
        (made, doc), _, _ = scene("moves.usda", body, 1, "Y", 5)
        data = (folder / "moves.usda").read_bytes()
        eyes = doc["cameras"][0]["perspective"]
        assert abs(eyes["yfov"] - 2 * math.atan(0.5)) < 1e-6 and abs(eyes["aspectRatio"] - 1.5) < 1e-6 and near((eyes["znear"], eyes["zfar"]), (0.5, 80))
        asset = next((folder / "scene3d-assets").glob("*/model.glb"), None)
        clip = doc["animations"][0]
        blob = None
        for g in (folder / "scene3d-assets").glob("*/model.glb"):
            if glb(g)[1] == doc:
                raw = g.read_bytes()
                blob = raw[28 + struct.unpack_from("<I", raw, 12)[0]:]
        assert blob and asset

        def read(i, width):
            a = doc["accessors"][i]
            flat = struct.unpack_from(f"<{a['count'] * width}f", blob, doc["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0))
            return [flat[k:k + width] for k in range(0, len(flat), width)]
        ways = {c["target"]["path"]: clip["samplers"][c["sampler"]] for c in clip["channels"]}
        assert set(ways) == {"translation", "rotation"}
        clock = [t[0] for t in read(ways["translation"]["input"], 1)]
        assert clock[0] == 0 and abs(clock[-1] - 2) < 1e-6
        # A half turn between two keys could go either way, so there are keys between.
        assert max(b - a for a, b in zip(clock, clock[1:])) * 180 < 46, clock
        for t, p in zip(clock, read(ways["translation"]["output"], 3)):
            assert near(p, (min(t, 1) * 10, 0, 0)), (t, p)
        for t, q in zip(clock, read(ways["rotation"]["output"], 4)):
            angle = math.radians(t * 180) / 2
            assert min(math.dist(q, (0, math.sin(angle), 0, math.cos(angle))), math.dist(q, (0, -math.sin(angle), 0, -math.cos(angle)))) < 1e-4, (t, q)

        outdoors(folder)
        lights(scene)
        copies(folder, scene)
        bodies(folder, scene)

        # Out and in again: as text and as a package, with movement, cameras and a picture.
        out = folder / "out.json"
        run("new", out, "--name", "out")
        run("add", out, "box", "Red", "--size", "1,2,3", "--at", "0,1,0", "--color", "#c80000")
        run("add", out, "cylinder", "Post", "--size", "0.5,1,0.5", "--at", "3,0.5,0")
        run("import", folder / "looks.usda", out, "Model", "--at", "-6,0,0")
        run("import", folder / "moves.usda", out, "Mover", "--at", "0,0,-6")
        run("export", out, folder / "all.glb")
        want, there = glb(folder / "all.glb")
        for f in ("all.usda", "all.usdz"):
            said = run("export", out, folder / f)
            assert f"{len(want)} triangles" in said and "moving" in said, said
            (made, doc), _, said = kept(folder, f)
            same_places(made, [t for t, _ in want]) if len(want) < 2000 else None
            for (_, a), (_, b) in zip(sorted(made, key=lambda t: [[round(x, 2) for x in p] for p in t[0]]), sorted(want, key=lambda t: [[round(x, 2) for x in p] for p in t[0]])):
                assert near(a, b, 2e-3), (a, b)
            assert len(doc.get("cameras", [])) == len(there.get("cameras", [])) and len(doc["images"]) == 1
            for a, b in zip(doc.get("cameras", []), there.get("cameras", [])):
                assert abs(a["perspective"]["yfov"] - b["perspective"]["yfov"]) < 1e-5
            assert max(doc["accessors"][s["input"]]["max"][0] for s in doc["animations"][0]["samplers"]) - max(there["accessors"][s["input"]]["max"][0] for s in there["animations"][0]["samplers"]) < 1e-3
        # The package as anybody opens it: whole, not pressed, the scene first, everything at a multiple of 64.
        with zipfile.ZipFile(folder / "all.usdz") as z:
            assert z.testzip() is None and z.namelist()[0] == "all.usda" and len(z.namelist()) == 2
            raw = (folder / "all.usdz").read_bytes()
            for e in z.infolist():
                a, b = struct.unpack_from("<HH", raw, e.header_offset + 26)
                assert e.compress_type == 0 and (e.header_offset + 30 + a + b) % 64 == 0
        with zipfile.ZipFile(folder / "pressed.usdz", "w", zipfile.ZIP_DEFLATED) as z:
            z.write(folder / "all.usda", "all.usda")
        assert "pressed" in run("inspect", folder / "pressed.usdz", code=1)

        # What cannot be read is said in words.
        (folder / "x.usd").write_bytes(b"PXR-USDC" + bytes(100))
        assert "version" in run("inspect", folder / "x.usd", code=1)
        (folder / "x.usda").write_text(HEAD % (1, "Y", 0) + 'def Xform "A" ( prepend references = @./other.usda@ ) { }\n')
        assert "other files" in run("inspect", folder / "x.usda", code=1)
        (folder / "x.usda").write_text(HEAD % (1, "Y", 0) + 'def Mesh "A" {\n' + BOX + '}\ndef PortalLight "L" {}\ndef PointInstancer "P" { def Mesh "B" {\n' + BOX + '} }\nover "O" { def Mesh "C" {\n' + BOX + '} }\ndef Mesh "Hidden" {\n token visibility = "invisible"\n' + BOX + "}\n")
        said = run("inspect", folder / "x.usda")
        assert "not known" in said and "set by points" in said and "12 triangles" in said, said
        (folder / "x.txt").write_text("hello")
        assert "no model file" in run("inspect", folder / "x.txt", code=1)
        for words in ("", "#usda 1.0\n", "#usda 1.0\ndef Mesh", "#usda 1.0\n" + 'def Xform "a" {' * 5000, "#usda 1.0\n(" * 3000, '#usda 1.0\ndef Mesh "m" { point3f[] points = ' + "(" * 100000):
            (folder / "x.usda").write_text(words)
            assert run("inspect", folder / "x.usda", code=1).startswith("scene3d: ")
        # Damaged in every way: an answer each time, never a crash.
        rest = random.Random(7)
        used = 0
        sources = [folder / f for f in ("looks.usda", "moves.usda", "a.usda", "all.usdz", "Capsule.usda", "arm.usda", "copies.usda", "lights.usda", "person.usdz")]
        trials = int(sys.argv[2]) if len(sys.argv) > 2 else 150
        for trial in range(trials):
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
                    data[at:at] = rest.choice((b"-1", b"99999999999", b"nan", b"1e999", b"\n", b"(", b"]", b"}", b"{", b'"', b"@", b"<", b"#", b"1e300", bytes(8), b"\xff" * 8))
                elif rest.random() < 0.3:
                    data = data[:at + 1]
            harmed = folder / ("harmed" + source.suffix)
            harmed.write_bytes(data)
            done = subprocess.run([sys.argv[1], "inspect", str(harmed)], capture_output=True, timeout=20)
            assert done.returncode in (0, 1), (trial, done.returncode, done.stderr[-300:])
            used += done.returncode == 0
        assert used > trials // 10, used
    print(f"scene3d formats: USD passed; {trials} damaged files, {used} used, {trials - used} refused")


if __name__ == "__main__":
    main()
