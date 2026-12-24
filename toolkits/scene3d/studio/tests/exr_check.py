"""exr_check.py EXR_TEST.exe FFMPEG WORK : the EXR writer read back by another program. Test only; nothing ships it."""
import os
import struct
import subprocess
import sys

tool, ffmpeg, work = sys.argv[1:4]
path = os.path.join(work, "studio-exr-test.exr")
try:
    print(subprocess.run([tool, path], check=True, capture_output=True, text=True).stdout.strip())
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "gbrpf32le", "-"], check=True, capture_output=True).stdout
finally:
    if os.path.exists(path):
        os.remove(path)
got = struct.unpack("<%df" % (len(raw) // 4), raw)
assert len(got) == 105, len(got)
wrong = 0
for plane, channel in enumerate((1, 2, 0)):  # green, blue, red
    for i in range(35):
        want = (channel + 1) * 1000 + i // 7 * 10 + i % 7 + 0.125
        if i == 0 and channel == 0:
            want = struct.unpack("<f", struct.pack("<f", -0.00001))[0]
        if i == 0 and channel == 1:
            want = 65536000.0
        wrong += got[plane * 35 + i] != want
print("numbers that differ:", wrong)
sys.exit(1 if wrong else 0)
