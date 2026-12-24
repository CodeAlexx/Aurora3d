# 3D toolkit: cars in detail

A low mid-engined sports car, made for paint that mirrors its surroundings. It is not built from faces that were pushed into shape: its skin is
one smooth function (`form.ai`), put together from sheets of numbers seen from above, from the side, from the front and from behind. The skin is
turned into triangles whose vertices lie on it and carry its own direction, and is then cut along drawn lines into panels, panes and openings.

    scene3d-car see car.png clay 0.014          six views in clay; `along` and `across` show striped light mirrored in the paint
    scene3d-car see car.png along 0.014 near    one large view from low in front
    scene3d-car check - clay 0.03               how far every part reaches out through the skin, in millimetres
    scene3d-car add scene.json "Black car" 2 0 -30 0.012 "#050506"      into a scene; the materials for its look are written beside it
    scene3d-car materials "Sports car" car.json                         materials for the library's car, to put into a look
    scene3d-car night night.json                a wet shopping street at night round it, ready for studio-shoot

The car faces +Z, stands on y 0, and z 0 is halfway between its axles. About 4.57 m long, 1.95 m wide without mirrors, 1.2 m high.

## From the library

    scene3d add scene.json sports-car "Sports car" --at 2,0,0          in blocks, for scenes that guide a video model
    scene3d detail scene.json "Sports car"                             in detail; `--on no` goes back to blocks

On the Add page it is under vehicles; the tick "Vehicles and animals in detail" gives the detailed form at once. The scene keeps the blocks and
a note; whoever draws the scene draws the detailed car in their place, **in every view, block pictures and block clips included**, so leave it
off for clips that guide a video model. Everything that moves the blocks moves it, each wheel by its own group. It has 1.4 million triangles, and
building it takes many seconds. A window never waits for that: the blocks stand there, the car is built in another thread and written into the
window's own folder, and is then taken in one small sheet at a time, for the realistic view as well. The next time it is only read. Clips and
renders wait for it by themselves. A program without a window builds it for its first picture, every time it is started. A coloured "body" block gives the paint; else it is black.

`scene3d-car add` is another way: it writes the detailed meshes beside the scene, one object for each material, without blocks. Its wheels do not turn by themselves.

| File | What |
|---|---|
| `spline.ai` | Smooth sheets from few numbers, evened; closed outlines and the distance to them |
| `form.ai` | The shape: change the car's lines here |
| `skin.ai` | From the shape to triangles; cutting, thickness with rounded edges, cups under holes; checks for closed and alike |
| `bits.ai` | Turned parts, tubes, soft blocks, spokes, a whole wheel |
| `sports.ai` | Where the lines run, all parts by name and by what they are made of; `steer` turns the front wheels |
| `doors.ai` | The hinges, the inside of the doors, the opening in the body and the lining of the cabin; which part is drawn while the doors are shut and which while one is open |
| `plain.ai`, `coat.ai` | The library's recipe in blocks; the detailed car in the place of those blocks, and its files |
| `window/` | Building beside the window (`beside.ai`), what the window does with it (`page.ai`), the realistic view (`real.ai`) |
| `into.ai` | Meshes into a scene; from the library; materials for a look |
| `night.ai` | The street, its lights, the pictures of the wet road |
| `see.ai` | Quick pictures on the processor |

To change a line: edit its numbers, look at `clay`, then at both kinds of stripes. A stripe with a kink is a dent in black paint.

