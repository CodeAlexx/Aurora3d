# Aurora 3D

The 3D toolkit and its window. A native 3D core for blocking out shots: rooms and things, people made of blocks, cameras, motion and
shots, kept in one JSON file. It knows nothing about any app or video model. This page covers the scene side;
drawing is done by whatever takes a `frame.Frame`.

Everything is metres, seconds and degrees; Y is up; a figure with yaw 0 faces +Z. `frame.ai` has the rest of
the conventions.

## Modules

| Module | What it is for |
|---|---|
| `frame.ai` | One picture's worth of data; all that the scene side and a renderer share |
| `space.ai` | Vectors, rotations, placements, look-at, projection, picking rays |
| `shapes.ai` | Box, plane, cylinder, sphere, capsule, checkerboard, at their real size |
| `actor.ai` | The figure: joints and limits, styles, poses, reaching, looking, walking |
| `scene.ai` | The scene and its rules: add, find, change, remove, copy, notes, undo |
| `act.ai` | What people do while they stand or sit, and the moods of a walk |
| `motion.ai` | Where everything is at a moment: keyframes, walks, cameras, shake |
| `sample.ai` | Scene + shot + frame number -> `frame.Frame`, with or without people |
| `file.ai` | The scene file |
| `moves.ai` | Camera moves that write ordinary keyframes, and what a camera does in words |
| `place.ai` | Anchors, standing at, sitting on, putting on, carrying; usual camera framings |
| `furniture.ai` | Table, round table, chair, wall with a window, from plain blocks |
| `profile.ai` | What one use of the clips asks for, as data |
| `same.ai`, `passes.ai` | Whether the shots tell of the same people, place, hour and light; shots longer than the video program makes in one go |
| `prompt.ai` | Who and what each block is, the reference list, a first draft of the prompt |
| `check.ai` | Warnings; they never stop anything |
| `paint/` | Unwrapping bodies and painting them in layers ([README](paint/README.md)) |
| `match/` | A room and camera from a photo, a camera move from a film ([README](match/README.md)) |
| `tool.ai` | The command line; `RECIPES.md` has tested command lists for common shots |
| `turn.ai` | One program at a time for one file |
| `look.ai` | Contact sheets and floor plans without a graphics card |
| `board/`, `library/boardtext.ai` | The Storyboard page of the window, and the changes it makes to a film's text |
| `formats/` | OBJ, STL, PLY and the text form of USD in and out, FBX in, and the page Model files; `load.ai` takes any model file by its ending |
| `film.ai` | A whole film from one text: scenes, prompts, clips, packages and a sheet ([STORYBOARD.md](STORYBOARD.md)) |
| `model/` | Bodies of our own: shaping, solids, modifiers, letters ([README](model/README.md)) |
| `gltf/` | Models from and for other 3D programs: `.glb` and `.gltf` files, below |
| `rig/` | Characters with bones, skins and movements; has its own [page](rig/README.md) |
| `camerawork/` | Rigs, lenses, framings that find a free place, whole scenes covered in a style; its own [page](camerawork/README.md) |
| `library/` | Ready-made things and places, made of ordinary blocks, below |
| `nature/` | The outdoors: plants, ground with hills, water, sky and weather, plain or detailed ([README](nature/README.md)) |
| `movers/` | Vehicles that drive, ships, planes, animals, crowds, traffic, chases; has its own [page](movers/README.md) |
| `buildings/` | Rooms, houses, streets and towns from a simple plan or a sentence ([README](buildings/README.md)) |
| `text/` | Words and flat drawings as solid letters, moving titles, credits ([README](text/README.md)) |
| `draw/` | Lines drawn in space with the pointer, for oneself or for the film ([README](draw/README.md)) |
| `sound/` | Sounds in a scene, and the mix heard from its camera ([README](sound/README.md)) |

## Use from a program

    var world: scene.Scene = match file.load(path) { ok(found) => found, err(failure) => { ... }, }
    let shot: u64 = option.unwrap(scene.slot_of(world, scene.SHOTS, shot_id))
    let count: u64 = sample.frame_count(world, shot)
    let picture: frame.Frame = try sample.build(world, shot, number, true)     // false: the empty room
    let view: frame.Frame = sample.view_frame(world, time, eye, option.none(), false)   // any eye, for an editor

