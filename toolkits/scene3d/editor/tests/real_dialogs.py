"""The real window's file dialogs, clipboard and Ctrl/Shift keys, on a desktop of its own.

  python real_dialogs.py EXE OUT_DIR SCENE

The program and its dialogs open on a second, never shown desktop, so nothing can be seen on the screen or take the focus.
The clipboard is one for all desktops: everything in it is read first, put back within seconds and compared. If it holds
something that cannot be put back exactly, or somebody copies in the meantime, the clipboard part is left out or left alone.
SCENE is what end_to_end.txt
saves. The program is driven by messages to its own windows only.
"""
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
from ctypes import wintypes as wt

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
for name, res, args in (
    ("CreateDesktopW", wt.HANDLE, [wt.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, wt.DWORD, ctypes.c_void_p]),
    ("SetThreadDesktop", wt.BOOL, [wt.HANDLE]),
    ("SendMessageW", ctypes.c_ssize_t, [wt.HWND, wt.UINT, wt.WPARAM, ctypes.c_void_p]),
    ("GetDlgItem", wt.HWND, [wt.HWND, ctypes.c_int]),
    ("GetWindow", wt.HWND, [wt.HWND, wt.UINT]),
    ("GetClipboardData", wt.HANDLE, [wt.UINT]),
    ("SetClipboardData", wt.HANDLE, [wt.UINT, wt.HANDLE]),
    ("OpenClipboard", wt.BOOL, [wt.HWND]),
):
    f = getattr(user32, name)
    f.restype, f.argtypes = res, args
kernel32.GlobalAlloc.restype = wt.HGLOBAL
kernel32.GlobalAlloc.argtypes = [wt.UINT, ctypes.c_size_t]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [wt.HGLOBAL]
kernel32.GlobalUnlock.argtypes = [wt.HGLOBAL]
kernel32.GlobalSize.restype = ctypes.c_size_t
kernel32.GlobalSize.argtypes = [wt.HGLOBAL]

desk = user32.CreateDesktopW("scene-test", None, None, 0, 0x10000000, None)
assert desk and user32.SetThreadDesktop(desk), "no desktop of its own (%d); nothing was started" % ctypes.get_last_error()
DESKTOP = "WinSta0\\scene-test"

import real_window as real  # after the desktop, because its calls belong to this thread's desktop

VK = {"ctrl": 0x11, "shift": 0x10}


def windows_of(pid):
    out = []
    kind = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def each(hwnd, _):
        owner = wt.DWORD()
        user32.GetWindowThreadProcessId(wt.HWND(hwnd), ctypes.byref(owner))
        if owner.value == pid:
            name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(wt.HWND(hwnd), name, 64)
            out.append((hwnd, name.value))
        return True

    user32.EnumWindows(kind(each), 0)
    return out


