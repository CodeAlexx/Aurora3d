"""The program is called Aurora 3D wherever a person reads it. Looks through every text in the toolkit's sources for the old name.

  python name_test.py [TOOLKIT-FOLDER]

Names of files, folders, commands, schemas and environment variables stay as they were (scene-director.exe, air.scene3d, the settings
folder "AIR Scene Director"), and so may comments. drive.ai looks for the same in everything the window shows, at every step of every script.
"""
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OLD = re.compile(r"scene\s+director", re.I)
ALLOWED = {'"AIR Scene Director"', '"scene director"'}  # the settings folder, which would lose the owner's settings; what drive.ai looks for
found = 0
texts = 0
for folder, _, names in os.walk(root):
    for name in names:
        path = os.path.join(folder, name)
        if name.endswith(".ai"):
            for number, line in enumerate(open(path, encoding="utf-8"), 1):
                for text in re.findall(r'"(?:[^"\\]|\\.)*"', line.split("//")[0] if '"' not in line.split("//")[0] else line):
                    texts += 1
                    if OLD.search(text) and text not in ALLOWED:
                        found += 1
                        print("%s:%d: %s" % (os.path.relpath(path, root), number, text[:120]))
        elif name.endswith(".md"):
            for number, line in enumerate(open(path, encoding="utf-8"), 1):
                if OLD.search(line):
                    found += 1
                    print("%s:%d: %s" % (os.path.relpath(path, root), number, line.strip()[:120]))
print("%d texts looked at, the old name in %d" % (texts, found))
sys.exit(1 if found else 0)