Things are found by id (`scene.find`, `scene.named`) and changed in place: borrow the entry, set its fields,
then ask `scene.problem`. `add_...`, `set_key`, `remove`, `duplicate`, the moves and the placing calls check
for themselves and leave the scene as it was when they refuse. For undo call `scene.remember(steps, world)`
before a change, then `scene.undo` and `scene.redo`.

A frame depends only on the scene and the time, so any frame may be made alone or in any order. Within one
shot the meshes and the order of the instances stay the same from frame to frame.

## Use by an assistant

`mcp/aurora-mcp.ai` is an MCP server: an assistant such as Claude Code builds scenes with it, looks at them, and makes pictures and
guide clips. See [mcp/README.md](mcp/README.md).

## Use from a command line

    airc build toolkits/scene3d/tool.ai -o scene3d --mode release
    scene3d new cafe.json
    scene3d add cafe.json room Cafe --size 6,2.6,6
    scene3d add cafe.json table Table --parent Cafe
    scene3d add cafe.json actor Ana --height 1.68 --color "#2446b8"
    scene3d place cafe.json Ana stand-at Table.left
    scene3d add cafe.json camera A --at 0,1.5,2.8 --aim 0,1,0
    scene3d move cafe.json A push-in --start 0 --duration 5 --by 0.8
    scene3d add cafe.json shot "Shot 1" --camera A --room Cafe --profile "MiniMax H3 reference"
    scene3d check cafe.json
    scene3d prompt cafe.json "Shot 1"

`scene3d help` lists every command and option. A change is saved only if the whole scene still makes sense.
Commands that change the same file at the same time take turns; an editor window that has the scene open does not know of that yet.
[RECIPES.md](RECIPES.md) shows how to get from one sentence to a shot, with 23 tested examples. `scene3d look film.json sheet.png`
draws moments of every shot, and `scene3d map film.json map.png` the floor from above, both without a graphics card.

**Shots that go together.** People, clothes, place, hour, weather and sound are told in the same words in every prompt, because they are
written once: a person's and a room's description, the notes of the scene. Only a shot with an hour, weather or look of its own differs. `check`
and the warnings in the window compare each shot with the one before: another hour or weather, somebody who is in two places at a cut, light
told from another side than before, one person under two descriptions, more reference pictures than the program
takes. A prompt somebody wrote by hand is never changed; the warnings say where it differs from the scene. For a shot longer than one pass
`scene3d prompt cafe.json "Shot 2" --pass 2` prints what its second part is told ([SHOT_PACKAGE.md](SHOT_PACKAGE.md)).

For a film of several shots write a storyboard, one text with the people, scenes and shots: `scene3d storyboard film.txt out` makes the
scenes, prompts and one sheet, `scene3d-film film.txt out` (film.ai) the clips and shot packages too. [STORYBOARD.md](STORYBOARD.md)
has the format, `examples/last-bus.txt` is one minute long.
`examples/table-shot.json` was made this way: two people, a table and a mug, a slow push-in, and a second
camera that goes round them.

## Models from other programs

    scene3d inspect chair.glb                                     what is in it, and what can be used
    scene3d import chair.glb cafe.json Chair --height 0.9 --at 1,0,0
    scene3d import dancer.glb cafe.json Dancer --height 1.7 --clip Waltz
    scene3d set cafe.json Dancer --block yes --color "#1e2860"    plain boxes in one flat colour, still dancing
    scene3d key cafe.json Dancer joint:Head --time 0 --value 0,0,30
    scene3d export cafe.json cafe.glb --shot "Shot 1"

Reads and writes glTF 2.0, `.glb` and `.gltf`, with buffers and pictures inside the file or beside it. Metres, Y up
and the front along +Z are glTF's own conventions, so nothing is turned. Many files are not in metres after all;
`inspect` says so when a size is odd, and `--height` puts it right.

