# Aurora 3D: materials

Surfaces made by formula: a graph of small steps as plain data, a compiler that turns it into a short list of numbers, one
interpreter that runs this list on the card and on the processor, and 267 named materials in 19 families. No pictures are
needed, nothing repeats, everything has its real size in metres. All of it is our own code.

## Use from a command line

    scene3d material list [FAMILY]
    scene3d material show "oak, oiled"                                   its controls, steps and cost
    scene3d material picture "oak, oiled" oak.png --set "wear=0.3 ring=0.008"
    scene3d material sheet woods.png --family wood
    scene3d material write "oak, oiled" mine.material.json               then change it and use it by its path
    scene3d material bake "brick wall, red" brick --across 2 --texels 2048    colour, roughness, bump and normal pictures
    scene3d material check mine.material.json
    scene3d material kinds                                               every step there is

`materials/material_tool.ai` is the same without the rest of `scene3d`. Everything runs on the processor.

## A material

A JSON file; `compile.ai` begins with an example. `controls` are what a person turns (a number with its range, or a
colour). `steps` are lines such as `tile = bricks at=floor long=size tall=size gap=0.003`, each a box of a graph: a name, a
kind, and fields. Fields take numbers, sums over the controls (`size*0.5`), or earlier steps. Steps of the first sort make places
(`place`, `bend`), the second values (`clouds`, `ridges`, `lumps`, `cells`, `bricks`, `weave`, `rings`, `veins`,
`scratches`, `spots`, `drops`, `waves`, `where`, `chance`, `add`, `multiply`, `smaller`, `larger`, `power`, `ramp`, `mix`, `level`),
the third put something on the surface (`colour`, `stain`, `shade`, `rough`, `metal`, `coat`, `sheen`, `skin`, `glass`, `height`, `glow` ...).

