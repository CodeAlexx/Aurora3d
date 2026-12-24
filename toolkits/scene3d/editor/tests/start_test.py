"""The program a person starts: it says plainly what is missing, and opens the window with nothing but Windows on the path.

  python start_test.py FOLDER NAME [--window]     FOLDER holds NAME.exe, NAME-window.exe and their libraries

Without --window only the refusals are tried. With it the real window opens on a second desktop that is never shown, the way
a double click in the file manager would start it (no console, no prepared environment), and is closed again; needs the GPU.
"""
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes as wt

folder, name = os.path.abspath(sys.argv[1]), sys.argv[2]
WINDOWS = os.environ["SystemRoot"]
bare = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LOCALAPPDATA", "APPDATA", "USERPROFILE", "SYSTEMDRIVE", "COMPUTERNAME", "USERNAME",
                                                            "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE")}
bare["PATH"] = WINDOWS + "\\system32;" + WINDOWS
wrong = 0


def check(good, words):
    global wrong
    wrong += 0 if good else 1
    print("ok   " if good else "WRONG", words, flush=True)


def refused(where, env, *words):
    done = subprocess.run([os.path.join(where, name + ".exe")], env=dict(env, SCENE_DIRECTOR_QUIET="1"), capture_output=True, text=True, timeout=60)
    said = done.stderr
    check(done.returncode == 1 and all(w in said for w in words), "says: " + said.strip().replace("\n", " ")[:230])


with tempfile.TemporaryDirectory() as empty:
    shutil.copy(os.path.join(folder, name + ".exe"), empty)
    refused(empty, bare, name + "-window.exe")
    open(os.path.join(empty, name + "-window.exe"), "wb").close()
    refused(empty, bare, "air_gpu_intel.dll")
    open(os.path.join(empty, "air_gpu_intel.dll"), "wb").close()
    nowhere = {k: v for k, v in bare.items() if not k.upper().startswith("PROGRAMFILES")}
    refused(empty, nowhere, "sycl9.dll", "oneAPI", "Install")

if "--window" in sys.argv:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.CreateDesktopW.restype = wt.HANDLE
    user32.CreateDesktopW.argtypes = [wt.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, wt.DWORD, ctypes.c_void_p]
    user32.SetThreadDesktop.argtypes = [wt.HANDLE]
    desk = user32.CreateDesktopW("scene-start-test", None, None, 0, 0x10000000, None)
    assert desk and user32.SetThreadDesktop(desk), "no desktop of its own; nothing was started"
    info = subprocess.STARTUPINFO()
    info.lpDesktop = "WinSta0\\scene-start-test"

    class Info(ctypes.Structure):
        _fields_ = [("process", wt.HANDLE), ("thread", wt.HANDLE), ("pid", wt.DWORD), ("tid", wt.DWORD)]

    class Start(ctypes.Structure):
        _fields_ = [("cb", wt.DWORD), ("r1", wt.LPWSTR), ("desktop", wt.LPWSTR), ("title", wt.LPWSTR)] + [("n%d" % i, wt.DWORD) for i in range(7)] + [("flags", wt.DWORD), ("show", wt.WORD), ("cb2", wt.WORD),
                    ("r2", ctypes.c_void_p), ("i", wt.HANDLE), ("o", wt.HANDLE), ("e", wt.HANDLE)]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    home = tempfile.mkdtemp()
    env = dict(bare, AIR_SCENE_DIRECTOR_HOME=home)
    block = ctypes.create_unicode_buffer("".join("%s=%s\0" % kv for kv in sorted(env.items(), key=lambda kv: kv[0].upper())) + "\0")
    start, got = Start(), Info()
    start.cb, start.desktop = ctypes.sizeof(start), "WinSta0\\scene-start-test"
    exe = os.path.join(folder, name + ".exe")
    began = time.time()
    assert kernel32.CreateProcessW(exe, ctypes.create_unicode_buffer('"%s"' % exe), None, None, False, 0x400, block, folder, ctypes.byref(start), ctypes.byref(got)), "it did not start"
    seen = []
    kind = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def each(hwnd, _):
        text = ctypes.create_unicode_buffer(100)
        user32.GetWindowTextW(wt.HWND(hwnd), text, 100)
        if text.value and user32.IsWindowVisible(wt.HWND(hwnd)):
            seen.append((hwnd, text.value))
        return True

    while time.time() - began < 60 and not seen:
        user32.EnumDesktopWindows(wt.HANDLE(desk), kind(each), 0)
        time.sleep(0.1)
    check(bool(seen) and "Aurora 3D" in seen[0][1], "the window opens by itself after %.1f s: %s" % (time.time() - began, [t for _, t in seen]))
    time.sleep(3)
    for hwnd, _ in seen:
        user32.PostMessageW(wt.HWND(hwnd), 0x10, 0, 0)
    kernel32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
    ended = kernel32.WaitForSingleObject(got.process, 20000) == 0
    code = wt.DWORD()
    kernel32.GetExitCodeProcess(wt.HANDLE(got.process), ctypes.byref(code))
    check(ended and code.value == 0, "and closing it ends both programs, code %#x" % code.value)
    if not ended:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(got.pid)], capture_output=True)
    shutil.rmtree(home, ignore_errors=True)
sys.exit(wrong)