**In a scene** a model is a box with an `asset`: the box is its size and place, so placing, picking, carrying and
copying work as for any box. `--at` says where the model's own origin goes. White leaves its colours alone; any
other colour is multiplied in, and `colored` off draws it in grey like other things. `as_block` draws up to 48 boxes
in one flat colour, one for each larger limb or part, which move along: the form a video model follows best. `clip`
plays one of the model's own movements. Keyframes on `joint:NAME` turn a joint, on top of how it rests and in place
of what the movement does to it; `shape:NAME` sets one of its shapes from 0 to 1.

**Kept** in `scene3d-assets/ID/model.glb` beside the scene file, once for each model. ID comes from the content: a
scene never holds a path, and a file that was changed is refused. Move the folder along with the scene, or call
`store.carry`. A model that is missing is drawn as its box, and `scene3d check` says so.

**Older programs** open a scene with models and see boxes; what they do not know they keep. Only a scene in which a
model is posed by keyframes is written as version 3, which they refuse.

**Drawn** by the block renderer in flat colours, taken from the material, its picture and the colours at the
vertices, up to 16 to a surface. Everything else about the material (roughness, metal, glass, coat, sheen, bumps,
pictures with their UVs, tangents) is kept in `library.Asset.model` for a renderer that can use it.

**Export** writes a scene, a shot (`--shot`) or some things (`--only`), with names, parents, colours, the camera, the
light and all movement worked out at `--rate` steps a second, the shot's own rate by default. People are a node for
each joint, or with `--skin yes` one surface with a skin. Imported again, every triangle is within 0.02 mm of where
it was at the times of the pictures.

| Module | What it is for |
|---|---|
| `model.ai` | What a file holds, as plain data; the limits |
| `read.ai`, `write.ai` | Bytes to a model and back. `read` trusts nothing |
| `pack.ai` | A file with others beside it into one; keeps file names inside the folder |
| `geometry.ai`, `pose.ai`, `paint.ai` | Surfaces, movement and skins, the colour of each triangle |
| `library.ai` | Models ready to draw: `sample.view_frame_with` and `build_with` take one |
| `store.ai` | The folder beside the scene file |
| `bring.ai`, `export.ai` | Into a scene and out of it |
| `commands.ai` | Import, export and inspect as one call each |

From a program:

    var lib: library.Library = library.empty()
    var missing: array<string> = store.fill(lib, world, "cafe.json")              // again after an undo or a load
    let picture: frame.Frame = try sample.build_with(world, lib, shot, number, true)
    let done: commands.Brought = try commands.bring_in(world, lib, "chair.glb", "cafe.json", "", wishes)

Texture coordinates come along as `uvs` of the meshes, as the colour picture of the material lies on the surface, and go out again. The
colours of vertices (COLOR_0) become `inks` when the program sets `lib.bodies.blend`, because its renderer can blend them; block
pictures keep one colour for each surface. Where a picture gives the colour there are no inks. Opacity in them is lost.

OBJ (with its MTL and pictures), STL and PLY (`formats/`) go in and out by the ending of the file: `import chair.obj`, `export film.json
all.stl`. Coming in, each is turned into the same `.glb` a scene keeps, so all of the above goes for them too. STL and PLY files usually have
Z up and OBJ files Y; `--up y|z` says otherwise. None of them says its unit: 1 is a metre, `--height` or `--scale` corrects it. Going out,
they hold how everything stands at the first moment, without movement, cameras and lights. Not read: curves and free surfaces, strips,
clouds of points.

FBX comes in, binary and text, from version 7 (2011) on; it does not go out. The format has no official description, so `fbx_parse.ai` follows
public notes about the file and `fbx_read.ai` the public documentation of the maker's own programming kit, and its head says what is guessed.
In: the tree of things with every part of a placement, units and axes, normals, places on pictures, colours, materials with pictures beside or
inside the file, and every movement of whole things with its round, straight and held curves. Left out with a note: bones and shapes,
cameras, lights, curves and free surfaces, more than one layer of a movement, pictures that are moved or sized on their surface.

