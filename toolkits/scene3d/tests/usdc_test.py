"""The binary form of USD: files are written here by a small writer of its own, after the public specification, from the text files that
usd_test.py writes and proves; read in both forms they have to give the same bytes of a model. Then damaged files, and, where a folder is
given, packages of other programs.

  python usdc_test.py SCENE3D_EXE [NUMBER OF DAMAGED FILES] [FOLDER WITH .usdz]
"""
import json
import random
import re
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import usd_test
from formats_test import kept, run
from usd_test import Played, asset_of

KINDS = {k: i for i, k in enumerate("- bool uchar int uint int64 uint64 half float double string token asset matrix2d matrix3d matrix4d quatd quatf quath double2 float2 half2 int2 double3 float3 half3 int3 double4 float4 half4 int4".split())}
ALIAS = {"point3f": "float3", "normal3f": "float3", "vector3f": "float3", "color3f": "float3", "texCoord2f": "float2", "point3d": "double3", "normal3d": "double3", "color3d": "double3", "vector3d": "double3", "texCoord2d": "double2", "normal3h": "half3"}
CODE = {"half": "e", "float": "f", "double": "d", "int": "i"}


# ---- the text form, read just far enough for the files of usd_test.py
TOKEN = re.compile(r'\s*(?:#[^\n]*\n\s*)*("(?:\\.|[^"\\])*"|@[^@]*@|<[^>]*>|[A-Za-z_!][\w:.!]*|[-+]?[\d.]+(?:e[-+]?\d+)?|.)', re.S)


