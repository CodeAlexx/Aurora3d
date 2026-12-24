"""Compares pictures made from a plan (from_cut.py) with those another program makes from the same cut list, before either is compressed.
python toolkits/scene3d/compose/tests/cut_check.py COMPOSE_TOOL.exe MAKE_CUT.py CUT.json PLAN.json FOLDER [--fine] FRAME [FRAME ...]"""
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

# --fine: the films' colours are opened as finely as the plan's are, so that only what is done to the pictures is compared.
FINE = '--fine' in sys.argv
sys.argv = [a for a in sys.argv if a != '--fine']
tool, script, cut, plan_file, folder = sys.argv[1:6]
FLAGS = 'lanczos+accurate_rnd+full_chroma_int+full_chroma_inp' if FINE else 'lanczos'
spec = importlib.util.spec_from_file_location('make_cut', script)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
c = json.load(open(cut, encoding='utf8'))
size, plan, total, wrong = m.plan_of(c, False)
w, h = size
worst = 0
for f in map(int, sys.argv[6:]):
    s = next(s for s in plan if s['at'] <= f < s['at'] + s['frames'])
    if not s['file']:
        continue
    e, i, n = s['entry'], f - s['at'], s['frames']
    own = bool(e.get('crop') or e.get('darken'))
    pw, ph = (s['width'], s['height']) if own else (w, h)
    here = s['first'] + i
    raw = subprocess.run([m.BIN + 'ffmpeg', '-v', 'error', '-i', s['picture'], '-an', '-vf', f"trim=start_frame={here}:end_frame={here + 1},setpts=PTS-STARTPTS,scale={pw}:{ph}:flags={FLAGS}:in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24",
                          '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    p = np.frombuffer(raw, np.uint8).reshape(ph, pw, 3)
    if own:
        p = m.darkened(p, e.get('darken'), here, pw / c['width'])
        p = m.cropped(p, e.get('crop'), here, pw / c['width'], size)
    g = m.grade_at(e, here)
    up = e['in']['frames'] if 'black' in e['in']['kind'] else 0
    down = e['out']['frames'] if 'black' in e['out']['kind'] else 0
    light = min(i / up if i < up else 1, (n - 1 - i) / down if n - 1 - i < down else 1)
    theirs = np.stack([np.clip(np.floor(p[:, :, k] * (g[k] * light) + 0.5), 0, 255) for k in range(3)], axis=2)
    out = os.path.join(folder, f'cut_{f}.png')
    subprocess.run([tool, 'picture', plan_file, out, '--frame', str(f), '--again', 'yes'], check=True, capture_output=True)
    mine = np.asarray(Image.open(out).convert('RGB')).astype(float)
    d = np.abs(mine - theirs)
    worst = max(worst, d.max())
    print(f"{f:5} shot {e['shot']:>3}  mean {d.mean():.3f}  largest {d.max():.0f}  over 2: {100 * (d.max(axis=2) > 2).mean():.3f} %")
print('largest difference', worst, 'of 255')