The outdoors (`nature/`) and the copies of effects are worked out for a picture; an export takes them as they stand at its first moment, each
surface once and a node for every copy. They are seen from the shot, or from the first camera, so what is far away is simpler. Plants stand
upright without wind. A file above 50 MB is not written before its size was said: `--large yes`. Of a scene's sky only USD keeps anything.
Vehicles and animals in their detailed form go out that way: a car's shell, doors and wheels as parts that move, an animal as one surface with
a skeleton. In deep bends it differs from the renderers by up to 3 cm, for files bend a skin more simply. What is painted on things goes along
as pictures. With `--close yes` (in the window "People from close by") people have finer skin with pictures of colour, roughness and
slopes, and eyes with a clear front, some 25 MB for each. Their hair goes out in
fewer, broader strands; with `--fine-hair yes` (in the window "Every strand of their hair") all of them, some 60 to 80 MB for each. Not in any file: rain and snow in the air, the stars of open space, painting on
vehicles in their detailed form.

USD goes in and out as text, `.usda`, and as a package, `.usdz`, after its public documentation. In: meshes with normals, places
on pictures and colours in every spread, groups of faces, the simple shapes, placements of every kind and order, movement of whole things,
UsdPreviewSurface materials with PNG or JPEG pictures, cameras, lights, bodies held by a skeleton and shapes they change into, copies set
by points (each a node, all sharing one surface; 100000 things at most), units and which way is up. Out: the same without copies; people
as parts that move whole, or as one surface with a skeleton with `--skin yes`.
Many copies of a few surfaces go out as one list of copies, and the sky as a picture on a light all round. A light with a surface comes in as a lamp at its middle.
Left out with a note: the light of a whole sky, movement of copies, variants and whatever lies in other USD files (let the other program
write one flattened file), steps in between of shapes, rounding by subdivision, a see-through picture of its own, roughness and
metal in two pictures. The binary form
(`.usdc`, and inside most packages) comes in too, after the public USD Core Specification 1.0.1 of the Alliance for OpenUSD, versions 0.7 to
0.12; what goes out is always the text form. In the window, the page Model files shows a file before it comes in and writes all of these formats.

Not there: points and lines, compressed shapes (a file that needs them is refused by name), WebP and KTX pictures,
movement of anything but nodes, shapes and the angle of a camera, parallel cameras in a scene. Glass is drawn solid
by the block renderer. Limits: 512 MB, 10 million triangles, 100000 nodes; `model.ai` has them all.

## Ready-made things and places

`library/` holds about a hundred things at their real sizes (furniture, kitchen and bathroom, food, bags, vehicles,
trees, buildings and more) and 25 places with cameras, ten of them outdoors with hills, plants and water (`nature/`). All are blocks made by the code here, no files. What is
added is an ordinary group: every block can be moved, coloured or taken out, and it is saved like anything else.

    scene3d library                          everything, by kind; `scene3d library couch` finds things that fit
    scene3d add film.json sofa "Sofa" --at 0,0,-1 --size 2.6,0.8,0.95
    scene3d place film.json Ben sit-on "Sofa.seat 2"
    scene3d spots film.json "Sofa"           where people fit on it, and what of it opens
    scene3d open film.json "Fridge" door --to 1 --start 2 --duration 1.5
    scene3d drive film.json "Car" --by 12 --start 0 --duration 5
    scene3d grab film.json "Suitcase" Ana --start 0 --duration 5
    scene3d new cafe.json --place cafe --people yes

From a program:

- `catalog.items()`, `catalog.kinds()` and `catalog.search(list, typed, kind)` fill a menu; `preview.item` draws the
  little picture of one with the block renderer, `preview.place` that of a place.
- `catalog.add` puts a thing into the scene, `catalog.resize` makes it again in another size (its ids and colours stay;
  feet, handles and cushions keep sensible sizes). A size outside `least` to `most` times the usual one is refused.
- `use.spots`, `use.movers`, `use.set_open`, `use.move_open`, `use.drive` and `use.grab` are the commands above;
  `place.sit_at` seats somebody on one of several seats.
- `places.all()`, `places.search`, `places.add` and `places.people` do the same for places. All cameras of a place are on
  one side of the line between the two likely people. The room's notes `anchor.mark 1`, `anchor.mark 2` and others are
  spots where somebody can stand, with floor to walk between the first two.