class Text:
    def __init__(self, words):
        self.t = [m.group(1) for m in TOKEN.finditer(words.strip())]
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else ""

    def next(self):
        self.i += 1
        return self.t[self.i - 1]

    def value(self):
        w = self.next()
        if w == "{":
            # What a program keeps for itself: stepped over.
            deep = 1
            while deep:
                deep += {"{": 1, "}": -1}.get(self.next(), 0)
            return {}
        if w in "([":
            out = []
            while self.peek() not in ")]":
                out.append(self.value())
                if self.peek() == ",":
                    self.next()
            self.next()
            return tuple(out) if w == "(" else out
        if w[0] == '"':
            return w[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        if w[0] == "@" and self.peek()[:1] == "<":
            self.next()
        return w if w[0] in "@<" else float(w) if re.fullmatch(r"[-+.\de]+", w) else w

    def about(self):
        out = {}
        while self.peek() != ")":
            k = self.next()
            if k == "prepend":
                k = self.next()
            assert self.next() == "=", k
            out[k] = self.value()
        self.next()
        return out

    def prim(self):
        spec, kind = self.next(), ""
        if self.peek()[0] != '"':
            kind = self.next()
        p = {"spec": spec, "kind": kind, "name": self.next()[1:-1], "about": {}, "attributes": [], "inside": []}
        if self.peek() == "(":
            self.next()
            p["about"] = self.about()
        assert self.next() == "{"
        while self.peek() != "}":
            if self.peek() in ("def", "over", "class"):
                p["inside"].append(self.prim())
                continue
            uniform, kind = False, self.next()
            if kind == "custom":
                kind = self.next()
            if kind == "uniform":
                uniform, kind = True, self.next()
            many = self.peek() == "["
            if many:
                self.next(), self.next()
            a = {"name": self.next(), "kind": kind, "many": many, "uniform": uniform, "about": {}}
            if self.peek() == "=":
                self.next()
                if a["name"].endswith(".timeSamples"):
                    self.next()
                    a["samples"] = []
                    while self.peek() != "}":
                        t = float(self.next())
                        assert self.next() == ":"
                        a["samples"].append((t, self.value()))
                        if self.peek() == ",":
                            self.next()
                    self.next()
                else:
                    a["value"] = self.value()
            if self.peek() == "(":
                self.next()
                a["about"] = self.about()
            for end in (".timeSamples", ".connect"):
                if a["name"].endswith(end):
                    a["name"] = a["name"][:-len(end)]
                    if end == ".connect":
                        a["to"] = a.pop("value")
            p["attributes"].append(a)
        self.next()
        return p


def text(words):
    t = Text(words[words.index("\n"):])
    head = {}
    if t.peek() == "(":
        t.next()
        head = t.about()
    prims = []
    while t.peek():
        prims.append(t.prim())
    return head, prims


# ---- pressing, as the specification has it. A block of bare letters is a block of LZ4 too; `short` also uses matches.
def lz4(data, short=True):
    out, at, seen, done = bytearray(), 0, {}, 0

    def sequence(letters, back=0, long=0):
        a = min(len(letters), 15)
        b = min(long - 4, 15) if back else 0
        out.append(a << 4 | b)
        for whole, part, body in ((len(letters), a, letters), (long - 4, b, struct.pack("<H", back) if back else b"")):
            if body is letters:
                if part == 15:
                    rest = whole - 15
                    while rest >= 255:
                        out.append(255)
                        rest -= 255
                    out.append(rest)
                out.extend(letters)
            elif back:
                out.extend(body)
                if part == 15:
                    rest = whole - 15
                    while rest >= 255:
                        out.append(255)
                        rest -= 255
                    out.append(rest)
    while short and at + 12 < len(data):
        key = bytes(data[at:at + 4])
        last = seen.get(key)
        seen[key] = at
        if last is not None and at - last < 65536:
            long = 4
            while at + long < len(data) - 5 and data[last + long] == data[at + long]:
                long += 1
            sequence(bytes(data[done:at]), at - last, long)
            at += long
            done = at
        else:
            at += 1
    sequence(bytes(data[done:]))
    return b"\0" + bytes(out)


def wholes(values, wide=False):
    """A list of whole numbers: the differences, the commonest of them first, two bits for each, then those that need more."""
    if not values:
        return struct.pack("<Q", 0)
    full, codes = (8, "hiq") if wide else (4, "bhi")
    top = 1 << (full * 8)
    steps = []
    for a, b in zip([0] + list(values), values):
        d = (b - a) % top
        steps.append(d - top if d >= top // 2 else d)
    usual = max(sorted(set(steps)), key=steps.count)
    bits, rest = bytearray((len(steps) + 3) // 4), b""
    for i, d in enumerate(steps):
        code = 0
        if d != usual:
            code = next(k + 1 for k, c in enumerate(codes) if -(1 << struct.calcsize(c) * 8 - 1) <= d < 1 << struct.calcsize(c) * 8 - 1)
            rest += struct.pack("<" + codes[code - 1], d)
        bits[i // 4] |= code << i % 4 * 2
    packed = lz4(struct.pack("<" + codes[2], usual) + bytes(bits) + rest)
    return struct.pack("<Q", len(packed)) + packed


class Crate:
    def __init__(self, version=8, press=True):
        self.version, self.press = version, press
        self.data = bytearray(b"PXR-USDC" + bytes([0, version, 0]) + bytes(5) + bytes(72))
        self.tokens, self.strings, self.fields, self.sets, self.specs, self.paths = [";-)"], [], [], [], [], ["/"]
        self.parents = {"/": None}

    def token(self, w):
        if w not in self.tokens:
            self.tokens.append(w)
        return self.tokens.index(w)

    def string(self, w):
        t = self.token(w)
        if t not in self.strings:
            self.strings.append(t)
        return self.strings.index(t)

    def path(self, whole, parent=None):
        if whole not in self.parents:
            if parent is None:
                bar, dot = whole.rfind("/"), whole.rfind(".")
                parent = whole[:dot] if dot > bar else whole[:bar] or "/"
                self.path(parent)
            self.parents[whole] = parent
            self.paths.append(whole)
        return self.paths.index(whole)

    def put(self, raw):
        self.data.extend(bytes(-len(self.data) % 8))
        at = len(self.data)
        self.data.extend(raw)
        return at

    @staticmethod
    def rep(kind, payload, flags=0):
        return flags << 56 | kind << 48 | payload

    def value(self, kind, v, many=False):
        kind = ALIAS.get(kind, kind)
        k = KINDS[kind]
        if kind in ("token", "string", "asset"):
            clean = [x.strip("@") for x in (v if many else [v])]
            if not many:
                return self.rep(k, self.string(clean[0]) if kind == "string" else self.token(clean[0]), 64)
            return self.rep(k, self.put(struct.pack("<Q", len(clean)) + b"".join(struct.pack("<I", self.token(x) if kind == "token" else self.string(x)) for x in clean)), 128) if clean else self.rep(k, 0, 128)
        base = re.match(r"[a-z]+", kind).group()
        base = {"matrix": "double", "quat": {"d": "double", "f": "float", "h": "half"}.get(kind[-1])}.get(base[:6] if base.startswith("matrix") else base[:4], base)
        if kind == "bool":
            return self.rep(k, int(v), 64)
        if kind.startswith("matrix"):
            base = "double"

        def flat(x):
            if isinstance(x, (tuple, list)):
                q = [y for z in x for y in flat(z)]
                return q
            return [x]
        rows = [flat(x) for x in (v if many else [v])]
        if kind.startswith("quat"):
            rows = [r[1:] + r[:1] for r in rows]
        long = kind == "int64"
        code = "q" if long else CODE[base]
        numbers = [int(x) if base == "int" else x for r in rows for x in r]
        if not many:
            r = numbers
            if len(r) == 1 and base in ("float", "int", "half"):
                return self.rep(k, int.from_bytes(struct.pack("<" + code, r[0]), "little"), 64)
            if len(r) == 1 and struct.unpack("<f", struct.pack("<f", r[0]))[0] == r[0]:
                return self.rep(k, int.from_bytes(struct.pack("<f", r[0]), "little"), 64)
            whole = all(x == int(x) and -128 <= x < 128 for x in r)
            if kind.startswith("matrix"):
                n = int(kind[6])
                if whole and all(x == 0 for i, x in enumerate(r) if i // n != i % n):
                    return self.rep(k, int.from_bytes(struct.pack(f"<{n}b", *[int(r[i * n + i]) for i in range(n)]), "little"), 64)
            elif len(r) <= 4 and len(r) > 1 and whole and kind != "half2" and not kind.startswith("quat"):
                return self.rep(k, int.from_bytes(struct.pack(f"<{len(r)}b", *map(int, r)), "little"), 64)
            return self.rep(k, self.put(struct.pack(f"<{len(r)}{code}", *r)))
        if not rows:
            return self.rep(k, 0, 128)
        head = struct.pack("<Q", len(rows))
        if self.press and len(numbers) == len(rows) and len(rows) >= 4:
            if base == "int":
                return self.rep(k, self.put(head + wholes(numbers, long)), 128 | 32)
            if all(x == int(x) for x in numbers):
                return self.rep(k, self.put(head + b"i" + wholes([int(x) for x in numbers])), 128 | 32)
            table = sorted(set(numbers))
            if len(table) * 2 <= len(numbers):
                return self.rep(k, self.put(head + b"t" + struct.pack("<I", len(table)) + struct.pack(f"<{len(table)}{code}", *table) + wholes([table.index(x) for x in numbers])), 128 | 32)
        return self.rep(k, self.put(head + struct.pack(f"<{len(numbers)}{code}", *numbers)), 128)

    def samples(self, kind, many, list_):
        values = [self.value(kind, v, many) for _, v in list_]
        clock = self.rep(48, self.put(struct.pack(f"<Q{len(list_)}d", len(list_), *[t for t, _ in list_])))
        at = self.put(struct.pack("<q", 8))
        self.data.extend(struct.pack("<Q", clock) + struct.pack("<q", 8) + struct.pack(f"<Q{len(values)}Q", len(values), *values))
        return self.rep(46, at)

    def links(self, targets):
        v = [self.path(x.strip("<>")) for x in (targets if isinstance(targets, list) else [targets])]
        return self.rep(34, self.put(struct.pack("<BQ", 3, len(v)) + struct.pack(f"<{len(v)}I", *v)))

    def spec(self, path, form, fields):
        start = len(self.sets)
        for name, rep in fields:
            f = (self.token(name), rep)
            if f not in self.fields:
                self.fields.append(f)
            self.sets.append(self.fields.index(f))
        self.sets.append(0xFFFFFFFF)
        self.specs.append((self.path(path), start, form))

    def prim(self, p, above):
        path = above.rstrip("/") + "/" + p["name"]
        fields = [("specifier", self.rep(42, ("def", "over", "class").index(p["spec"]), 64))]
        if p["kind"]:
            fields.append(("typeName", self.value("token", p["kind"])))
        for k, kind in (("displayName", "string"), ("active", "bool")):
            if k in p["about"]:
                fields.append((k, self.value(kind, p["about"][k])))
        if "apiSchemas" in p["about"]:
            v = [self.token(x) for x in p["about"]["apiSchemas"]]
            fields.append(("apiSchemas", self.rep(32, self.put(struct.pack("<BQ", 32, len(v)) + struct.pack(f"<{len(v)}I", *v)))))
        self.spec(path, 6, fields)
        merged = {}
        for a in p["attributes"]:
            merged.setdefault(a["name"], {}).update(a)
        for a in merged.values():
            if a["kind"] == "rel":
                self.spec(path + "." + a["name"], 8, [("targetPaths", self.links(a["value"]))])
                continue
            f = [("typeName", self.value("token", a["kind"] + "[]" * a["many"])), ("variability", self.rep(44, int(a["uniform"]), 64))]
            if "value" in a:
                f.append(("default", self.value(a["kind"], a["value"], a["many"])))
            if "samples" in a:
                f.append(("timeSamples", self.samples(a["kind"], a["many"], a["samples"])))
            if "to" in a:
                f.append(("connectionPaths", self.links(a["to"])))
            if "interpolation" in a["about"]:
                f.append(("interpolation", self.value("token", a["about"]["interpolation"])))
            if "elementSize" in a["about"]:
                f.append(("elementSize", self.value("int", a["about"]["elementSize"])))
            self.spec(path + "." + a["name"], 1, f)
        for q in p["inside"]:
            self.prim(q, path)

    def done(self):
        # The tree in its order: a thing, what is inside it, its neighbour. The numbers of the paths are mixed up on purpose.
        inside = {}
        for q in self.paths[1:]:
            inside.setdefault(self.parents[q], []).append(q)
        order = list(range(len(self.paths)))
        random.Random(3).shuffle(order)
        where = {q: order[i] for i, q in enumerate(self.paths)}
        rows = []

        def walk(list_):
            for n, q in enumerate(list_):
                word = 0 if q == "/" else self.token(q[len(self.parents[q]):].lstrip("/.")) if self.parents[q] != "/" else self.token(q[1:])
                rows.append([where[q], -word if "." in q[q.rfind("/"):] else word, 0])
                mine, more = len(rows) - 1, n + 1 < len(list_)
                if q in inside:
                    walk(inside[q])
                rows[mine][2] = (len(rows) - mine if more else -1) if q in inside else 0 if more else -2
        walk(["/"])
        # Paths told in values were told by their place in our list.
        for kind_at in self.moved:
            at, n = kind_at
            v = struct.unpack_from(f"<{n}I", self.data, at)
            struct.pack_into(f"<{n}I", self.data, at, *[order[x] for x in v])
        parts = []

        def part(name, raw):
            at = self.put(raw)
            parts.append((name, at, len(raw)))
        words = b"".join(t.encode() + b"\0" for t in self.tokens)
        packed = lz4(words)
        part(b"TOKENS", struct.pack("<3Q", len(self.tokens), len(words), len(packed)) + packed)
        part(b"STRINGS", struct.pack(f"<Q{len(self.strings)}I", len(self.strings), *self.strings))
        reps = lz4(struct.pack(f"<{len(self.fields)}Q", *[r for _, r in self.fields]))
        part(b"FIELDS", struct.pack("<Q", len(self.fields)) + wholes([n for n, _ in self.fields]) + struct.pack("<Q", len(reps)) + reps)
        part(b"FIELDSETS", struct.pack("<Q", len(self.sets)) + wholes([x - 2 ** 32 if x >= 2 ** 31 else x for x in self.sets]))
        part(b"PATHS", struct.pack("<2Q", len(rows), len(rows)) + b"".join(wholes([r[k] for r in rows]) for k in range(3)))
        part(b"SPECS", struct.pack("<Q", len(self.specs)) + wholes([order[p] for p, _, _ in self.specs]) + wholes([s for _, s, _ in self.specs]) + wholes([f for _, _, f in self.specs]))
        at = self.put(struct.pack("<Q", len(parts)) + b"".join(n.ljust(16, b"\0") + struct.pack("<2Q", a, l) for n, a, l in parts))
        struct.pack_into("<Q", self.data, 16, at)
        return bytes(self.data)


def binary(words, version=8, press=True):
    head, prims = text(words)
    c = Crate(version, press)
    c.moved = []
    plain = c.links

    def links(targets):
        rep = plain(targets)
        at = rep & (1 << 48) - 1
        c.moved.append((at + 9, struct.unpack_from("<Q", c.data, at + 1)[0]))
        return rep
    c.links = links
    kinds = {"upAxis": "token", "defaultPrim": "token", "metersPerUnit": "double", "timeCodesPerSecond": "double", "framesPerSecond": "double", "startTimeCode": "double", "endTimeCode": "double"}
    fields = [(k, c.value(kinds[k], v)) for k, v in head.items() if k in kinds]
    c.spec("/", 7, fields)
    for p in prims:
        c.prim(p, "/")
    return c.done()


def alike(a, b, where, names):
    if isinstance(a, dict):
        assert isinstance(b, dict) and a.keys() == b.keys(), (where, a.keys(), b.keys())
        for k in a:
            alike(a[k], b[k], (*where, k), names)
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), (where, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            alike(x, y, (*where, i), names)
    elif isinstance(a, float) or isinstance(b, float):
        assert abs(a - b) <= 2e-6 * (1 + abs(a)), (where, a, b)
    else:
        assert a == b or {a, b} == names, (where, a, b)


def main():
    exe, trials = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 200
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        # The text files of the other test, whose meaning is proved there.
        texts = {}
        write = Path.write_text

        def keep(self, data, *a, **k):
            if self.suffix == ".usda" and data.startswith("#usda") and len(data) < 400000:
                texts.setdefault(self.stem, data)
            return write(self, data, *a, **k)
        Path.write_text = keep
        try:
            mine = sys.argv
            sys.argv = [sys.argv[0], exe, "40"]
            usd_test.main()
        finally:
            sys.argv = mine
            Path.write_text = write
        usd_test.png(folder / "tex ture.png", (10, 200, 30))
        same = 0
        for stem, words in sorted(texts.items()):
            if stem in ("x", "odd"):
                continue
            (folder / f"{stem}-t.usda").write_text(words, encoding="utf8")
            (_, a), thing, said_a = kept(folder, f"{stem}-t.usda")
            for k, (version, press) in enumerate(((8, True), (7, False), (12, True))):
                f = f"{stem}-{k}.usdc"
                (folder / f).write_bytes(binary(words, version, press))
                (_, b), thing, said_b = kept(folder, f)
                # The binary form keeps 4 bytes of a number where the text keeps its digits, so they may differ in the seventh.
                old = next(o for o in json.loads((folder / f"{stem}-t.usda.scene.json").read_text())["objects"] if o["name"] == "It")
                p, q = Played(asset_of(folder, old)), Played(asset_of(folder, thing))
                alike(p.doc, q.doc, (f,), {f"{stem}-t", f"{stem}-{k}"})
                for i in range(len(p.doc["accessors"])):
                    alike(p.values(i), q.values(i), (f, "accessor", i), set())
                same += 1
        assert same >= 45, same

        # Text files of other programs, turned by the same writer.
        others = 0
        for f in sorted(Path(sys.argv[3]).rglob("*.usd*")) if len(sys.argv) > 3 else []:
            if f.suffix == ".usdz" or not f.read_bytes().startswith(b"#usda"):
                continue
            words = f.read_text(encoding="utf8")
            for bar in (f"{f.stem}-o.usda", f"{f.stem}-o.usdc"):
                (folder / bar).write_bytes(words.encode() if bar.endswith("a") else binary(words))
            first = subprocess.run([exe, "inspect", str(folder / f"{f.stem}-o.usda")], capture_output=True, text=True)
            second = subprocess.run([exe, "inspect", str(folder / f"{f.stem}-o.usdc")], capture_output=True, text=True)
            strip = lambda r: (r.returncode, re.sub(r"-o\.usd[ac]", "", r.stdout + r.stderr))
            left, right = strip(first), strip(second)
            # What a thing takes from elsewhere is not written by the writer here, so the note about it is missing.
            assert left[0] == right[0] and [x for x in left[1].splitlines()[1:] if "takes from other files" not in x and "Worth knowing" not in x and "Everything in it" not in x] == [x for x in right[1].splitlines()[1:] if "Worth knowing" not in x and "Everything in it" not in x], (f, left, right)
            others += 1

        # In a package, too, and what cannot be read is said in words.
        with zipfile.ZipFile(folder / "p.usdz", "w", zipfile.ZIP_STORED) as z:
            z.write(folder / "looks-0.usdc", "looks.usdc")
            z.write(folder / "tex ture.png", "tex ture.png")
        assert "1 picture" in run("inspect", folder / "p.usdz")
        for data, said in ((b"PXR-USDC" + bytes(100), "version"), (binary(texts["a"], 13), "version"), (binary(texts["a"])[:-40], "")):
            (folder / "x.usdc").write_bytes(data)
            assert said in run("inspect", folder / "x.usdc", code=1)

        rest, used = random.Random(17), 0
        sources = [folder / f for f in ("looks-0.usdc", "moves-2.usdc", "a-1.usdc", "arm-0.usdc", "copies-1.usdc", "lights-0.usdc")]
        for trial in range(trials):
            data = bytearray(sources[trial % len(sources)].read_bytes())
            for _ in range(rest.randint(1, 5)):
                at = rest.randrange(88, len(data)) if len(data) > 100 and rest.random() < 0.9 else rest.randrange(len(data))
                how = rest.randrange(5)
                if how == 0:
                    data[at] = rest.randrange(256)
                elif how == 1:
                    data[at:at + 8] = struct.pack("<Q", rest.choice((0, 1, 2 ** 32 - 1, 2 ** 63, 2 ** 64 - 1, len(data), 12345678901)))[:len(data[at:at + 8])]
                elif how == 2:
                    data[at] ^= 1 << rest.randrange(8)
                elif how == 3:
                    del data[at:at + rest.randint(1, 20)]
                elif rest.random() < 0.2:
                    data = data[:at + 1]
            harmed = folder / "harmed.usdc"
            harmed.write_bytes(data)
            done = subprocess.run([exe, "inspect", str(harmed)], capture_output=True, timeout=30)
            assert done.returncode in (0, 1), (trial, done.returncode, done.stderr[-300:])
            used += done.returncode == 0
        print(f"scene3d formats: binary USD passed; {same} files the same as their text, {others} of other programs; {trials} damaged files, {used} used, {trials - used} refused")


main()
