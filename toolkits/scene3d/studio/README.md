# Aurora 3D: studio renderer

A second, slower way to draw the same `frame.Frame` as `render.ai`: a path tracer on the GPU, with materials, real
lights and a lens. It is optional. The block renderer stays the one that makes clips for video models, and nothing here
changes it. Both pictures line up pixel for pixel.

It is our own code in AIR kernels: no ray tracing library, no graphics interface, no neural network.

It is round two of a long job, not a finished production renderer. The table below says what is there. "Works" means a
test named in the table passes; anything without a passing test is "Partly" or "Not yet".

## Use from a command line

    airc build toolkits/scene3d/studio/studio_shoot.ai -o studio-shoot --mode release
    studio-shoot kitchen.json 3 kitchen.png --quality Good
    studio-shoot kitchen.json 3 kitchen.exr --quality Good
    studio-shoot kitchen.json 3 kitchen.mp4 --quality Preview --frames 1-48

`kitchen.look.json` beside the scene is used by itself; `--look` names another. `--samples`, `--seconds`, `--size WxH`,
`--frame`, `--frames A-B`, `--seed`, `--raw` (no noise cleaning), `--empty` (no people) and `--close` (people made for close views, about 15 seconds more
for each) change one thing each. A
scene with a simulation needs its bake first (`scene3d sim bake SCENE.json`, about 20 seconds for the living room). Pictures a
look names are found beside it. A file that already exists is never replaced. `examples/` has a kitchen, a
modern living room with modelled furniture, a row of material balls and a table of skin, wax and velvet.

## Use from a program

    var s: studio.Studio = try studio.open(context)
    let windows: array<u64> = try film.fit(world, a_look)                 // names in the look become ids
    try studio.start(context, s, picture, later, a_look, windows, settings)
    loop { try studio.add_samples(context, s, 4) ... try studio.develop(context, s, true) ... }
    let image: draw.Surface = try studio.surface(context, s)

| Call | What it does |
|---|---|
| `studio.open`, `close`, `trim`, `forget` | Compile once; give memory back; forget meshes and pictures |
| `studio.open_beside`, `lend` | A second renderer that shares the compiled kernels of the first |
| `studio.start` | A new picture: uploads what changed, finds ids and distances, measures the exposure |
| `studio.add_samples` | More samples, as often as you like; the picture only gets better |
| `studio.work` | Samples for about so many milliseconds, for a window that must stay awake |
| `studio.develop`, `develop_work` | Cleans noise (or not) and writes the screen picture; the sums stay. The second does it in slices |
| `studio.unseen` | Objects the camera looks through while light, shadows and mirrors still meet them: a wall in the camera's way. `film` and `studio-shoot` do it by themselves for walls `buildings/views.ai` has left out |
| `studio.dress` | Materials by mesh key, for a person's skin, eyes and clothes under one object id |
| `studio.surface`, `light_of`, `object_ids`, `distances`, `motion_of`, `sums_of` | Read the picture, its light before exposure, ids, distances, motion, all sums |
| `studio.forget_exposure` | Measure the light again; otherwise the first picture's exposure is kept |
| `look.read`, `load`, `plain`, `problem`, `solid`, `qualities` | Looks and quality presets |
| `film.fit`, `still`, `clip`, `save_png`, `save_exr` | Shots of a scene file as PNG, EXR and MP4, with progress and cancel |
| `film.begin_still`, `begin_clip`, `step_with`, `finish`, `abandon` | The same in short steps, for a window |
| `film.begin_seen` | `begin_picture` with the focus and stop the shot's camera has at that moment; films and studio-shoot use it |
| `film.moment`, `begin_picture`, `go_on` | The same with frames the caller makes, and a look for each frame |

## Looks

A look is a JSON file beside the scene (`look.ai` describes every field). Everything may be left out. It holds
materials, which object has which, windows, lamps, flat lights, sky, sun, camera and finish.

- **Materials** start from a built-in one and change what they name: matte, chalk, plaster, paint, plastic, ceramic,
  lacquer, stone, concrete, marble, stone floor, oak, walnut, planks, tiles, fabric, velvet, skin, wax, leaf, steel,
  brushed steel, mirror, brass, bronze, copper, glass, smoked glass, frosted glass, window glass, lamp. Patterns have their real size in metres. A thing nobody mentions is matte in its own colour.