A thing keeps three kinds of notes: `library` (its name and size), `anchor.SPOT` (`x,y,z,yaw,floor`) and `move.NAME`
(a part that turns, slides or rolls). To add a thing, write a recipe with the builders of `draft.ai` in one of
`home.ai`, `small.ai`, `outside.ai` or `venue.ai`, and give it a line in `catalog.ai`; the tests then cover it.

## People

A figure is one flat colour with two dark eyes and a nose block. Its style is saved with it:

- **Block** (the default): one box for the body, a cube head on a short neck, two box arms. No legs; it glides with a small bob.
- **Jointed blocks**: boxes for hips, torso, arms, legs and feet.
- **Rounded**: the same with round limbs, neck and head.
- **Person**: a clothed human with a face, hair and fingers. Who it is follows from the actor's description, height and
  colour ("an old woman in a red skirt"); any part of it can be said instead: `--person "kind=old woman; hair=long"`.
  The scene file keeps those words only (and says version 4 then); the surfaces are made when they are needed, a second or two each,
  and kept in the user's cache folder. While one is being made the window shows the Rounded figure.

All four use the same sixteen joints, so changing the style changes only what is drawn. Motion is made of
walks, poses, reaches and looks, and of keyframes on top of them for anything else (`joint:left_hand` and so
on). Feet that are down stay down: when a leg is too short the hips come down. A sharp turn gets extra steps.
A reach leans in as far as it must and says how far the hand falls short (`motion.Figure.miss`).

In a new scene people walk as people were recorded: hips, back, head, arms and feet follow curves taken from real strides, at a slow, a middle and a hurried pace,
and no stride is like the one before (`gait_curves.ai`). The scene says so with the note `gait` = `natural`; one person can have his own. Scenes without it walk as
they always did (`scene3d note FILE scene gait natural` changes one, `plain` for one person keeps him out). Runs are from a recording too, and a walk
that begins where and when another one ends, hardly another way, goes on without a stop: so somebody walks, then runs. Who talks makes smaller gestures when
somebody stands close in front.
The curves are derived from **100STYLE** by Ian Mason, Sebastian Starke and Taku Komura, https://zenodo.org/records/8127870, licence CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/): averaged over strides, against the phase of the step, and carried over to our figures.

There they also sit down and get up as recorded people do (`sit_curves.ai`): bent forward out of the last step, hips back before down, hands on the thighs, and the first
step begins while the back still straightens. Hands lie on the arms of a seat that has some (parts called arm or armrest). Who turns round does it in three steps,
the first of them the last of the way. `idle`, `listen` and `talk` are recorded people too (`living.ai`, `living_curves.ai`): weight that goes from foot to foot, heads
and hands that talk. The plan's times and places hold: at its end the hips are on the seat, or up. A hand that reaches or holds something does that.
"The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."

Movements from files: bones called `rThigh` and `lThigh` say which side is which, also without toes. A head that leans by some 20 degrees or less half of the time
is taken for how that person carries it, not for a nod, and left out.

What somebody does while standing, sitting or kneeling is a pose with a name that moves (`act.ai`): `idle talk listen nod
"shake head" drink type dance "pick up" "put down" "open door"`, and `phone` and `hug` move a little too. They go on until the
next pose, and no two people do them alike. An arm that is held somewhere (crossed, on a hip) takes no part. A walk can have a mood:
`calm happy sad tired proud hurry`.

Under strain (`strain.ai`): `brace` (hands clamped to the armrests, the body thrown at each hit, the head late), `"wrestle controls"`, `flinch`,
`cower`, `"shield eyes"` and `stagger` (with steps that catch the fall). What throws people is the movement of the thing they ride on or
are in, read from its keyframes: a ship that jerks to the left throws them to the right. `--shaken-by THING` names it, else the smallest moving
thing around them is taken; when nothing moves there the hits are made up. Hands go to grips and controls a library thing says it has. It is the
same for blocks and people.

`reach ... --carry yes --put P` lets the hand take the thing along and put it down there.

