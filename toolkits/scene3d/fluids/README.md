# Aurora 3D: smoke, fire and water

A scene says what smokes and burns; the graphics card works it out once into a file beside the scene; every renderer draws from that file, so
pictures are the same on every computer.

    scene3d-fluid add camp.json campfire    # or candle, chimney, basin, pour, tub; or let a thing of your own burn, smoke or steam:
    scene3d-fluid source camp.json Curtain fire
    scene3d-fluid air camp.json --length 7 --wind 0.3,0,0
    scene3d-fluid bake camp.json            # camp.fluid; --until N stops early, --again yes goes on, to the same file
    studio-shoot camp.json 1 camp.png       # shaded-shoot as well: both take the smoke by themselves
    scene3d-fluid help                      # all of it

| Module | What it is for |
|---|---|
| `setup.ai` | what a scene says, kept in its notes "fluid", "fluid.source", "fluid.wall" |
| `ready.ai` | campfire, candle and chimney; a tap over a basin, a glass that is filled, a ball that falls into a tub: ready to use |
| `stage.ai` | scene -> box, sources, things in the way |
| `gas.ai`, `gas_air_kernels.ai` | the solver; the kernels of the water stand in the same file |
| `water.ai` | the solver for water: particles that carry it, a grid that keeps its volume |
| `surface.ai` | the surface of the water as a closed mesh |
| `card.ai` | lists, sending, fetching and starting kernels, for `water.ai` and `surface.ai` |
| `bake.ai` | the file: make, stop, go on, read, check |
| `water_bake.ai` | the file of the water, `camp.water`: its surface frame by frame; make, stop, go on, read, check |
| `water_setup.ai` | what a scene says about water, kept in its notes "water", "water.body", "water.tap", "water.vessel" |
| `water_show.ai` | the water in a picture: its surface for the things that were water, vessels drawn hollow |
| `water_stage.ai` | scene -> box, vessels, taps, the real distance to things in the way, and the file of it all |
| `blocks.ai` | plain shapes for the block view and for clips that guide a video program |
| `tell.ai` | the same in words, for prompts and warnings |
| `window/` | the page Fire and smoke |
| `show.ai` | the smoke of a scene for a renderer, picture after picture |
| `fluid_tool.ai` | the command line, a program of its own |

