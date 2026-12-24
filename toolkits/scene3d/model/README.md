# 3D toolkit: shaping bodies

Objects of our own, made out of vertices, edges and faces: by commands, by a program, later by an editor window. A body
belongs to an ordinary box of the scene, so everything that works on a box (placing, keyframes, handles) works on it, and a
program that does not know bodies shows the box and keeps the rest.

    scene3d new cup.json
    scene3d model cup.json new Cup cylinder --width 0.08 --height 0.1 --around 48
    scene3d model cup.json Cup choose faces facing up
    scene3d model cup.json Cup inset --by 0.004
    scene3d model cup.json Cup extrude --out -0.092
    scene3d model cup.json Cup modify "bevel width=0.0012 steps=3 angle=50; shade"
    scene3d-look cup.json cup.png --from "1,0.7,1.4;front" --edges yes

`scene3d model help` lists every command, `scene3d model FILE modifiers` every modifier with its values. `FILE run SCRIPT` does a
file of commands and saves only if all of them can be done. Scripts to learn from: `examples/model/` (a mug, a chair, a
car, a staircase), `examples/model/ship/` (a freighter: `ship.txt` outside, `inside.txt` all rooms, `refit.txt` what came after her
first film), `examples/model/station/` (a ring station) and `examples/model/room/` (a sofa, a glass table, floating stairs, a book, a frame, a palm, a carved figure).

## Files

| File | What |
|---|---|
| `body.ai` | The body: lists, ids, building (`add_face`, `knit`), looking things up (`Links`), the full check (`problem`) |
| `choose.ai` | Choosing vertices, edges, faces by place, direction, kind and neighbours |
| `make.ai`, `letters.ai` | New bodies: boxes, sheets, turned profiles, tubes along curves, words |
| `move.ai` | Move, turn, scale with a falloff; relax, flatten, snap; shading, sharp edges, creases, colours, map places |
| `grow.ai`, `bevel.ai`, `cut.ai`, `join.ai` | Extrude, inset; bevels; loop, plane and knife cuts, subdivide, connect; merge, bridge, fill, dissolve, delete, split, mirror, normals |
| `solid.ai` (with `exact.ai`, `points.ai`, `flat.ai`, `rings.ai`) | Union, difference, intersection without rounding |
| `snap.ai` | What a pointer means among many things: the point, edge or face to snap to |
| `sculpt.ai` | Brushes that push the surface about, with mask and mirrors, quick on millions of faces |
| `smooth.ai`, `thin.ai`, `cells.ai` | Smooth subdivision with creases, fewer triangles, even faces |
| `list.ai`, `modify.ai` | The list of modifiers as text and as a table; working it out |
| `show.ai` | To drawing meshes: triangles, normals, one mesh for each colour |
| `history.ai` | Undo that keeps only what differs |
| `store.ai`, `bodies.ai` | Body files; bodies of a scene: hold, work out, draw, put into an object |
| `squeeze.ai` | The packing of body files (zlib format) in our own code: no library is needed beside the program, and older files open |
| `panels.ai`, `stain.ai` | Faces into plates with seams; dirt and dust as colour |
| `boxes.ai` | A scene with each hollow body as small boxes along its surface: what warnings and way-finding look at |
| `tidy.ai` | Removing body files that no scene names any more |
| `commands.ai`, `look.ai` | The command line; pictures of what was built |

A script may run others beside it, each with its own values: `run OTHER.txt --with "NAME=VALUE;NAME=VALUE"` puts the values where OTHER says
{NAME}; a line `usual NAME=VALUE`, not the first of the file, says what stands there when nobody gives one. `strip` clears a ready-made
thing of its blocks and keeps its groups, hinges and spots, so a detailed form can take the place of the plain one.

## Use from a program

    var steps: history.History = history.history(100)
    var before: body.Body = history.begin(b)
    match grow.extrude(b, space.vec(0.0, 0.1, 0.0)) { ok(_) => {}, err(words) => { ... }, }      // b is as it was when refused
    let _ = history.finish(steps, before, b, "Extrude")

An operation works on what is chosen, answers `result<unit, string>`, and leaves a whole body or an unchanged one.
`modify.apply` and `bodies.dress` never change what is kept.