Muscles of a Person show when `muscles` in `--person` is above 0 (1 is strong): the upper arm swells when the elbow bends, the calf on tiptoe.
`tension:left_biceps`, `tension:all` and the like are keyframes from 0 to 1 that tense them. Without it everybody looks as before.
Recorded movements come from files (`animate/recorded.ai`): `scene3d recorded MOVES.bvh` tells what a .bvh, .fbx, .glb or .usd holds (bones are enough, but a .usd needs a surface), and
`scene3d recorded MOVES.bvh FILE WHO --from 2 --to 6 --start 1` puts it on somebody; in the window it is "From a file..." on the page Movements. It fits
people of every height, blocks too: turns are carried over, the way in leg lengths, and feet stay where they stand. The bones may have the usual names
or names that say nothing, rest with arms out or down, face any way, have Z up, and be in any unit. The scene keeps the movement in its own short form
(some 5 kB a second), so the file may go. Whoever does it goes along its way, and the next walk begins where it ended; with `--on-the-spot yes`, or while
they walk or ride anyway, they do it where they are. `--repeat yes --duration 20` goes round after round, each from where the last one ended. A bar longer
than the movement holds its end. Not taken along: fingers, shoulders by themselves, a back that bends in more than one place, and movements of animals.
`examples/recorded/walk-round.bvh` is one to try.

A Person also breathes, shifts weight, blinks, moves the eyes before the head, and opens the mouth when talking; a note `voice` on
the pose names a WAV file whose loudness the mouth follows, and a note `smile` (0 to 1) on the pose or the actor says how much of one; `brows` (0 to 1)
raises the brows the same way.

For faces that fill the picture the realistic renderer has `studio-shoot ... --close`: skin with pores, lines, freckles and moles, redness on
cheeks, nose, ears and knuckles, creases that follow the face, wet eyes, lashes and nails. It follows from age, skin tone and `seed`; `freckles`,
`moles`, `lines` and `oil` (0 to 1) in `--person` say it instead. Nobody else changes by it.

Limits: people do not avoid each other. Feet find steps and ramps, and hands close around things, only for the style Person; for
the others a walk rises evenly, except on ground with hills (`nature/`), where everybody's feet find it.

## Things, light and floor

Things are drawn in grey by how bright their colour is, from 42 to 85 percent, so only people have colours. Set
`colored` to draw a thing in its own colour. A room's floor has a light checkerboard, which makes camera
movement easy to see; `checker` 0 turns it off. The note `floor` on the scene, or on one floor, draws other marks instead: `soft`,
`specks` or `plain` (`scene3d note FILE scene floor specks`); a video model can take the checkerboard for real tiles. The note
`ground look` on the room tells the prompt what the real ground is; places from the library have one. The light is even at any hour. The time of day is a note named
"time of day" on the shot or the scene, and only goes into the prompt.

### What people do

`library/acts.ai` has whole actions as one call each: `go` (round the furniture, `way.ai`), `sit_down`, `lie_on`, `get_up`, `get_in`,
`get_out`, `ride`, `take`, `put`, `hand_over`, `shake_hands`, `hug`, `write`. Each returns when it is over, writes ordinary walks,
poses, reaches and keyframes, and leaves the scene as it was when it refuses. `library/held.ai` keeps things in hands: a note says
who holds what and how, so a program asks `held.untouched(world)` before a change to somebody's motion and gives the answer to
`held.refresh` after it; things in hands and following cameras then go along, and keyframes changed by hand are left alone.

`take`, `hold` and `grab` choose a grip by the thing's shape, its name and its notes, and whether the hand has it before the body or hangs with it. `--grip`, `--shift`, `--turn`
and `--arm` say it instead, in the window the page In the hand (People) does. The hand opens on the way, closes at the thing and opens again; the thing itself
starts from where it lies and ends where it is put. A phone and a letter are held up to the eyes. A cup whose handle is on the far side is taken round its body. In scenes saved before there were grips the holds stay
as they were; press a grip, or say `hold` again, to give them one.

    scene3d take film.json Phone Ana --start 1
    scene3d take film.json Cup Ben --start 1 --grip round --hand left --shift 0,0.01,0 --turn 0,0,15

Underneath are a few plain additions. A walk may have a `pace` (`run`, or `ride` on a thing) and a `rise`. A reach to a person may
name a `spot` (hand, shoulder, back and so on). Poses of the arms alone (`hand-up`, `phone`, `carry` ...) go on top of whatever the
body does. Files without any of these are unchanged.

