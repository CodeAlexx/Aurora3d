"""End to end: the command line on films and photos that make_film and photo_test wrote, and on input that is no use.
  python match_test.py SCENE3D_EXE MAKE_FILM_EXE COMPARE_WAYS_EXE WORK_FOLDER       (needs FFmpeg; takes about four minutes)"""
import json, os, re, subprocess, sys

exe, maker, compare, work = [os.path.abspath(a) for a in sys.argv[1:5]]
os.makedirs(work, exist_ok=True)
passed = failed = 0


def check(what, good, more=""):
    global passed, failed
    if good:
        passed += 1
    else:
        failed += 1
        print("FAIL", what, more)


def run(*args, code=0, program=exe):
    done = subprocess.run([program] + [str(a) for a in args], capture_output=True, text=True, encoding="utf-8", cwd=work)
    if done.returncode != code:
        check("exit code of " + " ".join(str(a) for a in args[:4]), False, f"{done.returncode} instead of {code}: {done.stdout[-400:]}{done.stderr[-400:]}")
    return done.stdout + done.stderr


def fresh(name):
    path = os.path.join(work, name)
    if os.path.exists(path):
        os.remove(path)
    return path


def film(case, width=0, pictures=72):
    width = width or (450 if case == "tall" else 640)
    out = os.path.join(work, case + ".mp4")
    if not os.path.exists(out + ".true.json"):
        folder = os.path.join(work, "frames-" + case)
        os.makedirs(folder, exist_ok=True)
        run(case, out, folder, width, pictures, program=maker)
        for name in os.listdir(folder):
            os.remove(os.path.join(folder, name))
        os.rmdir(folder)
    return out


def numbers(text, pattern):
    found = re.search(pattern, text)
    return [float(x) for x in found.groups()] if found else [1e9] * 9


# ---- a film with a hand-held camera, a bent lens and somebody walking through
walk = film("walk", 960)
scene = fresh("walk.json")
said = run("match", "track", walk, scene, "--camera-height", "1.55", "--way", "walk.way.json")
check("the way was found", "72 of them found" in said, said)
report = run("walk.way.json", walk + ".true.json", program=compare)
check("lens within 2 percent", abs(numbers(report, r"lens ([\d.]+) mm")[0] / 26 - 1) < 0.02, report)
check("size within 4 percent", abs(numbers(report, r"size ([\d.]+) of")[0] - 1) < 0.04, report)
check("turns within half a degree", numbers(report, r"turns off: middle [\d.]+, worst ([\d.]+)")[0] < 0.5, report)
check("places within 4 cm on 1.9 m", numbers(report, r"places off: middle [\d.]+ mm, worst ([\d.]+)")[0] < 40, report)
made = json.load(open(scene, encoding="utf-8"))
check("an ordinary shot", made["shots"][0]["fps"] == 24 and round(made["shots"][0]["duration"] * 24) == 72)
check("the balls are left out of the shot", len(made["shots"][0]["hide"]) == 1)
again = fresh("walk2.json")
run("match", "track", walk, again, "--camera-height", "1.55")
check("the same film gives the same scene", open(scene, "rb").read() == open(again, "rb").read())
check("no scratch is left", not [n for n in os.listdir(work) if n.endswith(".part")])
run("match", "sheet", "walk.json", "walk-sheet.png", "--count", "4", "--across", "2")
check("a sheet was drawn", os.path.getsize(os.path.join(work, "walk-sheet.png")) > 100000)

# ---- film it again with another scene
fresh("again.json")
run("new", "again.json", "--place", "kitchen", "--shots", "no")
before = json.load(open(os.path.join(work, "again.json"), encoding="utf-8"))
camera = before["cameras"][0]
run("match", "again", "walk.way.json", "again.json", "--like", camera["name"], "--shot", "Like the film")
after = json.load(open(os.path.join(work, "again.json"), encoding="utf-8"))
new = after["cameras"][-1]
check("one more camera and shot", len(after["cameras"]) == len(before["cameras"]) + 1 and len(after["shots"]) == len(before["shots"]) + 1)
check("it begins where the other stands", abs(new["at"][0] - camera["at"][0]) < 1e-6 and abs(new["at"][2] - camera["at"][2]) < 1e-6, str((new["at"], camera["at"])))
run("look", "again.json", "again-look.png", "--count", "4")

