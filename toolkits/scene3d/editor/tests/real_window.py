"""The real scene-director window, driven by messages to its own handle only.

  python real_window.py EXE OUT_DIR SCENE [WIDTH HEIGHT]  size of its inside in pixels; left out: as it opens

It opens without taking the focus, is moved off the visible screen at once, gets pointer, wheel and key messages the way the
system would send them, and is looked at with a picture of itself. No other window is touched. Prints the time from a pointer
message to the changed picture (the input delay). SCENE is what end_to_end.txt saves: the second person is Bo.
"""
import ctypes
import json
import os
import struct
import subprocess
import sys
import time
import zlib
from ctypes import wintypes as wt

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # real pixels, whatever the screen scale
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
user32.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT, ctypes.POINTER(ctypes.c_size_t)]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]
user32.GetDC.restype = wt.HDC
user32.GetDC.argtypes = [wt.HWND]
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
gdi32.CreateDIBSection.restype = wt.HBITMAP
gdi32.CreateDIBSection.argtypes = [wt.HDC, ctypes.c_void_p, wt.UINT, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
gdi32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
gdi32.DeleteObject.argtypes = [wt.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wt.HDC]
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
user32.GetClientRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetForegroundWindow.restype = wt.HWND
user32.ClientToScreen.argtypes = [wt.HWND, ctypes.POINTER(wt.POINT)]

SW_SHOWNOACTIVATE = 4
NOACTIVATE_NOZORDER = 0x0010 | 0x0004


class StartupInfo(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("r1", wt.LPWSTR), ("desktop", wt.LPWSTR), ("title", wt.LPWSTR), ("x", wt.DWORD), ("y", wt.DWORD),
                ("w", wt.DWORD), ("h", wt.DWORD), ("cw", wt.DWORD), ("ch", wt.DWORD), ("fill", wt.DWORD), ("flags", wt.DWORD),
                ("show", wt.WORD), ("cb2", wt.WORD), ("r2", ctypes.c_void_p), ("i", wt.HANDLE), ("o", wt.HANDLE), ("e", wt.HANDLE)]


def find_window(pid, seconds=30):
    end = time.time() + seconds
    found = []
    proto = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def each(hwnd, _):
        owner = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True

    while time.time() < end and not found:
        user32.EnumWindows(proto(each), 0)
        time.sleep(0.002)
    return found[0] if found else None


class Bitmap(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("w", wt.LONG), ("h", wt.LONG), ("planes", wt.WORD), ("bits", wt.WORD), ("comp", wt.DWORD),
                ("image", wt.DWORD), ("xp", wt.LONG), ("yp", wt.LONG), ("used", wt.DWORD), ("important", wt.DWORD)]


def grab(hwnd):
    """This window's own picture, BGRA, wherever it stands."""
    r = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    w, h = r.right, r.bottom
    screen = user32.GetDC(None)
    dc = gdi32.CreateCompatibleDC(screen)
    info = Bitmap(ctypes.sizeof(Bitmap), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = ctypes.c_void_p()
    bmp = gdi32.CreateDIBSection(dc, ctypes.byref(info), 0, ctypes.byref(bits), None, 0)
    old = gdi32.SelectObject(dc, bmp)
    user32.PrintWindow(hwnd, dc, 1 | 2)  # client area, full content
    data = ctypes.string_at(bits, w * h * 4)
    gdi32.SelectObject(dc, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(dc)
    user32.ReleaseDC(None, screen)
    return w, h, data


def save(hwnd, path):
    w, h, d = grab(hwnd)
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = d[2::4], d[1::4], d[0::4]
    rows = b"".join(b"\0" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))

    def part(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows, 6)) + part(b"IEND", b""))


user32.GetDpiForWindow.argtypes = [wt.HWND]
LDOWN, LUP, MOVE, MDOWN, MUP, RDOWN, RUP, WHEEL, KEYDOWN, KEYUP, SIZE = 0x201, 0x202, 0x200, 0x207, 0x208, 0x204, 0x205, 0x20A, 0x100, 0x101, 5


