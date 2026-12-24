"""A plan for compositing from the cut list of a film: the same decisions, said the way this folder says them.
python toolkits/scene3d/compose/tests/from_cut.py CUT.json PLAN.json [--large]
The cut list says frames of files, grades, fades, soft dark places, slow crops and extra sounds; shots that are missing are left out as black
cards, spares are used as the list wants. --large: films named h3-1664x960.mp4 beside the small ones, or `large`, are taken for the pictures."""
import json
import os
import sys

src, dst = sys.argv[1:3]
large = '--large' in sys.argv
c = json.load(open(src, encoding='utf8'))
fps, W, H = c['fps'], c['width'], c['height']
layers, sounds, plan, at = [], [], [], 0


def keys(rows):
    """Keyframes, one for each picture at most; a value that never changes stays a plain number."""
    out = []
    for r in sorted(rows, key=lambda r: r[0]):
        if out and out[-1][0] == r[0]:
            out[-1] = r
        else:
            out.append(r)
    return out[0][1] if len(out) == 1 or all(r[1] == out[0][1] for r in out) else {'keys': out}


for e in c['shots']:
    s = dict(e)
    if not os.path.isfile(e['file']):
        if e.get('spare') and os.path.isfile(e['spare']['file']):
            s = {**{k: v for k, v in e.items() if k not in ('speech', 'crop', 'darken', 'grades_before')}, **e['spare']}
        else:
            s['file'] = None
    first, n = s['first'], s['last'] - s['first'] + 1
    name = f"{e['shot']} {e['name']}"
    effects, place = [], {}
    for p in s.get('darken') or []:
        x, y, w, h = p['box']
        effects.append({'kind': 'fade', 'to': 0, 'light': 'display', 'masks': [{
            'kind': 'box', 'box': [x + 0.5, y + 0.5, w, h], 'soft': p['soft'],
            'strength': keys([[p['full_until'] - first, p['strength'], 'sine_in_out'], [p['gone_at'] - first, 0]])}]})
    if s.get('crop'):
        k = s['crop']
        if isinstance(k, dict):
            a, b = k['frames']
            place = {'fit': 'stretch', 'crop': {'keys': [[a - first, k['from'], 'sine_in_out'], [b - first, k['to']]]}, 'light': 'display'}
        else:
            place = {'fit': 'stretch', 'crop': k, 'light': 'display'}
    gain = lambda g: [g[k] * g['brightness'] for k in ('red', 'green', 'blue')]
    rows, done = [], 0
    for b in s.get('grades_before', []):
        rows.append([max(b_from := done, 0), gain(b['grade']), 'hold'])
        done = b['frame'] - first
    rows.append([done, gain(s['grade'])])
    if any(r[1] != [1, 1, 1] for r in rows):
        effects.append({'kind': 'grade', 'light': 'display', 'gain': keys(rows)})
    up = e['in']['frames'] if 'black' in e['in']['kind'] else 0
    down = e['out']['frames'] if 'black' in e['out']['kind'] else 0
    if up:
        effects.append({'kind': 'fade', 'to': {'keys': [[0, 0], [up, 1]]}})
    if down:
        effects.append({'kind': 'fade', 'to': {'keys': [[n - 1 - down, 1], [n - 1, 0]]}})
    if s['file']:
        picture = s['file']
        if large:
            big = e.get('large') or os.path.join(os.path.dirname(picture), 'h3-1664x960.mp4')
            picture = big if os.path.isfile(big) else picture
        layer = {'name': name, 'from': at, 'frames': n, 'source': {'kind': 'film', 'file': picture, 'first': first}}
        if place or large:
            layer['place'] = place or {'fit': 'stretch', 'light': 'display'}
        if effects:
            layer['effects'] = effects
        layers.append(layer)
        g = s['sound_gain_db']
        start = {'kind': 'file', 'file': s['file'], 'start': first / fps, 'gain': g}
        come = s.get('sound_in')
        if come:
            # Silent first, then up in a straight line of loudness: said here in decibels, picture by picture.
            q, u = come['silent_frames'], come['fade_frames']
            import math
            start['gain'] = {'keys': [[0, -200], [q, -200]] + [[q + i, g + 20 * math.log10(i / u)] for i in range(1, u)] + [[q + u, g]]}
        sounds.append({'name': name, 'from': at, 'frames': n, 'source': start})
    else:
        layers.append({'name': name, 'from': at, 'frames': n, 'source': {'kind': 'title', 'words': f"{e['shot']}   {e['name']}\nnot filmed yet", 'size': 30, 'colour': '#bebec4'}})
    plan.append(dict(shot=e['shot'], at=at, first=first, frames=n, file=s['file'], speech=s.get('speech', [])))
    at += n
total = at + c['end']['black_frames']


def where(a):
    s = next(s for s in plan if s['shot'] == a['shot'])
    f = a['frame']
    here = 0 if f == 'first' else s['frames'] - 1 if f == 'last' else min(max(f - s['first'], 0), s['frames'] - 1)
    return s['at'] + here + a.get('plus', 0)


for x in c['extra_sounds']:
    a, b = max(where(x['from']), 0), min(where(x['to']), total - 1)
    if b < a:
        continue
    row = {'name': x['name'], 'from': a, 'frames': b - a + 1}
    if x['kind'] == 'silence':
        row['source'] = {'kind': 'silence'}
    elif x['kind'] == 'hum':
        m = x['make']
        row['source'] = {'kind': 'hum', 'tones': m['tones_hz'], 'noise': m['noise'], 'level': m['mean_db'], 'gain': x['gain_db']}
    elif not os.path.isfile(x['file']):
        continue
    else:
        row['source'] = {'kind': 'file', 'file': x['file'], 'start': x['from_second'], 'until': x['to_second'], 'gain': x['gain_db']}
        if x.get('low_pass_hz'):
            row['source']['low_pass'] = x['low_pass_hz']
        if x.get('loop'):
            row['source'].update(loop='yes', join=x.get('loop_join_frames', 2) / fps)
    if 'gain_in_speech_db' in x:
        g, low, slope, points = x['gain_db'], x['gain_in_speech_db'], fps / 5, []
        for s in plan:
            for f, l in s['speech']:
                u, v = s['at'] + f - s['first'] - a, s['at'] + l + 1 - s['first'] - a
                if v + slope > 0 and u - slope < b - a + 1:
                    points += [[u - slope, g], [u, low], [v, low], [v + slope, g]]
        if points:
            row['source']['gain'] = {'keys': points}
    for k in ('fade_in', 'fade_out'):
        if x.get(k + '_frames'):
            row['source'][k] = x[k + '_frames']
    sounds.append(row)
json.dump({'schema': 'air.scene3d.compose', 'version': 1, 'name': c['title'], 'width': W, 'height': H, 'fps': fps, 'frames': total, 'limit': -1.5, 'layers': layers, 'sounds': sounds},
          open(dst, 'w', encoding='utf8', newline='\n'), indent=1)
print(total, 'pictures,', len(layers), 'layers,', len(sounds), 'sounds')