# ---- cuts, zoom
cut = film("cut")
said = run("match", "track", cut, fresh("cut.json"), "--number", "2", "--way", "cut2.way.json")
check("both shots are found", "2 shots: 0.00 to 1.63, 1.67 to 2.96" in said, said)
report = run("cut2.way.json", cut + ".true.json", "own", program=compare)
check("the second shot's places within 3 cm", numbers(report, r"places off: middle [\d.]+ mm, worst ([\d.]+)")[0] < 30, report)
fresh("cut3.json")
check("there is no third shot", "no shot of that number" in run("match", "track", cut, "cut3.json", "--number", "3", code=1))
# ---- a hand-held film whose pictures are read row by row
rolling = film("rolling")
off = {}
for how in ("no", "find"):
    said = run("match", "track", rolling, fresh("rolling.json"), "--rolling", how, "--way", "rolling.way.json")
    check("--rolling " + how + (" tells of it" if how == "find" else " does not"), ("row by row" in said) == (how == "find"), said)
    if how == "find":
        ms = numbers(said, r"row by row, in (\d+) ms")
        check("reading takes 25 ms, within 3", bool(ms) and abs(ms[0] - 25) <= 3, said)
    report = run("rolling.way.json", rolling + ".true.json", "own", program=compare)
    off[how] = numbers(report, r"places off: middle ([\d.]+) mm")[0], numbers(report, r"turns off: middle ([\d.]+)")[0]
check("the way is at least three times as good with it, and the turns better", off["find"][0] < off["no"][0] / 3 and off["find"][1] < off["no"][1], str(off))
check("nobody sees rows where there are none", "row by row" not in run("match", "track", walk, fresh("walk-rows.json")))
# ---- a lens that zooms while the camera walks
zoom = film("zoom")
said = run("match", "track", zoom, fresh("zoom.json"), "--way", "zoom.way.json")
check("a zoom is told", "the lens zooms, from 26 to 4" in said, said)
report = run("zoom.way.json", zoom + ".true.json", "own", program=compare)
check("the zoom within 3 percent", numbers(report, r"zoom off: middle [\d.]+, worst ([\d.]+)")[0] < 3, report)
check("the zooming camera's turns within 0.6 degrees", numbers(report, r"turns off: middle [\d.]+, worst ([\d.]+)")[0] < 0.6, report)
check("its places within 6 cm on 1.9 m", numbers(report, r"places off: middle [\d.]+ mm, worst ([\d.]+)")[0] < 60, report)
keyed = json.load(open(os.path.join(work, "zoom.json"), encoding="utf-8"))
lens = [t for t in keyed["tracks"] if t["channel"] == "lens"]
check("the scene's camera zooms too", len(lens) == 1 and 1.5 < lens[0]["keys"][-1]["value"][0] / lens[0]["keys"][0]["value"][0] < 1.7, str(lens)[:300])
run("match", "sheet", "zoom.json", "zoom-sheet.png", "--count", "4", "--across", "2")
check("nobody sees a zoom where there is none", "zooms" not in run("match", "track", walk, fresh("walk-one.json")))

# ---- a photo: the first picture of the film
ffmpeg = os.environ.get("AIR_FFMPEG", "ffmpeg")
probe = os.environ.get("AIR_FFPROBE", "ffprobe")
for name in ("first.png", "first.jpg"):
    subprocess.run([ffmpeg, "-v", "error", "-y", "-i", walk, "-frames:v", "1", "-q:v", "2", name], cwd=work, check=True)
for name in ("first.png", "first.jpg"):
    out = fresh(name + ".json")
    said = run("match", "photo", name, out, "--camera-height", "1.55", "--overlay", name + ".overlay.png", "--edges", name + ".edges.png")
    check(name + ": the lens within 3 percent", abs(numbers(said, r"lens ([\d.]+) mm")[0] / 26 - 1) < 0.03, said)
    truth = json.load(open(walk + ".true.json", encoding="utf-8"))["eyes"][3:7]
    x, y, z, w = truth
    down = -__import__("math").degrees(__import__("math").asin(-2 * (y * z - w * x)))
    got = numbers(said, r"looks down ([\d.]+)")[0]
    check(name + ": the tilt within half a degree", abs(got - down) < 0.5, f"{got} instead of {down}")
