"""blur_clip_test.py STUDIO_SHOOT.exe SCENE3D.exe FFMPEG WORK [FRAMES] : does the noise cleaner drag sharpness along in a focus pull? Needs the
graphics card (about three minutes). The same twelve frames are made three times: as raw stills with many samples (the truth), as cleaned
stills, and as a clip, where the cleaner looks at the pictures before. A spot in the clip that is as wide as the truth was a frame or two
earlier drags; one that is wrong in the cleaned still too is a matter of the cleaning itself. WORK must be a new, empty folder: everything
stays there to look at. The video encoder drops very faint patterns, so the squares at 7 m can seem a frame late in the finished clip.
FRAMES, a folder with the floor clip's pictures before encoding (f-1.png to f-12.png), settles that: then these are measured. Test only; nothing ships it.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

shoot, tool, ffmpeg, work = sys.argv[1:5]
before_encoding = sys.argv[5] if len(sys.argv) > 5 else None
WIDE, HIGH, FRAMES = 1280, 720, 12
FAR, SIDE = (2.0, 3.0, 4.5, 8.0), (-0.3, -0.1, 0.1, 0.3)
bad = checks = 0


def run(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'{a[0]} ended with {r.returncode}: {r.stdout[-600:]} {r.stderr[-300:]}')


def width(b):
    """Out to where the light of a spot, on average round its middle, has fallen to half."""
    if b.max() < 8:
        return 0.0
    y, x = np.mgrid[0:b.shape[0], 0:b.shape[1]]
    strong = b * (b > b.max() * 0.2)
    far = np.hypot(x - (strong * x).sum() / strong.sum(), y - (strong * y).sum() / strong.sum())
    rings = [b[(far >= k - 0.75) & (far < k + 0.75)].mean() if k else b[far < 1.0].mean() for k in range(0, 40)]
    level = np.average(rings, weights=[r * (k + 0.5) for k, r in enumerate(rings)])
    k = max(i for i, r in enumerate(rings) if r >= level / 2)
    return 2 * (k + (rings[k] - level / 2) / max(rings[k] - rings[k + 1], 1e-9))


def widths(path):
    a = np.asarray(Image.open(path).convert('L')).astype(float)
    return [width(a[HIGH // 2 - 60:HIGH // 2 + 60, int(WIDE * (0.5 + s)) - 60:int(WIDE * (0.5 + s)) + 60]) for s in SIDE]


path = os.path.join(work, 'pull.json')
run(tool, 'new', path)
names = []
for d, s in zip(FAR, SIDE):
    size = 0.002 * d
    names.append(f'Ball {d:g}')
    run(tool, 'add', path, 'sphere', names[-1], '--size', f'{size},{size},{size}', '--at', f'{s * 0.72 * d},1.5,{-d}')
run(tool, 'add', path, 'camera', 'Eye', '--at', '0,1.5,0', '--aim', '0,1.5,-4', '--mm', 50)
run(tool, 'add', path, 'shot', 'One', '--camera', 'Eye')
with open(path, encoding='utf8') as f:
    j = json.load(f)
eye = next(c['id'] for c in j['cameras'] if c['name'] == 'Eye')
j['shots'] = [s for s in j['shots'] if s['camera'] == eye]
j['shots'][0].update(width=256, height=144)
j['notes'] = j.get('notes', []) + [dict(owner=eye, name=k, text=v) for k, v in dict(stop='1.4', focus=f'0:2;{(FRAMES - 1) / 24:.3f}:8', pull='yes').items()]
with open(path, 'w', encoding='utf8') as f:
    json.dump(j, f)
with open(path[:-5] + '.look.json', 'w', encoding='utf8') as f:
    json.dump(dict(schema='air.studio.look', version=1, materials=[dict(name='spark', base='matte', colour='#000000', glow=20000.0)],
                   objects=[dict(object=n, material='spark') for n in names], sky=dict(kind='none'), sun=dict(strength=0.0),
                   camera=dict(exposure='6', shutter=0.0)), f)

size = ('--size', f'{WIDE}x{HIGH}')
truth, still = [], []
for n in range(1, FRAMES + 1):
    for list_, name, more in ((truth, 'raw', ('--raw', '--samples', 384)), (still, 'still', ('--samples', 64))):
        out = os.path.join(work, f'{name}-{n:02d}.png')
        run(shoot, path, 1, out, *size, '--frame', n, *more)
        list_.append(widths(out))
clip = os.path.join(work, 'clip.mp4')
run(shoot, path, 1, clip, *size, '--frames', f'1-{FRAMES}', '--samples', 64)
run(ffmpeg, '-v', 'error', '-i', clip, os.path.join(work, 'clip-%02d.png'))
moving = [widths(os.path.join(work, f'clip-{n:02d}.png')) for n in range(1, FRAMES + 1)]
for i, d in enumerate(FAR):
    print(f'a light at {d:g} m, width in pixels, frame by frame')
    for name, list_ in (('truth', truth), ('cleaned still', still), ('clip', moving)):
        print(f'  {name:<14}' + ' '.join(f'{w[i]:5.1f}' for w in list_))
    for name, list_ in (('cleaned still', still), ('clip', moving)):
        off = [abs(a[i] - b[i]) for a, b in zip(list_, truth)]
        limit = [max(2.0, 0.12 * b[i]) for b in truth]
        worst = int(np.argmax([o - l for o, l in zip(off, limit)]))
        checks += 1
        good = off[worst] <= limit[worst]
        bad += not good
        print(('  ' if good else 'WRONG ') + f'{name}: farthest from the truth in frame {worst + 1}, by {off[worst]:.1f} pixels')
# The same with a floor of squares, where the cleaner has surfaces to follow: how sharp the squares are at three distances.
EYE, LOOK, SPOTS = (0.0, 1.2, 0.0), (0.0, 0.0, -5.0), (3.2, 4.5, 7.0)
path = os.path.join(work, 'floor.json')
run(tool, 'new', path)
run(tool, 'add', path, 'box', 'Floor', '--size', '12,0.1,24', '--at', '0,-0.05,-8')
run(tool, 'add', path, 'camera', 'Eye', '--at', ','.join(map(str, EYE)), '--aim', ','.join(map(str, LOOK)), '--mm', 50)
run(tool, 'add', path, 'shot', 'One', '--camera', 'Eye')
with open(path, encoding='utf8') as f:
    j = json.load(f)
eye = next(c['id'] for c in j['cameras'] if c['name'] == 'Eye')
next(o for o in j['objects'] if o['name'] == 'Floor')['checker'] = 0.12
j['shots'] = [s for s in j['shots'] if s['camera'] == eye]
j['shots'][0].update(width=256, height=144)
j['notes'] = j.get('notes', []) + [dict(owner=eye, name=k, text=v) for k, v in dict(stop='1.4', focus=f'0:2;{(FRAMES - 1) / 24:.3f}:9', pull='yes').items()]
with open(path, 'w', encoding='utf8') as f:
    json.dump(j, f)
down = math.atan2(EYE[1] - LOOK[1], -LOOK[2])
f_px = 50.0 / 36.0 * WIDE


def rows():
    """The row of the picture where the floor is so many metres away along the camera's direction."""
    out = []
    for d in SPOTS:
        # A point (z, height -1.2) below the eye: along = z cos + 1.2 sin, under = 1.2 cos - z sin
        z = (d - EYE[1] * math.sin(down)) / math.cos(down)
        out.append(int(HIGH / 2 + f_px * (EYE[1] * math.cos(down) - z * math.sin(down)) / d))
    return out


