"""scene3d sound, as somebody types it: every command, what it prints, what it refuses without touching the file, the files it writes, and the
mix inside a clip. Only the standard library is needed.

    python commands_test.py SCENE3D_EXE [CLIP_WITH_SOUND]

AIR_FFMPEG and AIR_FFPROBE name the two programs clips need.
"""
import hashlib
import json
import math
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import wave

EXE = os.path.abspath(sys.argv[1])
CLIP = sys.argv[2] if len(sys.argv) > 2 else None
FFMPEG = os.environ.get("AIR_FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("AIR_FFPROBE", "ffprobe")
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
    want(open(film, "rb").read() == before, f"{' '.join(map(str, words))[:80]} refused, but the file changed")
    want(says in out, f"{' '.join(map(str, words))[:80]}: '{says}' is not in '{out.strip()[:300]}'")


def write_wav(name, samples, rate=48000, channels=1):
    with wave.open(name, "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(b"".join(struct.pack("<h", max(-32768, min(32767, round(v * 32768)))) for v in samples))


def read_wav(name):
    with wave.open(name, "rb") as f:
        raw = f.readframes(f.getnframes())
        size = f.getsampwidth()
        values = [int.from_bytes(raw[i:i + size], "little", signed=True) / (1 << (8 * size - 1)) for i in range(0, len(raw), size)]
        return f.getframerate(), f.getnchannels(), values


def click(name):
    write_wav(name, [0.5, 0, 0, 0])


def where(values):
    """The moments at which a pair is not silent."""
    return [i // 2 for i in range(0, len(values), 2) if abs(values[i]) > 1e-4 or abs(values[i + 1]) > 1e-4]


def begins(values):
    """Where every click begins. One that is not on a whole sample is a few samples wide, around its own moment."""
    out = []
    for i in where(values):
        if not out or i > out[-1][-1] + 40:
            out.append([])
        out[-1].append(i)
    return [sum(i * abs(values[2 * i]) for i in group) / sum(abs(values[2 * i]) for i in group) for group in out]


def ffmpeg(*words):
    subprocess.run([FFMPEG, "-v", "error", "-nostdin", "-y", *map(str, words)], check=True)


def packets(name, kind):
    done = subprocess.run([FFPROBE, "-v", "error", "-select_streams", kind, "-show_entries", "packet=pts,size,data_hash", "-show_data_hash", "md5", "-of", "csv=p=0", name],
                          capture_output=True, text=True, check=True)
    return done.stdout


home = os.getcwd()
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    os.chdir(folder)
    want("scene3d sound COMMAND" in run("sound", "help"), "help")
    want("sound COMMAND FILE" in run("help"), "the tool's own help names it")
    run("sound", code=2)
    run("sound", "sing", "x.json", code=2)

    # A quiet scene: one person who walks, a door, a radio, a ball that falls.
    film = "film.json"
    run("new", film)
    run("add", film, "box", "Ground", "--size", "30,0.1,30", "--at", "0,-0.05,0")
    run("note", film, "Ground", "ground", "the gravel")
    run("add", film, "actor", "Ana", "--height", 1.7, "--at", "-2,0,-4", "--yaw", 90)
    run("add", film, "walk", "Ana", "--start", 0.5, "--duration", 3, "--path", "2,-4")
    run("add", film, "box", "Radio", "--size", "0.3,0.2,0.1", "--at", "0,1.5,-1")
    run("add", film, "door", "Door", "--at", "3,0,-3")
    run("open", film, "Door", "door", "--to", 1, "--start", 0.4, "--duration", 0.5)
    run("open", film, "Door", "door", "--from", 1, "--to", 0, "--start", 2, "--duration", 0.5)
    run("add", film, "sphere", "Ball", "--size", "0.2,0.2,0.2", "--at", "-3,2.1,-3")
    run("add", film, "camera", "Ear", "--at", "0,1.5,0", "--aim", "0,1.5,-1")
    run("add", film, "camera", "Other", "--at", "0,1.5,3", "--aim", "0,1.5,-1")
    run("add", film, "shot", "One", "--camera", "Ear", "--start", 0)
    run("set", film, "One", "--fps", 24, "--frames", 48)
    run("add", film, "shot", "Two", "--camera", "Other", "--start", 2)
    run("set", film, "Two", "--fps", 24, "--frames", 24)

    # Pictures do not know of sounds: the same bytes before and after.
    run("look", film, "before.png", "--shots", "One", "--count", 3)
    want("no sounds yet" in run("sound", "list", film), "an empty list")
    click("click.wav")
    # The air dulls a click a little and so makes it longer; here single samples are looked for.
    run("sound", "level", film, "--air", "no")
    said = run("sound", "add", film, "click.wav", "--on", "Radio", "--start", 1.25, "--name", "Beep")
    beep = re.search(r"sound (\d+)", said).group(1)
    run("look", film, "after.png", "--shots", "One", "--count", 3)
    want(open("before.png", "rb").read() == open("after.png", "rb").read(), "a sound changes no picture")
    kept = os.listdir("scene3d-assets")
    want(len(kept) == 2 and {k.split(".")[1] for k in kept} == {"wav", "sound"}, f"one sound and its notes beside the scene, not {kept}")
    name = [k for k in kept if k.endswith(".wav")][0]
    want(hashlib.sha256(open(os.path.join("scene3d-assets", name), "rb").read()).hexdigest()[:32] == name[:32], "its name is its content")
    said = run("sound", "add", film, "click.wav", "--on", "Radio", "--start", 1.5)
    want(len(os.listdir("scene3d-assets")) == 2, "the same sound is kept once")
    run("sound", "remove", film, re.search(r"sound (\d+)", said).group(1))
    want("Beep  on Radio  from 1.250" in run("sound", "list", film), "the list")

    # The mix: as long as the pictures, the click on its sample, a metre away in the middle.
    said = run("sound", "mix", film, "one.wav", "--shots", "One")
    rate, channels, values = read_wav("one.wav")
    want((rate, channels, len(values)) == (48000, 2, 2 * 96000), f"48 pictures are 96000 samples, got {len(values) // 2}")
    want(where(values) == [60000], f"the click is at {where(values)[:5]}, not at 60000")
    want(abs(values[120000] - 0.5 * math.sqrt(0.5)) < 0.0005, f"its level is {values[120000]}")
    first = open("one.wav", "rb").read()
    refused(film, "sound", "mix", film, "one.wav", "--shots", "One", says="already")
    run("sound", "mix", film, "one.wav", "--shots", "One", "--replace", "yes")
    want(open("one.wav", "rb").read() == first, "twice the same bytes")
    for bits, size in ((24, 6), (32, 8)):
        run("sound", "mix", film, f"b{bits}.wav", "--shots", "One", "--bits", bits)
        want(os.path.getsize(f"b{bits}.wav") == 44 + 96000 * size, f"{bits} bits")
    raw = open("b32.wav", "rb").read()
    want(struct.unpack_from("<H", raw, 20)[0] == 3 and abs(struct.unpack_from("<f", raw, 44 + 8 * 60000)[0] - 0.35355) < 1e-4, "floating point")
    run("sound", "mix", film, "r44.wav", "--shots", "One", "--rate", 44100)
    rate, channels, values = read_wav("r44.wav")
    want(rate == 44100 and len(values) == 2 * 88200, "another rate")
    # Both shots: the second begins at the scene's second 2; the camera hears the click of 1.25 only in the first.
    run("sound", "mix", film, "both.wav")
    want(len(read_wav("both.wav")[2]) == 2 * 144000, "all shots together")
    run("sound", "mix", film, "free.wav", "--camera", "Ear", "--start", 1, "--duration", 0.5)
    want(where(read_wav("free.wav")[2]) == [12000], "a stretch without a shot")

    # Changing, giving, taking away.
    run("sound", "set", film, beep, "--loudness", -20, "--start", 0.5)
    run("sound", "mix", film, "soft.wav", "--shots", "One")
    values = read_wav("soft.wav")[2]
    want(where(values) == [24000] and abs(values[48000] - 0.05 * math.sqrt(0.5)) < 0.0002, "softer and earlier")
    run("sound", "set", film, beep, "--off", "yes")
    said = run("sound", "mix", film, "off.wav", "--shots", "One")
    want("silent" in said and not where(read_wav("off.wav")[2]), "off is silent, and it says so")
    run("sound", "set", film, beep, "--off", "no")
    run("sound", "give", film, beep, "Ana")
    want("Beep  on Ana" in run("sound", "list", film), "given to a person")
    run("sound", "give", film, f"Ana.{beep}", "scene")
    want("Beep  on scene" in run("sound", "list", film), "and to the scene")
    run("sound", "remove", film, beep)
    want("no sounds yet" in run("sound", "list", film), "taken away")

    # Refusals leave the scene alone.
    write_wav("empty.wav", [])
    open("words.wav", "w").write("this is no sound")
    refused(film, "sound", "add", film, "nothing.wav", says="no such file")
    refused(film, "sound", "add", film, "words.wav")
    refused(film, "sound", "add", film, "empty.wav")
    refused(film, "sound", "add", film, "click.wav", "--on", "Nobody")
    refused(film, "sound", "add", film, "click.wav", "--loudness", "nan", code=2)
    refused(film, "sound", "add", film, "click.wav", "--loudness", "loud", code=2)
    refused(film, "sound", "add", film, "click.wav", "--start", -1)
    refused(film, "sound", "add", film, "click.wav", "--from", 5, says="behind the end")
    refused(film, "sound", "add", film, "click.wav", "--when", "never")
    refused(film, "sound", "add", film, "click.wav", "--when", "engine")
    refused(film, "sound", "add", film, "click.wav", "--on", "Ana", "--when", "engine")
    refused(film, "sound", "add", film, "click.wav", "--on", "Radio", "--when", "step")
    refused(film, "sound", "add", film, "click.wav", "--louder", 3, code=2, says="means nothing here")
    refused(film, "sound", "add", film, "click.wav", "--on", "Radio", "--at", "1,2,3")
    refused(film, "sound", "set", film, 99999, "--start", 1)
    refused(film, "sound", "remove", film, "Radio", code=2)
    refused(film, "sound", "echo", film, "Radio", 1)
    refused(film, "sound", "wall", film, "Radio", -4)
    refused(film, "sound", "level", film, "--echo", 200)
    refused(film, "sound", "mix", film, "x.wav", "--shots", "Three")
    refused(film, "sound", "mix", film, "x.wav", "--shots", "Ear", says="no shot")
    refused(film, "sound", "mix", film, "x.wav", "--rate", 12345)
    refused(film, "sound", "mix", film, "x.wav", "--bits", 12)
    refused(film, "sound", "mix", film, "x.wav", "--camera", "Ear", "--start", 0, "--duration", 80000, says="4 gigabytes")
    want(not [n for n in os.listdir(".") if ".part" in n or n == "x.wav"], "nothing half done is left")

    # What is heard. The ball falls 2 metres: sqrt(2 * 2 / 9.81) = 0.6386 seconds.
    heard = run("sound", "heard", film, "--start", 0, "--duration", 5)
    steps = [float(l.split()[0]) for l in heard.splitlines() if "  step  " in l]
    want(len(steps) >= 6 and all("the gravel" in l for l in heard.splitlines() if "  step  " in l), f"steps on gravel: {len(steps)}")
    door = [float(l.split()[0]) for l in heard.splitlines() if "  opens  Door" in l or "  shuts  Door" in l]
    want(len(door) == 2 and 0.4 < door[0] < 0.5 and 2.4 < door[1] < 2.5, f"the door: {door}")
    words = run("sound", "words", film, "One")
    want("the steps of Ana on the gravel" in words and "the door of Door opens" in words, f"in words: {words.strip()}")
    run("sim", "body", film, "Ball", "--bounce", 0.4)
    run("sim", "world", film, "--length", 3)
    said = run("sound", "heard", film)
    want("sim bake" in said, "it says what is missing before the bake")
    run("sim", "bake", film)
    blows = [float(l.split()[0]) for l in run("sound", "heard", film).splitlines() if "  lands  Ball" in l]
    want(len(blows) >= 2 and abs(blows[0] - math.sqrt(4 / 9.81)) < 0.004, f"the ball lands at {blows[:3]}, not at 0.6386")

    # Sounds that follow all this are on those very samples.
    run("sound", "add", film, "click.wav", "--when", "step", "--name", "Any step")
    run("sound", "level", film, "--echo", "no")
    run("sound", "mix", film, "steps.wav", "--camera", "Ear", "--start", 0, "--duration", 4)
    got = begins(read_wav("steps.wav")[2])
    want(len(got) == len(steps) and all(abs(g / 48000 - s) < 0.0001 for g, s in zip(got, steps)), f"clicks at {[round(g / 48000, 4) for g in got]}, steps at {steps}")
    run("sound", "add", film, "click.wav", "--on", "Ana", "--when", "step", "--only", "snow|ice")
    run("sound", "mix", film, "steps.wav", "--camera", "Ear", "--start", 0, "--duration", 4, "--replace", "yes")
    want(begins(read_wav("steps.wav")[2]) == got, "steps on snow are not on gravel")
    for line in run("sound", "list", film).splitlines():
        run("sound", "remove", film, line.split()[0])
    run("sound", "add", film, "click.wav", "--on", "Ball", "--when", "lands")
    run("sound", "mix", film, "ball.wav", "--camera", "Ear", "--start", 0, "--duration", 2)
    got = begins(read_wav("ball.wav")[2])
    want(got and abs(got[0] / 48000 - blows[0]) < 0.0001, "the blow is on its sample")
    # The walk is changed, and the sound with it: nothing has to be placed again.
    run("sound", "remove", film, run("sound", "list", film).split()[0])

    # Saved elsewhere, copied away, damaged.
    run("sound", "add", film, "click.wav", "--on", "Radio", "--start", 0.1, "--name", "Kept")
    sound = os.path.join("scene3d-assets", name)
    good = open(sound, "rb").read()
    open(sound, "wb").write(good[:-1] + bytes([good[-1] ^ 1]))
    want("changed or damaged" in run("check", film) and "changed or damaged" in run("sound", "list", film), "a damaged sound is told by check and by list")
    refused(film, "sound", "mix", film, "damaged.wav", "--shots", "One", says="The sound Kept of Radio has been changed or damaged")
    want(not os.path.exists("damaged.wav"), "no mix without its sound")
    said = run("sound", "mix", film, "damaged.wav", "--shots", "One", "--anyway", "yes")
    want("changed or damaged" in said and not where(read_wav("damaged.wav")[2]), "asked for, it is mixed without, and told")
    # The scene was moved and its folder was not: the file is under another name.
    os.rename(sound, "away.wav")
    want("The sound Kept of Radio cannot be read" in run("check", film) and "cannot be read" in run("sound", "list", film), "a missing sound is told by check and by list")
    refused(film, "sound", "mix", film, "gone.wav", "--shots", "One", says="Move that folder along")
    want(not os.path.exists("gone.wav"), "no silent file that looks like a mix")
    kept_id = run("sound", "list", film).split()[0]
    run("sound", "set", film, kept_id, "--off", "yes")
    want("cannot be read" not in run("check", film), "one that is switched off is not missed")
    run("sound", "set", film, kept_id, "--off", "no")
    run("sound", "add", film, "click.wav", "--start", 0.2)
    want(open(sound, "rb").read() == good, "bringing it in again makes it good")
    want("sound" not in run("check", film).lower(), "and check has nothing against it any more")

    # Bad numbers inside a floating-point file.
    head = b"RIFF" + struct.pack("<I", 36 + 16) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 1, 48000, 192000, 4, 32) + b"data" + struct.pack("<I", 16)
    open("odd.wav", "wb").write(head + struct.pack("<4f", 0.5, math.nan, math.inf, 0.25))
    want("2 of its samples were no numbers" in run("sound", "add", film, "odd.wav", "--name", "Odd"), "samples that are no numbers")

    # Damaged files of every sort end in a sentence, not in a crash.
    dice = random.Random(7)
    base = open("one.wav", "rb").read()[:4000]
    for n in range(60):
        raw = bytearray(base)
        for _ in range(dice.randrange(1, 12)):
            raw[dice.randrange(0, 64 if n % 2 else len(raw))] = dice.randrange(256)
        open("bad.wav", "wb").write(bytes(raw[:dice.randrange(0, len(raw))]))
        done = subprocess.run([EXE, "sound", "find", "bad.wav"], capture_output=True, text=True)
        want(done.returncode in (0, 1) and "panic" not in done.stderr, f"damaged file {n}: {done.returncode} {done.stderr[:200]}")

    # Out of a clip and into one. The clip: 48 pictures with a tone of 440 hertz that is loud for a moment at 0.5 seconds.
    film2 = "road.json"
    run("new", film2)
    run("add", film2, "car", "Car", "--at", "-20,0,-8", "--yaw", 90)
    run("drive", film2, "Car", "--by", 30, "--start", 0.5, "--duration", 3)
    run("add", film2, "camera", "Ear", "--at", "0,1.5,0", "--aim", "0,1.5,-8")
    run("add", film2, "shot", "Pass", "--camera", "Ear", "--start", 0)
    run("set", film2, "Pass", "--fps", 24, "--frames", 48)
    ffmpeg("-f", "lavfi", "-i", "testsrc=size=128x72:rate=24:duration=2", "-pix_fmt", "yuv420p", "-c:v", "libx264", "silent.mp4")
    source = CLIP
    if not source:
        ffmpeg("-f", "lavfi", "-i", "aevalsrc=0.2*sin(2*PI*110*t)+0.1*sin(2*PI*220*t):s=32000:d=3:c=stereo", "-c:a", "aac", "tone.m4a")
        source = "tone.m4a"
    want("samples a second" in run("sound", "find", source), "what is in a clip")
    said = run("sound", "take", source, "engine.wav", "--from", 1.3, "--to", 2.9, "--loop", "yes", "--model", "a model", "--seed", 42, "--prompt", "an engine")
    want("percent alike" in said, "a loop")
    notes = json.load(open("engine.sound", encoding="utf-8"))
    want(notes["model"] == "a model" and notes["seed"] == "42" and notes["prompt"] == "an engine" and abs(notes["first"] - 1.3) < 0.001 and notes["joined"] == 0.1, f"where it is from: {notes}")
    want(notes["source"].endswith(os.path.basename(source)) and ":" not in notes["source"], f"its clip by folder and name: {notes['source']}")
    run("sound", "take", source, "high.wav", "--from", 1.3, "--to", 2, "--peak", -6)
    raw = open("high.wav", "rb").read()
    top = max(abs(v) for v in struct.unpack(f"<{(len(raw) - 44) // 4}f", raw[44:]))
    want(abs(top - 10 ** -0.3) < 0.0001, f"its highest sample is {top}")
    run("sound", "take", source, "engine.wav", "--from", 0, "--to", 1, code=1)
    run("sound", "take", source, "x.wav", "--from", 2, "--to", 1, code=1)
    run("sound", "take", source, "x.wav", "--from", 1, code=2)
    run("sound", "add", film2, "engine.wav", "--on", "Car", "--when", "engine", "--made-at", 12)
    want("made by a model" in run("sound", "list", film2), "the scene still knows what made it")
    said = run("sound", "clip", film2, "silent.mp4", "loud.mp4", "--shots", "Pass")
    want("2.0000 seconds, 96000 samples" in said, "the mix of a clip")
    want(packets("silent.mp4", "v") == packets("loud.mp4", "v") and packets("silent.mp4", "a") == "", "not one byte of the pictures has changed")
    want(subprocess.run([FFMPEG, "-v", "error", "-i", "loud.mp4", "-f", "null", "-"], capture_output=True).stderr == b"", "it plays")
    refused(film2, "sound", "clip", film2, "loud.mp4", "again.mp4", "--shots", "Pass", says="sound of its own")
    run("sound", "clip", film2, "loud.mp4", "again.mp4", "--shots", "Pass", "--instead", "yes")
    refused(film2, "sound", "clip", film2, "silent.mp4", "loud.mp4", "--shots", "Pass", says="already")
    refused(film2, "sound", "clip", film2, "silent.mp4", "x.mp4", code=2, says="--shots")
    run("set", film2, "Pass", "--frames", 50)
    refused(film2, "sound", "clip", film2, "silent.mp4", "x.mp4", "--shots", "Pass", says="48 pictures and the shots have 50")
    run("set", film2, "Pass", "--frames", 48)

    # In step with the pictures after the way through a file and back: clicks at pictures 6 and 30.
    run("new", "step.json")
    run("add", "step.json", "camera", "Ear", "--at", "0,1,0", "--aim", "0,1,-1")
    run("add", "step.json", "shot", "S", "--camera", "Ear", "--start", 0)
    run("set", "step.json", "S", "--fps", 24, "--frames", 48)
    write_wav("knock.wav", [0.8 * math.exp(-i / 200) * math.sin(i * 0.4) for i in range(2400)])
    run("sound", "add", "step.json", "knock.wav", "--start", 0.25)
    run("sound", "add", "step.json", "knock.wav", "--start", 1.25)
    run("sound", "mix", "step.json", "step.wav", "--shots", "S")
    run("sound", "clip", "step.json", "silent.mp4", "step.mp4", "--shots", "S")
    ffmpeg("-i", "step.mp4", "-map", "0:a:0", "-c:a", "pcm_s16le", "back.wav")
    a, b = read_wav("step.wav")[2][::2], read_wav("back.wav")[2][::2]
    want(abs(len(b) - 96000) <= 1024, f"{len(b)} samples in the clip")
    for at in (12000, 60000):
        piece = a[at:at + 600]
        best = max(range(-300, 301), key=lambda d: sum(x * y for x, y in zip(piece, b[at + d:at + d + 600])))
        want(best == 0, f"the knock at sample {at} is {best} samples off in the clip")
    os.chdir(home)
print(f"{checks - len(failed)} of {checks} checks passed")
sys.exit(1 if failed else 0)
