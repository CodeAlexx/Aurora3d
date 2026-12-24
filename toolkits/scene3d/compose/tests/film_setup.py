"""Makes what film.txt runs on, in a new folder FOLDER/t: a scene with three shots, packages as "Send" leaves them, and films that came back in them.
The films are drawn by FFmpeg, or cut from a film of your own, which is nicer to look at.
python toolkits/scene3d/compose/tests/film_setup.py SCENE3D_EXE FOLDER [FILM START START START START]"""
import json
import os
import subprocess
import sys

EXE, FOLDER = sys.argv[1], os.path.abspath(sys.argv[2]).replace('\\', '/')
FF = os.environ.get('AIR_FFMPEG', 'ffmpeg')
OWN = sys.argv[3:] if len(sys.argv) > 7 else None
T = FOLDER + '/t'
os.makedirs(T + '/packs')


def ff(*args):
    subprocess.run([FF, '-v', 'error', '-y', *args], check=True)


def clip(path, frames, which, tone, w=832, h=480, guide=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    long = frames / 24
    sound = [] if guide else ['-f', 'lavfi', '-i', 'sine=%d:sample_rate=48000:duration=%f,volume=%f' % (tone, long, 0.15 + 0.2 * (which % 3))]
    if OWN and not guide:
        picture = ['-ss', OWN[1 + which % 4], '-i', OWN[0]]
        look = 'scale=%d:%d,fps=24' % (w, h)
    else:
        picture = ['-f', 'lavfi', '-i', ('color=0x3c4a5c' if guide else 'testsrc2') + ('=' if not guide else ':') + 'size=%dx%d:rate=24' % (w, h)]
        look = ('drawbox=x=%d+t*24:y=%d:w=%d:h=%d:color=0xb08040:t=fill' % (w // 5, h // 3, w // 6, h // 2)) if guide else 'hue=h=%d' % (which * 70)
    ff(*picture, *sound, '-vf', look, '-map', '0:v', *([] if guide else ['-map', '1:a', '-c:a', 'aac']), '-frames:v', str(frames), '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', path)


scene = T + '/film.json'
subprocess.run([EXE, 'new', scene, '--place', 'living-room', '--people', 'yes'], check=True, capture_output=True)
subprocess.run([EXE, 'list', scene], check=True, capture_output=True)
d = json.load(open(scene, encoding='utf-8'))
cam = d['cameras'][0]['id']
keep = d['shots'][0]
d['shots'] = []
names = ['The ship lands', 'She runs', 'The end']
for i, name in enumerate(names):
    one = dict(keep)
    one.update(id=d['next_id'], name=name, camera=cam, start=3.0 * i, duration=[4.0, 3.0, 2.5][i], fps=24.0, width=832, height=480)
    d['next_id'] += 1
    d['shots'].append(one)
json.dump(d, open(scene, 'w', encoding='utf-8'))
ids = [s['id'] for s in d['shots']]
frames = [96, 72, 60]


def package(shot, stamp, takes):
    name = 'film-%d-%s' % (shot, stamp)
    p = T + '/packs/' + name
    clip(p + '/clip.mp4', frames[shot], shot, 0, guide=True)
    told = {'schema': 'air.scene3d.shot-package.v1', 'scene': scene, 'shot': names[shot], 'clip': 'clip.mp4', 'width': 832, 'height': 480, 'fps': 24, 'frames': frames[shot],
            'shots': [{'id': ids[shot], 'name': names[shot], 'first': 0, 'frames': frames[shot]}]}
    json.dump(told, open(p + '/shot.json', 'w'))
    for k, (made, seed, which, tone) in enumerate(takes):
        file = '%s-%s' % (made.replace('-', '').replace(':', '').replace('T', '-'), seed)
        clip('%s/takes/%s.mp4' % (p, file), frames[shot], which, tone)
        json.dump({'schema': 'air.scene3d.take.v1', 'film': file + '.mp4', 'scene': scene, 'shot': names[shot], 'shots': told['shots'], 'send': name, 'made': made, 'seed': seed,
                   'prompt': 'made for a test', 'width': 832, 'height': 480, 'fps': 24, 'frames': frames[shot], 'settings': {'steps': 8}}, open('%s/takes/%s.json' % (p, file), 'w'))


package(0, '20261223-090000', [('2026-12-23T09:30:00', '12045', 0, 220)])
package(1, '20261223-091000', [('2026-12-23T09:40:00', '18446744073709551615', 1, 330), ('2026-12-23T09:50:00', '7', 2, 440)])
# The third shot was sent, and nothing has come back yet.
package(2, '20261223-092000', [])
ff('-f', 'lavfi', '-i', 'anoisesrc=color=brown:duration=3:sample_rate=48000:amplitude=0.4', T + '/room.wav')
print(scene, ids)
