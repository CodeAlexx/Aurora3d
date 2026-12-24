"""Movements from files on our people. A walk along a bend, whose feet stand still while they stand, is reckoned here and written as motion files in
many ways: bones with usual names, with others and with names that say nothing, resting with arms down, out, or in the middle of a step, facing any
way, with Z up, in metres, centimetres and inches, and as a .glb. Whatever the file, people of all heights must do the same walk.

  python recorded_test.py SCENE3D_EXE RECORDED_PLACES_EXE
"""
import json
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import fbx_test as fbx

TOOL, PLACES = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
FOLDER = Path(tempfile.mkdtemp())


# ---------------------------------------------------------------- three by three, columns as lists of rows
def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def flip(a):
    return [[a[j][i] for j in range(3)] for i in range(3)]


def on(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def about(axis, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    m, a, b = [[float(i == j) for j in range(3)] for i in range(3)], (axis + 1) % 3, (axis + 2) % 3
    m[a][a], m[a][b], m[b][a], m[b][b] = c, -s, s, c
    return m


def add(a, b, k=1.0):
    return [x + k * y for x, y in zip(a, b)]


def unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


SAME = about(0, 0)

# ---------------------------------------------------------------- the walker, in metres, Y up, facing Z, the left hand on X
THIGH, SHIN, ANKLE = 0.44, 0.41, 0.08
UPPER, FORE = 0.29, 0.26
# Each bone hangs from another at a place in that one's axes, for somebody who stands with hanging arms.
BONES = [
    ("hips", None, [0, 0, 0]), ("spine", "hips", [0, 0.1, 0]), ("chest", "spine", [0, 0.17, 0]), ("neck", "chest", [0, 0.24, 0]), ("head", "neck", [0, 0.09, 0]),
    ("collar_l", "chest", [0.03, 0.2, 0]), ("arm_l", "collar_l", [0.15, 0, 0]), ("fore_l", "arm_l", [0, -UPPER, 0]), ("hand_l", "fore_l", [0, -FORE, 0]),
    ("collar_r", "chest", [-0.03, 0.2, 0]), ("arm_r", "collar_r", [-0.15, 0, 0]), ("fore_r", "arm_r", [0, -UPPER, 0]), ("hand_r", "fore_r", [0, -FORE, 0]),
    ("thigh_l", "hips", [0.09, 0, 0]), ("shin_l", "thigh_l", [0, -THIGH, 0]), ("foot_l", "shin_l", [0, -SHIN, 0]), ("toes_l", "foot_l", [0, -0.05, 0.14]),
    ("thigh_r", "hips", [-0.09, 0, 0]), ("shin_r", "thigh_r", [0, -THIGH, 0]), ("foot_r", "shin_r", [0, -SHIN, 0]), ("toes_r", "foot_r", [0, -0.05, 0.14]),
]
ENDS = {"head": [0, 0.18, 0], "hand_l": [0, -0.16, 0], "hand_r": [0, -0.16, 0], "toes_l": [0, 0, 0.06], "toes_r": [0, 0, 0.06]}
ABOVE = {name: above for name, above, _ in BONES}
NAMES = {
    "usual": dict(hips="Hips", spine="Spine", chest="Spine1", neck="Neck", head="Head", collar_l="LeftShoulder", arm_l="LeftArm", fore_l="LeftForeArm", hand_l="LeftHand",
                  collar_r="RightShoulder", arm_r="RightArm", fore_r="RightForeArm", hand_r="RightHand", thigh_l="LeftUpLeg", shin_l="LeftLeg", foot_l="LeftFoot", toes_l="LeftToeBase",
                  thigh_r="RightUpLeg", shin_r="RightLeg", foot_r="RightFoot", toes_r="RightToeBase"),
    "dots": dict(hips="pelvis", spine="spine.001", chest="spine.002", neck="neck", head="head", collar_l="clavicle.L", arm_l="upper_arm.L", fore_l="forearm.L", hand_l="hand.L",
                 collar_r="clavicle.R", arm_r="upper_arm.R", fore_r="forearm.R", hand_r="hand.R", thigh_l="thigh.L", shin_l="shin.L", foot_l="foot.L", toes_l="toe.L",
                 thigh_r="thigh.R", shin_r="shin.R", foot_r="foot.R", toes_r="toe.R"),
    "none": {name: f"b{(i * 7) % 21:02d}" for i, (name, _, _) in enumerate(BONES)},
}
SECONDS, STEP, STRIDE, BEND = 4.0, 0.5, 0.62, 60.0


def along(z):
    """The place and the way of the walk after z metres: a bend to the left."""
    far, turn = STRIDE * SECONDS / STEP, math.radians(BEND)
    r = far / turn
    a = z / r
    return [r * (1 - math.cos(a)), 0.0, r * math.sin(a)], math.degrees(a)


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def foot_at(t, left):
    """Where the ankle is over, how high it is lifted, the way it points, and whether it stands. The left foot steps in even steps."""
    k = int(t / STEP)
    part = t / STEP - k
    mine = k % 2 == (0 if left else 1)
    # Step k brings a foot to k + 1 strides; the first and the last step are half ones.
    from_z = max(0, k if not mine else k - 1) * STRIDE
    if not mine:
        z, lift = from_z, 0.0
    else:
        z, lift = from_z + ((k + 1) * STRIDE - from_z) * smooth(part), 0.09 * math.sin(math.pi * part) ** 2
    end = SECONDS / STEP * STRIDE
    p, yaw = along(min(z, end))
    return add(p, on(about(1, yaw), [0.09 if left else -0.09, 0, 0])), lift, yaw, not mine or z >= end


def pose(t):
    """World turns of all bones, and the place of the hips."""
    at, yaw = along(STRIDE * max(0.0, t / STEP - 0.5 * (1 - math.exp(-6 * t))))
    beat = math.pi * t / STEP
    turn = mul(about(1, yaw), mul(about(1, 5 * math.sin(beat)), about(2, 2 * math.sin(beat))))
    hips = add([at[0], 0.835 + 0.012 * math.cos(2 * beat), at[2]], on(about(1, yaw), [0.02 * math.cos(beat), 0, 0]))
    g = {"hips": turn}
    g["spine"] = mul(turn, about(0, 4))
    g["chest"] = mul(g["spine"], mul(about(1, -9 * math.sin(beat)), about(0, 3)))
    g["neck"] = mul(g["chest"], about(0, -4))
    g["head"] = mul(g["neck"], about(1, 12 * math.sin(1.3 * t)))
    for side, sign in (("l", 1), ("r", -1)):
        swing = -sign * math.sin(beat)
        g["collar_" + side] = g["chest"]
        g["arm_" + side] = mul(g["chest"], mul(about(0, -24 * swing - 6), about(2, sign * 11)))
        g["fore_" + side] = mul(g["arm_" + side], about(0, -28 - 10 * swing))
        g["hand_" + side] = mul(g["fore_" + side], about(0, -5))
        # The leg reaches its foot, the knee to the front.
        ground, lift, foot_yaw, _ = foot_at(t, side == "l")
        hip = add(hips, on(turn, [sign * 0.09, 0, 0]))
        ankle = [ground[0], ANKLE + lift, ground[2]]
        way = add(ankle, hip, -1)
        far = math.sqrt(dot(way, way))
        assert far < THIGH + SHIN, (t, far)
        way = unit(way)
        front = on(about(1, foot_yaw), [0, 0, 1])
        front = unit(add(front, way, -dot(front, way)))
        lean = math.acos((THIGH ** 2 + far ** 2 - SHIN ** 2) / (2 * THIGH * far))
        bone = add([x * math.cos(lean) for x in way], front, math.sin(lean))
        knee = add(hip, bone, THIGH)
        for name, a, b in (("thigh_", hip, knee), ("shin_", knee, add(hip, way, far))):
            y = unit(add(a, b, -1))
            x = unit(cross(y, front))
            g[name + side] = flip([x, y, cross(x, y)])
        g["foot_" + side] = about(1, foot_yaw)
        g["toes_" + side] = g["foot_" + side]
    return g, hips


def angles(m, order):
    """The three turns about the axes of `order` that make m, the first the outermost."""
    i, j, k = ("XYZ".index(c) for c in order)
    sign = 1 if (j - i) % 3 == 1 else -1
    a = math.degrees(math.atan2(-sign * m[j][k], m[k][k]))
    b = math.degrees(math.asin(max(-1, min(1, sign * m[i][k]))))
    c = math.degrees(math.atan2(-sign * m[i][j], m[i][i]))
    made = mul(mul(about(i, a), about(j, b)), about(k, c))
    assert max(abs(made[x][y] - m[x][y]) for x in range(3) for y in range(3)) < 1e-6
    return [a, b, c]


def places(g, hips):
    out = {"hips": hips}
    for name, above, at in BONES[1:]:
        out[name] = add(out[above], on(g[above], at))
    return out


# ---------------------------------------------------------------- files
def rests(kind):
    """How each bone is turned at rest against hanging arms and straight legs."""
    out = {name: SAME for name in ABOVE}
    for side, sign in (("l", 1), ("r", -1)):
        if kind != "down":
            for part in ("arm_", "fore_", "hand_"):
                out[part + side] = about(2, sign * (90 if kind == "out" else 45))
        if kind == "step":
            out["thigh_" + side] = about(0, -70 * sign)
            out["shin_" + side] = about(0, -70 * sign + 80)
            out["foot_" + side] = about(0, 35)
            out["toes_" + side] = about(0, 35)
    return out


class Way:
    def __init__(self, names="usual", rest="out", turn=SAME, unit_=100.0, lift=0.0, rate=30):
        self.names, self.rest, self.turn, self.unit, self.lift, self.rate = NAMES[names], rests(rest), turn, unit_, lift, rate

    def offset(self, name):
        above, at = next((a, p) for n, a, p in BONES if n == name)
        return [x * self.unit for x in on(self.turn, on(self.rest[above] if above else SAME, at))]

    def end(self, name):
        return [x * self.unit for x in on(self.turn, on(self.rest[name], ENDS[name]))]

    def locals(self, t):
        g, hips = pose(t)
        whole = {n: mul(self.turn, mul(mul(g[n], flip(self.rest[n])), flip(self.turn))) for n in g}
        at = [x * self.unit for x in on(self.turn, [hips[0], hips[1] + self.lift, hips[2]])]
        return at, {n: whole[n] if ABOVE[n] is None else mul(flip(whole[ABOVE[n]]), whole[n]) for n in whole}

    def bvh(self, path, order="ZXY"):
        lines = ["HIERARCHY"]

        def bone(name, depth):
            tab = "\t" * depth
            lines.append(f"{tab}{'ROOT' if depth == 0 else 'JOINT'} {self.names[name]}")
            lines.append(tab + "{")
            lines.append(f"{tab}\tOFFSET " + " ".join("%.6f" % v for v in self.offset(name)))
            turns = " ".join(c + "rotation" for c in order)
            lines.append(f"{tab}\tCHANNELS " + ("6 Xposition Yposition Zposition " if depth == 0 else "3 ") + turns)
            for n, above, _ in BONES:
                if above == name:
                    bone(n, depth + 1)
            if name in ENDS:
                lines.extend([f"{tab}\tEnd Site", tab + "\t{", f"{tab}\t\tOFFSET " + " ".join("%.6f" % v for v in self.end(name)), tab + "\t}"])
            lines.append(tab + "}")

        bone("hips", 0)
        frames = int(SECONDS * self.rate) + 1
        lines += ["MOTION", f"Frames: {frames}", "Frame Time: %.8f" % (1 / self.rate)]
        walk = []

        def down(name):
            walk.append(name)
            for n, above, _ in BONES:
                if above == name:
                    down(n)

        down("hips")
        for f in range(frames):
            at, turns = self.locals(f / self.rate)
            row = list(at)
            for n in walk:
                row += angles(turns[n], order)
            lines.append(" ".join("%.6f" % v for v in row))
        path.write_text("\n".join(lines) + "\n", "utf8")
        return path

    def glb(self, path):
        """Only bones, no surface: two movements, the second the walk, under a node that turns and scales as many programs write it."""
        blob, views, accessors = bytearray(), [], []

        def numbers(rows, kind):
            flat = [v for r in rows for v in r]
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": 4 * len(flat)})
            blob.extend(struct.pack(f"<{len(flat)}f", *flat))
            made = {"bufferView": len(views) - 1, "componentType": 5126, "count": len(rows), "type": kind}
            if kind == "SCALAR":
                made.update(min=[min(flat)], max=[max(flat)])
            accessors.append(made)
            return len(accessors) - 1

        def quat(m):
            w = math.sqrt(max(0, 1 + m[0][0] + m[1][1] + m[2][2])) / 2
            if w > 0.1:
                return [(m[2][1] - m[1][2]) / (4 * w), (m[0][2] - m[2][0]) / (4 * w), (m[1][0] - m[0][1]) / (4 * w), w]
            i = max(range(3), key=lambda a: m[a][a])
            j, k = (i + 1) % 3, (i + 2) % 3
            s = math.sqrt(max(0, 1 + m[i][i] - m[j][j] - m[k][k])) / 2
            q = [0, 0, 0, (m[k][j] - m[j][k]) / (4 * s)]
            q[i], q[j], q[k] = s, (m[j][i] + m[i][j]) / (4 * s), (m[k][i] + m[i][k]) / (4 * s)
            return q

        order = [n for n, _, _ in BONES]
        nodes = [{"name": "Armature", "children": [1], "scale": [0.01] * 3, "rotation": quat(flip(self.turn))}]
        for n in order:
            node = {"name": self.names[n], "translation": self.offset(n) if n != "hips" else [x * self.unit for x in on(self.turn, [0, 0.93, 0])]}
            kids = [order.index(c) + 1 for c in order if ABOVE[c] == n]
            if kids:
                node["children"] = kids
            nodes.append(node)
        times = [f / self.rate for f in range(int(SECONDS * self.rate) + 1)]
        all_ = [self.locals(t) for t in times]
        when = numbers([[t] for t in times], "SCALAR")
        samplers, channels = [{"input": when, "output": numbers([a for a, _ in all_], "VEC3")}], [{"sampler": 0, "target": {"node": 1, "path": "translation"}}]
        for n in order:
            rows, before = [], None
            for _, turns in all_:
                q = quat(turns[n])
                if before and dot(q, before) < 0:
                    q = [-v for v in q]
                rows.append(q)
                before = q
            samplers.append({"input": when, "output": numbers(rows, "VEC4")})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": order.index(n) + 1, "path": "rotation"}})
        nod = [{"input": when, "output": samplers[1]["output"]}]
        doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": nodes, "buffers": [{"byteLength": len(blob)}], "bufferViews": views, "accessors": accessors,
               "animations": [{"name": "Turn", "samplers": nod, "channels": [{"sampler": 0, "target": {"node": 1, "path": "rotation"}}]}, {"name": "Walk round", "samplers": samplers, "channels": channels}]}
        words = json.dumps(doc).encode()
        words += b" " * (-len(words) % 4)
        path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(words) + len(blob), len(words), 0x4E4F534A) + words + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
        return path


    def fbx(self, path):
        """Bones and their movement in the binary form of FBX, in centimetres; a turn is written as X, then Y about that, then Z about both."""
        order = [n for n, _, _ in BONES]
        times = [f / self.rate for f in range(int(SECONDS * self.rate) + 1)]
        rows = [self.locals(t) for t in times]
        objects, links, free = [], [], [1000]

        def new():
            free[0] += 1
            return free[0]

        def curve(values, node, axis):
            one = new()
            objects.append(("AnimationCurve", [fbx.L(one), "AnimCurve::", ""], [("KeyTime", [[int(t * fbx.TICKS) for t in times]], None), ("KeyValueFloat", [[float(v) for v in values]], None)]))
            links.append(("OP", one, node, "d|" + axis))

        objects.append(("AnimationStack", [fbx.L(1), "AnimStack::Walk round", ""], [fbx.props()]))
        objects.append(("AnimationLayer", [fbx.L(2), "AnimLayer::Base", ""], []))
        links.append(("OO", 2, 1))
        for i, n in enumerate(order):
            place = self.offset(n) if ABOVE[n] else [0.0, 93.0, 0.0]
            objects.append(("Model", [fbx.L(100 + i), "Model::" + self.names[n], "LimbNode"], [fbx.props(Lcl_Translation=tuple(place))]))
            links.append(("OO", 100 + i, 100 + order.index(ABOVE[n]) if ABOVE[n] else 0))
            tracks = [("R", "Lcl Rotation", [angles(turns[n], "ZYX")[::-1] for _, turns in rows])]
            if not ABOVE[n]:
                tracks.append(("T", "Lcl Translation", [at for at, _ in rows]))
            for letter, name, values in tracks:
                node = new()
                objects.append(("AnimationCurveNode", [fbx.L(node), "AnimCurveNode::" + letter, ""], [fbx.props(**{"d|X": 0.0, "d|Y": 0.0, "d|Z": 0.0})]))
                links.extend([("OO", node, 2), ("OP", node, 100 + i, name)])
                for k, axis in enumerate("XYZ"):
                    before, even = None, []
                    for v in values:
                        x = v[k]
                        if letter == "R" and before is not None:
                            x += 360 * round((before - x) / 360)
                        even.append(x)
                        before = x
                    curve(even, node, axis)
        path.write_bytes(fbx.binary(fbx.file(objects, links, {"UnitScaleFactor": 1.0})))
        return path


