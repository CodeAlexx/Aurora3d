"""Every recipe in RECIPES.md does what it says: each command is accepted, check says what is written there and nothing
else, the prompt has the words quoted, and a second run gives the same file.

  python recipes_test.py SCENE3D_EXE [SHEET_FOLDER]     with a folder: also a contact sheet and a map of each
"""
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

TEXT = (Path(__file__).parent.parent / "RECIPES.md").read_text(encoding="utf8")


def run(*words):
    return subprocess.run([sys.argv[1], *words], capture_output=True, text=True, encoding="utf8")


def recipes():
    for part in re.split(r"^### ", TEXT, flags=re.M)[1:]:
        part = re.split(r"^## ", part, flags=re.M)[0]
        title, body = part.split("\n", 1)
        commands = [line.strip() for line in body.splitlines() if line.startswith("    scene3d ")]
        told = body[body.index("Check"):]
        yield title, commands, told


def build(commands, path):
    shots = []
    for line in commands:
        words = [str(path) if w == "film.json" else w for w in shlex.split(line)[1:]]
        done = run(*words)
        assert done.returncode == 0, f"{line}\n{done.stderr}"
        if words[0] == "add" and words[2] == "shot":
            shots.append(words[3])
    assert shots, "a recipe without a shot"
    return shots


count = 0
bad = []
with tempfile.TemporaryDirectory() as folder:
    for title, commands, told in recipes():
        count += 1
        try:
            path = Path(folder) / f"{count}.json"
            shots = build(commands, path)
            checking, saying = told.split(" The prompt says ", 1)
            cut = re.match(r"Check with `--cut ([^`]+)`", checking)
            said = run("check", str(path), *(["--cut", cut[1]] if cut else [])).stdout.strip().splitlines()
            wanted = re.findall(r"`([^`]+)`", checking.split("it says", 1)[1]) if "it says" in checking else []
            if not wanted:
                assert said == ["Nothing to warn about."], said
            else:
                assert len(said) == len(wanted) and all(any(w in line for line in said) for w in wanted), said
            prompt = run("prompt", str(path), ",".join(shots)).stdout
            for words in re.findall(r"`([^`]+)`", saying):
                assert words in prompt, f"not in the prompt: {words}\n{prompt[prompt.find('[Shot 1] '):][:2500]}"
            assert "{" not in prompt and "  " not in prompt.replace("\n", ""), "loose ends in the prompt"
            again = Path(folder) / f"{count}-again.json"
            build(commands, again)
            assert path.read_bytes() == again.read_bytes(), "a second run gives another file"
            if len(sys.argv) > 2:
                name = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40]
                for extra in (["look", str(path), f"{sys.argv[2]}/{count:02}-{name}.png", "--count", "8"],
                              ["map", str(path), f"{sys.argv[2]}/{count:02}-{name}-map.png", "--size", "500"]):
                    assert run(*extra).returncode == 0, extra
                (Path(sys.argv[2]) / f"{count:02}-{name}.json").write_bytes(path.read_bytes())
        except AssertionError as failure:
            bad.append(title)
            print(f"FAIL {title}\n  {failure}\n")
print(f"scene3d recipes: {count - len(bad)} passed, {len(bad)} failed")
sys.exit(1 if bad or count < 18 else 0)