For a scene: `library.Library` holds the bodies (`lib.bodies`); `gltf/store.fill` reads them, `sample.build_with` and
`view_frame_with` draw them. `bodies.open` gives an object's body to work on, `bodies.give` puts one into an object,
`bodies.fit` makes the box fit after a change of modifiers, `bodies.save` writes bodies before the scene is saved. A scene
names a body by its content, so copying a scene for undo is enough: the old body is still held. While a tool is being dragged
work on one body with `history`, and `give` it when the drag ends: naming a body of a million faces takes a second.

## Sculpting

    var clay: sculpt.Clay = sculpt.begin(b)                       // looks at the whole body once
    var shown: sculpt.Drawn = sculpt.meshes(clay, b, key)         // the body in pieces of 8192 faces, to draw
    ... pointer down or moved:
    match sculpt.pick(clay, b, ray) { some(hit) => { let _ = sculpt.touch(clay, b, brush, hit, way, 0.2) }, none => {}, }
    let _ = sculpt.renew(clay, b, shown.meshes)                   // writes only the pieces under the brush
    ... pointer up:
    let _ = sculpt.finish(clay, b, steps, "Draw")                 // one step of the ordinary undo history

Brushes: draw, smooth, grab (`hold`, then `pull`), inflate, crease, flatten, mask, unmask. `sculpt.stroke` does a whole stroke along
points, `sculpt.undo` and `redo` keep the clay right. Without a window: `scene3d model FILE NAME sculpt BRUSH --at "P;P" --radius R`;
`examples/model/head.txt` is a person's head made from a ball that way. The number of faces does not change while sculpting, so
start with enough of them where the detail goes (`subdivide`, `modify "remesh size=...; smooth levels=1"`).

## Files on disk


`scene3d-models/NAME.body` beside the scene; NAME is the hash of what is in it. To move a scene, move its folder; `store.carry`
takes the bodies along when it is saved elsewhere. Old bodies stay there after an edit.
`scene3d model FILE tidy` says which of them no scene, copy or backup in that folder or below names any more, `--remove yes` removes
them. Anything it cannot read stops it, and bodies younger than an hour stay.

## What works

| Feature | State | Proof |
|---|---|---|
| Faces with any number of sides, ids, choosing, full check | Works | `shape_test`, `edit_test` (check after every random step) |
| Triangles of hollow and bent faces | Works | `shape_test` "hollow faces" |
| Exact undo and redo | Works | `shape_test`; `edit_test`, every random run |
| Move, turn, scale, falloff, snap to a grid, flatten | Works | `shape_test` "moving"; relax and swell only in the random runs |
| Extrude, inset | Works | `shape_test` "extrude and inset"; `edit_test` |
| Bevel of edges and corners, several rows | Works | `edit_test` "bevels". Corners of uneven width are rounded by eye, not exactly |
| Loop cut, plane cut, knife, subdivide, connect | Works | `edit_test` "cuts" |
| Merge, bridge, fill, dissolve, delete, split, mirror, symmetrise, normals | Works | `edit_test` "joining" |
| Union, difference, intersection | Works | `solid_test`: by hand, and random bodies whose volumes must agree |
| Modifiers, apply, clear errors | Works | `modify_test`, `command_test.py` |
| Smooth surfaces with creases, fewer triangles, even faces | Works | `modify_test` |
| Letters | Works | `modify_test`; TrueType only: no font with cubic outlines (.otf) has been tried |
| Tubes, turned shapes | Works | `shape_test` "new bodies" |
| Drawn anew only when something changed; cutters on keyframes; undo in a scene | Works | `modify_test` "bodies in a scene" |
| Out to glTF and back | Works | `command_test.py` (size only; worked out at one moment, without map places) |
| Body files, damage noticed | Works | `modify_test` "body files", `command_test.py` |
| Snapping to a point, an edge, its middle, a face or its middle of any other thing | Works | `snap_test`: by hand, and random boxes against a look at every corner; `../editor/tests/snapping_test`: whole drags. Models from files, people and plants as they are drawn, to seven digits |
| The nearest corner and edge of one body (`move.nearest_vert`, `nearest_edge`) | Works | `snap_test` |
| Map places (UV) | Works | reach the drawing meshes, split at seams: `shape_test` "map places"; box map in metres, round map; the flat one only in passing. No unwrapping |
| Colours that change inside a face | Partly | `paint-verts`; `show.blended` puts them on the vertices (`shape_test` "colours inside a face"). `Bodies.blend` turns it on; it is off until the renderers blend them, and such a face gets the middle of its colours |
| In the editor window | Not yet | it draws bodies once it passes a filled library; it has no tools for them |
| Sculpting: draw, smooth, grab, inflate, crease, flatten | Works | `sculpt_test`: known answers for each, then random strokes; `examples/model/head.txt` |
| Mask, mirrors, exact undo of strokes | Works | `sculpt_test`; a body that was the same on both sides stays so to twelve digits, whatever the strokes |
| More faces where the brush needs them | Not yet | subdivide or remesh first |
| Removing body files nothing uses | Works | `command_test.py`: copies, backups, a cut-off scene and one with two bytes to a letter keep theirs |

