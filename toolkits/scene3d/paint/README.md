# 3D toolkit: painting

Unwraps a body and paints it in layers: colour, roughness, metal, height and glow. By commands, by a program, or in the Aurora 3D window (work area Paint). It runs on the
processor alone. The painting lies beside the scene, and the object names it in a note, so the scene file has not changed and older programs still open it.

    scene3d new box.json
    scene3d model box.json new Box box --size 0.4,0.3,0.3
    scene3d paint box.json Box unwrap --size 1024
    scene3d paint box.json Box add fill Paint --color "#a02018" --rough 0.4
    scene3d paint box.json Box add fill Worn --color "#c8c4bc" --metal 1 --rough 0.35 --mask "edges width=0.01 amount=0.6"
    scene3d paint box.json Box look box.png --from 1,0.6,1.2

`scene3d paint help` lists every command, `scene3d paint FILE recipes` every pattern and mask with its values. `examples/paint/` has a worn metal toolbox, a wooden
crate with stencilled letters, and a face for the head of `examples/model/head.txt`.

## Files

| File | What |
|---|---|
| `surface.ai` | The body as triangles that know where they lie on the picture; which triangle each texel belongs to; nearest place, first place on a line |
| `flatten.ai`, `pack.ai`, `unwrap.ai` | Laying pieces flat; putting them side by side; seams, projections, and measuring the result |
| `sheet.ai` | Pictures in tiles of 64 x 64 texels; colours and numbers in a texel |
| `layers.ai` | Layers in words, blending |
| `recipe.ai`, `noise.ai` | Patterns and smart masks as one line of text |
| `picture.ai` | PNG and JPEG files used by layers, brush tips and stencils |
| `easel.ai` | A painting being worked on: what the layers come to, undo, carrying paint to another unwrapping, size or body |
| `brush.ai`, `spread.ai` | Brushes; bucket and gradients |
| `bake.ai` | From a detailed body to a simple one |
| `store.ai`, `fit.ai` | Files beside the scene; `frame.Mesh.paint_uvs` for renderers |
| `out.ai`, `hand.ai`, `see.ai` | PNG and `.glb`; pictures in memory with what changed; looking without a graphics card |
| `letters.ai`, `dress.ai` | Block letters of our own for stencils; putting materials into a look file |
| `whole.ai`, `many.ai` | One body out of many meshes, and its places back on those meshes in a frame |
| `models.ai`, `people.ai`, `things.ai` | Imported models; people; everything that can be painted, by one number |
| `commands.ai`, `words.ai` | The command line |
| `window/` | The Paint area of the window, below |

## Use from a program

    var e: easel.Easel = try store.load(scene_file, store.of_object(world, id), body, ink)      // or easel.start for a new one
    match brush.pick(e, ray) { some(hit) => {
      var k: brush.Stroke = try brush.begin(e, layer_id, false, a_brush, a_load)
      let _ = brush.to(e, k, hit, pressure)          // again for every move of the pointer
      let _ = hand.update(e, sheet)                  // the pictures a renderer needs, and which rectangle of them is new
      let _ = brush.finish(e, k, "Paint")            // one step for easel.undo
    }, none => {}, }
    let name: string = try store.save(e, scene_file)
    try store.give(world, id, name)

A change of the layers is `easel.begin`, any change of `e.doc`, `easel.finish`, which refuses what makes no sense and puts it back.

## What a renderer gets

- `frame.Mesh.paint_uvs`, filled by `sample.ai` for every body with a painting (`gltf/store.fill` reads the unwrapping). Vertices are split at seams, nothing is
  mirrored, and paint runs on past the rim of every island by the margin.
- PNG files (`scene3d paint FILE NAME export`), or `hand.Sheet` in memory. The top of `out.ai` says what the numbers mean. A channel nobody painted has no picture.
  Values replace those of the material.

- For films without the window: `scene3d paint FILE export-look OUT.look.json [--from A.look.json]` writes the pictures of every painted object beside the look and gives
  each a material that shows them. The paths are relative, so the folder can be copied to another machine. What a painting gives off as light is not in it: a look has no
  picture for that.

## In the window

The work area Paint has three pages and one tool. Paint: colour, what is put on, brush, stencil. Layers: the stack, masks, ground. Unwrap: seams, sizes, and
below the view the flat picture, on which the same brush paints. The tool finds the place on the surface, in the view or on the flat picture, and goes on from
there, so a stroke is as wide in one as in the other.

| File in `window/` | What |
|---|---|
| `state.ai` | What is remembered while the window is open |
| `hold.ai` | The open paintings: one step in the scene for each of theirs, undo through the scene, opening, unwrapping and packing beside the window, saving |
| `tool.ai` | One gesture, wherever it comes from |
| `view.ai` | Painted things in the block view: drawn white there, then multiplied with the paint |
| `real.ai` | The same paint in the realistic view, a moment after the last stroke |
| `pages.ai`, `layers_page.ai`, `flat.ai`, `common.ai`, `colour.ai` | The pages |

A scene names the state of a painting. After a stroke that is a name nobody else has; on saving it becomes the name of the file. Undo brings the older name
back, and the painting goes to that state. Pictures for the realistic view and paintings packed for saving lie in the program's own folder under `paint/`; what is
older than two days goes when the program starts. A scene opened on another machine makes the pictures anew.

