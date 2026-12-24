# Aurora 3D: the window of the 3D toolkit

A program of its own for blocking shots: a room of plain shapes, people as coloured block figures, cameras, and what
happens when. It exports clips, pictures of the empty room, and shot packages that any other program can take
([SHOT_PACKAGE.md](../SHOT_PACKAGE.md)). It knows no video model: what a model needs is a profile, which is a data file
(`profile.ai`; choose one with "Find a profile file..." in the Shot panel).

    scene-director [SCENE.json] [--packages DIR] [--profile NAME-OR-FILE]

`scene-director` is a small program (`start.ai`) that needs nothing itself. It finds the runtime of the graphics card, starts
the window (`scene-director-window`, in the same folder) and says in a message what is missing when something is. A double
click on it is enough. It also has the compiled GPU kernels kept in the editor's own folder, under `compiled`.

It needs a GPU for the 3D picture and says so when there is none; everything else still works and can be saved. Clips
need FFmpeg: `AIR_FFMPEG` / `AIR_FFPROBE`, then `PATH`, then the folder of the program. Beside the program on Windows:
`air-native-dialogs.dll` (open and save windows), `air-ui-host.dll` (copy and paste of text) and the GPU library.

## Build

    airc build toolkits/scene3d/editor/start.ai -o scene-director --mode release --provider hash.sha256=portable
    airc build toolkits/scene3d/editor/scene-director.ai -o scene-director-window --mode release --provider hash.sha256=portable --gpu-vendor VENDOR

`airc` links console programs. On Windows `editbin /SUBSYSTEM:WINDOWS` for both stops the console window.

## Working in it

File, New scene offers an empty room, two people at a table, a street corner and an interview (`starts.ai`), and every place of the
library, with or without two people, all made of ordinary things. Help, How to (F1) explains the first steps in plain words (`howto.ai`).

| | |
|---|---|
| Look around | middle button turns the view, Shift and middle slides it, wheel zooms toward the pointer, Alt and left turns it too |
| Fly | hold the right button: W A S D, Q down, E up, Shift faster |
| Sides | 5 front, 6 back, 7 right, 8 left, 9 above, 0 through the camera and back, F brings what is chosen into view. Sides are flat, without perspective, until the view is turned; 4 switches that by hand |
| Choose | click; Shift and click for several; drag a box; click again for what is behind, or for one part of a table |
| Handles | 1 move, 2 turn, 3 size. Ctrl while dragging: steps. Shift: ten times finer. Esc or right button: put back |
| Snap | the button Snap, or Alt while dragging: what is moved jumps to a point, edge or face of another thing, shown by a green mark. The page Snap says to what, and which point of it lands there |
| By key | G move, R turn, S size; then X, Y or Z for one direction (Shift and X: the plane square on it); or type a number and Enter |
| Hands, feet, head | click one on a person, then drag it: the body follows as far as its joints allow, and a dotted red line shows what is missing |
| Numbers | type, type a sum such as `1.5+0.2`, or drag the name of the number sideways |
| Time line | click the ruler to go there; drag keyframes, actions and shots; ends of actions and shots make them longer; Ctrl and wheel zooms |
| Keyframes | I sets one; with Record on every change makes one; a thing that already has keyframes gets another where you change it |

| Add page | Shift and A: ready-made things and whole places by name, kind and small picture; a click adds one |
| Seats | a person moved near a chair, bed or counter sees rings where they can sit or stand, and takes the place on letting go |
| Doors, drawers, cars | Chosen has an Open box for each part that opens, and Drive for what has wheels; with Record on, opening makes keyframes |
| Realistic view | Z: materials and light instead of blocks. Rough at once, finer while nothing changes, begun again by any change |
| Look page | materials as small balls, every value, lights, sky, sun, exposure, focus and blur; undone and saved like the rest |
| Render page | stills (PNG, EXR) and clips (MP4) in a list, with a picture of the one at work; the window stays usable |
| Models | File, Bring in a model (.glb, .gltf); File, Export the scene as a model |

All keys are in Edit, Change the keys. Every command is also in a menu. Unsaved work is copied every 15 seconds
(Edit, Settings) and offered again after a crash.

A scene that another program is building, an assistant for one, appears by itself while **File > Follow changes from outside** is ticked, or when the program was started with
`--follow`: `live.ai`, tested by `tests/live.txt`. How an assistant uses it: [../mcp/README.md](../mcp/README.md).

## Layers

Lower ones never import higher ones, and only the last two know about windows.

