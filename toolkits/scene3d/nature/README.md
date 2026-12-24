# Aurora 3D: the outdoors

Plants, ground with hills, water, sky and weather for the scenes of this toolkit, made by rules: no files, no pictures.
A scene keeps only short settings in notes; everything is worked out from them when a picture is made, the same in every
program.

Everything has **two forms**, and one setting of the scene switches:

- **block**, the usual one: plain grey shapes (a ball or two cones on a post, a box for a hedge), light and dark squares on the
  ground so that camera movement is easy to see, two gentle waves on the water. No grass, no flowers, no rain, no sky: hour,
  season and weather are words in the prompt. This is what a video model follows best.
- **detailed**: branches, leaves, grass, stones, coloured ground, waves with foam, rain with splashes, snow that lies on roofs, clouds.

## Use from a command line

    scene3d new film.json --place meadow --people yes        ten places outdoors; `scene3d library outside` lists them
    scene3d nature form film.json detailed
    scene3d nature look film.json sheet.png                  every shot, without a graphics card
    scene3d nature ground film.json Land --size 300,300 cover=meadow hills=3 size=60 "road=3:0,-140;4,0;0,140"
    scene3d nature plant film.json oak "Old oak" --at -6,-12 --high 14 --seed 4
    scene3d nature scatter film.json Wood kind=spruce:3,birch:1 box=-90,-120,90,-20 spacing=5
    scene3d nature water film.json Sea --size 900,600 --at 0,0,-320 kind=sea waves=0.6
    scene3d nature sky film.json date=2026-06-21 time=20:40 lat=48 lon=11 zone=2 clouds=0.3
    scene3d nature weather film.json wind=6 toward=80 rain=0.5
    scene3d nature season film.json autumn
    scene3d nature space film.json sun=-100,20               stars and a sun instead of the sky over the ground
    scene3d nature planet film.json Home --at 260,-60,-330 --size 260 kind=blue hit=3 beam=2.5 spread=8 break=12
    scene3d nature stand film.json Ana --at 3,-20            her walks follow the ground from there
    scene3d nature drive film.json Car --along "0,-60;4,0;0,60" --start 0 --duration 8

`scene3d nature help` lists everything. `scene3d nature at film.json 3,-20` says how high and steep the ground is there and
who can stand on it, `way` does so for a whole way, `sun` says where the sun and the moon stand, `count` how many copies and
triangles a picture has.

## In the window

The editor has two pages in the work area Scene. **Outdoors**: blocks or leaves, the season, an hour by name or by the clock, clouds, haze, fog,
weather, the sky of open space, and a button that lights the realistic view with this sky. **Grow**: adds ground, pond, river, sea or a planet, and shows
every setting of the one that is chosen as a number or a word. Three tools work in the 3D view: **Plant** sets one with each click, **Field**
fills what is dragged over and moves the corners of a field, **Path** goes from click to click and moves the places of paths that are there. Each
change is one step to undo.

Plants, the fine ground and the places of a field are worked out between the pictures there (`garden.for_window`, `grow_one`), so the window
does not stand still; a rough ground and an emptier field are seen for about a second. A film never waits for anything: it gets everything at
once, and the same picture. `scene3d nature count` tells the longest step.

## Through the windows of a room

`scene3d nature view film.json fitting` (or `garden`, `street`, `nothing`), then `nature light`; in the window: Outdoors, Through the windows. A
garden or a street is painted into the picture of the sky, so it costs the renderers nothing. It goes with the hour: windows over there are
lit when the sun is low. Block clips and prompts know nothing of it. It moves with the direction one looks in, not with a few steps of the camera.

## Use from a program

    scene.remember(steps, world)                                             // for undo, as with any change
    let id: u64 = try set.add_plant(world, "Old oak", "oak", 0, at, 0.0, 14.0, 0.0, 4, 1.0, "")
    try set.change(world, id, "season=autumn")
    let picture: frame.Frame = try sample.build_with(world, lib, shot, number, true)

Pictures need nothing more: `sample.ai` puts the outdoors into every frame. What was worked out is kept in `lib.garden`, so
keep one library for a scene. `lib.garden.form` overrides the scene's form for one program; `lib.garden.air = true` also draws
the sky as a dome and tints far things, for a renderer without a sky; `lib.garden.budget` is the number of triangles above
which plants get simpler.

