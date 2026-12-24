# Aurora 3D: simulation

Falling and colliding things, cloth, rope and hair for the scenes of this toolkit. It runs on the processor, on one
thread, in 64-bit floats. A scene says what is simulated; the motion is worked out once and kept in a file beside the
scene; pictures are then taken from that file, any frame in any order.

The table below says what is there: "Works" means a test named in it passes. Smoke, fire and water are not here; what a
solver for them can use, and the record a renderer takes smoke in, is described under "For another solver".

## Use from a command line

    scene3d sim body cafe.json Mug --density 2000 --bounce 0.2
    scene3d sim cloth cafe.json Cloth --fabric cotton
    scene3d sim pin cafe.json Flag left --to Pole
    scene3d sim cloth cafe.json Pillow --high 0.16 --filling 0.5
    scene3d sim hair cafe.json Ana --style wavy --length 0.4
    scene3d sim hair cafe.json Bo --style straight --length 0.6 --push 1.5
    scene3d sim hair cafe.json Rug --style shag --hairs 45000 --cap 40
    scene3d sim fall cafe.json Ana --at 1.7 --shove 2.6 --toward 90 --awake 1 --get-up 1.5
    scene3d sim fall cafe.json Bo --at 2 --push 0,0.2,2.6 --strength 0.2
    scene3d sim world cafe.json --length 5 --wind 3,0,0 --gust 0.5
    scene3d sim bake cafe.json
    scene3d sim inspect cafe.json --frame 60
    scene3d-sim-shoot cafe.json 1 cafe.mp4

`scene3d sim help` lists everything. `bake --until N` stops early and `bake --again yes` goes on; the result is the same
file, byte for byte, as one bake in one go.

## People who fall

From the moment `--at` a person's body goes on by itself, with the pose and the speed every part of it has then. Each joint has a muscle, a spring and damper toward
a wanted turn with limited strength: first the pose of that moment, within 0.7 s a relaxed one that is never the same left and right. What the muscles want is said in one
place (`chain.wants`), for each joint and each moment. Weights of the parts are de Leva's (1996), for men; the total goes with the height unless `--mass` says it.

`--awake 1` makes somebody of the body (`alive.ai`): nothing for 0.17 s, while the muscles go on with the movement; then arms out and steps to where the body is
tipping to; when that does not help, hands to the ground, the head away from it, hips and knees giving; on the ground the muscles let go one after the other, something
moves once more, and there is breath. All of it is targets for the same muscles, for each joint and each step anew; no force holds anybody up. Between 0 and 1 it is a mixture.
How far and when arms, head and legs go was measured from three recordings of the CMU collection. The data used in this project was obtained from mocap.cs.cmu.edu.
The database was created with funding from NSF EIA-0196217.

`--get-up T` (awake people): T seconds after coming to lie the muscles draw her for some 0.7 seconds toward the beginning of a recording of somebody getting up, the
one of four, or its mirror image, that fits which side of her is down and how her limbs are; then she follows it, and out of its end goes over into the scene again: the
rest of the walk that was cut off, from where she stands now, after turning round if she faces elsewhere. Who stayed on her feet goes on the same way. The recordings need even
ground and room: nobody gets up on stairs or under a table. What she would have done later (poses, reaching) stays at its time; only walks move.

Thrown at floors, stairs and a table (`fall_test`, eight seeds of 60 throws) all come to rest within 7 seconds and stay; a limp body gains no energy, no joint goes 2 degrees past its
limit, and joints open by at most 5 mm.

The 21 numbers for staying up were found by search over 42 pushes (`alive_lab`), standing and walking as in new scenes: 38 of the 42 end standing. Of ten middling pushes it never saw
(`alive_test`, 0.15 to 1 metre a second) nine do, after 3 to 6 steps; nobody reacts before 0.15 s, and in six of seven hard falls a hand is on the ground before the head. What fails:
a push of 0.5 forward takes three steps, not two at most; shoved straight back at 2.6 the head is down first; a walker shoved to his right by 0.55 to 0.8 falls more often than not.
Nobody goes on with half a movement, and two people do not hold each other. A thing in the hand stays in it. A shoulder stops at 78 degrees straight out to the side. A Block
has no legs to step with and only falls. In the window it is the page Physics ("Shove them now"). Who makes pictures without `play.build` asks `play.scene_at` for the scene with
the fallen in it. `fall_film` (tests) draws a shot on the processor; `figure_print` gives a movement as numbers.

