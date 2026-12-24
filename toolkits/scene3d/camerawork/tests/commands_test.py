"""scene3d camera, as somebody types it: every command once, what it prints, and what it refuses without touching the file.

    python commands_test.py SCENE3D_EXE
"""
import csv
import io
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import wave

EXE = os.path.abspath(sys.argv[1])
failed = []
checks = 0


def run(*words, code=0):
    done = subprocess.run([EXE, *map(str, words)], capture_output=True, text=True, encoding="utf-8")
    want(done.returncode == code, f"{' '.join(map(str, words))}: exit {done.returncode} instead of {code}: {done.stderr.strip()[:300]}")
    return done.stdout if code == 0 else done.stderr


def want(good, words):
    global checks
    checks += 1
    if not good:
        failed.append(words)
        print("FAIL", words)


def refused(film, *words, code=1, says=""):
    before = open(film, "rb").read()
    out = run(*words, code=code)
    want(open(film, "rb").read() == before, f"{words[1]} refused, but the file changed")
    want(says in out, f"{words[1]}: '{says}' is not in '{out.strip()}'")


home = os.getcwd()
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    os.chdir(folder)
    film = "film.json"
    run("new", film, "--place", "cafe", "--people", "yes", "--shots", "no")
    run("set", film, "Actor A", "--name", "Mia")
    run("set", film, "Actor B", "--name", "Leo")
    run("say", film, "Leo", "I sold your bicycle.", "--start", 0.5)
    run("say", film, "Mia", "You what?", "--start", 2.6)
    run("say", film, "Leo", "It was a very good price.", "--start", 4.1)
    run("say", film, "Mia", "It was not mine.", "--start", 6.6)

    refused(film, "camera", "list", film, says="no shots yet")
    said = run("camera", "cover", film, "--style", "comedy", "--aspect", "16:9")
    want(said.count("clip ") >= 1 and "frames)" in said, "cover prints its clips")
    for part in said.splitlines():
        if part.startswith("clip "):
            frames = int(part.rsplit("(", 1)[1].split()[0])
            want(124 <= frames <= 362 and (frames - 5) % 17 == 0, f"a clip of {frames} frames")
    scene = json.load(open(film, encoding="utf-8"))
    want(all(s["width"] / s["height"] > 1.7 for s in scene["shots"]), "wide pictures")
    first = open(film, "rb").read()
    count = len(scene["shots"])
    run("camera", "cover", film, "--style", "comedy", "--aspect", "16:9", "--replace", "yes")
    want(len(json.load(open(film, encoding="utf-8"))["shots"]) == count, "replaced, not added")

    words = run("camera", "list", film)
    want("Mia" in words and "mm" in words, "the list")
    table = list(csv.DictReader(io.StringIO(run("camera", "list", film, "--as", "table"))))
    want(len(table) == count and all(float(r["lens mm"]) > 5 for r in table), "the list as a table")
    rows = json.loads(run("camera", "list", film, "--as", "json"))["shots"]
    want(len(rows) == count and rows[0]["start"] == 0, "the list as JSON")
    board = run("camera", "list", film, "--as", "storyboard")
    want(board.count("  shot ") == count, "the list as a storyboard")
    run("camera", "plan", film, "floor.png")
    want(open("floor.png", "rb").read(8) == b"\x89PNG\r\n\x1a\n", "the plan is a picture")
    want(run("camera", "check", film).strip() != "", "check says something")
    # The lines of the list are a storyboard that gives the same cameras.
    text = 'film "Again"\npixels 256,144\nperson Mia --height 1.68\nperson Leo --height 1.8 --color "#c85020"\n\nscene "Cafe" --place cafe\n' \
           '  with Mia sit-on Chair\n  with Leo sit-on "Chair 2"\n' + board
    open("again.txt", "w", encoding="utf-8").write(text)
    run("storyboard", "again.txt", "again")
    made = json.load(open("again/storyboard.json", encoding="utf-8"))
    want(sum(len(c["shots"]) for c in made["clips"]) == count, "the storyboard has all shots")

    run("add", film, "camera", "Mine", "--at", "0,1.5,3", "--aim", "0,1,0")
    run("camera", "frame", film, "Mine", "close-up", "--on", "Mia", "--angle", 30)
    run("camera", "frame", film, "Mine", "medium-close", "--on", "Leo", "--past", "Mia", "--pixels", "256,144")
    run("camera", "frame", film, "Mine", "medium", "--on", "Mia,Leo")
    refused(film, "camera", "frame", film, "Mine", "enormous", "--on", "Mia", code=2, says="extreme-wide")
    refused(film, "camera", "frame", film, "Mine", "full", "--on", "Nobody", says="Nobody")
    said = run("camera", "lens", film, "Mine", "--mm", 35, "--format", "super-35", "--stop", 2.8, "--focus", "Mia")
    want("35 mm on super-35" in said and "sharp from" in said, "what a lens is like: " + said)
    refused(film, "camera", "lens", film, "Mine", "--stop", -3)
    said = run("camera", "rack", film, "Mine", "--from", "Mia", "--to", "Leo", "--start", 1, "--duration", 1)
    want("from " in said, "a focus pull")
    said = run("camera", "play", film, "Mine", "push-in", "--rig", "dolly", "--start", 0, "--duration", 1, "--by", 3)
    want("too fast" in said, "a dolly in a hurry: " + said)
    refused(film, "camera", "play", film, "Mine", "truck", "--rig", "tripod", "--start", 0, "--duration", 2, "--by", 1, says="tripod")
    refused(film, "camera", "frame", film, "Mine", "full", "--on", "Mia", says="keyframes")
    run("camera", "rig", film, "Mine", "handheld", "--seed", 4)
    name = run("camera", "reshape", film, rows[0]["name"], "--aspect", "9:16").splitlines()[0]
    again = json.load(open(film, encoding="utf-8"))
    shot = [s for s in again["shots"] if s["name"] == name][0]
    want(shot["height"] > shot["width"], "an upright version")
    want("tripod" in run("prompt", film, rows[0]["name"]), "the prompt says what the camera stands on")

    style = json.loads(run("camera", "styles", "thriller"))
    style["name"] = "mine"
    style["usual"] = 2.4
    json.dump(style, open("mine.json", "w"))
    run("camera", "cover", film, "--style", "mine.json", "--replace", "yes", "--who", "Mia,Leo", "--seed", 3)
    style["moves"] = 7
    json.dump(style, open("bad.json", "w"))
    refused(film, "camera", "cover", film, "--style", "bad.json", says="moves")
    refused(film, "camera", "cover", film, "--style", "no-such-style", says="calm-drama")
    refused(film, "camera", "cover", film, "--only", "backflip", says="backflip")
    refused(film, "camera", "cover", film, "--colour", "red", code=2, says="--colour")
    # shots for this scene: others stay, theirs go again, and a refusal touches nothing
    before = json.load(open(film, encoding="utf-8"))["shots"]
    said = run("camera", "takes", film, "--aspect", "16:9")
    after = json.load(open(film, encoding="utf-8"))["shots"]
    want(len(after) > len(before) and after[:len(before)] == before, "takes adds shots and leaves the others")
    want(all(abs(s["duration"] * s["fps"] - 124) < 1e-6 for s in after[len(before):]), "every take is one pass")
    want(said.count(" 124 frames") == len(after) - len(before), "takes prints its shots")
    want("taken out" in run("camera", "takes", film, "--out", "yes"), "takes --out")
    want(json.load(open(film, encoding="utf-8"))["shots"] == before, "takes --out leaves the others")
    refused(film, "camera", "takes", film, "--only", "backflip", code=2, says="shoulders")
    refused(film, "camera", "takes", film, "--length", 0.1, says="0.6")
    refused(film, "camera", "somersault", film, code=2)
    run("camera", code=2)
    want("COMMAND" in run("camera", "help"), "help")

    rate = 22050
    sound = bytearray()
    for i in range(rate * 12):
        since = max(0.0, i / rate - 0.25)
        ago = since % 0.5
        loud = math.exp(-20 * ago) * math.sin(2 * math.pi * 90 * ago) if i / rate >= 0.25 else 0.0
        sound += struct.pack("<h", int(24000 * loud))
    with wave.open("song.wav", "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(bytes(sound))
    want(abs(float(run("camera", "beats", "song.wav").split()[0]) - 120) < 1, "120 beats a minute")
    said = run("camera", "cover", film, "--style", "music-video", "--song", "song.wav", "--seconds", 8, "--replace", "yes")
    want("120" in said, "cut to a song")
    starts = [s["start"] for s in json.load(open(film, encoding="utf-8"))["shots"] if s["start"] > 0.1 and s["name"] != name]
    near = [t for t in starts if abs((t - 0.25) / 0.5 - round((t - 0.25) / 0.5)) < 0.16]
    want(len(near) >= len(starts) * 0.7, f"most cuts are on beats: {len(near)} of {len(starts)}")
    ffmpeg = os.environ.get("AIR_FFMPEG", "")
    if ffmpeg:
        subprocess.run([ffmpeg, "-loglevel", "error", "-i", "song.wav", "song.mp3"], check=True)
        want(abs(float(run("camera", "beats", "song.mp3").split()[0]) - 120) < 1, "120 beats a minute in an MP3")
    refused(film, "camera", "cover", film, "--song", "nothing.wav", says="no such sound file")
    os.chdir(home)

print(f"{checks - len(failed)} of {checks} checks passed")
sys.exit(1 if failed else 0)