Every material also has `wear`, `wetness` and `own_colour` (how much of the thing's own colour, or that of its vertices, it takes for its main one). Wear lets `under` through, on edges of the thing's box and high places first, in flakes or
(`fades`) little by little. Wetness darkens what soaks (`soaks`), lays a film on it, and lets water stand in the low places of level ground.

A material that does not make sense is refused with the step and field that are wrong.

## Other graphs than materials

`graph.ai`, `edit.ai` and `window/graphs.ai` know nothing about surfaces. Whoever has boxes of another sort makes two things:

- A `graph.Set`: the list of kinds (`graph.kinds_from`), the marks in it that are no lines (`k0`, `col`), how long the line of a box may be, what the sorts are called, which sort ends a graph (none when every box gives something), what each
  kind is for, and a function that refuses what makes no sense. Every function of `edit.ai` takes it first. A field takes a line when its slot
  is `at`, `a`, `a?`, `b0`, `c0`, or `@t` and `@t?` for any sort with the letter t. A mark that is neither is named in the window instead of the graph. `compile.set` is the one of materials.
- For the window a `graphs.Host`: 220 widget keys and 70 labels of its own, the Set, and five functions: the open graph's words, its name, how it is read, and what
  happens with a changed graph and with moved boxes. Then `graphs.build_graph` for the large area, `build_box` for the chosen box on the page, `act` and `tick`.

`graph.read_bare` and `write_bare` are for files without `under`, `relief`, `soaks` and `view`, which only materials have; there they are refused.
`tests/edit_test.ai` has a small second Set.

## In the window

The page Surfaces in the work area Materials (`window/`). Choose a thing, click a picture of the library: the thing is made of it. Sliders,
exact numbers and a palette change it; a ball shows it at once. Below the view is the graph: put in a box by what it does ("noise", "tiles"), draw a line from
one box to another, move, name and group boxes, take them out. Nobody needs that part. Everything is one step to undo.

The material is kept in the scene as the note `materials.graph.NAME`. For the realistic view it is also a material of the scene's look, whose `surface` is
the material itself. It is seen in its mean colour at once and with its pattern as soon as this computer has the pictures, a few seconds later.
Whatever page is shown, the window finds or makes the pictures of the scene it has open, so a scene from another computer needs nothing from anybody.

## In a look file

    {"name": "hull", "surface": "painted hull, cream", "surface_controls": "own_colour=1 wear=0.05", "picture_size": 8}

`surface` is a built-in name, a `.material.json` file beside the look, or the material's own text; `picture_size` is about how many metres the picture shows
(left out: as usual for it). What the look says besides (`colour`, `roughness`, `bump`) stays. studio-shoot and shaded-shoot make the pictures
before the first ray and keep them; the second time they are there. With `own_colour=1` the picture is nearly white and the renderer multiplies it with the
thing's own colour or the inks of its vertices, so one weathering does for every plate.

## Pictures

`pictures.ai` makes colour, roughness, bump and, where some of it is metal and some not, metal pictures. They repeat without a seam: what is laid in rows gets a
whole number of rows, the same tile lies on both sides of the edge, and the first eighth goes over from what would lie beyond the far end. The folder is
`AIR/scene3d-materials` beside the person's other local program data; file names hold two hashes over everything a picture depends on. Water and
other coats that differ from place to place go into the roughness, because the renderers take one coat for a whole thing. All this goes away
when the renderers run materials themselves.

## Use from a program

| Call | What it does |
|---|---|
| `library.list`, `families`, `material(name)` | The built-in ones; one of them as a graph of its own |
| `shelf.open_(name or path)`, `view_of`, `lies` | One material; how many metres a picture of it should show; whether it is a ground |
| `shelf.controls(g)`, `change(g, name, value)` | Sliders. `change` gives back the old value: calling it with that is the exact undo |
| `shelf.made(g, settings)` | The compiled material with its means measured |
| `shelf.together(codes, buffer)` | Many in one buffer, and where each begins |
| `shelf.picture_of(code, size, view, lying, seed, threads)` | The small picture, r g b bytes |
| `pictures.dress(look, folder, threads)` | Fills in the pictures of every material of a look that names a surface |
| `pictures.begin`, `go_on`, `finish`, `keep`; `ready` | The same for one material, bit by bit or at once |
| `edges.fill(mesh, 30)` | frame.Mesh.edges: which sides of the triangles are sharp or hollow |
| `run.room()`, `run.surface(...)` | The 24 numbers of one place on the processor, for painting and baking |
| `edit.boxes`, `rows`, `add`, `take_out`, `connect`, `set_field`, `rename`, `move_to`, `group`, `tidy`, `find_kinds` | Changing a graph box by box. Each gives a changed copy or a reason; the old graph is the undo |
| `compile.kinds()`, `graph.step_of`, `line_of`, `compile.problem(g)` | What a graph editor is made of |

On the card: `ops_air_kernels.surface(code, start, p, n, low, high, world, grain, seed, tint, flags, o)`. The 24 numbers in `o`, agreed with
the realistic renderer and the painting: 0-2 colour (linear), 3 roughness, 4 metal, 5 coat, 6 its roughness, 7 its index, 8-10 sheen, 11 its
roughness, 12 stretch, 13 skin, 14 glass, 15 index, 16-18 the normal with its bumps in the thing's space (the normal itself, bit for
bit, where there are none), 19 height in metres, 20-22 glow in cd/m2, 23 nothing. Header words 4-6 of a material hold its mean colour, 7 its mean
roughness, 8-10 its mean glow. `p.w` is how wide the ray is on the surface. Every number that decides where the kernel reads or
writes is checked by the compiler, on the processor.

`run.ai` is made from `ops_air_kernels.ai` by `twin.py`; run it after every change of that file.

## Bounds

At most 48 steps, 16 values and 4 places at a time, and a cost of 64 evaluations of noise for one place with its bumps (96 with wear and
wetness). Noise finer than the ray is not evaluated, so what is far away costs less. Private memory: 16 pairs, 4 places, 24 numbers.

## How it stays steady

Every value carries how much of its variation is finer than the ray. Thresholds soften by it, lines become the share of them that the
ray covers, the larger of two unseen values is taken for what it is on average, and lost bumps turn into roughness. What is still wrong in the mean
is measured when the material is made, for eight widths of ray, and put right.

## What works