## Use from a program

    scene.remember(steps, world)                                    // for undo, as with any change
    try setup.set_body(world, id, body)                             // also set_cloth, set_joint, set_rope, set_hair, set_world, clear, saw
    let done: bake.Outcome = try bake.make(world, path, again, state, keep_going)
    var p: play.Player = try play.open(world, path)                 // refuses a missing, damaged or outdated bake
    let picture: frame.Frame = try play.build(p, world, shot, number, true)

A renderer that draws strands itself sets `p.tubes = false` and takes them from `play.strands_at`. Under a jacket or coat
the body and its close clothes are drawn up to 20 mm farther in, so that no shirt comes through (`tuck.ai`, 1 to 2 ms a picture for each jacket; hair is left where it lies). The window leaves it out while a shot with more
than two jackets plays; `p.tucked = false`
shows them as the movement met them, and `obstacles.at` always does.

For a window that must not stand still `bake.make_with` comes in parts: `bake.begin`, then `bake.go_on` again and again (a step while
clothes are put on and hair comes to rest, then a frame each), and `bake.finish` at the end or when somebody presses Stop. A `bake.Work`
can go to another thread and back; let go of it with `bake.drop_it`, or a file called `cafe.sim.new0` stays (one that is an hour old is taken away by the next bake). What was at the path stays until `finish` puts the new file there. A bake carries how
its cloth is cut and where hair grows, so `play.open` needs neither models nor people.

`play.lay_over` does the same to a frame made by `sample.view_frame`, for an editor's own eye. `bake.look` says how a bake
stands to the scene: missing, ready, stopped after so many frames, out of date, damaged, or made by an older or newer version of the program.

| Module | What it is for |
|---|---|
| `setup.ai` | What a scene says about its simulation, kept in its notes; sawing a box into glued pieces |
| `stage.ai` | Scene -> solids, cloth, strands; whole frames; state in and out |
| `bake.ai` | The file: make, stop, go on, read, check |
| `tuck.ai` | What a jacket covers, drawn a little farther in |
| `play.ai` | Frames of a shot with the bake laid over them; strands for a renderer that draws strands |
| `chain.ai` | A person as sixteen bodies with masses, limits and muscles; a fallen one back into the scene |
| `risen.ai`, `risen_curves.ai` | Getting up by a recording, and going on with what was planned; the recordings |
| `alive.ai` | What somebody awake does who loses balance: steps, arms, hands to the ground, letting go, breath |
| `shape.ai`, `collide.ai`, `rigid.ai` | Outlines and mass; contacts and first touch; bodies, joints, sleep |
| `touch.ai`, `veil.ai` | Cloth against cloth, its own and other pieces; soft things against surfaces that move as they are told |
| `seen.ai`, `net.ai` | Things as they are drawn, as something to bump into and to make cloth from |
| `links.ai` | Who holds whom in a copied group; `scene.duplicate` asks it |
| `wearer.ai`, `tailor.ai` | A person's drawn surface in motion; clothes cut to her measure |
| `cloth.ai`, `strand.ai`, `thread.ai`, `bump.ai`, `air.ai` | Cloth; hair and rope; rows that keep their length; soft things against solids; wind |
| `press.ai`, `mane.ai` | Hair against hair; how much of it a scene asks for, and hair of several things that meets |
| `shared.ai` | The records for strands and for smoke that a renderer reads |
| `obstacles.ai` | What is in the way at a moment and how fast it moves, for a solver of something else |
| `sim_tool.ai`, `sim_shoot.ai` | The command line; clips and pictures |

## For another solver

Everything is in metres, seconds, kilograms and kelvin, right-handed, Y up. Bakes are 64-bit inside; what is handed out is
32-bit where the type says f32. Nothing here needs the graphics card.

**When.** `setup.world_of(world)` gives the time line of a simulation: it begins at `start` on the scene's clock, goes on for `length`
seconds and keeps `rate` frames a second. Frame n is the moment `stage.frame_time(set, n)`; there are `stage.frames(set)`, the
first one included. Keep the same frames and yours and ours fall together. Between two frames our pictures are on the straight way
between them.