## Imported models and people

    scene3d import car.glb room.json Car
    scene3d paint room.json Car unwrap --size 2048
    scene3d paint room.json Car brush Paint --at 0.4,0.6,1.1 --radius 0.05 --color "#ffe000"

- A model is painted as one body in its own space, at rest. Its first painting takes over what the file shows: colour, and roughness, metal and light where there are any.
  Glass and holes come out solid, and its normal map is not taken over.
- Its own places are used when no two parts lie on each other, no picture repeats and nothing is too small. When only the materials lie on each other, each gets a square of
  its own. Otherwise a sentence says why, and an unwrapping of its own goes on (`--by found`, or New places on the page).
- A person is painted on skin, top, under, bottom and shoes. Everything else lies on one spot each and keeps its colour. Who gets other clothes or another
  height is another shape: carry the paint over. Other colours of the clothes show below the paint when the scene is opened again.
- In the window the pointer is brought from where a triangle is now to where it is at rest (`window/posed.ai`), so a figure can be painted in any pose.
- `studio-shoot --close` makes people of other triangles; it refuses painted ones and says so.

## Files on disk

`scene3d-paint/` beside the scene holds paintings, tiles, pictures and shapes, each named by the hash of what is in it and never changed. An edit writes only the
channels of layers that differ. `scene3d paint FILE tidy` finds what no scene names any more.

## What works

| Feature | State | Proof |
|---|---|---|
| Seams by hand, by angle, found; pieces laid flat with little stretch | Works | `unwrap_test`: box and cylinder exact, a ball 3.5 % on the mean; random crumpled bodies with holes: no overlap, nothing mirrored |
| Packing with margin, equal texels to a metre | Works | `unwrap_test`, by exact areas and by counting texels. The margin is kept between islands, not between two arms of one island |
| Projections: box, cylinder, sphere, view | Works | `unwrap_test`. They are as stretched as such projections are |
| Paint carried to another unwrapping, size or body | Works | `paint_test` "carried"; `command_test.py` |
| A body that is only bent keeps its paint | Works | `paint_test` "carried" |
| Layers: paint, fill, pattern, picture; masks; nine blends; opacity | Works | `paint_test` "stacks" against the formulas. Picture layers are only looked at |
| Exact undo that keeps touched tiles only | Works | `paint_test` "random": back and forth to the last bit. Carrying paint over keeps the whole old picture |
| Brushes: paint, erase, smudge, clone, soften; softness, flow, spacing, mirrors | Works | `paint_test` "brushes", "movers" |
| Tilt, squash, turn, following, scatter, tips, stencils | Partly | in the random runs and the examples; no known answers |
| No line or gap across seams; nothing on the back or behind a gap | Works | `paint_test` "brushes", "hidden" |
| Bucket and gradients | Works | `paint_test` "regions" |
| Masks: edges, corners, top, height; patterns | Works | `recipe_test`. Drips, scratches, grain and spots are judged by eye |
| Baking height, normals, corners, thickness, colour | Works | `bake_test`, a hill and a wall of known shape. Baked normals are a picture of their own, not a layer |
| Files, damage noticed | Works | `bake_test` "written", `command_test.py` |
| PNG and `.glb` of one body | Works | `bake_test` "outward", `command_test.py` |
| Letters, a whole scene seen in its paint, a look with all painted objects | Works | `command_test.py`; `tests/look_check.ai` reads a look with the realistic renderer's own reader |
| `scene3d export` of a whole scene with its paint | Not yet | it writes the bodies' own colours; use `paint NAME glb` |
| In the realistic renderer | Works | its `surface_test`, on two makes of card |
| The window: drawing, layers, unwrapping, stencils, undo, saving, opening | Works | `editor/tests/paint.txt`, `paint_more.txt`, without the card |
| The window stays quick with 4096 dots | Works | `editor/tests/paint_large.txt`: no step over a quarter second. Not tried with 8192 |
| Paint over the blocks, and in the realistic view of the window | Partly | `tests/cover_test.ai` without the card; `editor/tests/paint_real.txt` needs it |
| Baking in the window | Not yet | by command only |
| Imported models: their own places, their own colours as the lowest layer, several materials, copies painted apart | Works | `models_test` against pictures of known dots, `models_command_test.py`; `editor/tests/paint_models.txt` |
| People of the style Person: skin, clothes and shoes, painted at rest or in the middle of a movement | Works | `models_test` "person", `models_command_test.py`; `editor/tests/paint_people.txt` |
| Models and people with paint in the realistic view | Partly | meshes and look files are tested; no picture was made with the card |

## Limits worth knowing

- A picture is 64 to 8192 texels wide, one for each object. A material of its own for each painted object is needed in a look: a painted model or person
  shows its paint in the realistic view, not the materials it had, such as glass or skin that light goes under.
- The masks for edges and corners look at places within `width`; one much smaller than a texel shows nothing.
- When cutters move with keyframes, an object has paint only while its faces are the ones it was painted on.
- A ball of 8192 texels with one masked layer: `export` 17 s, `glb` 22 s, both with at most 1.1 GB of memory, on a busy machine. More layers take more.
- Undo in the window keeps up to 300 steps of a painting, or 600 MB; an older step brings back the scene but not the paint.
- Recipes use 8 tasks, laying flat as well; everything else runs on one core.