class Hand:
    def __init__(self, hwnd):
        self.hwnd = hwnd

    def post(self, msg, wparam, x, y):
        user32.PostMessageW(self.hwnd, msg, wparam, (int(y) & 0xFFFF) << 16 | (int(x) & 0xFFFF))

    def settle(self, seconds=5):
        """Until the window has worked off everything sent so far."""
        got = ctypes.c_size_t()
        user32.SendMessageTimeoutW(self.hwnd, 0, 0, 0, 2, int(seconds * 1000), ctypes.byref(got))

    def key(self, vk):
        scan = user32.MapVirtualKeyW(vk, 0) << 16
        user32.PostMessageW(self.hwnd, KEYDOWN, vk, scan | 1)
        user32.PostMessageW(self.hwnd, KEYUP, vk, ctypes.c_ssize_t(0xC0000001 | scan))  # marked as a release, or it types again

    def click(self, x, y):
        self.post(MOVE, 0, x, y)
        self.post(LDOWN, 1, x, y)
        self.post(LUP, 0, x, y)

    def wheel(self, x, y, notches):
        p = wt.POINT(int(x), int(y))
        user32.ClientToScreen(self.hwnd, ctypes.byref(p))
        for _ in range(abs(notches)):
            self.post(WHEEL, ((120 if notches > 0 else -120) & 0xFFFF) << 16, p.x, p.y)


def part_of(d, w, box):
    x0, y0, x1, y1 = box
    return b"".join(d[(y * w + x0) * 4:(y * w + x1) * 4] for y in range(y0, y1, 7))