**What is in the way, and how it moves.** `obstacles.at(world, lib, player, time)` answers with all surfaces at a moment, in the world:
falling things where they are by then, cloth as it hangs, people in their pose with what they wear. They come in the same order with
the same corners at every moment, so `obstacles.speeds(before, after, seconds)` gives metres a second for every corner; it answers none
for a cloth that tore in between. `obstacles.is_closed(surface)` says whether there is an inside; ask once, it does not change. Triangles
run counter-clockwise seen from outside. The role `none`, hidden things, hair and ropes are left out. Several surfaces may belong to
one id, and may lie in each other: an arm in its sleeve.

    var lib: library.Library = library.empty()                       // gltf/library.ai
    let missing: array<string> = store.fill(lib, world, scene_path)  // gltf/store.ai: models and shaped bodies
    lib.people = crowd.with_folder(crowd.usual_folder())             // rig/crowd.ai
    let _ = crowd.fill(lib.people, world)                            // the first time a second or two for each person
    var player: option<play.Player> = if setup.is_used(world) { option.some(try play.open(world, bake.beside(scene_path))) } else { option.none() }
    let now: array<obstacles.Surface> = try obstacles.at(world, lib, player, time)

`play.open` refuses a bake that is missing, damaged or out of date, and says so in words; have it worked out first.

**Wind.** `air.Air { way, gust, density, seed }` from the same `setup.world_of`: `wind_x`, `wind_y`, `wind_z`, `gust`, `air` and `seed`.
`air.wind_at(a, place, time)` is the wind cloth and hair feel there, the same for the same place and moment, and what smoke
should drift with so that a flag and the smoke beside it agree. Gravity is `gravity`, downwards.

**The other way round** goes only while a bake is being made, not into one that is finished: a stage `run` from `stage.open_with` is
taken on by `stage.next` a frame at a time, and between two frames `rigid.push_on(run.world, body, push, twist, shift, tilt)` gives a free
body newton seconds at its middle of mass and newton metre seconds about it (`shift` and `tilt` zero). `run.moved` says which body is
which thing, `rigid.owner_place` where it is, `rigid.motion` how fast, `rigid.mass_of` how heavy. Nobody has tried this for floating things yet,
and what is pushed that way is not in the fingerprint, so such a bake is not known to be out of date when the water changes.

**The bake's file.** `cafe.json` has `cafe.sim` beside it. Read it through `play.open`; `play.still_at(player, time)` gives the bare numbers of a
moment. If you must read the file itself, `bake.open_file(path)` and `bake.read(b, number)` check it and give frame `number`. All little-endian:

- `AIRSIM01`; the length of the head (u64); the head, which is JSON: `engine`, `scene` (the fingerprint), `rate`, `start`, `frames` (as many as asked for);
  the SHA-256 of the head.
- Then chunks, each of eight u64 (a mark, the kind, its number, how many f64, how many 32-bit numbers, three zeros), a check of 32 bytes,
  the f64 and the 32-bit numbers. The check is the SHA-256 of three SHA-256 one after another: of the eight u64, of the f64, of the 32-bit
  numbers; a part that is empty counts too. Kind 3 comes first: how cloth is cut and where hair grows. Kind 1 is a frame, from number 0
  on. Kind 2 is the inner state after the last frame, only in a bake that was stopped; nobody but us can use it.
- A frame's f64: how many numbers the things, the cloths, the strands and the hair's places have (four counts); for each cloth how many numbers its points and
  its triangles have; for each set of strands how many numbers; then for each falling thing seven numbers, its place and its quaternion (x, y, z, w), and
  twelve for each head of hair, the three axes and the middle of what it grows on. Its 32-bit numbers: for each cloth its points (f32) and, only
  when it has torn, its triangles (u32); then the strands' points (f32).
- Which thing, cloth or head comes first follows the scene and is not in the file; `play` knows it. Nothing reads across versions: a file with
  another `engine` is `Older` or `Newer` to `bake.look`, and the window asks whether to work it out again.

**Your own results.** Keep them in a file of your own beside the scene, not in ours. `setup.fingerprint(world)` is a SHA-256 in hex that changes with
everything our motion depends on (not with names, colours, labels, cameras, shots, light or prompts); keep it, with your own settings and a version number of
your solver, and refuse the file when it differs. Settings belong into a note of the scene (`scene.set_note(world, id, "fluid...", json)`): so they are
saved, copied and undone with it. The names `sim` and `sim....` are ours, and only those are in our fingerprint: a scene whose smoke changes
does not have to have its cloth worked out again.