| Feature | State | Proof, or what is missing |
|---|---|---|
| Smoke, heat, burning, wind, lift, things in the way | Works | `tests/gas_test.ai`, 36 checks on an RTX 5080, Linux; no other card yet |
| The amount of smoke stays right | Works | the same: 400 whirling steps in a closed box change it by 0.04 percent |
| Smoke and fire in realistic pictures | Works | `studio/tests/mist_test.ai`, 21 checks on the same card; the noise cleaner on moving smoke is not measured yet |
| Fire lights the room (at most 24 lamps where the flames are) | Works | `mist_test` fire: 3 percent too dark for thin flames, 10 percent too bright for thick ones; shiny things that are no mirrors show round lamps |
| From a scene file, baked to a file, commands | Works | `tests/bake_test.ai FOLDER`: walls, box, stop and go on, damaged and outdated files; says its greatest size first and stops cleanly when the disk is nearly full |
| Smoke in studio-shoot and shaded-shoot | Works | drawn and looked at; no test of its own yet |
| Things in the way | Partly | whatever is drawn and closed, also when it moves; a bending body holds the air but does not push it; things moved by the simulation are taken where the scene has them |
| The page Fire and smoke in the window | Works | `editor/tests/fire.txt`, `fire_renders.txt` |
| Fire and smoke as plain shapes, in the block view and in clips of blocks | Works | `tests/bake_test.ai` (closed, at most two, no crumbs), `editor/tests/fire_blocks.txt`; looked at |
| Told in the prompt of a shot, warned of when it is not, or when it ends before the shot | Works | `tests/bake_test.ai` told |
| Ready-made campfire, candle, chimney | Partly | drawn and looked at; they burn already when the scene begins |
| Right under the middle of a fire | Partly | the ground there gets 50 to 80 percent of its light (the reviewer's calculation) |
| A candle and a campfire in one scene | Works | each ready-made fire has air of its own, as fine as it needs: `tests/bake_test.ai`; smoke of one does not reach the other's |
| A film by MiniMax H3 from a clip with these shapes | Works | one scene, seed 43, 832x480, 124 frames, on the RTX 5080: real flames in every frame, as large as the shape (without it about a third of the area), with a flicker of their own |
| Firelight on faces in such a film | Partly | works at night from a realistic clip (drawn people, exposed for them) with "the campfire is the only light, and it lights the faces of the people brightly in warm orange" where the prompt tells the light: warmest and brightest of the six films compared; from a clip of blocks the same words only make the light warmer; against an evening sky, from a clip of blocks, words did nothing. One scene, seed 43 |
| Water: falls, fills, splashes, comes to rest | Works, but only as a part for programs: `water.ai` | `tests/water_test.ai`, 51 checks on an RTX 5080, Linux; no other card yet |
| Water against the real thing | Works | the same: free fall; the period of a wave in a tank, 2 percent long; the column of Martin and Moyce 1952: its fall within 9 percent, its front 12 percent early at five widths, for our floor does not hold water back |
| None of it is lost, and stop and go on gives the same numbers | Works | the same |
| Cells too coarse for a glass, or for the mouth of a tap | Works | refused in words, with the size that would do: six cells across a vessel, three across a mouth |
| Water in a file | Works, but only as a part for programs: `water_bake.ai` | `tests/water_bake_test.ai FOLDER`, 31 checks on an RTX 5080, Linux: a stopped file that goes on ends as the same bytes; damage is found; a tenth of the size of the bare mesh |
| Water in a scene file, commands | Works | `tests/water_scene_test.ai FOLDER`, 62 checks on an RTX 5080, Linux, no other card yet: a thing is water, a tap or a hollow vessel; other things are in the way as they are for smoke; a file is out of date when any of it changes |
| Water in what moves | Partly | the same: a glass pushed 20 cm a second keeps every particle, its mesh is 2 percent short with cells of 2.75 mm, 5 with 2 mm. Slow: 24 frames in 51 s with 2.7 million cells, since the walls are laid anew for each half cell |
| Water while it splashes | Partly | drops are left out of the mesh: a basin held 0.24 litres 0.2 s after its tap closed, its mesh 0.21 |
| Thin vessels | Partly | from within a wall is right however thin it is; for water outside it is 1.6 cells thick. Full at the beginning only when it stands upright |
| Water in pictures and clips: blocks, lit, realistic | Works | `tests/water_show_test.ai FOLDER`, 18 checks, and `../editor/tests/water.txt` with `examples/tap.json`, both on an RTX 5080, Linux, no other card yet. Not worked out, or out of date: the solid shape as before, and one sentence. Pictures of scenes without water are the same bytes as before (kitchen and materials in both, skin in the realistic one) |
| Water in the lit view | Partly | it bends what is seen where the ray goes in, not where it comes out, so a glass of water does not turn things round; its edge at a wall can be a little jagged. Water and glass take 1.6 ms of 15 at 1920 x 1080 |
| Water against glass | Partly | a hair of air stays between the two, or both would be in one place; at walls that are not glass the water touches |
| Water in guide clips and in the prompt | Works | plain blue in clips of blocks, from the window and from `scene3d-shoot`; a vessel of glass is drawn as its base, rim and four uprights, so its water is seen. The prompt says what the water does and when (`tell.ai`), and that the blue shape is water; `scene3d check` warns when it has no name or stands still too early: `tests/water_tell_test.ai`. No film made with it yet |
| Ready-made water with a button | Works | Tap, Glass and Tub on the page Fire and water: put where one looks, worked out by itself once the scene has a file, one to two minutes each on an RTX 5080: `../editor/tests/water_ready.txt`; one water in a scene |
| The surface of the water as a mesh | Works, but only as a part for programs: `surface.ai`. Drops up to three and a half cells wide were left out in the test, pieces under 20 cells always are | `tests/surface_test.ai`, 16 checks on an RTX 5080, Linux: closed; litres 0.4 percent short in a tub, 1.6 in a round glass, 4.3 for a ball 16 cells wide |
| How water clings to things and to itself, foam, water that pushes things | Not yet | drops and thin films are too lively |

Water on an RTX 5080, worked out alone, without a file: a basin 40 x 30 cm under a tap, 3 mm cells, 6 s of film in 65 s, 0.3 GB on the card; a glass poured
full, 1.25 mm cells, 5 s in 90 s, 0.2 GB; a ball into a tub of 90 litres, 5 mm cells, 4 s in 29 s, 0.6 GB (`water_test cost`).

Space: 3 s of the campfire take 24 MB, of the candle 6 MB, of the chimney 15 MB or less; `bake` says the most it can take first.

    airc build toolkits/scene3d/fluids/tests/gas_test.ai -o gas_test --mode release
    airc build toolkits/scene3d/fluids/tests/water_test.ai -o water_test --mode release
    airc build toolkits/scene3d/fluids/tests/surface_test.ai -o surface_test --mode release
    airc build toolkits/scene3d/fluids/tests/water_bake_test.ai -o water_bake_test --mode release
    airc build toolkits/scene3d/fluids/tests/water_scene_test.ai -o water_scene_test --mode release
    airc build toolkits/scene3d/fluids/tests/water_show_test.ai -o water_show_test --mode release

A tap over a basin; the scene file has a box "basin" and a cylinder "spout":

    scene3d-fluid vessel tap.json basin --wall 0.004 --floor 0.005
    scene3d-fluid tap tap.json spout --litres 0.3 --until 4
    scene3d-fluid pool tap.json --length 5
    scene3d-fluid bake tap.json

## Wishes for the AIR language

A kernel takes a struct from another module only when the import is named exactly like that module (`as one`); under any other name it is
refused with AIR-F0014, and a module with dots in its name can never be imported that way. So kernels that share settings stand in one file:

    // one.ai:  module one    pub type Box = struct { wide: f32 }
    // two.ai:  import "one.ai" as box    pub kernel fn fill(b: box.Box, out: ptr<f32>) effects {gpu} { out[thread_idx.x] = b.wide }