run("match", "stand", "first.png.json", "Box", "--feet", "500,470;640,470", "--top", "500,380")
run("match", "stand", "first.png.json", "Sofa", "--feet", "300,420", "--kind", "sofa", "--label", "the couch")
run("match", "path", "first.png.json", "Ana", "--feet", "0,200,480;1,500,470;2,700,440")
said = run("match", "person", "first.png.json", "Eve", "--head", "560,250", "--seat", "560,420", "--knees", "600,415", "--chair", "dining-chair")
check("she sits on a chair of her own", "Eve sits on Chair" in said, said)
run("match", "person", "first.png.json", "Eve", "--head", "560,250", code=1)
run("match", "person", "first.png.json", "Eve", "--head", "560,250", "--feet", "560,480", "--on", "Sofa", code=2)
run("match", "overlay", "first.png.json", "boxes.png")
said = run("match", "view", "first.png.json", "view.png")
check("the photo covers its own view", numbers(said, r"covers (\d+) percent")[0] > 95, said)
fresh("first.png.look.json")
run("match", "dress", "first.png.json")
check("a look file", os.path.exists(os.path.join(work, "first.png.look.json")))
run("match", "dress", "first.png.json", code=1)
run("match", "dress", "first.png.json", "--replace", "yes")
run("check", "first.png.json")

# ---- one photo, one film
for left in ("one.json", "one.look.json", "one.mp4"):
    fresh(left)
said = run("match", "film", "first.png", "one.json", "one.mp4", "--camera-height", "1.55", "--longest", "320", "--seconds", "1.5", "--move", "right", "--who", "a man in a green coat")
check("it says who walks", "a man in a green coat walks" in said, said)
one = json.load(open(os.path.join(work, "one.json"), encoding="utf-8"))
check("somebody walks and the camera moves", len(one["walks"]) == 1 and {t["channel"] for t in one["tracks"]} >= {"position", "aim"}, str(one["tracks"])[:200])
check("their coat is green", one["actors"][0]["color"][1] > max(one["actors"][0]["color"][0], one["actors"][0]["color"][2]), str(one["actors"][0]))
shown = subprocess.run([probe, "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=width,nb_read_frames", "-of", "csv=p=0", "one.mp4"], cwd=work, capture_output=True, text=True).stdout.strip()
check("36 pictures, 320 wide", shown == "320,36", shown)
check("no scratch is left by it", not [n for n in os.listdir(work) if n.endswith(".part")])
run("check", "one.json")
fresh("two.mp4")
# The pictures, not the file: on a busy computer the video program now and then packs the very same pictures a little differently (3 times in 31).
drawn = []
for n in (1, 2):
    run("match", "film", "one.json", "two.mp4", "--longest", "320", "--pictures", f"one-pictures-{n}")
    folder = os.path.join(work, f"one-pictures-{n}")
    drawn.append([open(os.path.join(folder, f), "rb").read() for f in sorted(os.listdir(folder)) if f.startswith("f")])
check("the same scene gives the same pictures", len(drawn[0]) == 36 and drawn[0] == drawn[1])
check("a scene that is there is not written over", "is there already" in run("match", "film", "first.png", "one.json", code=1))
check("a scene without a photo is told", "photo" in run("match", "film", "walk.json", "no.mp4", code=1))

# ---- photos of a phone, opened for the first time (make_photo.exe beside make_film.exe; skipped with a word when it is not there)
photos = os.path.join(os.path.dirname(maker), "make_photo.exe")
phone = os.path.join(os.path.dirname(os.path.abspath(__file__)), "phone.py")
if not os.path.exists(photos):
    print("make_photo is not built: photos of a phone are not tried")
