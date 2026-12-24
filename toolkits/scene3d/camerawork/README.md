# Camera work

Real rigs, lenses, framings that find a free place, and coverage: from people who already act in a scene to cameras and shots, cut
together. Everything it makes are ordinary cameras, keyframes, shots and notes of the scene, which can be changed afterwards.

    scene3d camera cover film.json --style calm-drama        cameras and shots for what is acted
    scene3d camera takes film.json                           the shots a director would take of it, one by one
    scene3d camera list film.json                            the shot list; --as table|json|storyboard
    scene3d camera plan film.json floor.png                  the floor with the cameras, the people and the line
    scene3d camera check film.json                           what an editor would object to
    scene3d look film.json sheet.png --count 3               see it

`scene3d camera help` has every command and option.

## Coverage

Act the scene first (`say`, `add walk`, `take`, `sit` ...), without a shot. `cover` then

1. chooses whole clips, because a video model takes only certain numbers of frames (the profile says which), and the cuts inside
   each: as a line begins, in a movement, as a hand goes out, to whoever listens, on a beat;
2. chooses for each piece whom to show and how large: everybody, two, one, past a shoulder, a listener, a thing a hand goes to, what
   somebody sees, or somebody who walks, followed or accompanied;
3. finds a free place for each camera on one side of the line, and never cuts to nearly the same picture.

What it could not do as wished it says: `Ana moves: The camera stands 9 degrees further to the right: there Lamp 2 is in the way.`
The same `--seed` gives the same film, another one another version. `--replace yes` takes the last coverage out first.
`--only single,reaction` allows only some kinds of shots, `--one-shot-clips yes` makes no cuts inside clips.

Styles are data (`styles.ai`): `calm-drama`, `thriller`, `comedy`, `documentary`, `action`, `music-video`. `scene3d camera styles
thriller` prints one as JSON; change the copy and give its file name to `--style`.

A song: `--song music.wav --song-at 2` cuts to its beats. WAV is read here, anything else through FFmpeg.

A silence of more than 1.2 seconds after a line is held on one face; how firmly, each style says (`hold` in its JSON, 0 to 1; a music
video does not). Hold another time with `scene3d camera hold FILE WHO --start 8.5 --duration 2`; `--off yes` lets it go. Two who stand in each other's
arms are held together, not one of them.

## Shots for this scene

`takes` makes shots by themselves instead of a cut film: the place, everybody, whoever comes in, walks or drives, past the shoulder both ways,
a face for each at the line that matters most, a close one of what is touched, put down or handed over, and a last one. What happens is read from the scene.

- Each is one pass of the video program (124 frames for H3) or shorter, and lies in the time line where it happens; they may overlap. `Send all
  shots` takes them as they are, in this order.
- They share one side of the line, that of the shots that are there already; looks meet; the size changes from one to the next; no head is cut or
  hidden, but the one whose shoulder it is; nothing stands close before the lens; in a room the camera stays under the ceiling.
- In a car the camera is fixed to it. Whoever is never in a shot's picture is hidden in it, or the prompt would tell of them.
- What makes no sense or cannot be seen is left out, with a sentence why. A line matters by how it is said, a question or a cry, a silence
  after it, and being the last.

    scene3d camera takes film.json --only faces,hands --many 5 --length 3 --without Ben --replace yes
    scene3d camera takes film.json --out yes                 takes them out again

Without `--replace` all shots that are there stay. A length the video program does not take is made as asked, and said.

## Framing

    scene3d camera frame film.json CAMERA medium-close --on Ana --angle 30 --line Ana,Ben --side same --time 2 --until 6

Sizes are counted in body heights at the person, so 1.7 m people fill a medium shot (0.56 of a body) the same at any lens:
extreme-wide 4.2, wide 1.9, full 1.24, medium-full 0.8, medium 0.56, medium-close 0.38, close-up 0.24, extreme-close-up 0.115.
An upright picture is wider than that where a face would not fit between its edges. The top of the head gets its usual room, whoever
looks aside stands on the third behind the look, and the eyes count in the nearest size.

## Rigs

`tripod slider dolly jib crane stabiliser handheld handheld-walking handheld-running shoulder car-mount drone cable`, each with how
far, fast and hard it can go, how high it reaches, how late its operator is and how restless it is (`rig.ai`).

    scene3d camera play film.json CAMERA push-in --rig dolly --start 0 --duration 5 --by 0.8
    scene3d camera play film.json CAMERA track --rig handheld-walking --who Ana --start 0 --duration 5

A move that is too far for the rig in that time, or that would go through a wall or a person, is made shorter and says so. Moves start
and stop softly. `follow` turns with somebody, `track` goes along; both a moment late, and the steps of whoever carries the camera are
in the keyframes. The horizon is level unless `lens --dutch` tips it. Shakes are the camera's own `--shake`, set by the rig.

## Lenses