# ---------------------------------------------------------------- our people
def do(*words, fails=False):
    done = subprocess.run([str(TOOL), *map(str, words)], capture_output=True, text=True, encoding="utf8", cwd=FOLDER)
    assert (done.returncode != 0) == fails, (words, done.returncode, done.stdout, done.stderr)
    return done.stdout + done.stderr


JOINTS = "hips chest neck head arm_l fore_l hand_l arm_r fore_r hand_r thigh_l shin_l foot_l thigh_r shin_r foot_r".split()


def seen(file, who, until, rate=30):
    done = subprocess.run([str(PLACES), str(file), who, str(rate), str(until)], capture_output=True, text=True)
    assert done.returncode == 0, (done.returncode, done.stdout[-300:], done.stderr[-300:])
    out = []
    for line in done.stdout.splitlines():
        v = [float(x) for x in line.split()]
        out.append({"t": v[0], "root": v[1:4], "yaw": v[4], **{n: v[5 + 3 * i:8 + 3 * i] for i, n in enumerate(JOINTS)}, "soles": [v[53 + 3 * i:56 + 3 * i] for i in range(4)]})
    return out


count = 0


def scene(*people, name=None):
    global count
    count += 1
    file = FOLDER / f"{name or 'scene'}{count}.json"
    do("new", file)
    for who, height, style, at, yaw in people:
        do("add", file, "actor", who, "--height", height, "--at", at, "--yaw", yaw)
        do("set", file, who, "--style", style)
    return file


