"""blur_test.py STUDIO_SHOOT.exe SCENE3D.exe FFMPEG WORK [BEFORE.exe] : the depth of field of the realistic renderer against the numbers
of camerawork/lens.ai. Needs the graphics card (about two minutes). Small glowing balls stand at five distances; the size of each spot is
measured and compared with a lens of the camera's format, stop and focus. Then a focus pull over eight frames. With BEFORE, an older
studio-shoot, a camera without stop and focus must give the same picture as there. Test only; nothing ships it.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

shoot, tool, ffmpeg, work = sys.argv[1:5]
before = sys.argv[5] if len(sys.argv) > 5 else None
WIDE, HIGH, FAR = 1280, 720, (1.0, 2.0, 4.0, 8.0, 16.0)
SIDE = (-0.34, -0.17, 0.0, 0.17, 0.34)                              # where each ball is, as a part of the picture's width
FORMATS = {'full-frame': 36.0, 'super-35': 24.89}                   # the longer side of each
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


def scene(name, notes, mm=50.0):
    """A dark place, a camera at the origin that looks along -z, five balls."""
    path = os.path.join(work, name + '.json')
    if os.path.exists(path):
        os.remove(path)
    run(tool, 'new', path)
    names = []
    for d, s in zip(FAR, SIDE):
        size = 0.0016 * d
        names.append(f'Ball {d:g}')
        run(tool, 'add', path, 'sphere', names[-1], '--size', f'{size},{size},{size}', '--at', f'{s * 36.0 / mm * d},1.5,{-d}')
    run(tool, 'add', path, 'camera', 'Eye', '--at', '0,1.5,0', '--aim', '0,1.5,-4', '--mm', mm)
    run(tool, 'add', path, 'shot', 'One', '--camera', 'Eye')
    with open(path, encoding='utf8') as f:
        j = json.load(f)
    eye = next(c['id'] for c in j['cameras'] if c['name'] == 'Eye')
    j['notes'] = j.get('notes', []) + [dict(owner=eye, name=k, text=v) for k, v in notes.items()]
    j['shots'] = [s for s in j['shots'] if s['camera'] == eye]
    j['shots'][0].update(width=256, height=144)
    with open(path, 'w', encoding='utf8') as f:
        json.dump(j, f)
    look = dict(schema='air.studio.look', version=1, materials=[dict(name='spark', base='matte', colour='#000000', glow=2000.0)],
                objects=[dict(object=n, material='spark') for n in names], sky=dict(kind='none'), sun=dict(strength=0.0),
                camera=dict(exposure='0', shutter=0.0))
    with open(path[:-5] + '.look.json', 'w', encoding='utf8') as f:
        json.dump(look, f)
    return path


def picture(exe, path, frame, out):
    out = os.path.join(work, out)
    if os.path.exists(out):
        os.remove(out)
    run(exe, path, 1, out, '--size', f'{WIDE}x{HIGH}', '--samples', 384, '--frame', frame, '--raw')
    raw = subprocess.run([ffmpeg, '-v', 'error', '-i', out, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gbrpf32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)[:WIDE * HIGH].reshape(HIGH, WIDE).astype(np.float64)


def spots(a):
    """How far the light of each ball lies from its middle: the root of the mean square, in pixels. A disc of width w has w / sqrt(8)."""
    out = []
    for s in SIDE:
        x0, half = int(WIDE * (0.5 + s)), 100
        b = a[HIGH // 2 - half:HIGH // 2 + half, x0 - half:x0 + half]
        y, x = np.mgrid[0:2 * half, 0:2 * half]
        t = b.sum()
        mx, my = (b * x).sum() / t, (b * y).sum() / t
        out.append(math.sqrt(((x - mx) ** 2 * b + (y - my) ** 2 * b).sum() / t))
    return out


def wanted(form, stop, focus, d, mm=50.0):
    """The width of the spot in pixels, as lens.ai has it: a real lens of `mm` * format / 36 on that format."""
    side = FORMATS[form]
    f = mm * side / 36.0
    return f * f / (stop * (focus * 1000.0 - f)) * abs(d - focus) / d / side * WIDE


plain = spots(picture(shoot, scene('blur-plain', {}), 1, 'blur-plain.exr'))
check(max(plain) < 3.0, 'without stop and focus every ball is sharp: ' + ' '.join(f'{v:.2f}' for v in plain))
for form, stop, focus in (('full-frame', 1.4, 4.0), ('full-frame', 5.6, 2.0), ('super-35', 2.0, 8.0)):
    got = spots(picture(shoot, scene('blur', dict(format=form, stop=str(stop), focus=f'0:{focus}')), 1, 'blur.exr'))
    for d, now, sharp in zip(FAR, got, plain):
        spot = math.sqrt(max(now * now - sharp * sharp, 0.0) * 8.0)
        want = wanted(form, stop, focus, d)
        check(abs(spot - want) <= max(1.0, want * 0.04), f'{form} at {stop}, focus {focus:g} m, a light at {d:g} m: {spot:.1f} pixels wide, wanted {want:.1f}')
# The focus goes from 1 m to 16 m in eight frames, evenly in one over the distance: smooth at both ends (lens.focus_at).
pull = scene('blur-pull', dict(stop='1.4', focus=f'0:1;{7 / 24:.3f}:16', pull='yes'))
best = []
for n in range(1, 9):
    got = spots(picture(shoot, pull, n, 'blur.exr'))
    u = min((n - 1) / 24.0 / round(7 / 24, 3), 1.0)
    u = u * u * (3 - 2 * u)
    focus = 1.0 / (1.0 + (1.0 / 16.0 - 1.0) * u)
    off = [abs(math.sqrt(max(now * now - sharp * sharp, 0.0) * 8.0) - wanted('full-frame', 1.4, focus, d)) for d, now, sharp in zip(FAR, got, plain)]
    worst = max(o / max(1.0 / 0.05, wanted('full-frame', 1.4, focus, d)) for o, d in zip(off, FAR))
    best.append(FAR[int(np.argmin(got))])
    check(worst <= 0.06, f'pull, frame {n}: focus {focus:.2f} m, sharpest is {best[-1]:g} m, worst spot {max(off):.1f} pixels off')
check(best == sorted(best) and best[0] == 1.0 and best[-1] == 16.0, 'the sharp place goes from the first light to the last')
if before:
    path = os.path.join(work, 'blur-plain.json')
    a, b = picture(shoot, path, 1, 'blur-new.exr'), picture(before, path, 1, 'blur-old.exr')
    with open(os.path.join(work, 'blur-new.exr'), 'rb') as f, open(os.path.join(work, 'blur-old.exr'), 'rb') as g:
        check(f.read() == g.read(), 'without stop and focus the file is the same as before, byte for byte')
for f in ('blur-new.exr', 'blur-old.exr', 'blur.exr', 'blur-plain.exr', 'blur.json', 'blur.look.json', 'blur-plain.json', 'blur-plain.look.json',
          'blur-pull.json', 'blur-pull.look.json'):
    if os.path.exists(os.path.join(work, f)):
        os.remove(os.path.join(work, f))
print(f'depth of field: {checks - bad} of {checks} right')
sys.exit(1 if bad else 0)