def sharpness(name):
    a = np.asarray(Image.open(name).convert('L')).astype(float)
    out = []
    for r in rows():
        b = a[max(r - 10, 0):min(r + 10, HIGH), 340:940]
        out.append(np.abs(np.diff(b, axis=1)).mean() / b.mean() * 100)
    return out


truth, still = [], []
for n in range(1, FRAMES + 1):
    for list_, name, more in ((truth, 'floor-raw', ('--raw', '--samples', 512)), (still, 'floor-still', ('--samples', 64))):
        out = os.path.join(work, f'{name}-{n:02d}.png')
        run(shoot, path, 1, out, *size, '--frame', n, *more)
        list_.append(sharpness(out))
clip = os.path.join(work, 'floor-clip.mp4')
run(shoot, path, 1, clip, *size, '--frames', f'1-{FRAMES}', '--samples', 64)
run(ffmpeg, '-v', 'error', '-i', clip, os.path.join(work, 'floor-clip-%02d.png'))
moving = [sharpness(os.path.join(work, f'floor-clip-{n:02d}.png')) for n in range(1, FRAMES + 1)]
# A video makes weak patterns weaker. So the cleaned stills go through one of the same size too, and the clip is held against that.
rate = os.path.getsize(clip) * 8 * 24 // FRAMES
run(ffmpeg, '-v', 'error', '-framerate', 24, '-i', os.path.join(work, 'floor-still-%02d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-b:v', rate,
    '-maxrate', rate, '-bufsize', rate, os.path.join(work, 'floor-pressed.mp4'))
run(ffmpeg, '-v', 'error', '-i', os.path.join(work, 'floor-pressed.mp4'), os.path.join(work, 'floor-pressed-%02d.png'))
pressed = [sharpness(os.path.join(work, f'floor-pressed-{n:02d}.png')) for n in range(1, FRAMES + 1)]
if before_encoding:
    moving = [sharpness(os.path.join(before_encoding, f'f-{n}.png')) for n in range(1, FRAMES + 1)]
    pressed = still
for i, d in enumerate(SPOTS):
    print(f'squares at {d:g} m, how sharp, frame by frame')
    for name, list_ in (('truth', truth), ('cleaned still', still), ('still as video', pressed), ('clip', moving)):
        print(f'  {name:<14}' + ' '.join(f'{w[i]:5.2f}' for w in list_))
    t, c = np.array([w[i] for w in pressed]), np.array([w[i] for w in moving])
    # Dragging: the clip fits the stills better when it is moved back by some frames. A clip is a little softer all over; that is no drag.
    fits = []
    for late in range(-3, 4):
        x, y = (t[:len(t) - late], c[late:]) if late >= 0 else (t[-late:], c[:late])
        k = (x * y).sum() / (x * x).sum()
        fits.append((np.abs(y - k * x).mean() / y.mean(), late))
    late = min(fits)[1]
    checks += 1
    bad += late != 0
    print(('  ' if late == 0 else 'WRONG ') + f'the clip fits the stills best when it is taken {late} frames late (mean difference {min(fits)[0] * 100:.1f} %)')
print(f'focus pull in a clip: {checks - bad} of {checks} right')
sys.exit(1 if bad else 0)