| Feature | State | Proof, or what is missing |
|---|---|---|
| Plates closed, faces looking outward, all directions the skin's own, both sides alike, size, wheels round and on the ground, nothing sticking out | Works | `car_test`, at 0.03 m only |
| In blocks from the library, all allowed sizes, wheels that roll | Works | `tests/library.ai`, `car_test` |
| In detail in the place of its blocks, same space, driven, a wheel missing, things put into it | Works | `car_test`, on the meshes |
| Materials for a look | Partly | `scene3d-car add` was rendered; the list for the library's car was not |
| Steered front wheels, with their calipers | Works | `doors_use_test`: by hand and driven round a bend, in the library's car |
| People sitting in it | Works | `tests/library.ai` (1.5, 1.75 and 2 m), `car_test`. Nobody puts their hands on the wheel by themselves |
| Kept in files, a damaged one noticed | Works | `car_test` with a folder |
| The window never stands still for it: first time, from its files, a damaged file, deleted or closed while it is built | Works | on an Arc Pro B70 `editor/tests/car_first.txt`, `car_damaged`, `car_gone`, `car_closed`: no step over 155 ms |
| The same in the realistic view | Works on a quiet computer | `car_shown.txt`, 14 runs: no step over 220 ms. On a computer 70 to 100 percent busy one step now and then took 0.4 to 1.8 s, also with only blocks in the view |
| A block clip with it | Works | `car_again.txt`, 124 frames, looked at. One step of the export took 1.7 s, which is not explained |
| Doors that open, with a finished inside | Works | `doors_test`: at every half degree no part of the left door goes through anything (the right one is its mirror image), looked into from 60 places nothing is seen from its back or through |
| The same from the page, the command line and on keyframes, in blocks and in detail; getting in and out through them | Works | `doors_use_test`, `editor/tests/car_doors.txt` |
| Shut, the car is drawn as before it had doors | Works | `doors_test`: the very same triangles as `sports.ai` alone |
| Metal flake in the paint | Not yet | the renderer has none |

Two people sit in it: `scene3d place scene.json Ana sit-on "Sports car.seat"`, and `seat 2`. The block car is open over the seats and has no panes
before or beside them, so that they are seen, also from ahead; the detailed one is drawn without its panes in block pictures and clips while somebody sits in it, and with them where the renderer looks through glass; somebody of 2 m looks out a little, also through the roof of the detailed one.

## Doors

On the page Chosen, under "Opens: 0 is shut, 1 is open", Door is the left one and Door 2 the right; the diamond beside the number sets a keyframe. Or

    scene3d open scene.json "Sports car" door --to 1                                          as it stands
    scene3d open scene.json "Sports car" door --from 0 --to 1 --start 2 --duration 1.2        opening
    scene3d get-in scene.json Ana "Sports car" --start 1                                      walks there, opens, sits down, shuts it

1 is 62 degrees. In blocks a door is the group `NAME-door`; whatever is put into it goes along. A car from before this has none and stays shut until it
is given its size again (a number under Size on its page, or `scene3d set`). As long as both doors are shut everything is drawn that was always drawn;
while one is open, the lining of the cabin, the walls of the opening and the insides of both doors take the place of what was never made to be looked
at. At that moment a joint of 4 mm appears at the front upper corner of the doors: that corner stays on the body, because it would swing into the
foot of the screen's post. Whoever gets in waits 0.55 m beside the car (`library/acts.ai`, `door_for`), within reach of the opening door, which sweeps
through them there; that is so with the saloon's doors as well. After a change to the shape run `doors_test`: it tells what goes through what, and where.

**After any change to the shape** `car_test` with a folder says that the car is another one: raise `MADE` in `coat.ai` and set `MARK` to the number it
tells. Files made by older programs are then left alone and new ones are made.

## Next

What is wrong in the night picture of 2026-12-22 (`scene3d-car night`):

- The front is too dark: the bars of the grille do not show, and the lip under the nose catches only a thin line.
- The rough road in the foreground is an even grey-brown without grain.
- The house at the end is a flat wall with a row of equal windows.
- A round grey shape is mirrored behind the side intake; nobody has found out what it is.
- The panel of the tail is plain. No haze round the lamps, only a glow made by the lens.

What gives it away close by in daylight, in a built street:

- Reflections on the panes are jagged, triangle by triangle: thin glass is mirrored by its flat faces (`studio/path_air_kernels.ai`).
- The upper edge of the side intake is ragged.
- The windows are so dark that the inside hardly shows; tyre walls and brake discs are plain.

    airc run toolkits/scene3d/cars/tests/car_test.ai --mode release -- NEW_FOLDER
    airc run toolkits/scene3d/cars/tests/doors_test.ai --mode release
    airc run toolkits/scene3d/cars/tests/doors_use_test.ai --mode release
    airc build toolkits/scene3d/cars/tests/doors_look.ai -o doors_look      quick pictures with the doors open
