"""The compositing command line from outside, with films that FFmpeg makes and reads: the right pictures at the right time, sound at the
right place, wrong plans refused, nothing left behind. python toolkits/scene3d/compose/tests/command_test.py COMPOSE_TOOL.exe
AIR_FFMPEG and AIR_FFPROBE say where FFmpeg is, when it is not in the PATH."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

EXE, FF = sys.argv[1], os.environ.get('AIR_FFMPEG', 'ffmpeg')


def run(*args, code=0):
    done = subprocess.run([EXE, *args], capture_output=True, text=True, encoding='utf-8', timeout=300)
    assert done.returncode == code, (args, done.returncode, done.stdout, done.stderr)
    return done.stdout if code == 0 else done.stderr


def frames(path, w, h):
    raw = subprocess.run([FF, '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(float)


def heard(path):
    raw = subprocess.run([FF, '-v', 'error', '-i', path, '-vn', '-ac', '2', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def plan(path, layers, frames=30, w=64, h=48, **more):
    json.dump({'schema': 'air.scene3d.compose', 'version': 1, 'width': w, 'height': h, 'fps': 24, 'frames': frames, 'layers': layers, **more}, open(path, 'w'))


with tempfile.TemporaryDirectory() as folder:
    p = lambda name: os.path.join(folder, name)
    grey = lambda k: '#%02x%02x%02x' % (k, k, k)
    # A film whose pictures get lighter by 7 each: 20, 27, 34 ...
    plan(p('steps.json'), [{'name': str(i), 'source': {'kind': 'colour', 'colour': grey(20 + 7 * i)}, 'from': i, 'frames': 1} for i in range(30)],
         sounds=[{'name': 'tone', 'source': {'kind': 'hum', 'tones': [440], 'noise': 0, 'level': -12}, 'from': 12, 'frames': 6}])
    assert 'Nothing is missing' in run('check', p('steps.json'))
    run('film', p('steps.json'), p('steps.mp4'), '--quality', '1')
    got = frames(p('steps.mp4'), 64, 48)
    assert len(got) == 30 and all(abs(got[i].mean() - (20 + 7 * i)) < 1.2 for i in range(30)), got.mean(axis=(1, 2, 3))
    s = heard(p('steps.mp4'))
    level = lambda a, b: 20 * np.log10(np.sqrt(np.mean(s[int(a * 2000) * 2:int(b * 2000) * 2] ** 2)) + 1e-9)
    assert abs(level(13, 17) + 12) < 0.6 and level(2, 10) < -70 and level(20, 28) < -70, (level(13, 17), level(2, 10), level(20, 28))
    # From picture 5 on, every second one; as many cores as wanted give the same film.
    plan(p('some.json'), [{'name': 'film', 'source': {'kind': 'film', 'file': 'steps.mp4', 'first': 5, 'every': 2}, 'from': 3, 'frames': 8}], frames=12)
    run('film', p('some.json'), p('a.mp4'), '--quality', '1', '--cores', '1')
    run('film', p('some.json'), p('b.mp4'), '--quality', '1', '--cores', '7')
    a, b = frames(p('a.mp4'), 64, 48), frames(p('b.mp4'), 64, 48)
    assert (a == b).all() and a[2].max() <= 1 and a[11].max() <= 1
    assert all(abs(a[3 + i].mean() - (20 + 7 * (5 + 2 * i))) < 1.5 for i in range(8)), a.mean(axis=(1, 2, 3))
    # Single pictures anywhere, larger, and only a part of the film.
    run('picture', p('some.json'), p('one.png'), '--frame', '9', '--scale', '2')
    im = np.asarray(Image.open(p('one.png')).convert('RGB')).astype(float)
    assert im.shape == (96, 128, 3) and abs(im.mean() - (20 + 7 * 17)) < 1.5
    run('film', p('some.json'), p('part.mp4'), '--from', '4', '--to', '6', '--quality', '1')
    part = frames(p('part.mp4'), 64, 48)
    assert len(part) == 3 and np.abs(part - a[4:7]).max() <= 2
    # Rows of numbered pictures out and in again, EXR to the last digit.
    run('pictures', p('some.json'), p('n_###.exr'), '--from', '3', '--to', '6')
    assert sorted(f for f in os.listdir(folder) if f.endswith('.exr')) == ['n_003.exr', 'n_004.exr', 'n_005.exr', 'n_006.exr']
    plan(p('row.json'), [{'name': 'row', 'source': {'kind': 'picture', 'file': 'n_###.exr', 'first': 3}}], frames=4)
    run('film', p('row.json'), p('row.mp4'), '--quality', '1')
    assert np.abs(frames(p('row.mp4'), 64, 48) - a[3:7]).max() <= 2
    run('sheet', p('steps.json'), p('sheet.png'), '--count', '6', '--across', '3', '--wide', '32')
    assert Image.open(p('sheet.png')).size == (96, 48)
    # EXR files as another program writes them: not packed and packed three ways, half and full floats.
    rng = np.random.default_rng(3)
    small = np.concatenate([rng.integers(0, 256, (20, 37, 3)), np.full((15, 37, 3), 90)]).astype(np.uint8)
    Image.fromarray(small).save(p('small.png'))
    for packing in ('none', 'rle', 'zip1', 'zip16'):
        for kind in ('half', 'float'):
            f = f'e_{packing}_{kind}.exr'
            subprocess.run([FF, '-v', 'error', '-i', p('small.png'), '-vf', 'format=gbrpf32le', '-compression', packing, '-format', kind, '-y', p(f)], check=True)
            plan(p('e.json'), [{'name': f, 'source': {'kind': 'picture', 'file': f}}], frames=1, w=37, h=35)
            run('picture', p('e.json'), p('e.png'), '--again', 'yes')
            back = np.asarray(Image.open(p('e.png')).convert('RGB')).astype(float)
            # That program puts the display values into the file as they are; as light they are shown lighter.
            v = small / 255.0
            want = 255 * np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
            assert np.abs(back - want).max() <= 1.01, (f, np.abs(back - want).max())
    # Accents are drawn, one letter wide each; what the plain letters lack is named, by check as well.
    def title(name, words, font='plain'):
        plan(p(name), [{'name': 't', 'source': {'kind': 'title', 'words': words, 'font': font, 'size': 40}}], frames=1, w=400, h=100)
        return p(name)
    ink = {}
    for k, words in enumerate(('GRUSSE', 'GR\u00dcSSE', 'Cafe 5', 'Caf\u00e9 5 \u20ac')):
        run('picture', title('w%d.json' % k, words), p('w%d.png' % k))
        a = np.asarray(Image.open(p('w%d.png' % k)).convert('L')).astype(float)
        xs = np.nonzero(a.max(0) > 40)[0]
        ink[k] = (a.sum(), xs.min(), xs.max())
    assert ink[1][0] > ink[0][0] * 1.01 and abs(ink[1][1] - ink[0][1]) < 2 and abs(ink[1][2] - ink[0][2]) < 2, ink
    assert ink[3][0] > ink[2][0] * 1.1, ink
    for call in (('check', title('far.json', 'Mir \u041c\u0438\u0440 \u6d77')), ('picture', p('far.json'), p('far.png'))):
        told = run(*call, code=1)
        assert '\u041c' in told and '\u6d77' in told and 'choose a font' in told, told
    assert 'no such font file' in run('check', title('lost.json', 'A', p('nobody.ttf')), code=1)
    # Letters of a font file lie where another program puts them.
    font = next((f for f in ('C:/Windows/Fonts/segoeui.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') if os.path.exists(f)), None)
    if font:
        from PIL import ImageDraw, ImageFont
        plan(p('t.json'), [{'name': 't', 'source': {'kind': 'title', 'words': 'Hag 27', 'font': font, 'size': 60}}], frames=1, w=300, h=100)
        run('picture', p('t.json'), p('t.png'))
        mine = np.asarray(Image.open(p('t.png')).convert('L')) > 127
        im = Image.new('L', (300, 100))
        ImageDraw.Draw(im).text((10, 10), 'Hag 27', font=ImageFont.truetype(font, 60, layout_engine=ImageFont.Layout.BASIC), fill=255)
        theirs = np.asarray(im) > 127
        box = lambda a: [np.flatnonzero(a.any(axis=1))[[0, -1]], np.flatnonzero(a.any(axis=0))[[0, -1]]]
        (my, mx), (ty, tx) = box(mine), box(theirs)
        assert abs(np.ptp(my) - np.ptp(ty)) <= 1 and abs(np.ptp(mx) - np.ptp(tx)) <= 4 and abs(mx.mean() - 150) <= 3, (my, mx, ty, tx)
        shown = np.asarray(Image.open(p('t.png')).convert('L')) / 255.0
        cover = np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4).sum()
        assert abs(cover / (np.asarray(im).sum() / 255.0) - 1) < 0.02, cover
    # The same picture twice is the same file.
    plan(p('grain.json'), [{'name': 'g', 'source': {'kind': 'colour', 'colour': '#808080'}, 'effects': [{'kind': 'grain'}, {'kind': 'glow', 'from': 0.1}]}])
    for name in ('g1.png', 'g2.png'):
        run('picture', p('grain.json'), p(name), '--frame', '4')
    assert open(p('g1.png'), 'rb').read() == open(p('g2.png'), 'rb').read()
    # What cannot be done is said, and leaves nothing.
    before = set(os.listdir(folder))
    assert 'not written over' in run('film', p('some.json'), p('a.mp4'), code=1)
    assert 'even width' in run('film', p('some.json'), p('odd.mp4'), '--scale', '1.02', code=1)
    plan(p('late.json'), [{'name': 'late', 'source': {'kind': 'film', 'file': 'steps.mp4', 'first': 25}}], frames=9)
    assert 'it has 30 pictures, and number 33' in run('check', p('late.json'), code=1)
    assert 'picture 30' in run('film', p('late.json'), p('late.mp4'), code=1)
    plan(p('gone.json'), [{'name': 'gone', 'source': {'kind': 'film', 'file': 'nothing.mp4'}}])
    assert 'no such file' in run('check', p('gone.json'), code=1)
    run('picture', p('gone.json'), p('gone.png'), code=1)
    assert '--frame is a number' in run('picture', p('some.json'), p('x.png'), '--frame', '99', code=1)
    assert 'means nothing' in run('picture', p('some.json'), p('x.png'), '--fame', '9', code=1)
    assert 'no command' in run('flim', code=1)
    assert set(os.listdir(folder)) - before == {'late.json', 'gone.json'}, set(os.listdir(folder)) - before
    # A plan to begin with, from a film.
    run('new', p('fresh.json'), '--film', p('steps.mp4'))
    assert 'Nothing is missing' in run('check', p('fresh.json')) and json.load(open(p('fresh.json')))['frames'] == 30
    assert 'grade' in run('kinds', 'effect') and 'lens' in run('kinds', 'lens')
print('scene3d compose command line: passed')