| Call in `set.ai` | What it does |
|---|---|
| `add_plant`, `change_plant` | One plant or stone |
| `add_ground`, `add_water`, `add_scatter`, `change` | From settings as text; `change` alters some of them |
| `set_sky`, `set_weather`, `set_season`, `set_form` | Of the whole scene; the sky also sets the light's direction and the prompt's words |
| `stand`, `drive` | Put on the ground; drive along points over hill and dale, wheels turning |
| `ground_at`, `way_over`, `problems` | Ask: height and slope, the steepest place of a way, what the settings say wrongly |

`scatter.obstacles(world)` and `scatter.blocked(o, x, z, wide)` say whether a trunk, bush or stone of a scatter is in somebody's way.

| Module | What it is for |
|---|---|
| `kinds.ai` | The 41 kinds of plants and stones: sizes, outlines, colours for each season |
| `grow.ai`, `crown.ai`, `build.ai` | Growing one plant from kind, seed, age, season and size, at four levels of detail and as blocks |
| `ground.ai` | Height, slope, colour and surface of ground: hills, mountains, shore, lakes, a river bed, roads, level places |
| `scatter.ai` | Where many copies stand; obstacles |
| `water.ai` | Waves, ripples, the river's flow, foam |
| `sky.ai`, `panorama.ai` | Sun, moon, stars, clouds, brightness; a look and a picture of the sky for the realistic renderers |
| `planet.ai`, `cosmos.ai`, `ball.ai` | The sky of open space; planets by day and night, and one that burns and breaks apart |
| `weather.ai` | Wind, drops, flakes, leaves at a time |
| `garden.ai` | Into the frame, with everything that is kept from picture to picture |
| `set.ai`, `places.ai`, `nature_tool.ai` | Changes to a scene; the places; the command line |
| `chance.ai`, `words.ai` | Numbers by seed and place; settings as text |

The settings are explained at the top of `ground.ai`, `scatter.ai`, `water.ai`, `sky.ai` and `weather.ai`.

## How a scene holds it

- Ground and water are planes, a plant is a box, a scatter is a group, each with a note (`nature.ground`, `nature.water`,
  `nature.plant`, `nature.scatter`). Older programs show the plane and the box and keep the notes. The box of a tree is only its trunk,
  so people walk under its crown.
- Sky, weather, season and form are notes of the scene itself.
- Copies carry the object id of their scatter, so picking, the prompt and the checks see "the oaks and birches" as one thing.
- Notes are copied with the scene and come back with undo. `scene.duplicate` does not copy notes, so a copied plant is a box
  until it is told again.

## Nothing pops

How finely a plant is drawn, and which far grass is left out, is settled for a whole shot from the nearest the camera comes to
it. All frames of a shot have the same copies in the same order; only their placement (wind) and the numbers of moving water change.
A camera that is moved freely in an editor is taken in steps of three metres, so there things may change as it goes.

## What works

"Works" means a part of `tests/nature_test.ai` (named here) passes for many seeds; "Partly" says what is missing.

