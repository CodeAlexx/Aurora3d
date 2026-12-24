"""No two parts of the window own the same widget keys. The table "Widget keys" in ../README.md says which numbers belong to which folder;
this looks whether the ranges are apart from each other, and whether every key a folder's code names lies in a range of that folder.

  python keys_test.py [TOOLKIT-FOLDER]

drive.ai looks for the rest while the window runs: "same" says when a key is seen on two pages, and every step when it is there twice at once.
"""
import glob
import os
import re
import sys

root = (sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")
FIRST = 40000  # below are the window's own
wrong = 0


def say(words):
    global wrong
    wrong += 1
    print("WRONG", words)


ranges = []
for row in open(root + "/editor/README.md", encoding="utf-8").read().split("Widget keys (")[1].splitlines():
    cells = [c.strip() for c in row.strip().strip("|").split("|")]
    if row.startswith("| ") and len(cells) == 3 and re.match(r"\d", cells[0]):
        for part in cells[0].split(","):
            low, high = (int(n) for n in re.fullmatch(r"\s*(\d+) to (\d+)\s*", part).groups())
            ranges.append((low, high, cells[1], [f.strip().strip("`") for f in cells[2].split(",")]))
ranges.sort()
for a, b in zip(ranges, ranges[1:]):
    if b[0] <= a[1]:
        say("%s (%d to %d) and %s (%d to %d) overlap" % (a[2], a[0], a[1], b[2], b[0], b[1]))

keys = 0
seen = {}
for path in sorted(glob.glob(root + "/**/*.ai", recursive=True)):
    name = path.replace("\\", "/")[len(root) + 1:]
    source = open(path, encoding="utf-8").read()
    if "/tests/" in name or "import std.widgets" not in source:
        continue
    for found in re.finditer(r"^(?:pub )?const ([A-Z_0-9]+): u64 = ([0-9]+)\s*(?://.*)?$", source, re.M):
        if found.group(1).endswith("_NS"):
            continue  # a length of time, not a widget
        key = int(found[2])
        if not FIRST <= key < 1 << 32 or found[1].startswith("MOST"):  # MOST is how many there may be, not a key
            continue
        keys += 1
        folder = name.split("/")[0]
        if seen.setdefault(key, (folder, name))[0] != folder:
            say("%d is in %s and in %s" % (key, seen[key][1], name))
        if not any(low <= key <= high and any(name == f or name.startswith(f + "/") for f in folders) for low, high, _, folders in ranges):
            whose = [r[2] for r in ranges if r[0] <= key <= r[1]]
            say("%s: %s = %d %s" % (name, found[1], key, "belongs to " + whose[0] if whose else "is in nobody's range"))
print(len(ranges), "ranges,", keys, "keys,", wrong, "wrong")
sys.exit(1 if wrong or not keys else 0)