**To the renderer.** Smoke and fire go to it as `shared.Volume`: cubic cells, `density` in light lost per metre, `heat` in kelvin above
the air. Its rules are in the head of `shared.ai`. Water is a surface: a `frame.Mesh` made with `frame.mesh`, laid into the picture like
our cloth; raise `version` with every frame when you give it a `key`.

## How a scene is read

- A thing with the role `free` falls, `led` follows its keyframes, `fixed` stays, `none` is not in the way. A thing nobody
  says anything about is in the way: led if it has keyframes, else fixed. People are led. Hidden things are left out.
- A role on a group holds for everything in it; a free group moves as one body.
- A cloth is a plane; with `--high` a loose cushion of two sheets sewn at the rim, with `--sides` a seat cushion with walls, seams and
  foam. Any other thing that is drawn, a shaped body or an imported model too, is cloth in its own shape; `--full yes` fills a closed one.
  It keeps its place in the list of instances, so a shot's structure stays the same.
- Shaped bodies and models are met as they are drawn: exactly where they stand or are led, by the solid outline around them where they fall.
  For that a program gives the scene's library to `bake.make_with` or `bake.begin`, and to `play.build_with` for the picture; without it they are boxes.
- A jacket or coat is cut to the person's own measure: 8 to 10 cm wider than the body around chest, waist and hips (a coat 14 to 16 at the chest, and it widens downwards), shaped in at the
  waist as far as the figure goes in, the shoulder seam ending at the shoulder's bone, sleeves that follow the arm, 8 cm wider above the elbow and 6 at
  the wrist, cut for an arm that is bent forward a little, and a collar that stands at the neck and folds over. For children both the ease and
  the squares of cloth are smaller. `tests/wear_fit.ai` measures it as a tape would.
- `wear` puts a skirt, jacket or coat on a person of style Person. A group holds it and gives the colour. Before the start she stands at
  rest for `--settle` seconds while it falls into place, and then takes the pose of the first frame.
- Hair against hair is a number of its own (`push`, in the note `sim.hair.push`): the room hair keeps from hair, 0 none, 1 usual, 2 twice as much.
  Hair without that note goes through hair and moves exactly as it did before there was any. New hair has 1, a rug 0. Between
  hair of two things it works when both have more than 0.
- The settings are notes on the things (`sim.body`, `sim.cloth` ...). They are saved with the scene, go with their thing
  and come back with undo. `scene.duplicate` copies them; ropes, joints and pins inside a copied
  group are tied to the copies, at places that moved along (`links.ai`).
- What makes a bake out of date is everything the motion depends on. Names, colours, labels, cameras, shots, light and
  prompts are not.

## What works

