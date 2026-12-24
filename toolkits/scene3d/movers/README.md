# Aurora 3D: things that move by themselves

Vehicles, ships, animals, crowds, traffic, chases. Everything ends up as ordinary keyframes, walks, poses and looks, so the block
renderer, the other renderers, export, picking and undo need to know nothing about it. `scene3d move help` lists the commands.

    scene3d add film.json car "Red car"
    scene3d move film.json "Red car" go --start 0 --through "0,20" --to 14,34 --face 90 --lights yes
    scene3d add film.json horse Star --at -8,0,0 --yaw 90
    scene3d move film.json Star carry --who Ana --start 0
    scene3d move film.json Star run --start 0.5 --to 12,2
    scene3d chase film.json Thief --after Police --start 0 --through "0,55" --to 60,70 --speed 17 --start-speed 14
    scene3d traffic film.json Traffic --lanes "-60,2;60,2 | 60,-2;-60,-2" --count 8
    scene3d crowd film.json People --count 60 --area -12,6,12,14 --facing 90
    scene3d move film.json Ship take-off --start 1 --height 12
    scene3d send film.json Star --start 4 --to 20,8                                anything goes there, whatever it is
    scene3d film film.json Thief,Police --start 0 --duration 5.9 --cuts 2          cameras and shots of them

## Good to know

- **One order after another.** An order begins where the thing is at `--start`, at the speed it has then, and replaces whatever it did
  from that time on. Each prints when it is over; start the next one there.
- **A shot that begins in the middle of a drive** wants `--start-speed`; a crowd sets off from standing, so let the shot begin a second
  after its `--start`.
- **Crowds last.** They keep clear of what is there when they are added: things, vehicles, animals, people. `disperse` takes one out.
- **Cameras.** `film` finds a way to show what moves: along ahead of, beside or behind them, or from a place beside their way, whichever keeps
  them large (`--fill`), whole and in sight, with one lens where one will do. `--from above` is for parking and formations. People who act
  are the business of `scene3d camera cover`.
- **Colours.** `add film.json car Red --color "#c82828"`, or `set`: the body, not glass, tyres and lamps. Grey cars on a grey floor are hard to see.
- **Riders.** Somebody placed on the seat of a bicycle or motorbike pedals and steers when it moves; `carry` puts somebody on a horse or
  dragon. They are held there by keyframes until `move FILE Star get-off --start T`, while it stands still: the far leg swings over, and from
  then on they walk and act like anybody (a note `own feet T` = x,y,z,yaw on the person). Cars, buses and ships take along who sits or stands
  in them, with pitch and bank; `get-in` and `get-out` work before and after a drive.
  Give riders and whoever sits the style `Jointed blocks` or `Person`: a plain `Block` figure has no legs while it sits.
- **Hills.** On ground of `nature/` whatever has wheels follows it, each wheel on the ground, trailers on their hitch; a deck or bridge more
  than a metre above the ground is left alone. Animals keep the height they start from.
- **Dust** of a ship is only told in the prompt, unless `--dust yes`: round puffs were read as boulders.
- **Detail.** `scene3d detail FILE WHAT` gives an animal one smooth surface that bends with its bones, a car a rounded shell with dark
  glass, and everything else soft edges, for the shaded and realistic renderers. While somebody sits in a detailed car or one of its doors
  stands open, its windows are open and one sees people, seats and wheel; else its glass is dark and it is one closed body. Block clips want blocks.
- **Prompt.** What a mover does is kept in notes `leg START END` = WORDS|slides|back and told from there. A crowd is one subject, its people
  carry a note `background`.
- **Warnings** (`scene3d check`): movers that run into each other or into people, speeds and jerks no such thing can do, wheels that go
  sideways, feet that slide.

## In the window

Two pages of the area Animate. **Drive**: choose what should move, draw its way by clicking on the ground, drag places about, Go; the line shows how
it will really go and when it is there. Below: what such a thing can do from the mark on, and Film it. **Crowd**: an area for people or lanes for
cars, then Make; the sliders change the crowd that is chosen, which remembers its settings. All work is done beside the window (`window/beside.ai`) with the
same commands as above, each one step to undo.

## Files