- **Pictures** (`picture`, `roughness_picture`, `metal_picture`, `bump_picture` or `normal_picture`): `"pictures_on": "box"`, the default,
  lays them on the sides of the object's box and multiplies the colour; `"paint"` lays each once over the whole object by the mesh's
  `paint_uvs`, and a colour picture then replaces the colour. On the card a colour or normal picture takes 5.3 bytes per texel with its
  smaller copies, a grey one 1.33: colour, roughness, metal and height together are 157 MB at 4096 x 4096 and 626 MB at 8192 x 8192;
  with a normal picture instead of a height 224 and 895 MB. 24 bytes per triangle of a painted mesh come on top.
- **Walls in pieces**: `"pattern_from": "x y z"` beside an object's material names the point, in metres in its own axes, that patterns and
  repeated pictures are counted from. Pieces that are all given the same real place go on into each other.
- **Sky**: `land_haze` in degrees lets the land below a computed sky go over into the air, so that the edge of a scene's ground does not
  show; 0, the default, is a sharp horizon.
- **Windows**: name the panes. Rays toward the sky are then sent through them, which is what makes a room lit by one
  window clean in reasonable time. Leaving them out is still right, only noisier.
- **Light** is in real units: lumens, candela per square metre, a sun of 128000 lux above the air. Exposure is automatic
  unless given in stops (EV at ISO 100).
- **Skin** (`skin`, `skin_depth`, `skin_colour`) lets light in and out again nearby; the thing must be closed. **Sheen**
  (`sheen`, `sheen_colour`, `sheen_roughness`) is the soft light on standing fibres.
- **Finish**: `halo` (a glow around bright things), `vignette` and `grain`, all 0 unless asked for.
- **smooth_shapes** rebuilds the toolkit's simple shapes with more sides and slightly round edges. Outlines then differ
  from the block renderer's by the roundness; leave it off where they must match.

## The filmic transform

After exposure, middle grey is 0.18. Each channel is mixed with 6 % of the sum of all three (so strong light turns
paler, as on film), then `y = x^c / (x^c + 0.18^c (1/0.18 - 1))` with contrast `c` (1.3), then the sRGB curve. Grey 0.18
stays 0.18, nothing clips. `"transform": "plain"` clips at 1 instead.

## What works

