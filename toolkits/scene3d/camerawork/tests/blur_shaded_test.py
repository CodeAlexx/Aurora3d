"""blur_shaded_test.py SHADED_SHOOT.exe SCENE3D.exe WORK : the depth of field of the shaded view against k * |d - focus| / d, which
camerawork/lens.ai gives it (lens.sharp_at). Needs the graphics card (under a minute). Small glowing balls stand at five distances; the
light of each spot in the finished picture, from its middle outward, gives its width. Test only; nothing ships it.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

shoot, tool, work = sys.argv[1:4]
WIDE, HIGH, FAR, SIDE = 1280, 720, (1.0, 2.0, 4.0, 8.0, 16.0), (-0.34, -0.17, 0.0, 0.17, 0.34)
MOST = 0.03 * HIGH * 2                                              # the pass draws no spot wider than this
bad = checks = 0


def check(good, words):
    global bad, checks
    checks += 1
    bad += not good
    print(('  ' if good else 'WRONG ') + words)


def run(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'{a[0]} ended with {r.returncode}: {r.stdout[-600:]} {r.stderr[-300:]}')


def scene(path):
    names = []
    for f in (path, path[:-5] + '.look.json'):
        if os.path.exists(f):
            os.remove(f)
    run(tool, 'new', path)
    for d, s in zip(FAR, SIDE):
        size = 0.0024 * d
        names.append(f'Ball {d:g}')
        run(tool, 'add', path, 'sphere', names[-1], '--size', f'{size},{size},{size}', '--at', f'{s * 0.72 * d},1.5,{-d}')
    run(tool, 'add', path, 'camera', 'Eye', '--at', '0,1.5,0', '--aim', '0,1.5,-4', '--mm', 50)
    run(tool, 'add', path, 'shot', 'One', '--camera', 'Eye')
    with open(path, encoding='utf8') as f:
        j = json.load(f)
    eye = next(c['id'] for c in j['cameras'] if c['name'] == 'Eye')
    j['shots'] = [s for s in j['shots'] if s['camera'] == eye]
    j['shots'][0].update(width=256, height=144)
    j['background'] = [0, 0, 0]
    with open(path, 'w', encoding='utf8') as f:
        json.dump(j, f)
    look = dict(schema='air.studio.look', version=1, materials=[dict(name='spark', base='matte', colour='#000000', glow=20000.0)],
                objects=[dict(object=n, material='spark') for n in names], sky=dict(kind='none'), sun=dict(strength=0.0), camera=dict(exposure='6'))
    with open(path[:-5] + '.look.json', 'w', encoding='utf8') as f:
        json.dump(look, f)


def picture(path, name, *more):
    out = os.path.join(work, name)
    if os.path.exists(out):
        os.remove(out)
    run(shoot, path, 1, out, '--size', f'{WIDE}x{HIGH}', *more)
    with open(out, 'rb') as f:
        data = f.read()
    return np.asarray(Image.open(out).convert('L')).astype(float), data


def seen(spot, ball):
    """How wide a ball of `ball` pixels shows when each of its points becomes a disc of `spot` pixels, by the same measure."""
    y, x = np.mgrid[-60:60:0.5, -60:60:0.5] + 0.25
    near = np.hypot(x, y)
    if spot < 1:
        return ball
    a, b = (near < spot / 2).astype(float), (near < ball / 2).astype(float)
    fine = np.fft.fftshift(np.fft.irfft2(np.fft.rfft2(np.fft.ifftshift(a)) * np.fft.rfft2(np.fft.ifftshift(b)), a.shape))
    fine = fine.reshape(120, 2, 120, 2).mean((1, 3))
    page = np.zeros((HIGH, WIDE))
    x0 = int(WIDE * (0.5 + SIDE[0]))
    page[HIGH // 2 - 60:HIGH // 2 + 60, x0 - 60:x0 + 60] = fine / fine.max() * 200
    return widths(page)[0]


def widths(a):
    """The width of each spot: out to where its light, on average round the middle, has fallen to half. A spot may have holes."""
    out = []
    for s in SIDE:
        x0 = int(WIDE * (0.5 + s))
        b = a[HIGH // 2 - 60:HIGH // 2 + 60, x0 - 60:x0 + 60]
        if b.max() < 8:
            out.append(0.0)
            continue
        y, x = np.mgrid[0:120, 0:120]
        strong = b * (b > b.max() * 0.2)
        far = np.hypot(x - (strong * x).sum() / strong.sum(), y - (strong * y).sum() / strong.sum())
        rings = [b[(far >= k - 0.75) & (far < k + 0.75)].mean() if k else b[far < 1.0].mean() for k in range(0, 40)]
        # The brightness of the whole spot: what most of its light has, not the middle alone.
        level = np.average(rings, weights=[r * (k + 0.5) for k, r in enumerate(rings)])
        k = max(i for i, r in enumerate(rings) if r >= level / 2)
        out.append(2 * (k + (rings[k] - level / 2) / max(rings[k] - rings[k + 1], 1e-9)))
    return out


path = os.path.join(work, 'shaded-blur.json')
scene(path)
plain, first = picture(path, 'shaded-plain.png')
sharp = widths(plain)
check(min(sharp) > 0 and max(sharp) < 7, 'without a lens every ball is small and there: ' + ' '.join(f'{v:.1f}' for v in sharp))
_, second = picture(path, 'shaded-none.png', '--focus', 4000, '--blur', 0)
check(first == second, 'a focus without a blur gives the same file, byte for byte')
for focus, k in ((4.0, 0.012), (2.0, 0.030), (8.0, 0.020)):
    got = widths(picture(path, 'shaded-blur.png', '--focus', int(focus * 1000), '--blur', int(round(k * 1000)))[0])
    for d, now, small in zip(FAR, got, sharp):
        spot = min(k * abs(d - focus) / d * WIDE, MOST)
        want = seen(spot, small)
        if spot < small:                                            # smaller than the ball itself: it must just stay small
            check(0 < now <= small + 2.5, f'focus {focus:g} m, k {k:g}, a light at {d:g} m stays small: {now:.1f} pixels')
        else:
            # Bright light makes the edge of a small spot look wider in a finished picture: in the realistic renderer, whose spots are
            # right, those of 6 to 11 pixels measure 2.4 to 3.2 more than reckoned here.
            check(abs(now - want) <= max(3.2, want * 0.12), f'focus {focus:g} m, k {k:g}, a light at {d:g} m: {now:.1f} pixels wide, wanted {want:.1f}')
os.remove(os.path.join(work, 'shaded-none.png'))
print(f'depth of field in the shaded view: {checks - bad} of {checks} right')
sys.exit(1 if bad else 0)