| Files | What |
|---|---|
| `document.ai` | the scene with undo and redo; every change is `begin`, edit, `finish`, and `finish` refuses a scene that makes no sense |
| `props.ai`, `sums.ai`, `keys.ai` | everything that can be read and set, by name and as text; keyframes and actions |
| `edits.ai` | each thing a person or program can do, as one step to undo |
| `navigate.ai`, `handles.ai`, `pick.ai`, `body.ai` | maths of the view, the handles, picking and pulling a limb |
| `starts.ai`, `howto.ai` | the scenes to begin with and the How to page |
| `looks.ai` | materials, lights and camera in the scene's notes, and as the realistic renderer takes them |
| `session.ai`, `commands.ai`, `gestures.ai`, `rows.ai` | what is chosen, the table of commands with their keys, what the pointer does in the view and on the time line |
| `snapping.ai`, `snap_ready.ai`, `snap_land.ai`, `snap_mark.ai`, `snap_page.ai` | snapping to other things: where it goes, what there is to snap to, the last digit, the mark, the page; `shape/snapped.ai` does it for parts of a shape |
| `scenery.ai`, `map.ai`, `stage.ai` | lines over the picture, the map, the GPU |
| `library_panel.ai`, `thumbs.ai`, `spots.ai` | the Add page, its small pictures, where people can sit and stand |
| `start.ai`, `warm.ai` | the program one starts; the slow first times, done beside the window |
| `real.ai`, `balls.ai`, `photos.ai`, `renders.ai`, `slices.ai` | the realistic view in short pieces, material balls, one picture of a shot in pieces, the list of renders, PNG files written in slices |
| `package.ai`, `export.ai`, `keep.ai` | shot packages, exports in small pieces, settings and unsaved work |
| `app.ai`, `panels.ai`, `studio_panels.ai`, `window.ai`, `scene-director.ai` | the window |
| `extras.ai`, `kit.ai`, `overlay.ai`, `states.ai` | where the areas join the window: pages, tools, rows, commands; what they draw and remember |
| `work.ai`, `jobs.ai` | work beside the window |
| `../animate/` | the pages Curves, Pose and Movements and the Bones tool; `../curve.ai` and `../mix.ai` play what they make |
| `acting.ai`, `physics.ai`, `moving.ai`, `physics_panel.ai` | whole actions of people; falling, cloth and hair |

A new property of a thing is a line in `props.of` with its reading and writing. Everything else that is new comes from an area:

## Adding a page, a tool or a whole area

The window has work areas along the top: Scene, Shape, Paint, Materials, People, Animate, Effects, Shots, Finish. Each shows its own pages at the
right and its own tools over the view; the list of things, the view and the time line stay. An area without a page is not shown yet. Every
page is also in the menu Go to, every tool in the menu Tools, so nothing is hidden.

An area is a folder of its own with `pub fn register(k: ref<kit.Kit>)`. Four files of the editor get one line each, nothing else is touched:

| File | Line |
|---|---|
| `extras.ai` | `mine.register(k)` in `everything` |
| `states.ai` | a field for what your pages and tools remember while the window is open |
| `jobs.ai` | which function does your work beside the window, if you have any |
| the table of keys below | your range of widget keys |

`kit.ai` has every call with its meaning. `example/` is a complete area to copy: `copies.ai` (page, tool with handle, exact number and live preview, one
step to undo, remembered settings, menu entry, work beside the window), `touching.ai` (that work, in turns) and `notes.ai` (rows in the time line, data
in the scene).