| Feature | State | Proof, or what is missing |
|---|---|---|
| No memory growth over 200 moving pictures | Works | `scene_test long` |
| Two-level tree, any number of copies | Works | `bvh_test`; `scene_test many` (5 million triangles, 20000 copies) |
| Many small meshes made ready at the same time (`bvh.build_many`, `studio.prepare_many`) | Works | `bvh_test`: the same trees as one by one; 73 meshes of 19000 triangles in 0.26 s instead of 3.5 s on 24 threads, the processor 62 % busy with other work |
| A start when little has changed since the last picture | Works | `start_test SCENE SHOT`: the same picture and records as when all is loaded anew. Camera moved, on a busy PC: kitchen 1.6 ms, furnished room 2.5 to 3.8, street of 1652 things 20, street at night 26 (22 of it the tree of its many lights) |
| Curved thin glass (`"thin": "yes"`) mirrors as one surface | Works | `surface_test round`: lamps in a ball of 48 sides are off by 0.07, in steel by 0.04, facet by facet it was 1.04. How much it mirrors still goes by the facet |
| The edge of the light on round things of few triangles | Works | `surface_test round`: a ball of 16 sides against one of 384. The smooth normal decides, the ray starts on the round surface; the shaded view does the same. Not for solid glass |
| Relief of cloth, knitting and carpet (`relief`, 1 in `fabric` and all on it) | Works | `surface_test relief`: near by threads hide each other, far off not a bit differs. The outline stays that of the shape, and threads throw no shadows on each other. Not with pictures laid by `paint_uvs` |
| Creases of cushions (`creases`, metres; built-in `cushion`) | Partly | only shaded, not real folds; judged by eye |
| Outlines and distances as the block renderer's, perspective and parallel | Works | `scene_test lines` |
| No light through closed shapes | Works | `scene_test shapes` |
| Right light transport between matte surfaces | Works | `scene_test box`, against a separate tracer on the processor |
| Both ways of finding light agree with each alone | Works | `light_test ways` |
| Noise falls as it should; more samples may be added later | Works | `scene_test less`, `promises` |
| Same seed, same bytes | Works | `scene_test promises` |
| Matte base, shine, metal, clear coat, stretched shine, energy kept | Works | `light_test furnace` |
| Glass and rough glass, thin glass | Works | `light_test furnace`, `glass` |
| Sun and lamps straight through water (`"shines_through": "yes"`, off unless asked for) | Works | `light_test water`: a floor under 30 cm of still water against the value worked out on paper, with and without a tint; a wide sun as bright as when bent paths find it. RTX 5080, Linux; no other card yet. Pictures without it are the same byte for byte (kitchen, materials, skin) |
| Glass colour by thickness | Works | `light_test more` |
| Lamps, flat lights, sun with width | Works | `light_test forms`, `ways` |
| Glowing objects | Works | `light_test ways` (flat lights are glowing objects) |
| Cone lamps | Works | `light_test more` (the light inside and outside the cone; the shape of the soft edge is not tested) |
| Computed sky | Partly | `look_test` checks its size and colour only; no measured sky to compare with |
| Sky from an .hdr panorama | Works | `look_test`, `light_test glass` |
| Windows as openings to the sky | Works | `light_test more`: naming one changes the noise only |
| Colour pictures: upright, true colour, filtered | Works | `scene_test pictures` |
| Roughness and bump pictures | Works | `surface_test pictures`; normal map pictures are not read |
| Wood, planks, plaster, fabric, tiles, brushed metal, checks | Works | `surface_test patterns`: sizes, joints, direction of the grain, and the same mean colour from near and far. Whether they look real is judged by eye |
| Concrete, marble, stone slabs | Partly | looked at only |
| Lens blur, motion blur of things and camera | Works | `scene_test blur` |
| Sharp and soft in a clip with a focus pull | Works | `scene_test pull`: squares that differ in light only are never weaker than in a still of the moment by more than 0.04, nor stronger than the truth by more than 0.07 |
| Exposure, filmic transform | Works | `surface_test finish`, against the formula written above |
| Halo, vignette, grain | Works | `surface_test finish`; the shape of the halo is not tested |
| Noise cleaning | Partly | `scene_test clean` against 8192 samples: at Good over 60 % of the noise goes, blotches of about one step of 255 stay. `scene_test less`: never farther from the truth than raw. `scene_test hair`: thin glass keeps its detail, but PILE does not yet: there cleaning is farther from the truth than raw |
| Steady clips | Partly | `scene_test flicker`: following the last picture takes away more than half of the slow flicker and a fifth of that of single pixels. Single pixels of a moving picture may be up to a tenth farther from the truth than without it |
| Stills and clips with progress and cancel | Works | `scene_test film` |
| EXR with colour, albedo, normal, depth and id | Works | `surface_test layers` for the contents, `tests/exr_check.py` for the file, read back by another program |
| Direct and indirect light as layers | Works | `surface_test layers`: they add up to the picture. One layer per lamp is not there yet |
| Sheen | Works | `light_test furnace` (energy); the look by eye |
| Patterns that go on across the pieces of one wall | Works | `surface_test pieces` |
| Walls the camera looks through, there for the light | Works | `surface_test unseen`. Through solid glass they are seen, through thin panes not |
| A material for single meshes of one object (`studio.dress`) | Works | `surface_test parts` |
| Skin (light under the surface) | Works | `light_test skin`, against a separate walk on the processor |
| Adaptive sampling | Partly | `scene_test settle`: the picture stays as bright, but it does not pay yet: in the kitchen it has 8 % more noise than the same rays spread evenly. Off (`settle` 0) in every preset |
| Materials with a `surface`, worked out where a path meets them (`live.ai`, `studio.set_surfaces`, `studio-shoot --materials painted`) | Partly | `live_test` on Intel: stone lies where the processor finds it (0.99 alike), and a picture without such materials has the same bytes; coat, cloth and skin come out as bright as plain materials of the same numbers, and a glowing pattern lights a floor alike by both ways of finding light. Never run on NVIDIA. A ship with 14 such materials, on a busy PC: from no slower to a third slower than with pictures, but ready 5 s sooner. Off unless asked for; the usual way stays baked pictures. Not in it yet: sunlit places as lamps take the mean colour, sharp edges of meshes are not known, only those of the box |
| Good choice among many lights | Works | `light_test many`, `mist_test fire`, `look_test`. Glowing triangles and lamps are picked by strength, distance and direction (`lights.ai`) in scenes with many lights in many places; elsewhere, where that only costs time, by strength. `lights.gain` says which. On NVIDIA, a wet street at night (gain 22.7): a fifth less noise in the usual pixel for 14 % more time; a kitchen with one bulb (gain 1.0): the same bytes and time as without it. What is in the way and how the lit surface is turned are not looked at; sun, sky and lights still get fixed shares |
| Sunlit places as lamps for the room | Works | `light_test patch`: same light; in that test about 2 times less noise, as 4 times the samples would give |
| Caustics handling | Not yet | |
| Hair and pile | Partly | drawn as the thin tubes of the simulation; no hair material yet |
| Smoke | Works | `mist_test`. It uses up the bounces of `bounces`, and thin smoke is grainy |
| Fire as lamps for the room (`mist.ai`) | Partly | `mist_test`: against rays that run into the flames, within 5 % for thin flames and 10 % for a thick one. By a separate calculation the ground right under a flame gets only half to three quarters of its light, and a tall narrow flame that is one lump, as a candle's, gives 20 to 40 % too little |
| Displacement and fog | Not yet | |
| Tiles for very large pictures | Partly | paths run in passes, but all sums stay on the card; at most 16384 pixels a side |
| Pictures larger than the card's memory | Not yet | |
| Painted pictures, laid by the mesh's own `paint_uvs`: colour, roughness, metal, height or normal | Works | `surface_test paint`; a painted glow is not there yet |
| Repeating pictures laid by a mesh's `uvs` | Not yet | pictures are laid on the sides of an object's box |
| NVIDIA | Works | all suites run on an RTX 5080; the pile in `scene_test hair` fails there as it does on Intel |

