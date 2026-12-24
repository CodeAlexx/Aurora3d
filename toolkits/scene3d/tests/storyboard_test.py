"""Storyboards from the command line: the one-minute example and the one in STORYBOARD.md, the same people in every scene,
lengths the model takes, times and cuts, what is refused and with which line, and what is never overwritten.

  python storyboard_test.py SCENE3D_EXE
"""
import json
import re
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).parent.parent


def run(*words, code=0):
    done = subprocess.run([sys.argv[1], *map(str, words)], capture_output=True, text=True, encoding="utf8")
    assert done.returncode == code, (words, done.returncode, done.stdout, done.stderr)
    return done.stdout + done.stderr


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def tiny_png(path):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\0\x80\x40\x20")) + chunk(b"IEND", b""))


def check_film(text, out):
    """What must hold for every film: files, order, lengths, and that people are the same everywhere."""
    index = read(out / "storyboard.json")
    assert index["schema"] == "air.scene3d.storyboard.v1" and index["clips"]
    assert (out / "storyboard.png").read_bytes()[:4] == b"\x89PNG"
    looks, total = {}, 0
    for i, clip in enumerate(index["clips"]):
        assert clip["number"] == i + 1
        scene = read(out / clip["scene"])
        shots = [next(s for s in scene["shots"] if s["name"] == n) for n in clip["shots"]]
        frames = sum(round(s["duration"] * s["fps"]) for s in shots)
        assert frames == clip["frames"] and (frames - 5) % 17 == 0 and 124 <= frames <= 362, (clip["name"], frames)
        total += clip["seconds"]
        prompt = (out / clip["prompt"]).read_text(encoding="utf8")
        assert prompt.count("[Shot ") >= len(shots) and "{" not in prompt, prompt
        for a in scene["actors"]:
            look = (a["label"], a["height"], tuple(a["color"]), a["picture"], a["style"])
            assert looks.setdefault(a["name"], look) == look, f"{a['name']} changes between scenes"
        # Shots of a scene follow each other without a gap.
        ends = 0
        for s in scene["shots"]:
            assert abs(s["start"] - ends) < 1e-6, (s["name"], s["start"], ends)
            ends = s["start"] + s["duration"]
        run("check", out / clip["scene"])
    assert abs(total - index["seconds"]) < 0.01
    colours = [look[2] for look in looks.values()]
    assert len(set(colours)) == len(colours)
    return index