| You want | You call | Remember |
|---|---|---|
| a page | `kit.page(k, name, label, "Shape\|Paint", how, build, act)` | `how` is the how-to text: one to four short sentences, shown at the top of the page and in Help |
| more room than the page has: curves, nodes, an unwrapped surface | `kit.big(k, name, build)` | it lies under the 3D view while your page is shown; draw on a `w.surface` and take its pointer actions in `act` |
| a picture there that follows the time | `kit.big_picture(k, name, KEY, paint)` | painted with the view and the time line, also while a shot plays: a few milliseconds at most |
| a message with a button | `kit.say_with(a, words, button, command)`, `kit.say_realistic(a, words)` | the second one for changes that are seen only in the realistic view: it says so and offers to show it, unless it is shown already |
| something painted over the blocks | `kit.cover(k, wants, paint)` | after the blocks and before the lines, in the block view only; costs two more small pictures while `wants` says yes, nothing else |
| files of your own beside the scene | `kit.keeper(k, run)` | called before a scene is written, also with unsaved work; an error stops the saving |
| a tool in the 3D view | `kit.new_tool`, set its functions, `kit.tool(k, t)` | `pointer` answers false for a press that is not yours, and it chooses things as always; turning and zooming the view always work |
| lines, a brush ring, a handle, a number beside it | `overlay.ai` in the tool's `lines` | sizes are in points, so they are right with large text |
| a preview | the tool's `live`: change the picture, not the scene | it runs for every picture: a few milliseconds |
| the surface under the pointer | `kit.surface_at` | it looks at every triangle; bodies of millions of faces need a tree of their own |
| to change the scene in a drag | `kit.grab`, then `kit.again` before every change, at the end `kit.keep(a, "Words for Undo")` or `kit.put_back` | the window calls `put_back` by itself when the pointer is lost or Esc is pressed |
| to change it at once | `kit.grab`, change `kit.world(a)`, `kit.keep` | a scene that makes no sense is refused, and is as it was |
| numbers of a thing | lines in `props.ai` and `app.property_rows` | sums, undo, dragging the name and choices come with it |
| numbers of the page | `kit.number_row` and `kit.typed_number` | |
| a check box | `w.checkbox`, and in `act`: `match kit.ticked(event, KEY) { some(on) => ..., none => {}, }` | never compare the kind of the event yourself; `ticks.txt` clicks every box on every page |
| something remembered between runs | `kit.setting`, `kit.remember(a, "area.name", value)` | |
| a menu entry with a key | `kit.command` | menus: `extras.menu_name`; a key that is taken makes `editor_test` fail |
| files, a dialog, the GPU | `kit.deed` and `kit.ask`, `kit.ask_file` | at most a quarter of a second; longer work goes beside the window |
| longer work | `work.order`, `kit.order`; a function in `jobs.ai`; `kit.answers` | it runs in another thread with only what is in the order. After `order.milliseconds` it answers with `finished = false` and is called again with what it gave: that gives the bar and the Stop button |
| a small picture made bit by bit | `kit.ticker` | a few milliseconds each time; it is not called in a step that lays the page out anew, so paint what you have in `build` too |
| keys in your large area | take `w.action_surface_key` in `act` | your page gets a key first while its surface has the focus; answer true when you used it, else it is a command as always |
| rows in the time line | `kit.lane` | bars and marks; dragging them is done for you, `dropped` gets the result |

Rules: plain words; no Simple or Advanced; nothing greyed out or hidden; an exact number beside every handle; everything undone in one step;
nothing cut off at 1280 x 720 with 150 % text; no step longer than a quarter of a second; what belongs to the scene is kept in the scene.

Widget keys (`w.*` calls need one each, never the same twice; the tests look for doubles):

| Keys | Whose | Folder |
|---|---|---|
| below 40000 | the window and its own pages | `editor` |
| 40000 to 40999 | copies and notes, the examples | `editor/example` |
| 41000 to 41999, 55000 to 56999, 60000000 to 60099999 | shaping and sculpting | `editor/shape` |
| 42000 to 42999 | paint | `paint` |
| 43000 to 44999 | materials | `materials` |
| 45000 to 46999 | people and animation | `animate` |
| 47000 to 47999 | physics, also its bar at the foot of the window | `sim`, `editor/physics_panel.ai`, `editor/window.ai` |
| 48000 to 48999 | model files and storyboard | `formats`, `board` |
| 49000 to 49999 | camera | `camerawork` |
| 50000 to 50999 | nature | `nature` |
| 51000 to 51999, 75000 to 75999 | buildings | `buildings` |
| 52000 to 52999 | drive and crowd | `movers` |
| 53000 to 53999 | from a photo | `match` |
| 54100 to 54999 | add-ons | `addons` |
| 57000 to 57099 | the page First shot, the button in a message | `editor` |
| 57199 to 58199 | the list of beginnings | `editor` |
| 58200 to 59099 | effects | `effects` |
| 60000 to 60999 | text | `text` |
| 61000 to 61999 | drawing in space | `draw` |
| 62000 to 63499, 78000 to 78999 | compositing, film | `compose` |
| 64000 to 64999 | fire and smoke | `fluids` |
| 65000 to 65999 | sounds | `sound` |
| 72000 to 72999 | muscles; none used, their numbers are ordinary rows of `props.ai` | `rig` |
| 74000 to 74999 | corners, round walls, bays and towers | `buildings` |
| 76000 to 76999 | curtains, radiators and cables on the Build page | `buildings` |
| 66000 to 66099 | painting on models and people | `paint` |
| 66100 to 66199 | shots for this scene | `camerawork` |
| 68000 to 68999 | snapping | `editor/snap_page.ai` |
| 66200 to 66299 | how a thing lies in the hand | `library` |

Free are 54000 to 54099, 59100 to 59999, 63500 to 63999, 66300 to 67999, 69000 to 71999, 73000 to 73999 and 79000 up: ask, and enter yours here. `tests/keys_test.py` reads this
table and says when a folder names a key that is not its own.