def dialog(pid, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        for hwnd, name in windows_of(pid):
            if name == "#32770" and user32.IsWindowVisible(wt.HWND(hwnd)):
                time.sleep(1.0)
                return hwnd
        time.sleep(0.05)
    return None


def edit_of(hwnd):
    """The box for the file name: 1148 when opening, 1001 when saving."""
    out = []
    kind = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def each(child, _):
        name = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(wt.HWND(child), name, 64)
        if name.value == "Edit" and user32.GetDlgCtrlID(wt.HWND(child)) in (1148, 1001) and user32.IsWindowVisible(wt.HWND(child)):
            out.append(child)
        return True

    user32.EnumChildWindows(wt.HWND(hwnd), kind(each), 0)
    return out


def answer(pid, path, picture):
    box = dialog(pid)
    assert box, "no dialog came"
    if picture:  # only of a dialog that shows the test's own folder
        real.save(box, picture)
    title = ctypes.create_unicode_buffer(128)
    user32.GetWindowTextW(wt.HWND(box), title, 128)
    if path is None:
        user32.PostMessageW(wt.HWND(box), 0x111, 2, 0)
    else:
        edits = edit_of(box)
        assert edits, "no box for the file name"
        user32.SendMessageW(edits[-1], 0xB1, 0, -1)  # everything in it chosen, then typed over
        for letter in path:
            user32.SendMessageW(edits[-1], 0x102, ord(letter), None)
        time.sleep(0.3)
        user32.PostMessageW(wt.HWND(user32.GetDlgItem(box, 1)), 0xF5, 0, 0)  # press its button
    end = time.time() + 15
    while time.time() < end and user32.IsWindow(wt.HWND(box)):
        time.sleep(0.05)
    if user32.IsWindow(wt.HWND(box)):
        words = ctypes.create_unicode_buffer(300)
        for hwnd in [h for h, name in windows_of(pid) if name == "#32770"] + edit_of(box):
            user32.SendMessageW(hwnd, 0xD, 300, words)
            print("     still there:", hwnd, repr(words.value), user32.GetDlgCtrlID(wt.HWND(hwnd)))
        raise AssertionError("the dialog did not close")
    return title.value


class Held:
    """Keys that are down for the program's own input queue."""

    def __init__(self, hwnd, *names):
        self.names, self.thread = names, user32.GetWindowThreadProcessId(wt.HWND(hwnd), None)

    def __enter__(self):
        assert user32.AttachThreadInput(kernel32.GetCurrentThreadId(), self.thread, True)
        self.put(0x80)

    def put(self, value):
        state = (ctypes.c_ubyte * 256)()
        user32.GetKeyboardState(state)
        for n in self.names:
            state[VK[n]] = value
            state[{0x11: 0xA2, 0x10: 0xA0}[VK[n]]] = value
        user32.SetKeyboardState(state)

    def __exit__(self, *_):
        self.put(0)
        user32.AttachThreadInput(kernel32.GetCurrentThreadId(), self.thread, False)


def opened():
    for _ in range(100):
        if user32.OpenClipboard(None):
            return
        time.sleep(0.02)
    raise RuntimeError("another program keeps the clipboard")


def clip_all():
    """Every format with its bytes, in order; None when one of them is not plain memory."""
    out, form = [], 0
    opened()
    try:
        while True:
            form = user32.EnumClipboardFormats(form)
            if not form:
                break
            if form == 2:  # a picture handle the system makes from the picture data
                continue
            if form in (3, 9, 14, 0x80, 0x82, 0x83, 0x8E) or 0x300 <= form <= 0x3FF:
                return None
            h = user32.GetClipboardData(form)
            size = kernel32.GlobalSize(h) if h else 0
            if not size:
                return None
            p = kernel32.GlobalLock(h)
            out.append((form, ctypes.string_at(p, size)))
            kernel32.GlobalUnlock(h)
        forms = [f for f, _ in out]
        return None if user32.IsClipboardFormatAvailable(2) and 8 not in forms and 17 not in forms else out
    finally:
        user32.CloseClipboard()


def clip_put(parts):
    opened()
    try:
        user32.EmptyClipboard()
        for form, data in parts:
            h = kernel32.GlobalAlloc(2, len(data))
            ctypes.memmove(kernel32.GlobalLock(h), data, len(data))
            kernel32.GlobalUnlock(h)
            user32.SetClipboardData(form, h)
    finally:
        user32.CloseClipboard()


def clip_read():
    found = dict(clip_all() or [])
    return found[13].decode("utf-16-le").split("\0")[0] if 13 in found else None


def clip_write(words):
    clip_put([(13, (words + "\0").encode("utf-16-le"))])


def main():
    exe, out = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    scene = os.path.join(out, "scene.json")
    shutil.copyfile(sys.argv[3], scene)
    saved = os.path.join(out, "saved by dialog.json")
    if os.path.exists(saved):
        os.remove(saved)
    env = dict(os.environ, AIR_SCENE_DIRECTOR_HOME=os.path.join(out, "home-dialogs"))
    env.pop("AIR_UI_AUTOMATION", None)
    shutil.rmtree(env["AIR_SCENE_DIRECTOR_HOME"], ignore_errors=True)
    info = subprocess.STARTUPINFO()
    info.dwFlags = subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = 4
    desktop = real_start(exe, env, DESKTOP)
    pid, process = desktop
    wrong = 0

    def check(good, words):
        nonlocal wrong
        wrong += 0 if good else 1
        print("ok   " if good else "WRONG", words, flush=True)

    try:
        hwnd = real.find_window(pid)
        if not hwnd:
            code = wt.DWORD()
            kernel32.GetExitCodeProcess(process, ctypes.byref(code))
            print("no window; exit code %#x (0x103: still running); its windows: %s" % (code.value, windows_of(pid)))
            return 1
        hand = real.Hand(hwnd)
        time.sleep(3)
        hand.settle(20)

        def shown(name):
            hand.settle()
            time.sleep(0.6)
            real.save(hwnd, os.path.join(out, name))

        def keys(vk, *names):
            with Held(hwnd, *names):
                hand.key(vk)
                hand.settle()
                time.sleep(0.2)

        def read(path):
            return json.load(open(path, encoding="utf8"))

        shown("d1-start.png")
        # ---- open: taken back, then a file
        with Held(hwnd, "ctrl"):
            hand.key(0x4F)
            time.sleep(1.0)
        print("     dialog:", answer(pid, None, None))
        shown("d3-cancelled.png")
        with Held(hwnd, "ctrl"):
            hand.key(0x4F)
            time.sleep(1.0)
        answer(pid, scene, None)
        shown("d5-opened.png")
        # ---- save as
        with Held(hwnd, "ctrl", "shift"):
            hand.key(0x53)
            time.sleep(1.0)
        print("     dialog:", answer(pid, saved, os.path.join(out, "d6-save.png")))
        shown("d7-saved.png")
        check(os.path.exists(saved) and read(saved) == read(scene), "Ctrl+O opens the file chosen in the Windows dialog, Ctrl+Shift+S saves the same scene where its dialog says")
        if len(sys.argv) > 4 and sys.argv[4] == "look":
            return wrong
        k = user32.GetDpiForWindow(wt.HWND(hwnd)) / 96.0
        w, h, _ = real.grab(hwnd)

        def bo():
            keys(0x53, "ctrl")
            time.sleep(0.3)
            return next(a for a in read(saved)["actors"] if a["id"] == bo_id)

        bo_id = next(a["id"] for a in read(scene)["actors"] if a["name"] == "Bo")
        before = bo()
        # ---- the clipboard, in the box for the name of Bo
        hand.click(60 * k, BO_ROW * k)
        hand.settle()
        time.sleep(0.3)  # the panel on the right is laid out for him with the next picture
        name_box = (w - 100 * k, NAME_ROW * k)
        hand.click(*name_box)
        hand.settle()
        time.sleep(0.3)
        kept = clip_all()
        if kept is None:
            print("left out: the clipboard holds something that cannot be put back exactly")
            clip_part = False
        else:
            clip_part, copied, mine = True, None, None
            try:
                keys(0x41, "ctrl")
                keys(0x43, "ctrl")
                time.sleep(0.7)
                copied = clip_read()
                clip_write("Zo\u00eb \u00d8st")
                mine = user32.GetClipboardSequenceNumber()
                keys(0x41, "ctrl")
                keys(0x56, "ctrl")
                time.sleep(0.5)
            finally:
                if mine is not None and user32.GetClipboardSequenceNumber() != mine:
                    print("somebody copied something meanwhile; the clipboard is left as it is")
                else:
                    clip_put(kept)
                    check(clip_all() == kept, "the clipboard is back as it was, %d formats, every byte" % len(kept))
            hand.key(0x0D)
            shown("d9-pasted.png")
            check(copied == "Bo", "Ctrl+A, Ctrl+C in a box copies its text")  # never print it: it may be the person's own
            check(bo()["name"] == "Zo\u00eb \u00d8st", "Ctrl+V pastes text with accents: %r" % bo()["name"])
        if not clip_part:
            hand.key(0x59)
            hand.key(0x0D)
        hand.post(real.MOVE, 0, w // 2, h // 3)
        keys(0x5A, "ctrl")
        check(bo()["name"] == "Bo", "Ctrl+Z takes it back")
        keys(0x5A, "ctrl", "shift")
        check(bo()["name"] == ("Zo\u00eb \u00d8st" if clip_part else "y"), "Ctrl+Shift+Z does it again")
        keys(0x5A, "ctrl")
        # ---- G, X, a drag with Ctrl in steps and with Shift finely
        cx, cy = w // 2, h // 3

        def drag(flags, *names):
            hand.post(real.MOVE, 0, cx, cy)
            hand.key(0x47)
            hand.key(0x58)
            hand.settle()
            for i in range(1, 11):
                hand.post(real.MOVE, flags, cx + i * 11, cy)
            hand.settle()
            hand.post(real.LDOWN, flags | 1, cx + 110, cy)
            hand.post(real.LUP, flags, cx + 110, cy)
            hand.settle()
            time.sleep(0.3)
            x = bo()["at"][0] - before["at"][0]
            keys(0x5A, "ctrl")
            return x

        free, steps, fine = drag(0), drag(0x8), drag(0x4)
        tenth = abs(steps * 10 - round(steps * 10)) < 1e-6
        check(abs(free) > 0.05 and tenth and abs(steps - free) <= 0.051, "with Ctrl a drag goes in steps of 0.1 m: %.4f, freely %.4f" % (steps, free))
        check(abs(fine - free / 10) < abs(free) * 0.03, "with Shift a drag is ten times finer: %.4f" % fine)
        check(bo() == before, "and everything was taken back")
        shown("d10-end.png")
    finally:
        kernel32.TerminateProcess(process, 0)
    return wrong


def real_start(exe, env, desktop):
    class Info(ctypes.Structure):
        _fields_ = [("process", wt.HANDLE), ("thread", wt.HANDLE), ("pid", wt.DWORD), ("tid", wt.DWORD)]

    start = real.StartupInfo()
    start.cb = ctypes.sizeof(start)
    start.desktop = desktop
    start.flags = 1
    start.show = 4
    got = Info()
    block = ctypes.create_unicode_buffer("".join("%s=%s\0" % kv for kv in sorted(env.items(), key=lambda kv: kv[0].upper())) + "\0")
    line = ctypes.create_unicode_buffer('"%s"' % exe)
    ok = kernel32.CreateProcessW(exe, line, None, None, False, 0x400 | 0x08000000, block, os.path.dirname(exe), ctypes.byref(start), ctypes.byref(got))
    assert ok, "the program did not start (%d)" % ctypes.get_last_error()
    return got.pid, got.process


BO_ROW, NAME_ROW = 249.5, 178  # the tabs take two rows at this size

if __name__ == "__main__":
    sys.exit(main())