def main():
    exe, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ)
    env["AIR_SCENE_DIRECTOR_HOME"] = os.path.abspath(os.path.join(out, "home"))
    env.pop("AIR_UI_AUTOMATION", None)
    before = user32.GetForegroundWindow()
    info = subprocess.STARTUPINFO()
    info.dwFlags = subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = SW_SHOWNOACTIVATE
    child = subprocess.Popen([exe, os.path.abspath(sys.argv[3])], env=env, startupinfo=info, creationflags=subprocess.CREATE_NO_WINDOW, cwd=os.path.dirname(exe))
    result = {}
    try:
        hwnd = find_window(child.pid)
        if not hwnd:
            print("no window; the program", "ended with %s" % child.poll() if child.poll() is not None else "is still running")
            return 1
        if len(sys.argv) > 5:
            outer, inner = wt.RECT(), wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(outer))
            user32.GetClientRect(hwnd, ctypes.byref(inner))
            user32.SetWindowPos(hwnd, None, -9000, 100, int(sys.argv[4]) + outer.right - outer.left - inner.right,
                                int(sys.argv[5]) + outer.bottom - outer.top - inner.bottom, NOACTIVATE_NOZORDER)
        else:
            user32.SetWindowPos(hwnd, None, -9000, 100, 0, 0, NOACTIVATE_NOZORDER | 0x0001)
        result["took the focus"] = user32.GetForegroundWindow() != before
        hand = Hand(hwnd)
        time.sleep(3)
        hand.settle(20)
        save(hwnd, os.path.join(out, "w1-open.png"))
        w, h, d = grab(hwnd)
        result["inside of the window"] = [w, h]
        cx, cy = w // 2, int(h * 0.4)
        view = (cx - 40, cy - 20, cx + 40, cy + 20)

        # Input delay: a middle-button orbit, one move at a time, until the picture of the view has changed.
        hand.post(MDOWN, 0x10, cx, cy)
        time.sleep(0.2)
        # A look is a whole picture of the window and is slow itself; what is measured is the delay and up to one look.
        def look():
            w, h, d = grab(hwnd)
            return part_of(d, w, view)

        delays = []
        last = look()
        for i in range(60):
            start = time.perf_counter()
            hand.post(MOVE, 0x10, cx + (i + 1) * 7, cy + (i % 3))
            while True:
                now = look()
                if now != last or time.perf_counter() - start > 1:
                    break
            delays.append((time.perf_counter() - start) * 1000)
            last = now
            time.sleep(0.01)
        start = time.perf_counter()
        for i in range(20):
            look()
        result["one look costs ms"] = round((time.perf_counter() - start) * 50, 1)
        delays.sort()
        result["pointer to changed picture ms (with the look), median"] = round(delays[len(delays) // 2], 1)
        result["and the slowest"] = round(delays[-1], 1)

        # Very fast input: 2000 moves at once must be worked off quickly, not one picture each.
        start = time.perf_counter()
        for i in range(2000):
            hand.post(MOVE, 0x10, cx + (i * 37) % 300, cy + (i * 13) % 200)
        hand.settle(20)
        result["2000 moves worked off in ms"] = round((time.perf_counter() - start) * 1000)
        hand.post(MUP, 0, cx, cy)
        hand.settle()
        time.sleep(0.3)
        save(hwnd, os.path.join(out, "w2-orbit.png"))
        hand.wheel(cx, cy, 4)
        hand.settle()
        time.sleep(0.3)
        save(hwnd, os.path.join(out, "w3-zoom.png"))
        # Space plays; the picture must go on changing by itself.
        hand.click(cx, cy)
        hand.settle()
        # Keys sent to the window: choose Bo in the list, then G X 1 Enter moves him one metre.
        def unsaved():
            end = time.time() + 40
            folder = os.path.join(env["AIR_SCENE_DIRECTOR_HOME"], "unsaved")
            seen = None
            while time.time() < end:
                files = [f for f in os.listdir(folder) if f.endswith(".json")]
                if files:
                    seen = json.loads(json.load(open(os.path.join(folder, files[0]), encoding="utf8"))["scene"])
                    break
                time.sleep(0.5)
            return seen

        def bo(scene):
            return next(a for a in scene["actors"] if a["name"] == "Bo")["at"]

        k = user32.GetDpiForWindow(hwnd) / 96.0
        start_at = bo(json.load(open(sys.argv[3], encoding="utf8")))
        hand.click(60 * k, (89.5 + 20 * 8) * k)
        hand.settle()
        hand.post(MOVE, 0, cx, cy)
        for vk in (0x47, 0x58, 0x31, 0x0D):
            hand.key(vk)
        hand.settle()
        time.sleep(0.5)
        save(hwnd, os.path.join(out, "w4-moved.png"))
        moved = unsaved()
        result["Bo before and after G X 1 Enter"] = [start_at, bo(moved) if moved else None]
        # A drag that loses the window, one that leaves it on every side and is taken back, both put things back.
        hand.key(0x47)
        for x, y in ((cx + 90, cy), (-300, cy), (cx, -200), (w + 500, h + 500)):
            hand.post(MOVE, 0, x, y)
        hand.settle()
        user32.PostMessageW(hwnd, 0x8, 0, 0)  # the focus goes
        user32.PostMessageW(hwnd, 0x7, 0, 0)
        hand.settle()
        hand.key(0x47)
        for x, y in ((cx - 90, cy + 40), (30000, 30000), (-30000, -30000)):
            hand.post(MOVE, 0, x, y)
        hand.key(0x1B)
        hand.settle()
        time.sleep(17)
        again = unsaved()
        result["drags that were lost or taken back changed nothing"] = again == moved
        save(hwnd, os.path.join(out, "w5-back.png"))
        result["still open"] = child.poll() is None
        user32.PostMessageW(hwnd, 0x10, 0, 0)
        time.sleep(1)
        save(hwnd, os.path.join(out, "w6-question.png"))
        result["asks before it closes with unsaved work"] = child.poll() is None
        hand.key(0x09)
        hand.key(0x0D)
        try:
            child.wait(15)
            result["closed by itself with"] = child.returncode
        except subprocess.TimeoutExpired:
            result["closed by itself with"] = "it did not close"
    finally:
        if child.poll() is None:
            child.kill()
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