Test it as a person would, with a script for `tests/drive.ai` and without the GPU while you work (`--no-gpu`); `tests/areas.txt` is the one of the
example. Useful steps: `page NAME`, `area NAME`, `tool NAME`, `press KEY`, `field KEY words`, `key Enter`, `drag V x y V x y STEPS` (parts of the view),
`drag G x z G x z STEPS c` (metres on the floor, with Ctrl), `drag L time row L time row STEPS` (time line), `K45010 x y` in the place of `V x y` for the widget with that key, `helped` (wait for the work beside the window), `finished` (also until the pages have nothing left to do bit by bit), `within MS`
(nothing took longer), `same` (the picture is painted right and no key is used twice), `picture FILE`, `expect message`, `expect value THING PROPERTY words`,
`expect things N`, `expect note NAME words`. LOOK at the pictures.

## Looks in a scene file

Everything realistic is in the scene's notes, so an older program keeps it without understanding it. On the scene (owner 0)
`studio.look` holds materials, sky, sun, camera and finish as the JSON of `studio/look.ai`. On a thing or person
`studio.material` names its material (on a group or room: of everything inside, the nearest one counts), `studio.shape`
and `studio.window` say how it is drawn, and `studio.light` makes a group a light that shines along its own downward
direction. The block pictures never look at any of it.

## Tests

- `tests/editor_test.ai`: undo, properties, keyframes, handles and whole drags against known answers. No GPU.
- `tests/snapping_test.ai`: whole drags with snapping against known answers, and how long they take in a scene of half a million triangles. `tests/snap.txt` does it in the window.
- `tests/stress.ai SEED STEPS HOME [--gpu]`: random use of the whole window; checks the scene, undo, files and memory.
- `tests/drive.ai SCRIPT`: runs a script of pointer and key input on a hidden window and saves pictures of it.
  `tests/end_to_end.txt` makes a scene with two people and two shots, saves, opens again, exports and sends;
  `panels.txt`, `timeline.txt` and `controls.txt` go through typing, the time line and the controls,
  `flat_views.txt` through the views without perspective, `new_scenes.txt` through File, New and the How to page, and
  `gpu_loss.txt` through a GPU that stops, `realistic.txt`, `renders.txt` and `models.txt` through what their names say. `realistic_clips.txt`
  exports clips that show the realistic picture. `encoders.txt` shows that never more than one video encoder is open, across the list of renders and all exports, also after a stop;
  every other script checks the same after each step. The scripts make the folders they need, below the one they are run in.
- `tests/curves.txt`, `poses.txt`, `movements.txt` and `bones.txt` go through the pages of `animate/`: keys and handles of every animated number, ready-made and own
  poses, movements on layers in the time line, and dragging a person by the joints. `animate/tests/` has the tests of what is behind them.
- `tests/paint.txt`, `paint_more.txt` and `paint_large.txt` go through the Paint area, the last with a painting of 4096 dots; `paint_real.txt` looks at paint in the realistic view.
- `../board/tests/storyboard.txt` makes a film from scenes on the Storyboard page, `sending.txt` sends all its clips (with the card).
- `tests/areas.txt` goes through the work areas and the example area, `physics.txt` through falling, cloth and hair,
  `physics_more.txt` through stopping and going on, rope, hinge and glue, cushions and clothes, `physics_files.txt` through a
  scene of an older version, saving elsewhere, opening another scene in the middle and what waits for the movement. `physics_test.ai` checks the steps behind that page without a window.
- `tests/physics_fall.txt`: somebody is shoved on the Physics page, worked out, seen where she fell in blocks, lit and realistic (pictures only with the card).
- `tests/apart_test.py` (with the card) plays the `fire_*.txt` scripts: fire worked out in a process of its own, stopped, ended once and twice, and the window
  closed meanwhile; the files have to be the same. `six_walk.txt` plays a shot with six people.
- `tests/outside.txt`: another program changes the file of the open scene; both versions are kept.
- `tests/library.txt` goes through the Add page, places, seats, doors and a car, `people.txt` through dressing people, and
  `no_freezes.txt` (with `--warm`) fails when the window stands still for longer than it says.
- `tests/muscles.txt`: how strong muscles show, tension by hand and with Record on, undo, a copy, saving and opening.
- `tests/startup_times.ai FOLDER [encoder|renderer]` measures the slow first times one by one.
- `tests/start_test.py FOLDER NAME [--window]`: what the starting program says when parts are missing, and that it opens the
  window with nothing but Windows on the path.
- `tests/real_window.py EXE DIR SCENE`: the real window off the visible screen, by messages to its own handle; measures the
  input delay.
- `tests/real_dialogs.py EXE DIR SCENE`: Windows' open and save dialogs, text on the clipboard, Ctrl and Shift, on a
  second desktop that is never shown. What is on the clipboard is put back and compared.