## Speed

Milliseconds on one processor core, `tests/speed.ai`, a ball of about so many four-sided faces:

| | 10 thousand | 100 thousand | 1 million |
|---|---|---|---|
| To a drawing mesh | 4 | 36 | 494 |
| Move a part with a falloff | 0.4 | 5 | 126 |
| Extrude some faces | 2 | 21 | 266 |
| Copy for undo, keep the step | 0.8 | 6 | 88 |
| Cut in half and close | 3 | 28 | 370 |
| Difference with a plain box, one core | 33 | 324 | 4100 |
| ... all cores (24 threads) | 37 | 147 | 1850 |
| Difference of two such balls, one core | 70 | 654 | 8500 |
| ... all cores | 35 | 298 | 4200 |
| Smooth subdivision up to it | 0.8 | 9 | 97 |
| Reduce to a tenth | 29 | 384 | 7400 |
| Remesh into as many | 57 | 591 | 9000 |
| Pack for a file | 24 | 210 | 2800 |

Sculpting, for one touch of a brush, with normals, box tree and undo kept up:

| | 10 thousand | 100 thousand | 1 million |
|---|---|---|---|
| Look at the body once, first meshes | 5 | 63 | 610 |
| Vertices under a small brush | 18 | 168 | 1668 |
| Any brush, small | under 0.1 | 0.1 | 0.2 to 0.6 |
| Vertices under a large brush | 151 | 1508 | 15178 |
| Any brush, large | under 0.1 | 0.1 to 0.4 | 1 to 4.4 |
| Large draw, mirrored | 0.1 | 0.8 | 11 |
| ... once, before the first mirrored touch: who is whose twin | 1 | 19 | 380 |
| Pieces written again after 40 touches, large | under 0.1 | 1.4 | 6.4 |
| Keep a stroke of 40 touches, large | under 0.1 | 0.9 | 8 |
| Undo it | 0.2 | 3 | 38 |

A touch costs about 0.3 microseconds for each vertex under it, whatever the size of the body, so a screen refresh has room for some
fifty thousand vertices on one core. Nothing here calls for the GPU so far.

## Limits worth knowing

- Solids need closed bodies. They work on a grid of 2^28 steps over both together, so new points are good to about a hundred
  millionth of the size; new vertices nearer than a millionth of it are merged.
- A bevel is refused where more than two faces share an edge, and where it would use up a side; the modifier makes it fit.
- Two objects that `combine` with each other in a ring are told, not drawn.
- Each drawing copies the meshes of its bodies.
- `combine` as a modifier uses one core: the `thread` effect would spread to everything that draws. The commands use all.
- The mask holds parts still under brushes only; other operations move them.

## Tests

    airc run toolkits/scene3d/model/tests/shape_test.ai --mode release
    airc run toolkits/scene3d/model/tests/solid_test.ai --mode release -- SEED TRIALS
    airc run toolkits/scene3d/model/tests/edit_test.ai --mode release -- SEED TRIALS
    airc run toolkits/scene3d/model/tests/modify_test.ai --mode release -- SEED
    airc run toolkits/scene3d/model/tests/squeeze_test.ai --mode release -- SEED TRIALS
    airc run toolkits/scene3d/model/tests/sculpt_test.ai --mode release -- SEED TRIALS
    airc run toolkits/scene3d/model/tests/snap_test.ai --mode release -- SEED TRIALS
    python toolkits/scene3d/model/tests/command_test.py SCENE3D_EXE