def apart(a, b, names=JOINTS):
    return max(math.dist(x[n], y[n]) for x, y in zip(a, b) for n in names)


def angle(a, b):
    return math.degrees(math.acos(max(-1, min(1, dot(unit(a), unit(b))))))


def stands(left, t, margin=0.05):
    return all(foot_at(max(0, min(SECONDS, t + d)), left)[3] for d in (-margin, 0, margin))


def check_walk(got, height, start, yaw, said, limbs=True):
    """The walk of the file on somebody of this height: how each limb points, where the feet stand, how far it goes, and which way knees bend.
    limbs: the file's body has our proportions; else only the feet, the way and the knees can be the same."""
    leg = 0.48 * height
    ratio = leg / (THIGH + SHIN)
    # Measured from one second on, when the movement has come in.
    first = pose(1.0)[1]
    # They begin facing where the walk goes, not where the first step has swung the hips: a few degrees and centimetres apart.
    ends = add(pose(3.0)[1], first, -1), add(got[90]["hips"], got[30]["hips"], -1)
    aside = math.degrees(math.atan2(ends[1][0], ends[1][2]) - math.atan2(ends[0][0], ends[0][2])) - yaw
    aside = (aside + 180) % 360 - 180
    assert abs(aside) < 4, aside
    face = about(1, yaw + aside)
    start = [got[30]["hips"][0], start[1], got[30]["hips"][2]]
    assert math.dist(got[0]["hips"][::2], got[0]["root"][::2]) < 0.05 * height
    worst, slid, low, high, back = {}, 0.0, 0.0, 0.0, 0.0
    held = {}
    for one in got:
        if one["t"] > SECONDS + 1e-9:
            break
        g, hips = pose(one["t"])
        p = places(g, hips)
        # Fades: the first and the last third of a second belong to standing too.
        if 0.35 < one["t"] < SECONDS - 0.35:
            for a, b in (("arm_l", "fore_l"), ("fore_l", "hand_l"), ("arm_r", "fore_r"), ("fore_r", "hand_r"), ("thigh_l", "shin_l"), ("shin_l", "foot_l"), ("thigh_r", "shin_r"), ("shin_r", "foot_r"), ("chest", "neck")):
                off = angle(on(face, add(p[b], p[a], -1)), add(one[b], one[a], -1))
                worst[a] = max(worst.get(a, 0.0), off)
            for side, left in (("l", True), ("r", False)):
                hip, knee, foot = one["thigh_" + side], one["shin_" + side], one["foot_" + side]
                line = unit(add(foot, hip, -1))
                out = add(add(knee, hip, -1), line, -dot(add(knee, hip, -1), line))
                front = on(face, on(g["thigh_" + side], [0, 0, 1]))
                back = min(back, dot(out, front))
                if stands(left, one["t"]):
                    # The ball under a flat foot stays where it is, on the floor.
                    ball = one["soles"][1 if left else 3]
                    key = (side, round(foot_at(one["t"], left)[0][2], 4))
                    held.setdefault(key, ball)
                    slid = max(slid, math.dist([ball[0], ball[2]], [held[key][0], held[key][2]]))
                    low, high = min(low, ball[1] - start[1]), max(high, ball[1] - start[1])
        if not 0.35 < one["t"] < SECONDS - 0.35:
            continue
        wanted = add(start, [x * ratio for x in on(face, [hips[0] - first[0], 0, hips[2] - first[2]])])
        got_at = one["hips"]
        far = math.dist([wanted[0], wanted[2]], [got_at[0], got_at[2]])
        worst["way"] = max(worst.get("way", 0.0), far / height)
    print(f"   {said}: limbs off by at most {max(v for k, v in worst.items() if k != 'way'):.1f} degrees ({max((v, k) for k, v in worst.items() if k != 'way')[1]}), way {worst['way'] * height * 100:.1f} cm, "
          f"feet slide {slid * 100:.1f} cm, soles {low * 100:.1f} to {high * 100:.1f} cm")
    assert not limbs or max(v for k, v in worst.items() if k not in ("way", "chest")) < 4.0, worst
    assert worst["chest"] < 8.0, worst
    assert worst["way"] < 0.02, worst
    assert slid < 0.012 * height / 1.7 and low > -0.012 and high < 0.012, (slid, low, high)
    assert back > -0.002, ("a knee bends backward", back)
    assert len(held) >= 6, len(held)


