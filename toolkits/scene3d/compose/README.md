# Aurora 3D: compositing

Putting pictures together after rendering: layers of pictures and films with places, masks, effects, blends, titles and sound, as plain data
in a JSON file. Our own code. Light inside is linear, in floats, and the same plan gives the same pictures every time, on as many cores as
there are. FFmpeg opens and writes films and sounds; PNG and EXR are read by our own code.

    scene3d compose help
    scene3d compose kinds glow                      what there is, with every field, its usual value and its limits
    scene3d compose new cut.json --film shot.mp4
    scene3d compose check cut.json
    scene3d compose picture cut.json one.png --frame 40
    scene3d compose sheet cut.json sheet.png --count 12
    scene3d compose film cut.json cut.mp4 --scale 2

`compose_tool.ai` is the same as a program of its own. `compose_card.ai` has the same commands and makes the pictures on the graphics card; when the card
cannot do a step it says so and stops, it never goes on with the processor by itself.

## The page Compositing

In the work area Render. Begin with a film or a picture; put films, pictures, a title, a colour, a look over everything or a sound on top; click a box under
the view and change its numbers on the page; make the film, with a bar and a Stop button. The plan is a note of the scene (`compose.plan`), so it is saved and undone with it.

The boxes are the plan drawn as a graph (`boxes.ai`): a `layer` lays its `picture` over what is `under` it, an effect that takes from a layer works on everything
up to there, `result` is what the film shows. A box can feed several others. One that feeds nothing yet is kept in the plan (`loose`). Where boxes
stand is in `spots` and `bands`; the name of a box is `node`. None of these four changes a picture.

## The page Film

All shots of the scene in a row under Finish. For each the clips that were sent (guides) and every film that came back from them (`SHOT_PACKAGE.md`, `takes`); the
newest film is used until a person picks another, a guide stands in where there is no film, and the shot's name where there is nothing. Trim both ends, cut or change
softly, let a shot's sound go on under the next one, lay a steady sound under some shots, put titles on, play it, make it one file. A take that is not right gets
a word about it and is sent again with that. The film is a note of the scene (`film.cut`); `film/line.ai` turns it into a plan as above.

## A plan

`plan.ai` begins with an example. `layers` lie over each other from the bottom up, each `from` one picture on for so many `frames`:

| | |
|---|---|
| `source` | `film`, `picture` (PNG, EXR, numbered rows with `###`), `colour`, `title`, `below` (everything under it, for effects over all), `group` (layers put together first) |
| `effects` | in order, on the source as it is: grade, curve, blur, sharpen, glow, lens, grain, vignette, key, limit, fade. Each can have `masks` of its own |
| `place` | crop, fit, move, scale, turn |
| `masks` | box, ellipse, drawn shape, ramp, objects by number, distance, colour, brightness, a picture; soft, turned round, joined |
| `mix` | opacity and blend |

Any number can have keyframes: `{"keys": [[0, 0, "sine_in_out"], [24, 1]]}`, counted from the layer's own first picture. Lengths are pixels of the plan's
size, so `--scale 2` draws the same thing twice as large. Colours are `#rrggbb` or three numbers. A word that is not known is refused with its place.

`light` says where a grade, a blend or a resize works: in `light`, which is how light adds up, or in `display` values, which is what tools for 8 bit pictures do.

`sounds` are files, loops or silence, with gain over time, fades and a low pass. Peaks over `limit` decibels are turned down for a few milliseconds. The mixing
itself is that of `sound/track.ai`. The kind `hum` is there only so that a finished film can be made again exactly: new sounds come from our models or from files.

Titles use our own plain letters: Latin with its accents, digits and the usual signs (`signs.ai`). For anything else give a font file. A letter that is missing is
named, by `check` too.

EXR files of the realistic renderer bring distances (`depth.Z`) and object numbers (`id.Y`); `lens`, `distance` and `things` use them, also through `below`.

## Files