| Feature | State | Proof, or what is missing |
|---|---|---|
| Same scene, same bits; stop and go on | Works | `bake_test`, `rigid_test`, `cloth_test`, `strand_test`; one kind of machine (Windows, this processor) |
| Any frame alone equals playing up to it | Works | `bake_test` |
| Out-of-date, damaged and foreign files | Works | `bake_test` (300 damaged files a run) |
| Progress and cancel | Works | `bake_test` |
| Box, ball, capsule, cylinder, convex outline | Works | `rigid_test` |
| Shaped bodies and models as obstacles | Works | `rigid_test`, `bake_test` bowls |
| Triangle mesh as a free body | Not yet | refused; use its convex outline |
| Fast and spinning things against thin walls | Works | `rigid_test` (200 at up to 400 m/s) |
| Mass, friction, bounce, stacks, sleep | Works; a stone under something a hundred times heavier may dip up to 2 cm into the floor while a heap settles, and in about 1 of 100 heaps something still stirs after 10 s | `rigid_test`, and by hand 550 random heaps of 60 |
| Ball, hinge with limits and drive, glue, distance limits, breaking | Works | `rigid_test`, `bake_test` |
| Limits of a ball joint: how far it bends, leans (the cone) and twists | Works, as sockets between the parts of a person; not yet for the joints of a scene | `fall_test` |
| A person who falls out of any movement | Works from the command line, for every style; in the window on the page Physics | `fall_test`: free fall, momentum, energy, limits, rest, taking over the pose and the speed, the same file when stopped, what is drawn is what was simulated |
| Staying up after a push, protecting oneself in a fall | Partly: from the command line; what fails is said above | `alive_test` |
| Getting up and going on | Works on even ground with room | `alive_test` getting up: the recording that fits, no jerk, arrives, the same file when stopped |
| Cloth: stretch, shear, bend, pins, wind, tearing | Works | `cloth_test`, see the limits below |
| Cloth against solids that stand, move or fall | Works | `cloth_test` |
| Cloth against itself and other cloth | Works | `cloth_test` cloth on cloth, crumpled: no crossing left at the end; while a cloth goes on tearing into more than about a hundred pieces some stay |
| A blanket over cushions, cushions on each other | Works | `cloth_test` cloth on cloth, found inside a cushion |
| Seat cushions with walls, seams, piping and foam | Works | `cloth_test` seat cushions |
| Cushions: closed, filled, pressed in and coming to rest | Works | `cloth_test` cushions; crushed quite flat the two sheets may cross |
| Fabrics (cotton, silk, wool, denim, leather) | Partly | plausible numbers, not measured from real cloth |
| Cloth from any shape, closed ones filled | Works | `cloth_test` cloth from any shape, `bake_test` bowls |
| A skirt on a walking person | Works | `wear_test`: three steps and a turn, never more than 4 mm in the body, no crossing at the end; at the widest step single threads are stretched by up to 60 percent |
| An open jacket or coat | Partly | `wear_fit` how wide it is, `wear_test` and `wear_grid.py` people of every kind walking. Jackets are offered to everybody, coats up to a build of 0.5 (`setup.doubt`; for broader ones the window says why not). No more than 12 mm in the body in 89 of 90 walks in jackets and 35 of 36 in coats up to 0.5; in the others single points are up to 15 mm in the upper arm. The picture hides that (`tuck_test`, `wear_test 7`). Under the arms the cloth still crosses itself, in some 60 places on average; a hand may go through the skirt of a coat that flies |
| Hair on a person's own head, outside head, neck and shoulders | Works | `wear_test` hair on a head; give her `hair=bald` |
| Hair against cloth | Works one way | `veil_test`: cloth pushes hair, hair does not push cloth |
| Hair: length, bending, coils, solids, many from few | Works | `strand_test` |
| Rugs: pile on a plane | Works | `strand_test` a rug |
| Hair against hair, of one head and of several things | Works | `mane_test`: two that cross at up to 3 metres a second, a bundle's volume, energy, two tails swung into each other, heads at random; faster than that single hairs may still go through |
| Hair against hair, the number on the page | Works | `editor/tests/physics_test.ai`, `hair_push.txt` through the hidden window |
| Rope between places and things | Works | `strand_test` |
| Rope that a free thing hangs on | Partly | right period, but the drawn end may be some millimetres off the thing |
| In the window, on the Physics page | Works | `editor/tests/physics_test.ai` every step, its undo and its settings; `physics.txt` and `physics_more.txt` through the hidden window |
| Smoke, fire, water | Not here | see "For another solver"; `bake_test` what is in the way |

## Limits worth knowing

- A sheet that is very stiff for its weight needs more small steps (`--fine`) to be as stiff as asked; with too few it is
  softer, never unstable. `cloth_test` needs 256 for its shelf.
- Pushing a cloth hard with a heavy thing stretches it more than the fabric should allow.
- A rolling cylinder has 24 sides, as it is drawn.
- Between two kept frames a picture is on the straight way between them; a cloth that tears there tears at the next.

## Speed

This machine, one thread:

| What | Time for one second of motion |
|---|---|
| 60 mixed bodies falling into a heap | about 40 ms |
| Tablecloth of 961 points | about 0.9 s |
| Tablecloth of 3721 points | about 9 s |
| Sofa of four seat cushions, a pillow and a throw | about 21 s |
| A skirt of 1281 points on a walking person | about 10 s |
| 120 guide hairs of 20 points | about 0.2 s |
| A walking person's hair, 100 guides of 18 points, 0.45 m | about 7.5 s; with hair against hair 7.9 s |
| The same, 200 guides of 28 points, 0.7 m | about 16 s; with hair against hair 30 s |

## Tests

    airc run toolkits/scene3d/sim/tests/rigid_test.ai --mode release -- SEED COUNT
    airc run toolkits/scene3d/sim/tests/cloth_test.ai --mode release -- SEED COUNT CASE
    airc run toolkits/scene3d/sim/tests/strand_test.ai --mode release
    airc run toolkits/scene3d/sim/tests/mane_test.ai --mode release
    airc run toolkits/scene3d/sim/tests/bake_test.ai --mode release -- SEED
    python toolkits/scene3d/sim/tests/sim_tool_test.py SCENE3D_EXE