For the prompt, a note `does` on a motion says it in other words (`none`: not at all), a note `beat START DURATION` on a person or
thing tells what no block shows, and notes `weather` and `time of day` on the scene or a shot are words only. `{12}` in such words is
the thing or person with that id.

A ready-made place brings notes on its room for the prompt: `sound` (distant traffic; birds and wind) and `ground` (what footsteps are
on). `weather` is what is seen, and how it sounds follows from it, or from a note `weather sound`. The light and the weather are said in the
summary and again where the picture is described; a note `film look` on the scene goes in once.

Not there: people do not look out for each other (a crowd does, `movers/`), and a thing cannot vanish into a pocket.

## Profiles

A profile holds sizes, frame rate, allowed frame counts, lengths, reference limits, labels, the prompt's
sections and every sentence of the draft. "MiniMax H3 reference" and "Plain video" come along. For another
model print one with `scene3d profiles NAME`, change the JSON, and give the file's name wherever a profile
is asked for. The draft is a start: the text a person settles on is kept in the shot's `prompt`.

## The scene file

`"schema": "air.scene3d"`, `"version": 2`, 3 when an imported model is posed, or 4 when somebody has the style Person. Every known field must be there and in range; otherwise loading
stops and names the thing and the field, such as `at /actors/0/height (Ana, id 27): expected metres from 0.4
to 3, got 17`. A misspelt field is therefore reported as missing, together with the word that was probably
meant.

- Members a version does not know are kept where they were and written back, so programs can add their own.
  `scene3d check` lists them, with the closest known field, in case one is a slip of the pen.
- Older versions are read and brought up to date. Version 1 files get "Rounded" people and coloured things,
  which is how they looked. A newer version is refused.
- Ids are never given out twice, not even after an undo.
- Saving writes a new file beside the old one and swaps them.
- Files over 16 MB, more than 20000 entries, or things nested deeper than 64 are refused (`scene.MOST_ENTRIES`,
  `scene.DEEPEST`, `file.MOST_BYTES`).

### Room for later

Nothing of this is built here yet. The places for it are:

- **Materials**: a top-level `materials` list and an optional member on objects.
- **Other figures**: a new name in `actor.part`; joints and motion stay as they are.

Each raises the file version by one and adds its defaults to the reading of older versions in `file.ai`.

## Tests

    airc run toolkits/scene3d/tests/core.ai --mode release
    airc run toolkits/scene3d/tests/same_test.ai --mode release
    airc run toolkits/scene3d/tests/stress.ai --mode release -- 7
    airc run toolkits/scene3d/tests/figure.ai --mode release
    python toolkits/scene3d/tests/tool_test.py SCENE3D_EXE
    python toolkits/scene3d/tests/keeps_test.py SCENE3D_EXE
    airc run toolkits/scene3d/tests/gltf.ai --mode release
    airc run toolkits/scene3d/tests/library.ai --mode release
    airc run toolkits/scene3d/tests/library_places.ai --mode release
    airc run toolkits/scene3d/tests/acts.ai --mode release -- 7
    python toolkits/scene3d/tests/recipes_test.py SCENE3D_EXE
    python toolkits/scene3d/tests/storyboard_test.py SCENE3D_EXE
    python toolkits/scene3d/tests/formats_test.py SCENE3D_EXE
    airc run toolkits/scene3d/tests/boardtext.ai --mode release
    airc run toolkits/scene3d/tests/storyboard_stress.ai --mode release -- toolkits/scene3d/examples/last-bus.txt 1 60
    airc run toolkits/scene3d/tests/gltf_stress.ai --mode release -- 7 0 40000

`core` checks known answers for the maths, winding and normals, the scene's rules, sampling and the file.
`stress` makes random edits, undoes and saves them, and reads damaged and hostile files; its argument is the
seed. `figure` checks limbs, planted feet, reaching, styles, moves, framings, warnings, prompts and the
example, which it finds from any folder inside the repository. `gltf` has known answers for model files, and sends
shots out and back; `gltf_stress` damages model files, its own or ones it is given. All of it runs on the
processor. `gltf_pictures` compares pictures of a shot before and after an export, and needs a GPU.