## Speed

Measured on an Arc Pro B70 with `examples/kitchen.json` (356368 triangles, up to 16 bounces): 17 ms per sample at
864 x 480 and 62 ms at 1920 x 1080. Five million triangles take 3 seconds to get ready and then 7 ms per sample outdoors.
A kitchen still at 864 x 480 takes about 4 seconds at Good and 17 at Final; Final at 1920 x 1080 takes 65.

## Limits worth knowing

- Light swapped with the eye may differ slightly for shiny painted surfaces: the layers are stacked by what the viewing
  side sees (`surface_air_kernels.ai`). A surface may give back up to 0.4 % too much light at the
  worst angle, 0.02 % on average, because its tables are read linearly between their entries.
- Sunlight through solid (not thin) glass, or mirrored by a pane or polished metal onto something else, is found only by
  luck, so it is noisy and mostly removed by the limit on bright dots. Use window glass for panes.
- `shines_through` lets the sun and lamps straight through a closed clear thing: each surface takes what it mirrors, the inside its colour.
  The light is not bent, so there are no bright ripples on the floor (caustics), shadows under water lie where they would without it, and
  the way through is a little long when the sun is low. The sky and glowing things, flat lights too, are still found by bent paths only.
  Leave a small gap to walls (0.1 mm does): where water lies exactly on a wall, light slips behind the wall and the water looks dark.
- Few samples make a room darker as well as noisier: the rare strong paths are cut down by that limit and by the cleaner.
  Preview is for looking at the framing and the materials, not for judging the light.
- Motion between shutter open and closed is a straight line for every point; a fast spin is cut short a little.
- Lamps (not flat lights or glowing objects) are not seen in mirrors.
- An object pressed flat to no thickness is refused; the block renderer draws it.
- The limit on indirect light in the quality presets takes a little light away (`clamp` 0 is exact).

## Tests

    airc build toolkits/scene3d/studio/tests/light_test.ai ...    light_test [furnace|forms|glass|ways|more|patch|skin] [FOLDER]
    airc build toolkits/scene3d/studio/tests/scene_test.ai ...    scene_test box|less|lines|shapes|pictures|blur|promises|many|long|film|clean|flicker|settle [SCENE.json or FOLDER] [LOOK.json or FOLDER]
    airc build toolkits/scene3d/studio/tests/surface_test.ai ...  surface_test FOLDER [patterns|pictures|finish|layers|parts|inks|paint|round|unseen|pieces]
    airc build toolkits/scene3d/studio/tests/look_test.ai ...     look_test [KITCHEN.json KITCHEN.look.json]
    airc build toolkits/scene3d/studio/tests/exr_test.ai ...      then tests/exr_check.py EXR_TEST.exe FFMPEG FOLDER
    airc build toolkits/scene3d/studio/tests/bvh_test.ai ...      bvh_test [COUNT]

`clean`, `flicker` and `settle` take `examples/kitchen.json examples/kitchen.look.json`. `tests/clip_flicker.py` measures a
finished clip. `tests/stdlib/scene3d_studio_test.py` runs the set from the repository's test list.

`lines`, `long` and `film` take `../examples/table-shot.json`; `glass` and `pictures` write small files into FOLDER and remove them.
