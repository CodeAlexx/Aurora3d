"""clip_flicker.py FFMPEG CLIP... : how restless clips are, in steps of a screen's 0 to 255. Test only; nothing ships it.

Every frame is averaged over blocks of 8 x 8 pixels. What a block does from frame to frame beyond going on evenly, a - 2 b + c, is
flicker; dividing by the square root of 6 gives the size of independent noise per frame that would look the same. Half of
all blocks lie below the median, which edges and moving things do not touch; the mean square is over the calmer 80 percent."""
import subprocess
import sys

import numpy as np

ffmpeg = sys.argv[1]
for path in sys.argv[2:]:
    probe = subprocess.run([ffmpeg, "-hide_banner", "-i", path], capture_output=True, text=True).stderr
    size = next(word.strip(",") for line in probe.splitlines() if "Video:" in line for word in line.split() if "x" in word and word.strip(",").replace("x", "").isdigit())
    width, height = map(int, size.split("x"))
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "gray16le", "-"], check=True, capture_output=True).stdout
    frames = np.frombuffer(raw, dtype="<u2").reshape(-1, height, width).astype(np.float64) / 257.0
    h, w = height // 8 * 8, width // 8 * 8
    blocks = frames[:, :h, :w].reshape(len(frames), h // 8, 8, w // 8, 8).mean(axis=(2, 4))
    jump = np.abs(blocks[:-2] - 2 * blocks[1:-1] + blocks[2:]) / np.sqrt(6.0)
    calm = np.sort(jump.reshape(len(jump), -1), axis=1)[:, : int(jump[0].size * 0.8)]
    print(f"{path}: {len(frames)} frames, flicker of 8 x 8 blocks: median {np.median(jump):.3f}, calm 80 percent (root mean square) {np.sqrt((calm ** 2).mean()):.3f}")