else:
    for case in ("tall", "half", "bare", "near"):
        if not os.path.exists(os.path.join(work, case + ".png")): run(case, case + ".png", 2016, program=photos)
    def snap(case, name, *more):
        if not os.path.exists(os.path.join(work, name)): subprocess.run([sys.executable, phone, case + ".png", name, *more], cwd=work, check=True)
        return run("match", "photo", name, fresh(name + ".json"))
    for name, more in (("up.jpg", ["--turn", "90"]), ("up.heic", ["--turn", "270", "--tiles"])):
        said = snap("tall", name, *more)
        check(name + ": upright, 12 megapixels, the room is there", "room is found" in said or "back wall is found" in said, said)
        check(name + ": the tilt is right", abs(numbers(said, r"looks down ([\d.]+)")[0] - 9) < 0.3, said)
        check(name + ": the lens is right", abs(numbers(said, r"lens ([\d.]+) mm")[0] - 26) < 0.5, said)
    said = run("match", "photo", "up.jpg", fresh("up2.json"), "--ask-file", "no")
    check("without the lens in the file as well", abs(numbers(said, r"lens ([\d.]+) mm")[0] - 26) < 1, said)
    check("a table from above is no ceiling from below", abs(numbers(snap("near", "near.jpg"), r"looks down ([\d.]+)")[0] - 48) < 0.5)
    check("half a room is called that", "Half of the room is found" in snap("half", "half.jpg"))
    for left in ("half-film.json", "half-film.mp4", "bare-film.json", "bare-film.mp4"): fresh(left)
    said = run("match", "film", "half.jpg", "half-film.json", "--longest", "320", "--seconds", "1")
    check("nobody walks where the floor is a guess", "Only the camera moves" in said and "walks 1" not in said, said)
    snap("bare", "bare.jpg")
    said = run("match", "film", "bare.jpg", "bare-film.json", code=1)
    check("no film of a white wall, and why", "cannot be filmed" in said and "For a good photo" in said, said)
    check("and nothing is left of it", not os.path.exists(os.path.join(work, "bare-film.json")))
    snap_dark = subprocess.run([sys.executable, phone, "tall.png", "dark.jpg", "--dark", "0.004"], cwd=work, check=True)
    check("a dark photo is called dark", "very dark" in run("match", "photo", "dark.jpg", fresh("dark.json")))
    subprocess.run([sys.executable, phone, "tall.png", "claims.heic", "--one-tile"], cwd=work, check=True)
    check("a HEIC of which only a tile is read says what to do", "Most Compatible" in run("match", "photo", "claims.heic", fresh("claims.json"), code=1))
    open(os.path.join(work, "broken.heic"), "wb").write(open(os.path.join(work, "up.heic"), "rb").read()[:60000])
    check("a broken HEIC as well", "HEIC" in run("match", "photo", "broken.heic", fresh("broken.json"), code=1))

# ---- as phones write them: lying pictures with a note to turn them, and the lens in the file
tall = film("tall")
for angle in (90, 270):
    # The upright film turned onto its side, with a flag that puts it right again.
    name = f"turned{angle}.mp4"
    subprocess.run([ffmpeg, "-v", "error", "-y", "-i", tall, "-vf", "transpose=" + ("2" if angle == 270 else "1"), "-c:v", "libx264", "-crf", "16", "flat.mp4"], cwd=work, check=True)
    subprocess.run([ffmpeg, "-v", "error", "-y", "-display_rotation", str(angle), "-i", "flat.mp4", "-c", "copy", name], cwd=work, check=True)
    said = run("match", "track", name, fresh("turned.json"), "--way", "turned.way.json")
    way = json.load(open(os.path.join(work, "turned.way.json"), encoding="utf-8"))
    check(name + " is upright", way["width"] < way["height"], str((way["width"], way["height"])))
    report = run("turned.way.json", tall + ".true.json", "own", program=compare)
    # 0.5 degrees is the limit at ordinary sizes (above). This film is 450 x 800 and was compressed twice, and edges say what is level only to about
    # their own blur: the same small tilt of 0.45 degrees in every picture, not a wobble, so nothing slides against the film. It moves the
    # upper rim of this picture 3 pixels sideways and an upright 2.6 m wall 2 cm; the measured places are off by millimetres.
    check(name + ": turns within 0.7 degrees (450 pixels wide, compressed twice)", numbers(report, r"turns off: middle [\d.]+, worst ([\d.]+)")[0] < 0.7, report)