| Feature | State | Proof, or what is missing |
|---|---|---|
| Known answers: bricks and joints where they should be, share of a joint from afar, tilt by a slope, water, wear, seeds | Works | `materials_test answers` |
| Bad files refused with a reason; 3000 damaged graphs, no crash, nothing out of range | Works | `materials_test bad` |
| Every control of every material at both ends, dry, worn and wet | Works | `materials_test sliders` (9356 settings) |
| Reflectance of 53 materials within handbook ranges; nothing but metal brighter than fresh snow; soaked things darker | Works | `materials_test physics`. The ranges are ours, gathered from general knowledge of handbook values, not from one measured source |
| Same brightness from near and far | Works | `materials_test far` |
| Steady when moved by a third of a pixel, no more change than a perfect picture allows | Works | `materials_test steady` |
| No visible repetition over 6 m | Works | `materials_test repeat`; things laid in rows (tiles, bricks, cloth) are left out |
| Pictures side by side show no seam, all 267 | Works | `pictures_test seams` |
| No line where two sides of the box meet on a round thing | Works | `pictures_test round` |
| A look names a surface; its pictures are made once, never mixed up, refused when unclear | Works | `pictures_test folder` |
| A scene from another computer gets its pictures by itself | Works | a saved scene opened with an empty folder; by script, without the GPU |
| Edges of a mesh | Works | `materials_test edges` |
| No more light back than there is, and nothing lost, by the renderer's own reflection | Works | `materials_lit` on the Intel card: 12816 places, 262144 samples each; the most 1.0041, the least 0.9904, limits from its own standard error |
| Wear and wetness on any material | Works | `sliders`, `physics`; the look by eye |
| Changing a graph box by box; 4000 random changes, none leaves anything broken | Works | `edit_test` |
| The page and the graph in the window, by pointer and keys, at 1600 x 900 and at 1280 x 720 with 150 % text | Works | `tests/surfaces.txt`, `tests/surfaces_graph.txt` for the editor's `drive`; run without the GPU |
| Card and processor agree, same input same bits | Works | `materials_card` on the Intel card: 25632 places, none off by more than 0.01, a second run the same bit for bit. An NVIDIA card has not run it |
| The interpreter compiles in seconds | Works | `materials_compile`: 1.1 to 2.2 s on a 5080; on the Intel card 4 to 13 s the first time and 0.3 to 0.5 s at every later start, because the driver keeps it |
| One launch that works out materials for every renderer | Works | `paint_air_kernels.ai`, `materials_paint` on the Intel card: the same bits as `many` in any order and any batches, nothing beyond the count; 1920 x 1080 requests of all materials mixed 9.6 ms, 4.4 ms without the finest and bumps, 0.12 ms with a count of 0. No renderer uses it yet |
| The pictures' mean is the mean in the header | Works | `pictures_test means`: within 0.02 of the screen's scale, on average 0.0015, but for what runs along a whole thing |
| Speed on the Intel card, every pixel of 1920 x 1080 a material | Works | 6 to 8 ms with everything; 2.7 to 3.5 ms without the finest detail and bumps |
| Looks like the real thing | Partly | judged by eye on contact sheets, not against photographs |
| Drawn by the realistic renderer and the shaded view | Not yet | their side; baked pictures work today |
| Hollows from the shape itself | Not yet | the renderers pass 0; `where in=hollow` then does nothing |

## Limits worth knowing

- Flat patterns (cloth, tiles, boards) are laid on the six sides of the thing's box. On round things two sides go over into each other within about 15 degrees; that is
  soft for grass or leather and a double image for bricks. The realistic renderer lays pictures without this, so there the line can still be seen.
- Wear goes by the sharp edges of the mesh (frame.Mesh.edges) once a renderer hands over the way to them; until then by the edges of the box. It knows
  the edges of one triangle only.
- At a slant of less than about 15 degrees the renderer's tables, read between their entries, give up to 0.4% too much under a coat or a clear shine; satin and silk lose up to 1% when wet.
- In ops_air_kernels.ai no loop around much code may show how often it runs at most: NVIDIA's compiler writes such a loop out that many times. `follow` asks only for the count, and sides and passes take their three from a header word that is always 0.
- A picture that repeats cannot show what runs along the whole length of a thing: `steel, heat stained` and `titanium, heat stained` have one colour there and their bands only when they are worked out for the thing itself.
- Bumps change the light, not the outline.
- Colour is right in the mean for a ray of any width; roughness only follows the bumps that were lost.

## Tests

    airc build toolkits/scene3d/materials/tests/materials_test.ai ...   materials_test [answers|edges|bad|sliders|physics|far|steady|repeat|sources]
    airc build toolkits/scene3d/materials/tests/edit_test.ai ...        edit_test [COUNT]
    airc build toolkits/scene3d/materials/tests/pictures_test.ai ...    pictures_test FOLDER [seams|round|folder|means]
    airc build toolkits/scene3d/materials/tests/materials_card.ai ...   materials_card      (77 without a card)
    airc build toolkits/scene3d/materials/tests/materials_compile.ai ... materials_compile   (77 without a card)
    airc build toolkits/scene3d/materials/tests/materials_paint.ai ...  materials_paint     (77 without a card)
    airc build toolkits/scene3d/materials/tests/materials_lit.ai ...    materials_lit       (77 without a card)
    drive surfaces.txt --no-gpu --home t/home --size 1600 900           with the editor's tests/drive.ai; the same for surfaces_graph.txt

`sources` prints what the noises really do on average, for whoever changes them. `tests/stdlib/scene3d_materials_test.py` runs all but the window's.