with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder)
    example = HERE / "examples" / "last-bus.txt"
    said = run("storyboard", example, folder / "bus")
    index = check_film(example.read_text(encoding="utf8"), folder / "bus")
    assert 55 <= index["seconds"] <= 70 and len(index["clips"]) == 11, index["seconds"]
    assert "on the other side of the line" not in said and "goes through" not in said, said
    cut = next(c for c in index["clips"] if len(c["shots"]) == 2)
    words = (folder / "bus" / cut["prompt"]).read_text(encoding="utf8")
    assert 'says quietly: "I thought you would not come."' in words and words.count("not come") == 1 and "[Shot 2] At 00:0" in words
    # A second run gives the same film, but only where that was asked for.
    before = {p.relative_to(folder / "bus"): p.read_bytes() for p in (folder / "bus").rglob("*") if p.is_file()}
    assert "--replace yes" in run("storyboard", example, folder / "bus", code=1)
    run("storyboard", example, folder / "bus", "--replace", "yes")
    assert before == {p.relative_to(folder / "bus"): p.read_bytes() for p in (folder / "bus").rglob("*") if p.is_file()}
    # Never into a folder with something else in it.
    (folder / "mine").mkdir()
    (folder / "mine" / "letter.txt").write_text("dear")
    run("storyboard", example, folder / "mine", code=1)
    run("storyboard", example, folder / "mine", "--replace", "yes", code=1)
    assert [p.name for p in (folder / "mine").iterdir()] == ["letter.txt"]

    # The example of the documentation, with one picture that is there and one that is not.
    page = (HERE / "STORYBOARD.md").read_text(encoding="utf8")
    text = "\n".join(line[4:] for line in page.split("## An example")[1].split("## The lines")[0].splitlines() if line.startswith("    "))
    board = folder / "film.txt"
    board.write_text(text.replace("in a dark coat\"", "in a dark coat\" --picture nowhere.png"), encoding="utf8")
    tiny_png(folder / "ana.png")
    said = run("storyboard", board, folder / "page")
    index = check_film(text, folder / "page")
    assert "nowhere.png" in said, said
    prompt = (folder / "page" / index["clips"][1]["prompt"]).read_text(encoding="utf8")
    assert "exactly those of the person in <Picture 1>" in prompt and "<Picture 2>" not in prompt, prompt
    scene = read(folder / "page" / index["clips"][1]["scene"])
    ana = next(a for a in scene["actors"] if a["name"] == "Ana")
    assert Path(ana["picture"]) == folder / "ana.png" or Path(ana["picture"]).samefile(folder / "ana.png")
    away = (folder / "page" / index["clips"][2]["prompt"]).read_text(encoding="utf8")
    assert "drives" in away and "inside" in away, away

    # Times: from the beginning of the shot, then, then+, and a length that follows from them. --from takes the set-up along.
    base = 'person Ana --height 1.7\nperson Ben --height 1.8\nscene one --place park\n hour "noon"\n with Ana stand-at "Park.mark 1"\n with Ben stand-at "Park.mark 2"\n'
    wide = " --frame two-shot --on Ana,Ben"
    board.write_text(base + f' shot a --seconds 5.2{wide}\n say Ana "Hello." --start 1 --duration 1\n say Ben "Hello yourself." --start then+0.5\n'
                     f' shot b --seconds auto{wide}\n  add walk Ana --start 1 --to Ben --gap 0.8\n  add pose Ana --start then --pose wave\n'
                     f'scene two --from one\n hour "midnight"\n shot c --seconds 5.2{wide}\n', encoding="utf8")
    run("storyboard", board, folder / "times")
    check_film("", folder / "times")
    one, two = read(folder / "times/scenes/01-one.json"), read(folder / "times/scenes/02-two.json")
    beats = [n["name"] for n in one["notes"] if n["name"].startswith("beat ")]
    assert beats[0] == "beat 1 1" and beats[1].startswith("beat 2.5 "), beats
    walk, wave = one["walks"][0], one["poses"][0]
    assert abs(walk["start"] - one["shots"][1]["start"] - 1) < 1e-6 and abs(wave["start"] - walk["start"] - walk["duration"]) < 0.002
    hours = [next(n["text"] for n in s["notes"] if n["name"] == "time of day") for s in (one, two)]
    assert hours == ["noon", "midnight"] and [a["at"] for a in one["actors"]] == [a["at"] for a in two["actors"]] and not two["walks"]

    # What is refused, with its line.
    shot = f" shot a --seconds 5{wide}\n"
    for text, line, words in [
        ("", None, "no scene"),
        ("film X\n", None, "no scene"),
        ("bogus X\n", 1, "not known before the first scene"),
        ("person\n", 1, "needs a name"),
        ("person Ana\nperson Ana\n", 2, "there already"),
        ("prop Car\n", 1, "needs a kind"),
        ('film "X\n', 1, "not closed"),
        ("hour a b\n", 1, "quotes around it"),
        ("scene x --place moon\n shot a --seconds 5 --at 0,1,5 --aim 0,1,0\n", 1, "no ready-made place"),
        ("scene x --colour red\n", 1, "not known here"),
        ("scene x\nscene x\n", 2, "of that name already"),
        ("scene x --from y\n", 1, "no earlier scene"),
        (base, None, "no shot"),
        (base + " with Ana --at 0,0,0\n" + shot, 7, "in this scene already"),
        (base + " with Zoe --at 0,0,0\n" + shot, 7, "no person or prop"),
        (base + " with\n" + shot, 7, "needs a name"),
        (base + " shot a --seconds 5\n", 7, "no camera"),
        (base + " shot a --seconds 5 --frame wide\n", 7, "--frame needs --on"),
        (base + " shot a --seconds 5 --at 0,1,5\n", 7, "--at needs --aim"),
        (base + " shot a --seconds nan --at 0,1,5 --aim 0,1,0\n", 7, "--seconds"),
        (base + " shot a --seconds -3 --at 0,1,5 --aim 0,1,0\n", 7, "--seconds"),
        (base + " shot a --seconds 5 --camera Nobody\n", 7, "no camera of this scene"),
        (base + " shot a --cut yes --at 0,1,5 --aim 0,1,0\n", 7, "nothing before it"),
        (base + shot + shot, 8, "of that name already"),
        (base + shot + "  hug Ana Ben --start soon\n", 8, "no time"),
        (base + shot + "  hug Ana Ben --start 0.1\n", 8, "is the earliest"),
        (base + shot + "  dance Ana\n", 8, "cannot be used here"),
        (base + shot + "  new other.json\n", 8, "cannot be used here"),
        (base + shot + " shot b --seconds 5 --at 0,1,5 --aim 0,1,0\n  place Ana beside Ben\n", 9, "from the beginning of the scene"),
        ("person Ana --height 1.7\nperson Ben --height 1.8\nscene one --place park\n with Ana --at 0,0,0\n shot a --seconds 5 --at 0,1,5 --aim 0,1,0\n  hug Ana Ben --start 3\n", 6, "add `with Ben"),
        ("person Ana --height 1.7\nscene one --place park\n with Ana --at 0,0,0 --height 2\n", 3, "belongs to the person line"),
        ("pixels 145,256\nscene x --place park\n shot a --seconds 5 --at 0,1,5 --aim 0,1,0\n", 1, "two even numbers"),
        ("floor stripes\nscene x --place park\n shot a --seconds 5 --at 0,1,5 --aim 0,1,0\n", 1, "checks, soft, specks or plain"),
        (base + shot + "  look Ana --to Ben\n", 8, "add look Ana --to Ben"),
        (base + shot + "  floor plain\n", 8, "whole scene"),
        ("profile moon\nscene x --place park\n shot a --seconds 5 --at 0,1,5 --aim 0,1,0\n", 1, "moon"),
    ]:
        board.write_text(text, encoding="utf8")
        said = run("storyboard", board, folder / "never", code=1)
        assert words in said and (line is None or f"line {line}:" in said), (text, line, words, said)
        assert not (folder / "never").exists(), "a refused storyboard leaves nothing behind"
    run("storyboard", folder / "nothing.txt", folder / "never", code=1)
    # Letters of every kind, Windows line ends, quotes in quotes.
    board.write_bytes('film "Überall — 雨"\r\nperson Zoë --height 1.7 --label "Zoë, who says \\"no\\""\r\nscene "Straße" --place park\r\n with Zoë --at 0,0,0\r\n shot "Éins" --seconds 5.2 --at 0,1.4,4 --aim 0,1,0\r\n  say Zoë "Naïve? \\"Moi\\"?" --start 1\r\n'.encode("utf8"))
    run("storyboard", board, folder / "letters")
    index = check_film("", folder / "letters")
    assert index["film"] == "Überall — 雨" and 'Zoë, who says "no"' in (folder / "letters" / index["clips"][0]["prompt"]).read_text(encoding="utf8")
    # In space: no room to walk in, things that fly, one ship in every scene, stars that every camera sees.
    ship = HERE / "examples" / "the-way-home.txt"
    run("storyboard", ship, folder / "space")
    index = check_film("", folder / "space")
    told = [(folder / "space" / c["prompt"]).read_text(encoding="utf8") for c in index["clips"]]
    for text, word in zip(told, ("a cold night wind", "rises on its downward jets", "jolts hard", "flies toward the camera", "shoots away in a streak")):
        assert word in text, (word, text)
    assert all("two swivelling engine pods" in t for i, t in enumerate(told) if i != 2)
    assert not any("the pod of" in t or "checkerboard" in t for i, t in enumerate(told) if i != 2)
    assert "plain dark background" in told[3] and "walls and floor" not in told[3]
    far = read(folder / "space" / index["clips"][3]["scene"])
    assert min(c["far"] for c in far["cameras"]) >= 400
    # A look of its own for a scene and for a shot; the film's everywhere else, each once.
    board.write_text('look "quiet dusk"\nscene x --place park\n shot a --seconds 5.2 --at 0,1.6,4 --aim 0,1,0\nscene y --place park\n look "a storm of fire"\n shot b --seconds 5.2 --at 0,1.6,4 --aim 0,1,0\n shot c --seconds 5.2 --at 0,1.6,4 --aim 0,1,0\n  look "cold starlight"\n', encoding="utf8")
    run("storyboard", board, folder / "looks")
    for clip, look in zip(read(folder / "looks" / "storyboard.json")["clips"], ("quiet dusk", "a storm of fire", "cold starlight")):
        prompt = (folder / "looks" / clip["prompt"]).read_text(encoding="utf8")
        assert [prompt.count(x) for x in ("quiet dusk", "a storm of fire", "cold starlight")] == [int(x == look) for x in ("quiet dusk", "a storm of fire", "cold starlight")], prompt
    # Scenes from files, as the window makes them: all their shots, or the ones named, the cast dressed as in the film, models along.
    mine = folder / "made here"
    mine.mkdir()
    one, two = mine / "one.json", mine / "two.json"
    for made in (one, two):
        run("new", made, "--place", "cafe", "--shots", "no")
        run("add", made, "actor", "Zoe", "--height", "1.5", "--color", "#ffffff", "--at", "0.5,0,0")
        run("add", made, "actor", "Extra", "--height", "1.8", "--color", "#2a8c4a", "--at", "-1,0,0.4")
        run("add", made, "camera", "Mine", "--at", "0,1.6,4", "--aim", "0,1,0")
        run("add", made, "shot", "Shot 1", "--camera", "Mine")
        run("add", made, "shot", "Shot 2", "--camera", "Mine", "--start", "9")
        run("set", made, "Shot 2", "--duration", "6.1")
        run("note", made, "scene", "weather", "a clear morning")
    tiny_png(mine / "zoe.png")
    run("set", two, "Extra", "--picture", "zoe.png")
    run("export", one, mine / "chair.glb", "--only", "Extra")
    run("import", mine / "chair.glb", one, "Statue", "--at", "2,0,0")
    board.write_text('pixels 160,96\nweather "rain"\nhour "evening"\nperson Zoe --height 1.62 --label "Zoe in red" --color "#c02020"\n'
                     'scene "First" --file "made here/one.json"\nscene "Second" --file "made here/two.json"\n shot "Shot 2" --seconds 5.2\n'
                     ' shot "New" --seconds 5.2 --frame medium --on Zoe\n  say Zoe "Hello." --start 1\n', encoding="utf8")
    before = [made.read_bytes() for made in (one, two)]
    run("storyboard", board, folder / "from files")
    index = read(folder / "from files" / "storyboard.json")
    assert [(c["name"], c["shots"]) for c in index["clips"]] == [("Shot 1", ["Shot 1"]), ("Shot 2", ["Shot 2"]), ("Second Shot 2", ["Shot 2"]), ("New", ["New"])], index["clips"]
    for clip in index["clips"]:
        made = read(folder / "from files" / clip["scene"])
        shot = next(s for s in made["shots"] if s["name"] == clip["shots"][0])
        assert (shot["width"], shot["height"]) == (160, 96) and round(shot["duration"] * shot["fps"]) == clip["frames"] and (clip["frames"] - 5) % 17 == 0
        zoe = next(a for a in made["actors"] if a["name"] == "Zoe")
        assert (zoe["label"], zoe["height"], zoe["color"]) == ("Zoe in red", 1.62, [192, 32, 32]), zoe
        notes = {n["name"]: n["text"] for n in made["notes"] if n["owner"] == 0}
        assert notes["weather"] == "a clear morning" and notes["time of day"] == "evening", notes
        run("check", folder / "from files" / clip["scene"])
    # The same shot again under another name and length.
    board.write_text('scene First --file "made here/one.json"\n shot "Shot 2" --seconds 5.2\n shot Again --of "Shot 2" --seconds 7.3\n shot Mine --of "Shot 1"\n', encoding="utf8")
    run("storyboard", board, folder / "again")
    again = read(folder / "again" / "storyboard.json")
    assert [(c["name"], c["frames"]) for c in again["clips"]] == [("Shot 2", 124), ("Again", 175), ("Mine", 124)], again["clips"]
    made = {s["name"]: s for s in read(folder / "again" / again["clips"][0]["scene"])["shots"]}
    assert made["Again"]["camera"] == made["Shot 2"]["camera"] and made["Again"]["start"] == made["Shot 2"]["start"] == 9 and made["Mine"]["start"] == 0
    first = read(folder / "from files" / index["clips"][0]["scene"])
    statue = next(o for o in first["objects"] if o["name"] == "Statue")
    assert statue["asset"] and list((folder / "from files" / "scenes").rglob("*.glb")), "the model goes along"
    extra = next(a for a in read(folder / "from files" / index["clips"][2]["scene"])["actors"] if a["name"] == "Extra")
    assert extra["picture"].endswith("made here/zoe.png") and Path(extra["picture"]).is_file()
    assert [made.read_bytes() for made in (one, two)] == before, "the scenes themselves are only read"
    for text, words in (('scene a --file nothing.json\n', "nothing.json"), ('scene a --file "made here/one.json" --place park\n', "leave --place"),
                        ('scene a --file "made here/one.json"\n shot "Shot 1" --mm 20\n', "--mm"), ('scene a --file "made here/one.json"\n shot X --of Y\n', "no shot of the scene file"), ('scene a --file "made here/one.json"\n shot "Shot 1"\n  say Zoe "Hi."\n', "changed there")):
        board.write_text(text, encoding="utf8")
        assert words in run("storyboard", board, folder / "never", code=1), (text, words)
    # The floor of the block clip: only what is drawn is named beside the real ground, and the pictures differ.
    seen = set()
    for floor, named in (("checks", ", checkerboard or"), ("soft", ", floor squares or"), ("specks", ", specks on the floor or"), ("plain", "shape, colour or")):
        board.write_text(f"floor {floor}\nscene x --place street\n shot a --seconds 5.2 --at 0,1.6,0 --aim -4,0.5,-3\n", encoding="utf8")
        run("storyboard", board, folder / floor)
        clip = read(folder / floor / "storyboard.json")["clips"][0]
        prompt = (folder / floor / clip["prompt"]).read_text(encoding="utf8")
        assert named in prompt and prompt.count("Underfoot is a pavement of smooth grey concrete") == 1, (floor, prompt)
        assert ("checkerboard" in prompt) == (floor == "checks"), prompt
        seen.add((folder / floor / "storyboard.png").read_bytes())
    assert len(seen) == 4
    print("scene3d storyboard passed")