| Feature | State | Proof, or what is missing |
|---|---|---|
| 41 kinds of plants and stones by seed, age, season and size | Works | `plants`: the same again bit for bit, the height and width asked for, faces outward, at all four levels and as blocks. That they look like their kind is judged by eye |
| Simpler with distance | Works | `plants`, `frames` |
| Ground: hills, shore, lake, river bed, level places, roads cut in | Works | `ground`: known heights and slopes, roads level from side to side and gentle enough for cars, no cliffs, the drawn surface on the heights |
| Mountains | Partly | looked at only |
| Height and slope at a place, along a way | Works | `ground`, `nature_tool_test.py` |
| People walk and run over hills, feet on the ground | Works | `edits`, for all four styles; the feet to within 5 centimetres, the body lags by up to 20 on steep hills |
| Things driven over hills, wheels on the ground | Works | `edits` |
| Scatters: density, spacing, slope, heights, roads, places and things kept free | Works | `scatter` |
| Edits move no other copy | Works | `scatter`: density, area, a house, a kept place |
| On any surface | Works | `scatter`, on a ball; imported models go the same way and are not tested |
| Hundreds of thousands of copies | Works | see Speed |
| Is a trunk in the way | Works | `scatter`, against a plain search; `library/way.ai` does not ask it yet |
| Water: waves, slopes, ripples, shore, the same points in every picture | Works | `water` |
| River that flows, foam, rings of rain | Partly | looked at only |
| Sun for a date, hour and place | Works | `sky`: the worked example of the published solar position algorithm within 0.012 degrees, sunrise and sunset, solstice, equinox, poles |
| Moon and its phase, bright stars | Works | `sky`: published examples within 0.02 degrees, two eclipses of 2026, the pole star, Sirius. Faint stars are by chance; the planets of our own sky are missing |
| Stars and sun of open space, fixed in the sky | Works | `space`; how it looks is judged by eye |
| Planets of seven kinds with a lit and a dark side | Works | `space` |
| A planet that is struck, cracks, burns and breaks apart | Works | `space`: closed pieces that fill the crust, the fire's way, pieces that start from rest and never come back, the same copies in every picture. The realistic renderers do not let the cracks shine yet: `cosmos.glows` says which meshes should |
| Clear sky, sunset colours | Works | `sky`: within a third of the realistic renderer's computed sky, from high to low sun |
| Clouds | Partly | `sky`: they cover what is asked for; one flat layer, no shadows on the ground |
| Fog and haze | Partly | only where the sky dome is drawn; the realistic renderers have no fog yet |
| Sky for the realistic renderers | Works | `sky`: written and read back the same, the light of a full moon |
| Wind that moves plants | Works | `weather`; plants lean as a whole, their leaves do not flutter one by one |
| Rain, snow, blowing leaves | Works | `weather`: how they move; under a flat and a leaning roof it does not rain |
| Snow that lies | Partly | on boxes, plants and ground; looked at only |
| Nothing pops within a shot | Works | `frames`: ten places, both forms, a moving camera: the same copies in the same order; any frame alone is the frame in its turn |
| Scenes without the outdoors unchanged | Works | `frames`; dumps of four scenes are byte for byte those of three builds without it |
| Exact undo, files read and written again | Works | `edits` |
| Bad settings are refused with a reason | Works | `hostile`: 6000 damaged lines a run |
| Ten places with three or four cameras | Works | `frames`, `tests/library_places.ai` |

## Speed

Working out one picture, on one thread of this machine, without drawing it:

| Scene | The first picture of a shot | Each one after |
|---|---|---|
| The ten places, detailed: 25 to 4400 copies, 0.2 to 2.9 million triangles | 0.1 to 2.6 s | 0.03 to 0.4 s |
| 435000 copies of 50 meshes (grass, daisies, oaks, spruces), all moving in the wind | 3.7 s | 0.3 s |
| Eight people walking over hills | | 3.6 ms (0.9 ms on a flat floor) |

The large scene takes 170 MB of memory in all.

## Limits worth knowing

- So far all of this has been looked at through `look.ai`, on the processor. The block, shaded and realistic renderers have not drawn it on a card
  yet, neither the places nor the scene with 435000 copies.
- People and cars follow the ground; other keyframes do not. Somebody who starts a walk more than 0.6 metres above or below the ground is
  taken to be on something else and stays at that height.
- A person is not led round the trees of a scatter: use `keep=` or a road, or ask `scatter.blocked`.
- The ground is a height for each place: no caves and no overhanging rock.
- Water does not push things and is not pushed by them; `ripples=` says where rings begin. It is drawn as an opaque surface.
- Rain and snow are drawn within nine metres of the camera. Snow lies on boxes, plants and ground, not on imported models, round things or people.
- Wet ground is darker; there are no puddles and no reflections in it yet.
- The sky dome is for looking and for the block renderer. The realistic renderers get their sky from the files `scene3d nature light` writes.

## Tests

    airc run toolkits/scene3d/nature/tests/nature_test.ai --mode release -- SEED [PART]
    python toolkits/scene3d/nature/tests/nature_tool_test.py SCENE3D_EXE
    airc run toolkits/scene3d/tests/library_places.ai --mode release
    airc build toolkits/scene3d/nature/tests/sheets.ai ...       pictures of every kind, level and season, to look at
