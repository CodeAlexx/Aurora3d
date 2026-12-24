# 3D toolkit: rooms, houses, streets

A floor plan as a few lines of text, or a sentence, becomes a building of ordinary scene objects: walls with thickness, doors that open,
windows, stairs, floors, a roof, furniture. It stays joined to its plan, so a changed plan changes the building and keeps what stands in it.

    scene3d build flat.json add --words "a two-bedroom flat with an open kitchen, windows to the south" --seed 2 --furnish yes --style cosy
    scene3d build flat.json map plan.png                     every storey from above, as an architect draws it
    scene3d build flat.json change "window living south wide 2.4 key window:living|south"
    scene3d build flat.json views living --make yes          cameras and shots for a room, walls out of their way
    scene3d build flat.json form full                        all details and colours; `form plain` goes back
    scene3d build flat.json look                             materials for the realistic renderer
    scene3d build town.json town --blocks 2,2 --mood "old town" --seed 3

`scene3d build help` has every command and the whole plan language. A plan in one look:

    plan Beach house
    storey 2.6
    room living living 0,0 5.2x4.2 "Living room"
    room kitchen kitchen 5.2,0 3x4.2
    room hall hall 0,4.2 8.2x1.5
    front hall south at 1
    door hall living at 2
    open living kitchen
    window living north wide 2
    roof gable pitch 40

x is east, z is south, metres. A room is measured from the middle of an inner wall to the middle of the next, so it is clear by 0.12 m less
each way. Walls are never written: they stand where two rooms, or a room and the open air, meet.

## Walls at any angle, and round ones

A room can be drawn by its corners. In the window: click a room on the floor map and drag one of its corners, or click a wall and type its
radius. In a plan:

    room living living corners 0,0 6,0 round 4 6,5 0,5 "Living room"     from corner 2 to corner 3 the wall is round, radius 4 m
    room pavilion room circle 20,0 3                                       round; `sides 6 20,0 3` has six equal sides
    window living wall2 wide 1.2                                           wall2 begins at corner 2; north-east and so on work too
    bay living north at 2 wide 2.4 deep 0.8 window                         three walls that stand out, or one with `round`
    tower living south-west 1.8                                            a new round room at a corner of the house; `sides 8`
    corner living 2 6.5,-0.4        corner living north-west cut 1.2       round living east 5

The last four change rooms that are there: what `show` prints has only the corners that come of it. Rooms that meet at a corner follow
it, on other storeys too where it is a corner of the house; doors and windows stay where they are in the house. A round wall is drawn in
straight pieces that leave the circle by at most 2.5 mm; doors and windows in it are flat, and refused where they are too wide for the bend.

Such a plan goes through `bent.ai` as a whole, its square rooms too, and a plan of rectangles through the older files, so that it gives what
it always gave. What differs: corners are mitred, the edges of floors show between the storeys in the colour of the wall, and a gable or hip
roof covers the square part of the house only (the rest is flat), or goes up to one point where there is none. Flat and leaning roofs fit
every outline. Furniture stands at walls that run along x or z; at others it keeps its distance, so round rooms are emptier.

## Three forms

| Form | What is there | For |
|---|---|---|
| `plain` | all rooms, in grey: walls round their openings, panes, door leaves, floors with a checkerboard; furniture in 3 to 8 blocks each | block scenes that guide a video model |
| `full` | also frames, bars, sills, skirting, handles, bands, shutters, awnings, letters on signs, plaster inside, colours | shaded and realistic pictures |
| `mass` | the outside only, a block for each storey with panes laid on | towns seen from afar |

`change` goes from any form to any other; groups, doors and rooms keep their ids.

## From storey to storey, and the roof

    scene3d build house.json change "stairs hall landing spiral 0,0 2.2x2.2 up north"
    scene3d build house.json dig                                  a cellar with stairs and light shafts, where they fit
    scene3d build house.json uplift                               a lift through all storeys
    scene3d build house.json climb Ana --start 2                  one foot on every step
    scene3d build house.json lift --from 0 --to 2 --start 3 --with Ana
    scene3d build house.json change "dormer south at 3 wide 1.6"

or in words: "a house with 3 bedrooms, spiral stairs, a cellar, a lift and two dormers". On the Build page all of it stands under "Stairs,
cellar and lift" and "Dormers in the roof".

- A **spiral stair** goes once round to the left and ends over where one came in; a storey over about 3.6 metres takes two rounds. It stands in
  the square at the far end of its rectangle. The smallest is about 1.9 metres each way for a usual storey: a tread is never less deep than 18
  centimetres where one walks.