| File | What |
|---|---|
| `road.ai`, `pace.ai` | a way with a bend that changes without jumps; how fast along it, standing exactly on the mark |
| `keys.ai` | many fine values into few keyframes, in place of what was there |
| `frame.ai`, `drive.ai`, `go.ai` | wheels, axles, springs; rolling without slipping, leaning, trailers, trains; orders |
| `hills.ai` | wheels on ground with hills |
| `riders.ai`, `parts.ai` | people on saddles; lamps, blinkers, brake lights, wipers |
| `fly.ai`, `ship.ai`, `void.ai` | planes, helicopters, boats; spaceships; stars, rocks, a way between them, rooms that shake |
| `beasts.ai`, `animals.ai`, `herd.ai` | how animals are built and stand; their blocks; an animal of a scene |
| `gaits.ai`, `wings.ai` | walking, trotting, running, sitting, eating, looking; flying, landing, swimming |
| `chase.ai`, `crowds.ai`, `traffic.ai` | many at once |
| `film.ai` | cameras and shots of what moves |
| `watch.ai` | what `check` finds |
| `coats.ai` | the detailed forms; `sample.ai` puts them into a picture |
| `fleet.ai` | vehicles for the library |
| `commands.ai` | the command line |
| `window/` | the pages Drive and Crowd |
| `sports_car.ai` | the low sports car of `cars/` on wheels that roll and steer, in detail or in blocks, with beams that go along; its doors stay shut |
| `night_drive.ai` | that car through a wet street at night: the scene, its guide in blocks for a video model (`guide FOLDER`, no card needed), and path traced pictures with lamps that move (`shoot`, `pictures`) |

A vehicle of your own works when it is a group with its front toward +Z whose wheels are groups `NAME-wheel` ... with a note `move.wheels`
(library/README.md), and a note `mover` that names one of the kinds of `frame.kind_named`. A ship: groups `pod`, `pod 2` (axis X, jets back), moves
`gear` ... (low down, high folded), a spot `dock`.

An animal is a skeleton as in `rig/`: bones by name, front +Z, left +X, limbs along -Y, one group each; keys on their `rotation` are the pose.

## From a program

    var o: go.Order = go.order(start)
    array.push(o.places, mark)
    let trip: go.Trip = try go.to_mark(world, car, o)              // also straight, turn, turn_in_three, park_beside
    let trip = try ship.fly(world, id, o, ship.plain())             // take_off, up_and_away, land, hover, jump, dock
    let trip = try gaits.go_to(world, dog, order)                   // turn, take, graze, look, mount; wings.flight, wings.swim
    let down = try riders.get_off(world, who, start, 0.0, 0.0)      // from a horse or a bicycle; the answer is when they stand
    let made = try crowds.add(world, wish)                          // react, remove, members; traffic.add, lamps
    let shots = try film.cover(world, film.ask(ids, start, seconds))
    let end = try chase.chase(world, first, others, order, gap, jink, weave)      // formation, bolts

An order that is refused leaves the scene exactly as it was.

## Limits

- Speed is measured along the map, so a steep road is driven a little faster than told. Rails do not follow hills. Vehicles look out for nothing;
  only traffic does.
- People in a flying ship keep their place in it; they cannot walk about in it while it flies.
- A chase's followers keep to the line of the first; formations of animals in the air and of planes keep their times only roughly.
- Turns are for wheels and feet; there is no swimming for people, no jumping for animals, no falling over.
- Rotors turn slower than life, or a film of 24 pictures a second would show them standing or going backward.

## Tests

    airc run toolkits/scene3d/movers/tests/road_test.ai  --mode release -- SEED    roads and speeds against known answers
    airc run toolkits/scene3d/movers/tests/drive_test.ai --mode release -- SEED    slip, marks, parking, leaning, trailers, riders
    airc run toolkits/scene3d/movers/tests/ship_test.ai  --mode release -- SEED    ships, planes, helicopters, boats, rocks, a shaken room
    airc run toolkits/scene3d/movers/tests/beast_test.ai --mode release -- SEED    planted feet, positions, wings, chases, formations
    airc run toolkits/scene3d/movers/tests/crowd_test.ai --mode release -- SEED    crowds, reactions, traffic, warnings, 300 people
    airc run toolkits/scene3d/movers/tests/refuse_test.ai --mode release -- SEED 250   orders of every kind at random: nothing of a refused one stays
    airc run toolkits/scene3d/movers/tests/tell_test.ai --mode release             a drive in words for the prompt, part by part
    airc run toolkits/scene3d/movers/tests/risen_test.ai --mode release            whose seat is taken away stands up
    airc run toolkits/scene3d/movers/tests/film_test.ai  --mode release -- SEED    a camera for what moves: large, whole, in sight; colours
    airc run toolkits/scene3d/movers/tests/sports_test.ai --mode release -- FOLDER  the sports car: rolling, steering, leaning, beams, materials
    airc run toolkits/scene3d/movers/tests/coat_test.ai  --mode release            detailed forms, lamps, wipers
    drive toolkits/scene3d/movers/tests/ways.txt --size 1600 900 --no-gpu         ways as they are clicked, Film it before Go
    drive toolkits/scene3d/movers/tests/pages.txt --size 1600 900 [--no-gpu]      the two pages, with pointer and keys (editor/tests/drive.ai)
    airc run toolkits/scene3d/movers/tests/sizes.ai      --mode release            prints the size of every animal