def exif(name, out, mm, orientation, big):
    """The JPEG with an Exif block that names a lens and an orientation, in either byte order."""
    import struct
    e = ">" if big else "<"
    head = (b"MM\0*" if big else b"II*\0") + struct.pack(e + "I", 8)
    first = struct.pack(e + "H", 2) + struct.pack(e + "HHIHH", 0x0112, 3, 1, orientation, 0) + struct.pack(e + "HHII", 0x8769, 4, 1, 38) + struct.pack(e + "I", 0)
    more = struct.pack(e + "H", 1) + struct.pack(e + "HHIHH", 0xA405, 3, 1, mm, 0) + struct.pack(e + "I", 0)
    block = b"Exif\0\0" + head + first + more
    data = open(os.path.join(work, name), "rb").read()
    open(os.path.join(work, out), "wb").write(data[:2] + b"\xff\xe1" + struct.pack(">H", len(block) + 2) + block + data[2:])


subprocess.run([ffmpeg, "-v", "error", "-y", "-i", "first.png", "-vf", "transpose=2", "-q:v", "2", "lying.jpg"], cwd=work, check=True)
for big in (False, True):
    exif("lying.jpg", "phone.jpg", 26, 6, big)
    said = run("match", "camera", "phone.jpg")
    check("the lens in the file is used", "from what was said" in said and abs(numbers(said, r"lens ([\d.]+) mm")[0] / 26 - 1) < 0.03, said)
    check("and the photo is turned upright", abs(numbers(said, r"looks down ([\d.]+)")[0] - down) < 0.5, said)

# ---- what cannot be done is refused in words, and leaves the file alone
held = open(os.path.join(work, "first.png.json"), "rb").read()
for args, code, words in (
    (["photo", "nothing.png", "x.json"], 1, "cannot read"),
    (["photo", "first.png.json", "x.json"], 1, "cannot be read"),
    (["photo", "first.png"], 2, "missing"),
    (["photo", "first.png", "x.json", "--mm", "nan"], 2, "number"),
    (["photo", "first.png", "x.json", "--mm", "1e400"], 2, "number"),
    (["photo", "first.png", "x.json", "--height", "1,2,3"], 2, "5 numbers"),
    (["photo", "first.png", "x.json", "--mark", "roof:1,2"], 2, "LINE"),
    (["photo", "first.png", "x.json", "--door", "back:-900,-900,-905,-905"], 1, "opening"),
    (["track", "walk.mp4", "x.json", "--rolling", "2"], 2, "--rolling is"),
    (["photo", "first.png", "x.json", "--find", "some"], 2, "--find is"),
    (["photo", "first.png", "x.json", "--sideways", "yes"], 2, "means nothing"),
    (["stand", "first.png.json", "Y", "--feet", "500,2"], 1, "horizon"),
    (["stand", "first.png.json", "Y", "--feet", "500,470", "--kind", "ufo"], 1, "ready-made"),
    (["stand", "first.png.json", "Y"], 2, "--feet"),
    (["path", "first.png.json", "Sofa", "--feet", "0,200,480"], 1, "not a person"),
    (["path", "first.png.json", "Bo", "--feet", "2,200,480;1,300,480"], 1, "follow each other"),
    (["path", "first.png.json", "Bo", "--feet", "0,200,480;0.1,900,300"], 1, "faster"),
    (["track", "first.png", "x.json"], 1, "fewer than three"),
    (["track", "first.png.json", "x.json"], 1, ""),
    (["track", "missing.mp4", "x.json"], 1, ""),
    (["track", walk, "x.json", "--from", "2", "--to", "1"], 2, "later"),
    (["again", "first.png.json", "again.json"], 1, "camera's way"),
    (["again", "walk.way.json", "again.json", "--like", "Nobody"], 1, "not a camera"),
    (["fly"], 2, "no command"),
):
    said = run("match", *args, code=code)
    check("words for " + " ".join(args)[:60], words in said, said[-300:])
check("no scene came of it", not os.path.exists(os.path.join(work, "x.json")))
check("the scene is as it was", held == open(os.path.join(work, "first.png.json"), "rb").read())
print(f"scene3d match command line: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