| | |
|---|---|
| `plane.ai` | A picture as floats; light and display values |
| `kinds.ai` | Everything a plan can say, as a list; the reader and the help use it, a page of the window can |
| `plan.ai`, `reading.ai`, `writing.ai` | The data, values at a moment, JSON |
| `place.ai`, `shape.ai`, `mask.ai`, `steps.ai`, `title.ai`, `signs.ai` | Resampling, outlines, masks, effects, letters |
| `layers.ai` | One picture from its layers, without files |
| `store.ai`, `exr_in.ai`, `sound.ai` | Files in and out |
| `make.ai`, `commands.ai` | Many pictures side by side; the command line |
| `card.ai`, `card_air_kernels.ai`, `with_card.ai` | The same steps on the graphics card |
| `film/` | The film of a scene: what it remembers, its takes, its time line as a plan, how loud a sound is; its page |
| `boxes.ai`, `window/` | A plan as boxes and back; the page, what it remembers, its work beside the window |

From a program: `reading.load`, `make.begin`, `make.picture` for a view, `make.run` for all, `make.end`. `make.picture` wants films in rising order; for
jumping back begin again.

## What works

| | | |
|---|---|---|
| Plans, keyframes, what is wrong said with its place | Works | `compose_test` "plans", `command_test.py` |
| Crop, scale, move, turn; masks, from pictures too; effects; blends; titles in our letters | Works | `compose_test`: known answers for each, then random plans |
| Plain letters with accents; missing letters and font files are named | Works | `command_test.py` |
| Titles from font files | Works | `command_test.py`: size, place and covered area as another program draws them |
| EXR in: full, half and whole numbers; not packed, RLE, ZIPS, ZIP | Works | `compose_test`, damaged files too; `command_test.py`: files of another program |
| Films in and out, the right picture at the right time, sound at its place | Works | `command_test.py` |
| A real film from its cut list | Works | `from_cut.py`, `cut_check.py`: within 2 of 255 of another program's pictures, before compression |
| A plan as boxes and back, changed through the editor | Works | `boxes_test`: known shapes, random plans, random changes |
| The page Compositing | Works | `tests/compositing.txt` with `editor/tests/drive.ai` |
| The film: time line, takes in packages, loudness (997 Hz at -23 dB is -23 LUFS) | Works | `film_test` |
| The page Film | Works; sound while it plays and guide clips not tried yet | `film_setup.py`, `film.txt` |
| On the graphics card (Intel; not run on NVIDIA yet) | Works | `card_test`: every step within 0.03 of 255 of the processor's, also at 1920 x 1080; 1200 random plans within 1 |

Times for 832 x 480 on one core: 0.4 seconds a picture with a grade, 0.5 to 0.8 with a blur, a glow or grain. `lens` takes longer the larger its discs.
At 1920 x 1080 one core needs 1.7 to 2.6 seconds for a grade, a glow, grain or sharpening and 5 to 7.5 for `lens`; the card 0.07 with the way there and back.
Masks are drawn by the processor in both cases, so masks by colour or from a file still take about 0.9 seconds. 300 pictures of 832 x 480 took 29 seconds with it, FFmpeg included.

## Tests

    airc run toolkits/scene3d/compose/tests/compose_test.ai --mode release -- SEED TRIALS
    airc run toolkits/scene3d/compose/tests/boxes_test.ai --mode release -- SEED TRIALS
    card_test SEED TRIALS [WIDTH HEIGHT]
    airc run toolkits/scene3d/compose/tests/film_test.ai --mode release -- EMPTY_FOLDER SEED TRIALS
    python toolkits/scene3d/compose/tests/film_setup.py SCENE3D_EXE FOLDER        then drive film.txt in FOLDER
    python toolkits/scene3d/compose/tests/command_test.py COMPOSE_TOOL_EXE
    python toolkits/scene3d/compose/tests/from_cut.py CUT.json PLAN.json
    python toolkits/scene3d/compose/tests/cut_check.py COMPOSE_TOOL_EXE MAKE_CUT.py CUT.json PLAN.json FOLDER --fine FRAME ...