The scene keeps one number, millimetres on a frame 36 mm wide. `lens --mm 35 --format super-35` takes a real lens on a real format,
anamorphic ones included, and prints what it is like and what is sharp. `play dolly-zoom` keeps what the camera looks at as large as it
was. `rack` pulls the focus. `reshape SHOT --aspect 9:16` makes the same shot in another shape.

Format, stop and focus are notes on the camera (`format`, `stop`, `focus`), because block pictures are sharp everywhere: `lens.focus_at`
and `lens.stop_of` give them to a renderer that can use them, and the prompt says them. A renderer asks for them in one call: `lens.sharp_at` (the focus, and how fast things get blurred away from it)
or `optics.dress`, which sets focus and stop in a look of `scene.look`. A camera without a stop or a focus changes nothing.

## From a program

| Call | |
|---|---|
| `cover.make(world, ask)` | cameras and shots; `cover.ask` fills an ask, the answer has the clips as lists of shot ids, and the notes |
| `takes.make(world, ask)`, `takes.clear` | shots one by one; `takes.ask` fills an ask, the answer has their ids and what was left out. Their note `setup` begins with `take=` |
| `cover.clear`, `cover.keep`, `cover.kept` | take coverage out; write down and read which shots make a clip |
| `solve.solve(world, wish)` | a place for a framing; `solve.wish` fills one. Changes nothing |
| `rig.play`, `rig.set_rig`, `rig.tilt_horizon`, `rig.faults` | moves on a rig; what a rig could not do |
| `lens.set_focus`, `set_stop`, `set_format`, `depth_of_field`, `scene_lens`, `pixels_for` | lenses |
| `reshape.reshape(world, shot, width, height, name)` | another shape |
| `review.sequence(world, shots)`, `review.shot` | warnings like those of `check.ai` |
| `report.rows`, `as_words`, `as_table`, `as_json`, `as_storyboard`, `floor` | lists and the plan |
| `report.floor_of` | the plan with its measures, also just as large as an area and round the people and cameras only |
| `first.on_pavement`, `first.best_indoors`, `first.seen_from` | the place of a first shot in a street or a room, judged in upright, wide and cinema: nothing large before the lens, and depth |
| `lens.sharp_at`, `optics.dress` | stop and focus for a renderer |
| `music.beats(sound)` | beats of a sound |

Those that change a scene leave it as it was when they refuse; for undo call `scene.remember` before. Notes they leave: `rig`, `stop`,
`focus`, `format`, `pull` on cameras, `setup` on shots (what it shows, how, and why it was cut there), `coverage` on the scene.

## In the window

Work area Shots (`window/pages.ai`; keys 49000 to 49999):

- **Coverage**, at its top **Shots for this scene** (`window/takes_page.ai`, keys 66100 to 66199): which kinds, how many, how long, `Make the shots`,
  `Take them out`, and what was left out. From when, who and the shape of the picture are those of the page. Below it a style or a style of your own, who it is about, from when and how long, the shape, a song; `Another version`; and
  holding a face, which has a row of its own in the time line to drag. It runs beside the window and is one step to undo. When the
  scene was changed meanwhile, nothing is put in and it says so.
- **Shot list**: all shots, and under each what an editor would object to. The floor from above is under the view: click a camera
  there, or a shot in the list, to go to it. Saves the list as a table and the plan as a picture.
- **Framing**: a size for whoever is chosen, round them, from above, past a shoulder, on the same side of the line; the shot in
  another shape. A framing removes the camera's keyframes and says so.
  Outdoors, by day, it says when the face of the one who is chosen lies in the shade, and where the nearest sun is, or when the sun stands
  behind them (`sunlight.ai`, with the sun the renderers have).
- **Rig and lens**: the rig, a move with its amount, the lens, stop, focus, a pull of the focus, the horizon.

## Limits

- Coverage is about people. A scene with nobody in it is refused; so is more than ten minutes at once.
- Things are boxes to it: a round table blocks the corners it does not have. Panes of glass block the view.
- At most six people are covered at once, the busiest. With three or more there is not always a place on the right side of every
  line; then the line of those who are seen counts.
- When people walk through the line it moves with them: the next shot keeps the side on which the last one ended.
- It does not know what a line means. It holds long silences; a short pause that matters has to be held by hand.
- `track` keeps its direction; it does not swing round with somebody who turns a corner.

## Tests

    airc run toolkits/scene3d/camerawork/tests/camerawork.ai --mode release -- 7 60       the seed, and how many random scenes
    python toolkits/scene3d/camerawork/tests/commands_test.py SCENE3D_EXE
    airc run toolkits/scene3d/camerawork/tests/first_test.ai --mode release -- 12       first shots of streets, towns and furnished flats
    airc run toolkits/scene3d/camerawork/tests/takes_test.ai --mode release -- 40       shots for this scene; how many random scenes
    drive toolkits/scene3d/camerawork/tests/takes.txt --no-gpu --home EMPTY_FOLDER --size 1600 900       the same in the window
    drive toolkits/scene3d/camerawork/tests/pages.txt --no-gpu --home EMPTY_FOLDER --size 1600 900       the pages; see its first lines