- A **cellar** is a storey with a number below 0. `cellar 2.3` stands in a plan like `storey 2.6`, its rooms behind it. The ground floor stays at
  height 0 and keeps its ids when a cellar comes or goes. Before its windows there are pits under bars; the land leaves them open. Ground that
  is not the house's own land (a plane, hills) is not cut.
- A **dormer** names the side it looks to. The roof is cut open under it and its own roof ends on the main one. It is refused where it would
  reach over the ridge.
- A **lift** names a room on every storey it stops at. Its ride is keyframes of "Lift cabin" and of the door leaves, and a ride (walk entry) for each
  person inside; they can be moved like all others. What the lift did after that moment is replaced. When ceilings change, the cabin's keyframes
  go to the same storeys.

## In the scene

The building is a `room` object (a group inside something else), its storeys are groups ("Cellar", "Ground floor", "Floor 1"), and in each storey stand groups for rooms, walls
and stairs. A room's group carries its name ("Kitchen", "Main bedroom"), has its origin in the middle of its floor, and is the parent for
what you put there: `scene3d add flat.json armchair Chair --parent "Main bedroom"`. Furnished rooms have the marks `mark 1` and `mark 2`, a
talk's distance apart. Doors open with `scene3d open flat.json "Door Hall to Kitchen" door --to 1`; people walk through open ones.

What a change does: parts still wanted keep their ids and only move; new ones come, others go. A part somebody moved, coloured or
removed stays as they left it (the answer says how many). Things, people, cameras, their keyframes and walks keep their distance to the
nearest wall of their room; what belongs together (a chair and its table, a lamp on its bedside table) goes together. A thing whose
room is gone stays where it was. Nothing is checked for room after such a change; look at `map`.

## Files

| File | What |
|---|---|
| `area.ai`, `plan.ai` | Rectangles in whole millimetres; the plan: records, text and JSON, changing, what is wrong with it |
| `walls.ai` | From rooms to walls, openings, railings |
| `parts.ai`, `facade.ai` | From walls to the list of blocks in each form; the styles as data |
| `build.ai` | Blocks into a scene, and changing them later |
| `floor.ai`, `furnish.ai`, `plainer.ai` | Where furniture may stand and whether people get through; rules for each kind of room; things in few blocks |
| `invent.ai` | A sentence to wishes, wishes and a seed to a plan |
| `views.ai` | Places for cameras; walls, ceilings and roofs out of a shot |
| `street.ai` | Streets and towns |
| `cuts.ai` | Blocks cut along a slanting wall |
| `sweep.ai`, `bent.ai` | Areas with sides at any angle; rooms drawn by their corners: their walls, faces and clear floors |
| `bent_parts.ai`, `bent_map.ai` | The blocks and the map of such walls, floors, railings and roofs |
| `reshape.ai`, `wishes.ai` | Corners moved, added, cut and rounded, bays, towers; the same asked for in a sentence |
| `roofs.ai` | One roof over any outline: slopes, gables, a single leaning one, as closed shapes |
| `storeys.ai` | All blocks of a building: those of `parts.ai` and the ones of the next lines |
| `spiral.ai`, `cellar.ai`, `dormers.ai`, `lifts.ai`, `lift_parts.ai` | The numbers and shapes of spiral stairs, cellars, dormers and lifts |
| `climb.ai`, `lift_run.ai`, `lift_keys.ai` | People on stairs; rides in a lift; its keyframes when the building changes |
| `fit_in.ai`, `wish_levels.ai` | Places for stairs, cellars and lifts in a plan that is there; the same from a sentence |
| `garden.ai` | A garden round a house, from the plants of nature/ |
| `see_in.ai` | Seeing into a building in the free view |
| `redraw.ai` | Changing a plan as one draws: a wall dragged with the rooms on both sides, a door slid, a room added |
| `window/` | The Build page of the window: `page.ai`, stairs to dormers `levels.ai`, its memory `state.ai`, the floor map `sheet.ai`, corners and round walls `corners.ai`, streets beside the window `beside.ai` |
| `fit_plan.ai`, `fittings.ai` | Curtains, blinds, radiators and sockets: their lines and words; where there is room for them, and their blocks |
| `sag.ai`, `soft.ai` | Folds and hanging cables by their length; cloth and cables as they are drawn |
| `cables.ai`, `step_aside.ai`, `fit_commands.ai` | Cables, poles, drawing curtains; furniture that makes room; their commands |
| `looks.ai`, `map.ai`, `commands.ai` | Look files, maps, the command line |

