"""A finished film folder of scene3d-film: every package is whole and in order, clips have the frames and the size they should,
the pictures inside the clips are the ones of their scene, and film.mp4 is the clips one after another.

  python film_test.py FOLDER        (needs ffmpeg and ffprobe: AIR_FFMPEG, AIR_FFPROBE or PATH; no graphics card)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

FFMPEG = os.environ.get("AIR_FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("AIR_FFPROBE", "ffprobe")


def probe(path):
    words = subprocess.run([FFPROBE, "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height,nb_read_frames,r_frame_rate", "-of", "json", str(path)],
                           capture_output=True, text=True, check=True).stdout
    s = json.loads(words)["streams"][0]
    top, low = map(int, s["r_frame_rate"].split("/"))
    return s["width"], s["height"], int(s["nb_read_frames"]), top / low


def picture(path, frame=0, size=(64, 36)):
    """One frame, small, as RGB bytes."""
    done = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-vf", f"select=eq(n\\,{frame}),scale={size[0]}:{size[1]}:flags=area",
                           "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    assert len(done) == size[0] * size[1] * 3, (path, frame, len(done))
    return done


def apart(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def main():
    out = Path(sys.argv[1])
    index = json.loads((out / "storyboard.json").read_text(encoding="utf8"))
    folders = sorted(p.name for p in (out / "clips").iterdir())
    assert len(folders) == len(index["clips"]), folders
    whole = probe(out / "film.mp4") if (out / "film.mp4").exists() else None
    at, worst = 0, 0.0
    for clip, name in zip(index["clips"], folders):
        folder = out / "clips" / name
        assert name.startswith(f"{clip['number']:02d}-") and name[3:] in clip["prompt"], (name, clip["prompt"])
        assert sorted(p.name for p in folder.iterdir()) == ["clip.mp4", "frame0.png", "prompt.txt", "room.png", "shot.json"], name
        wide, high, frames, fps = probe(folder / "clip.mp4")
        assert frames == clip["frames"], (name, frames, clip["frames"])
        assert abs(frames / fps - clip["seconds"]) < 0.01, (name, frames, fps)
        told = json.loads((folder / "shot.json").read_text(encoding="utf8"))
        prompt = (folder / "prompt.txt").read_text(encoding="utf8")
        assert prompt == (out / clip["prompt"]).read_text(encoding="utf8"), name
        assert told["prompt"].strip() == prompt.strip(), name
        # The first frame of the clip is frame0, and of no other clip as closely.
        firsts = [apart(picture(folder / "clip.mp4"), picture(out / "clips" / other / "frame0.png")) for other in folders]
        first = firsts[folders.index(name)]
        assert first < 4.0 and first == min(firsts), (name, "first frame", firsts)
        worst = max(worst, first)
        if whole:
            assert whole[:2] == (wide, high) and whole[3] == fps
            for k in (0, frames // 2, frames - 1):
                d = apart(picture(out / "film.mp4", at + k), picture(folder / "clip.mp4", k))
                assert d < 4.0, (name, "in film.mp4", k, d)
        at += frames
    assert not whole or whole[2] == at, (whole, at)
    print(f"scene3d film: {len(folders)} clips, {at} frames passed; largest difference {worst:.1f} of 255")


main()
