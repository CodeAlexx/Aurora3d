"""The player beside the window (player.ai), with silence, so nobody hears the test. A loudspeaker has to be there.

    python player_test.py FOLDER       where scene-director-sound and air-pcm-output lie
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import wave

HOME = os.path.abspath(sys.argv[1])
NAME = "scene-director-sound.exe" if os.name == "nt" else "scene-director-sound"
LIBRARY = "air-pcm-output.dll" if os.name == "nt" else "air-pcm-output.so"
failed = []
checks = 0


def want(good, words):
    global checks
    checks += 1
    if not good:
        failed.append(words)
        print("FAIL", words)


def quiet(name, seconds):
    with wave.open(name, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(48000)
        f.writeframes(bytes(4 * round(48000 * seconds)))


def start(file, begin="0", again="0", home=HOME, env=None):
    if os.path.exists("clock"):
        os.remove("clock")
    return subprocess.Popen([os.path.join(home, NAME), file, begin, again, "clock"], stdin=subprocess.PIPE, env={**os.environ, **(env or {})})


def first(process, most=15):
    since = time.time()
    while time.time() - since < most:
        if os.path.exists("clock"):
            time.sleep(0.01)
            return open("clock").read(), time.time() - since
        if process.poll() is not None and not os.path.exists("clock"):
            break
        time.sleep(0.002)
    return "", time.time() - since


def there(pid):
    if os.name != "nt":
        return os.path.exists(f"/proc/{pid}")
    return str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    os.chdir(folder)
    quiet("two.wav", 2)
    p = start("two.wav")
    said, delay = first(p)
    want(said == "go", f"it says when it is heard: {said!r}")
    print(f"  heard after {delay:.3f} seconds")
    since = time.time()
    p.wait(10)
    want(p.returncode == 0 and 1.5 < time.time() - since < 2.6, f"it ends with its sound, after {time.time() - since:.2f} seconds")
    p = start("two.wav", "1.5")
    first(p)
    since = time.time()
    p.wait(10)
    want(time.time() - since < 1.0, "from the middle")

    # Round and round until its input is closed; then it is gone within a tenth of a second.
    worst = 0
    for _ in range(5):
        p = start("two.wav", "0", "1")
        first(p)
        time.sleep(0.3)
        since = time.time()
        p.stdin.close()
        p.wait(5)
        worst = max(worst, time.time() - since)
    print(f"  silent at most {worst:.3f} seconds after Stop")
    want(worst < 0.1, f"Stop takes {worst:.3f} seconds")
    p = start("two.wav", "0", "1")
    first(p)
    time.sleep(2.6)
    want(p.poll() is None, "it goes round")
    p.stdin.close()
    p.wait(5)

    # Whoever started it is killed: it does not stay.
    code = f"import subprocess,sys,time; p=subprocess.Popen([{os.path.join(HOME, NAME)!r},'two.wav','0','1','clock'],stdin=subprocess.PIPE); print(p.pid,flush=True); time.sleep(60)"
    os.remove("clock") if os.path.exists("clock") else None
    parent = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    pid = int(parent.stdout.readline())
    first(parent)
    want(there(pid), "it plays")
    parent.kill()
    parent.wait()
    time.sleep(0.5)
    want(not there(pid), "it is gone when its window is")

    # What goes wrong is said in words.
    p = start("nothing.wav")
    said, _ = first(p)
    want(p.wait(5) == 1 and said.startswith("problem there is no such file"), said)
    open("words.wav", "w").write("this is no sound")
    p = start("words.wav")
    said, _ = first(p)
    want(p.wait(20) == 1 and said.startswith("problem "), said)
    p = start("two.wav", env={"AIR_PCM_OUTPUT_DEVICE": "a loudspeaker nobody has"})
    said, _ = first(p)
    want(p.wait(5) == 1 and said == "problem no loudspeakers were found", said)
    os.mkdir("bare")
    shutil.copy(os.path.join(HOME, NAME), "bare")
    p = start("two.wav", home=os.path.abspath("bare"))
    said, _ = first(p)
    want(p.wait(5) == 1 and "missing beside the program" in said, said)
    want(LIBRARY not in os.listdir("bare"), "no library there")

    if os.name == "nt":
        # A program for windows: no console can appear.
        raw = open(os.path.join(HOME, NAME), "rb").read(4096)
        at = int.from_bytes(raw[60:64], "little")
        want(int.from_bytes(raw[at + 92:at + 94], "little") == 2, "it is a program without a console")
    os.chdir(HOME)
print(f"{checks - len(failed)} of {checks} checks passed")
sys.exit(1 if failed else 0)