## Curtains, radiators, sockets and cables

    scene3d build flat.json add --words "a two-bedroom flat with heavy curtains, ribbed radiators and sockets, blinds in the kitchen"
    scene3d build flat.json change "curtains house; curtains living both pole open 0.4; curtains bed1 none; radiators house"
    scene3d build flat.json draw --of living --to 0 --start 1 --seconds 2      drawn shut as keyframes; without --seconds at once
    scene3d open flat.json "Curtains Living room" curtain --to 0.5             one half of one window
    scene3d build flat.json cable all                                          every standing lamp to the nearest socket
    scene3d build street.json poles --from -30,0,-8 --to 30,0,-8 --sag 0.8     poles with wires

Lines of the plan say it for the house, a room or one window (by its key); the nearer one counts, and `none` takes it away there. A word for
the house hangs curtains in rooms one lives in, and puts no radiator behind kitchen units. On the page Build the same stands at the window or
room that is chosen, and for the whole house under Furniture.

Nothing hangs or stands where a door swings, at stairs, or where less than 0.7 m of way would be left: that window goes without, or its rail
is shorter. Furniture the program puts in keeps off; what it had put there before steps forward, and what cannot is named. Curtains hang in
their window's wall, so a wall that is taken out of a shot takes them along.

Cloth and cables have a length that never changes. A curtain is drawn by a part that slides along the rail (`move.curtain`, as a door's), and
its folds get deeper as they get narrower; a keyframe on that part moves the cloth. A cable follows the things at its ends. Both are worked out for each picture
(`soft.ai`); an older program shows a box. A model file for other programs holds them as they hang at its first moment.
`draught 0.1` in its line blows the hem into the room by itself, at no cost. For real wind give one half to the simulation (sim/):

    scene3d sim cloth flat.json "Curtains Living room-curtain cloth" --fabric cotton
    scene3d sim pin flat.json "Curtains Living room-curtain cloth" top
    scene3d sim world flat.json --length 3 --wind 0,0,1 --gust 0.5          then sim bake

## Use from a program

    var p: plan.Plan = try plan.read(words)                                  // or invent.invent(wish, seed)
    let id: u64 = try build.add(world, lib.bodies, p, "Flat", 0, parts.PLAIN, at, yaw, 0.0, font)
    let n: u64 = try furnish.apply(world, id, wish)
    var next: plan.Plan = try plan.change(p, "window bed1 south wide 2 key window:bed1|south")
    let report: build.Report = try build.change(world, lib.bodies, id, next, parts.PLAIN, 0.0, font)
    let door: option<u64> = build.part_id(world, id, "door:hall|kitchen")
    let clear: views.Cleared = try views.wild(world, shot, false)

Every call leaves the scene as it was when it refuses. For undo call `scene.remember` before it, as everywhere. Bodies (gables, hipped
roofs, letters) are in `lib.bodies`: save them with `bodies.save` before the scene.

## Walls out of the way

`views.wild` takes what is between a camera and the room it looks into out of one shot. When the camera looks straight enough, its near
distance is set just past the wall. Then the wall is only not seen: it still keeps the sun out and the lamplight in, in every renderer.
From a corner or from above that would cut into the room, and the shot leaves out whole walls, the ceiling, the roof, storeys above,
other rooms' furniture, and what hangs on or leans at such a wall. The block renderer's light does not change by that; in the realistic
renderer light then does come in where the wall was. `views.restore` puts everything back.

## What works

| Feature | State | Proof, or what is missing |
|---|---|---|
| Plans as text and JSON, errors with their line | Works | `buildings_test` "plans that are refused", "there and back", "damaged plans" |
| Clear sizes, wall volumes, steps | Works | "known measures", "a house by hand" |
| Walls, floors and ceilings without a gap, at six heights of each storey | Works | exact cuts, not a grid: every random home |
| No block in another, furniture included | Works | every random home, plain and full. Rugs, bars across glass and chairs under tables are allowed for |
| 0.6 m wide from the front door to every room, furnished, by stairs as well | Works | every random home, from the blocks alone |
| Doors swing clear; nothing tall before windows; chairs look at tables | Works | every random home |
| Changes keep ids, things, hand changes; exact undo; copies | Works | "changes", "copies" |
| Several storeys, straight and turning stairs, balconies, terraces, garages | Works | by hand and random |
| Roofs: flat, gable, hip, shed, over a house of any outline with right angles, as one closed shape | Works | `roofs_test`: 9000 random outlines, every place covered once at the right height, no gap; looked at for L and T shaped houses. A wing's end that would be a triangle becomes a gable |
| Plans from words | Works | "words"; at least 98 of 100 random wishes get a plan with a window in every room one lives in. Words it does not know are told. English only |
| Styles of furniture: plain, cosy, modern, sparse | Works | random homes use all four; whether they look good is judged by eye |
| Facades: brick, render, glass office, shopfronts, old town, industrial | Partly | looked at. In blocks brick is a colour; the realistic renderers get the surface |
| Signs with letters | Works | `command_test.py`; without a font a light bar stands for the words |
| Interiors behind windows | Partly | the rooms are there and the panes are glass in the look file; no realistic picture of it has been looked at yet. In plain blocks panes are dark on purpose |
| Drawing on a floor map: rooms, walls, doors, windows, exact numbers, one step to undo | Works | `redraw_test`, `window.txt` on the hidden window. Balconies and stairs are not drawn there yet: say them as a line of a plan |
| The Build page: words, plans as files, looks, furniture, cameras, walls away, streets | Works | `window.txt`; without a card, so the 3D view above the map has not been looked at |
| Streets and towns by seed | Works | `street_test` "streets": nothing in anything, same seed same town |
| A street or town changed as a whole: mood, form, cars, trees, storeys; another house on a plot, plots cleared | Works | `street_test` "a town changed", `command_test.py`, `window.txt` with its map. Houses changed by hand stay while the plots are the same (same number, blocks and length); else those that find no plot go, and the count is told. An empty plot is only built on again by undo |
| Seeing into buildings in the free view: roof, ceilings, upper storeys and the walls toward the eye step aside, with the tick on the Build page | Works | `see_in_test`: everybody on the storey is seen from eight sides, about 24000 looks at 100 homes, nothing goes to and fro at the turning points; `see_in.txt` with the card. Stairs stay, and hide who stands behind them. Plain and full form only |
| Walls out of the way | Works | `street_test` "walls away" at all four sides, a corner and from above, building turned |
| ... with the light staying right | Partly | follows from how both renderers use the near distance; not yet compared in realistic pictures, and hiding does let light in there |
| Real surfaces: bricks, stucco, roof tiles, floorboards, tiles, asphalt, cloth at their true size, in look files and in the scene itself | Partly | `street_test` reads them back, `scene3d material dress` makes all their pictures; flats looked at by day and at night. All pieces of a house or a street count their rows from one place; on a slanting wall bricks are wider than they should be |
| A building or a street made on the page has its surfaces and glass from the start and keeps them when it changes. Where a scene would come to more than 15,000 things and notes, as with a town of 2 x 2 blocks, it stays plain and says so | Works | `surfaces_test`: every pane is an opening, every block is made of what the look file says, guide picture and prompt stay the same, a changed house is dressed like a new one |
| Places for cameras | Works | `street_test` "places for a camera"; never inside a thing |
| Plaster on the room side of outer walls, slanting ones too, and round their windows (form `full`) | Works | `buildings_test` and `slants_test` (nothing overlaps, volumes); a brick room looked at in realistic stills |
| Slanting walls across a corner, of a room or of the house itself, with a window | Works | `slants_test`: exact volumes, 11 mistakes refused, furniture of 550 random homes keeps out. The roof above keeps its square corner, bands and gutters stop at the cut, and what was put in the corner before stays there |
| Windows that open, one or two wings, outward | Works | `command_test.py`: `scene3d open` turns a wing, and it stays open when the plan changes; middle pieces of wide windows and shop windows are fixed |
| Rooms with walls at any angle and round ones, by their corners: doors and windows in them, floors, ceilings, skirting, flat and leaning roofs | Works | `corners_test`: a rectangle, a triangle, a hexagon and a circle by hand; in random houses every place looked at is filled once and once only, and nobody meets a wall in any door; text and JSON there and back; 30 changes that make no sense refused |
| ... drawn on the floor map: a corner dragged, a wall round by its radius, bays, towers, corners cut and rounded; each one step to undo | Works | `corners.txt` on the hidden window, without the card |
| ... from words: a round or eight-sided tower, a bay or round bay, a round end, rounded or cut-off corners, a round or six-sided pavilion | Works | `corners_test` "sentences"; which corner or wall it is cannot be said there, only in a plan |
| ... with a gable or hip roof | Partly | over the square part of the house, whose eaves lie on the flat roof of the parts beside it, or up to one point where the outline is as good as a circle or an even shape; other outlines get a flat roof, and that is said |
| ... furnished | Partly | nothing stands in a wall or before a door, but only walls along x or z have furniture at them; bushes and flowers of a garden stay away from slanting walls |
| Dormers, cellars, lifts, spiral stairs | Not yet | |
| Curtains on a rail or pole, heavy, sheer or both, to the floor or the sill, open by a number that takes keyframes; roller blinds and slats | Works | `fittings_test` "a window by hand", "as drawn"; `fittings_command_test.py`, `fittings.txt` on the hidden window. Looked at in block pictures. Not at windows in slanting walls, nor at glass doors |
| Radiators, panel or ribbed, as large as the window allows; sockets, and a light switch beside every door | Works | `fittings_test` "a window by hand", "random homes": out of the way of doors, furniture and people |
| Curtains and radiators into a furnished house | Works | `fittings_test` "furniture steps aside"; a plant, bath or desk between other things may have to stay, and is named |
| Cables: a lamp's along the floor to the nearest socket, wires between poles, with the sag their length gives | Works | `fittings_test` "lengths", "cables". On the floor a cable goes to the wall and along it; it does not look for a way round furniture |
| Curtains in a real draught, by the cloth simulation | Partly | one trial from the command line: 1 second of a 1.1 m wide half in a 3 m/s wind took 46 s to bake, its top stayed on the rail, 4 places where it crosses itself at the end; not looked at as a picture. Do not draw such a curtain by keyframes as well |
| Sheer curtains and cables in realistic pictures | Partly | they have their materials; no realistic picture has been looked at yet |
| Spiral stairs with a rail, round opening above, one or two rounds | Works | `levels_test` "spiral stairs in numbers", "a house round a spiral stair", random homes |
| People go up and down all stairs, one foot on every step | Works | `levels_test`: every standing foot of a Person is on a tread, each tread is used; block figures go up evenly |
| Cellars, also two, with light shafts and stairs; dug under a house that is there | Works | `levels_test` "a cellar", "a cellar dug under a house", random houses: nothing of the ground in them, ids above stay |
| Dormers in gabled, hipped and leaning roofs, on every side that slopes | Works | `levels_test` "dormers": the roof is closed round the holes and lacks just their size, by hand and in random houses. There is no room behind them yet: the roof space is empty |
| Lifts: shaft, cabin, doors, rides by keyframes, people go along | Works | `levels_test` "people in a lift": feet on the cabin's floor all the way, no door opens on an empty shaft, higher ceilings, refusals |
| Gardens: path, drive, terrace, hedge with gaps, trees, bushes, flowers, lawn, in four styles; they follow their house | Works | `garden_test`: 500 random homes, nothing grows in the house, on a way or in a trunk; moved and added things stay. A plant that was deleted comes back when the house changes |
| Street trees with their season | Works | looked at in four seasons on the processor; `street_test` counts them |
| Rain and snow outside only | Works | `garden_test` "dry inside". Snow on the slopes of a hipped roof sticks out at the corners, as snow is laid on boxes (nature/) |

## Tests

    airc run toolkits/scene3d/buildings/tests/buildings_test.ai --mode release -- SEED HOMES      about 0.3 seconds a home
    airc run toolkits/scene3d/buildings/tests/street_test.ai --mode release -- SEED
    airc run toolkits/scene3d/buildings/tests/roofs_test.ai --mode release -- SEED OUTLINES
    airc run toolkits/scene3d/buildings/tests/slants_test.ai --mode release -- SEED HOMES
    airc run toolkits/scene3d/buildings/tests/corners_test.ai --mode release -- SEED HOMES
    drive toolkits/scene3d/buildings/tests/corners.txt --no-gpu --home t/home --size 1600 900
    airc run toolkits/scene3d/buildings/tests/fittings_test.ai --mode release -- SEED HOMES
    airc run toolkits/scene3d/buildings/tests/levels_test.ai --mode release -- SEED HOMES
    drive toolkits/scene3d/buildings/tests/levels.txt --no-gpu --home t/home --size 1600 900
    airc run toolkits/scene3d/buildings/tests/garden_test.ai --mode release -- SEED HOMES
    airc run toolkits/scene3d/buildings/tests/see_in_test.ai --mode release -- SEED HOMES
    airc run toolkits/scene3d/buildings/tests/surfaces_test.ai --mode release -- SEED HOMES
    drive toolkits/scene3d/buildings/tests/see_in.txt --home t/home --size 1600 900      with the card
    airc run toolkits/scene3d/buildings/tests/redraw_test.ai --mode release -- SEED HOMES
    drive toolkits/scene3d/buildings/tests/window.txt --no-gpu --home t/home --size 1600 900      the page (editor/README.md)
    drive toolkits/scene3d/buildings/tests/fittings.txt --no-gpu --home t/home --size 1600 900
    python toolkits/scene3d/buildings/tests/command_test.py SCENE3D_EXE
    python toolkits/scene3d/buildings/tests/fittings_command_test.py SCENE3D_EXE [EXE_BEFORE]