def main():
    plain = Way().bvh(FOLDER / "plain.bvh")
    said = do("recorded", plain)
    assert "1 plain, 4 s" in said, said
    # Three people side by side: small, tall, and one of blocks.
    people = [("Small", 1.15, "Person", "-2,0,0", 0), ("Tall", 1.95, "Person", "0,0,0", 0), ("Block", 1.7, "Block", "2,0,0", 0), ("Turned", 1.7, "Jointed blocks", "5,0,1", 130)]
    file = scene(*people, name="people")
    said = do("recorded", plain, file, "Small,Tall,Block,Turned", "--name", "Walk round")
    assert "Walk round: 4 s, goes" in said, said
    first = {}
    for who, height, _, at, yaw in people:
        got = first[who] = seen(file, who, 5.0)
        check_walk(got, height, [float(v) for v in at.split(",")], yaw, who)
        # Afterwards they stand where the walk ended, and do not slide back.
        after = [one for one in got if one["t"] > SECONDS + 0.05]
        assert max(math.dist(one["root"], after[0]["root"]) for one in after) < 1e-9 and math.dist(after[0]["root"], got[0]["root"]) > 2.0 * height
    # The scene keeps it: the file may go.
    size = len(file.read_bytes())
    print("   the scene has", size // 1024, "kB")
    assert size < 250_000

    # Somebody with short thighs and long shins: turns alone would drag the feet about.
    global THIGH, SHIN
    keep_bones, keep_lengths = [list(b) for b in BONES], (THIGH, SHIN)
    THIGH, SHIN = 0.33, 0.52
    for b in BONES:
        if b[0][:5] in ("shin_", "foot_"):
            b[2][1] = -THIGH if b[0][:5] == "shin_" else -SHIN
    odd = Way().bvh(FOLDER / "odd.bvh")
    file = scene(("One", 1.8, "Person", "0,0,0", 0))
    do("recorded", odd, file, "One")
    check_walk(seen(file, "One", 5.0), 1.8, [0, 0, 0], 0, "Short thighs, long shins", limbs=False)
    THIGH, SHIN = keep_lengths
    for b, old in zip(BONES, keep_bones):
        b[2][:] = [0, -THIGH, 0] if b[0][:5] == "shin_" else [0, -SHIN, 0] if b[0][:5] == "foot_" else old[2]

    # However the file is made, it is the same walk.
    x, y, z = about(0, 90), about(1, 180), about(1, 90)
    ways = {
        "arms down": Way(rest="down"), "arms half out": Way(rest="half"), "in the middle of a step": Way(rest="step"), "other names": Way(names="dots"),
        "names that say nothing": Way(names="none"), "nothing, arms down": Way(names="none", rest="down"), "facing away": Way(turn=y), "facing away without names": Way(names="none", turn=y),
        "facing aside": Way(turn=z), "Z up": Way(turn=x), "Z up without names, facing away": Way(names="none", turn=mul(x, y)), "metres": Way(unit_=1.0), "inches": Way(unit_=1 / 0.0254), "another floor": Way(lift=0.4),
        "60 a second": Way(rate=60),
    }
    for name, way in ways.items():
        other = scene(("One", 1.7, "Jointed blocks", "0,0,0", 0))
        do("recorded", way.bvh(FOLDER / "other.bvh", "XYZ" if "names" in name else "ZXY"), other, "One")
        got = seen(other, "One", SECONDS)
        if name == "arms down":
            base = scene(("One", 1.7, "Jointed blocks", "0,0,0", 0))
            do("recorded", plain, base, "One")
            base = seen(base, "One", SECONDS)
        off = apart(base, got)
        print(f"   {name}: {off * 100:.1f} cm from the first")
        assert off < (0.04 if "half" in name or "step" in name or "down" in name else 0.012), (name, off)
    for name, way in (("glb", Way(rest="out")), ("glb, Z up inside, no names", Way(names="none", turn=x))):
        model = way.glb(FOLDER / "walk.glb")
        said = do("recorded", model)
        assert "1 Turn, 4 s" in said and "2 Walk round, 4 s" in said, said
        other = scene(("One", 1.7, "Jointed blocks", "0,0,0", 0))
        do("recorded", model, other, "One", "--which", "Walk round")
        off = apart(base, seen(other, "One", SECONDS))
        print(f"   {name}: {off * 100:.1f} cm from the first")
        assert off < 0.012, (name, off)

    other = scene(("One", 1.7, "Jointed blocks", "0,0,0", 0))
    model = Way(rest="out").fbx(FOLDER / "walk.fbx")
    assert "Walk round, 4 s" in do("recorded", model)
    do("recorded", model, other, "One")
    off = apart(base, seen(other, "One", SECONDS))
    print(f"   fbx: {off * 100:.1f} cm from the first")
    assert off < 0.012, ("fbx", off)

    # From one second to another, later, faster, and a walk of ours after it that begins where it ended.
    file = scene(("One", 1.7, "Jointed blocks", "1,0,2", 0))
    do("recorded", plain, file, "One", "--from", 1, "--to", 3, "--start", 2, "--speed", 2)
    got = seen(file, "One", 4)
    assert math.dist(got[0]["root"], got[60]["root"]) == 0 and math.dist(got[60]["root"], got[89]["root"]) > 1 and math.dist(got[90]["root"], got[-1]["root"]) < 1e-9
    a, b = (next(one for one in base if abs(one["t"] - t) < 1e-6) for t in (1.0, 3.0))
    whole, part = math.dist(a["hips"], b["hips"]), math.dist(got[60]["root"], got[-1]["root"])
    assert abs(whole - part) < 0.03, (whole, part)
    do("add", file, "walk", "One", "--to", "4,8", "--start", 4)
    on_ = seen(file, "One", 8)
    assert math.dist(on_[120]["root"], got[-1]["root"]) < 0.01 and max(math.dist(p["root"], q["root"]) for p, q in zip(on_, on_[1:])) < 0.12
    # Over and over: every round goes on from the last one.
    file = scene(("One", 1.7, "Jointed blocks", "0,0,0", 0))
    do("recorded", plain, file, "One", "--from", 1, "--to", 2, "--repeat", "yes", "--duration", 5)
    got = seen(file, "One", 5.5)
    assert max(math.dist(p["root"], q["root"]) for p, q in zip(got, got[1:])) < 0.09, "it jumps"
    turned = (got[-1]["yaw"] - got[0]["yaw"]) % 360
    assert 60 < turned < 90, turned
    # On the spot.
    file = scene(("One", 1.7, "Jointed blocks", "0,0,0", 0))
    do("recorded", plain, file, "One", "--on-the-spot", "yes")
    got = seen(file, "One", 5)
    assert max(math.dist(one["root"], [0, 0, 0]) for one in got) == 0 and max(math.hypot(one["hips"][0], one["hips"][2]) for one in got) < 0.12
    # Who walks already goes that way, and it is said.
    file = scene(("One", 1.7, "Jointed blocks", "0,0,0", 0))
    do("add", file, "walk", "One", "--to", "0,4", "--start", 1)
    before = [one["root"] for one in seen(file, "One", 6)]
    assert "walks or rides then" in do("recorded", plain, file, "One")
    assert [one["root"] for one in seen(file, "One", 6)] == before
    # What is no person's movement is refused in words, and the scene stays as it was.
    keep = file.read_bytes()
    dog = Way(names="none").bvh(FOLDER / "dog.bvh").read_text("utf8").splitlines()
    (FOLDER / "snake.bvh").write_text("HIERARCHY\nROOT a\n{\nOFFSET 0 0 0\nCHANNELS 3 Zrotation Xrotation Yrotation\nJOINT b\n{\nOFFSET 0 30 0\nCHANNELS 3 Zrotation Xrotation Yrotation\nEnd Site\n{\nOFFSET 0 30 0\n}\n}\n}\nMOTION\nFrames: 3\nFrame Time: 0.1\n" + "0 0 0 0 0 0\n" * 3, "utf8")
    (FOLDER / "cut.bvh").write_text("\n".join(dog[:len(dog) // 2]), "utf8")
    assert "No human body" in do("recorded", "snake.bvh", file, "One", fails=True)
    do("recorded", "cut.bvh", file, "One", fails=True)
    assert "no movement" in do("recorded", plain, file, "One", "--which", "Dance", fails=True)
    do("recorded", plain, file, "One", "--from", 3, "--to", 2, fails=True)
    assert file.read_bytes() == keep
    print(f"scene3d recorded movements passed   {FOLDER}")


if __name__ == "__main__":
    main()
