# Recipes

Short command lists for common shots, for a person or a program that builds a scene from one sentence. Every one of
them is run by `tests/recipes_test.py`, which also reads what `check` and `prompt` say; copy one and change it.

## How to go about it

1. **Start with a place.** `scene3d library` lists them. `new --place X --shots no` gives the place and its cameras without
   its ready shots, which follow each other in time and are rarely the ones you want. `scene3d list` says where everything is, and
   `scene3d map film.json map.png` shows the floor with a grid of metres (x along the top, z down the side).
2. **Put the people in** with `--label`, which is who the prompt says they are, and different `--color`s. `place` is where they
   are from the start; `Kitchen.mark 1` and other marks of a place are free spots to stand on (`scene3d spots film.json Kitchen`).
3. **Let them act.** `add walk --to` goes round the furniture and prints when they arrive, and so do `sit`, `take`, `put`,
   `get-in`, `get-out`, `get-up`, `hand-over`, `shake-hands`, `hug` and `write`. Begin the next thing when the last is over.
   Times are seconds of the whole scene.
4. **Say what blocks cannot show** with `say` and `does`, the hour and the weather with
   `note film.json scene "time of day" "..."` and `note film.json scene weather "..."`, the style with `note film.json scene "film look" "..."`.
5. **Add one shot** with one camera and one move. `frame` finds a usual framing; it uses the size, room and start of the shot, so
   add the shot first. For this kind of model 124, 141, 158, 175, 192 or 209 frames are right (`--frames`).
6. **Look.** `scene3d look film.json sheet.png` draws eight moments of each shot without a graphics card (`--count 8`). Then
   `scene3d check film.json`, and read `scene3d prompt film.json SHOT` against what you see.

Good to know:

- A shut door is in the way. `open` it first; a walk says which thing stands in its way.
- Arms and body are two things: `hand-up`, `phone`, `carry`, `arms-crossed`, `hands-on-hips` leave somebody sitting who sits;
  `arms-down` ends them.
- To swap a motion, `remove` it by the number that `add` printed and add another. Things in hands and following cameras go along.
- Keep all cameras of a talk on one side of the line between the two people. `check` says when one is not.
- "Face is turned out of view" is a hint, not a fault: a writer has their back to the class.
- For a clip with cuts let the shots follow each other in time, ask `check --cut A,B,C`, and give all of them to `prompt`.
- For a film of many shots write a storyboard: STORYBOARD.md.

## Films

### A couple argue in a kitchen and one walks out

Talk is `say`; arms take their own poses while the body stands. Open the door before somebody walks through it.

    scene3d new film.json --place kitchen --shots no
    scene3d add film.json actor Ana --height 1.68 --label "Ana, a woman in a green jumper"
    scene3d add film.json actor Ben --height 1.82 --color "#c85020" --label "Ben, a man in a grey shirt"
    scene3d place film.json Ana stand-at "Kitchen.mark 1" --gap 0
    scene3d place film.json Ben stand-at "Kitchen.mark 2" --gap 0
    scene3d add film.json look Ana --start 0 --to Ben
    scene3d add film.json look Ben --start 0 --to Ana
    scene3d say film.json Ben "You never listen to me." --how angrily --start 0.2
    scene3d add film.json pose Ben --start 0.3 --pose point
    scene3d add film.json pose Ben --start 1.8 --pose hands-on-hips
    scene3d add film.json pose Ana --start 0.6 --pose arms-crossed
    scene3d say film.json Ana "Then I am done." --how quietly --start 2.2
    scene3d open film.json Door door --to 1 --start 1.5 --duration 0.8
    scene3d add film.json walk Ana --start 3.3 --to -3.6,1.5
    scene3d add film.json shot Argument --camera "Camera the room" --room Kitchen --frames 175

Check: nothing to warn about. The prompt says `says angrily: "You never listen to me."`, `crosses the arms`, `and out of it`.

### A chase down an alley

`--pace run`. Two people a second apart make a chase; let the camera stand low and turn with them.

    scene3d new film.json --place alley --shots no
    scene3d add film.json actor Thief --height 1.76 --label "a thief in a black hoodie"
    scene3d add film.json actor Officer --height 1.84 --color "#c85020" --label "a police officer"
    scene3d set film.json Thief --at 0.5,0,-5
    scene3d set film.json Officer --at -0.5,0,-6.4
    scene3d add film.json walk Thief --start 1 --to 0.7,6.3 --pace run
    scene3d add film.json walk Officer --start 1.5 --to -0.2,6.3 --pace run --does "chases {Thief}, running hard, and out of the frame"
    scene3d add film.json look Thief --start 1.9 --to Officer
    scene3d add film.json look Thief --start 2.9
    scene3d add film.json camera Chase --at -1.2,1.1,6.4 --aim 0.3,1.1,-2 --mm 24
    scene3d add film.json shot Chase --camera Chase --room Alley --frames 124
    scene3d move film.json Chase pan --start 2.3 --duration 1.8 --by 30

Check: nothing to warn about. The prompt says `runs toward`, `chases <Subject 1>`.

### Someone parks a car and gets out

Whoever sits in a car goes along with it. Start `get-out` when `drive` is over.

    scene3d new film.json --place street --shots no
    scene3d add film.json car "Red car" --at -8,-0.12,1.0 --yaw 90
    scene3d remove film.json Car
    scene3d add film.json actor Ana --height 1.68 --label "Ana, a woman in a long coat"
    scene3d place film.json Ana sit-on "Red car.seat"
    scene3d drive film.json "Red car" --by 7 --start 0 --duration 3
    scene3d get-out film.json Ana "Red car.seat" --start 3.2
    scene3d add film.json walk Ana --start 5.9 --to 2.5,-2.4
    scene3d add film.json camera Park --at 3.2,1.7,-3.8 --aim -1.2,0.8,1 --mm 24
    scene3d add film.json shot Parking --camera Park --room Street --frames 192

Check: nothing to warn about. The prompt says `drives into the frame`, `opens the door and gets out of`, `shuts the door`.

### A teacher writes on the board while a pupil raises a hand

A raised hand does not make somebody stand up. Both have their backs to this camera, and check says so.

    scene3d new film.json --place classroom --shots no
    scene3d add film.json actor Teacher --height 1.74 --label "the teacher, a man with glasses"
    scene3d add film.json actor Pupil --height 1.45 --color "#c85020" --label "a pupil, a girl of about ten"
    scene3d place film.json Teacher stand-at "Classroom.mark 1" --gap 0
    scene3d place film.json Pupil sit-on "Chair 3"
    scene3d write film.json Teacher Whiteboard --start 0 --duration 3
    scene3d add film.json look Pupil --start 0 --to Teacher
    scene3d add film.json pose Pupil --start 1.5 --pose hand-up
    scene3d add film.json look Teacher --start 4.6 --to Pupil
    scene3d add film.json camera Back --at 3.4,1.7,3.2 --aim 0.3,1.0,-2.2 --mm 28
    scene3d add film.json shot Class --camera Back --room Classroom --frames 141

Check: it says `Teacher's face is turned out of view` and `Pupil's face is turned out of view`. The prompt says `writes on the whiteboard`, `is sitting`, `raises one hand high`.

### Two people hug at a bus stop in the rain

`hug` brings the first to the second, in time. Rain and the hour are notes on the scene: words for the prompt, never blocks.

    scene3d new film.json --place street --shots no
    scene3d add film.json bus-stop "Bus stop" --at 0,0,-3.6
    scene3d note film.json scene weather "heavy rain, wet ground with reflections"
    scene3d note film.json scene "time of day" "a grey evening, the street lamps are on"
    scene3d add film.json actor Ana --height 1.66 --at 1.8,0,-1.6 --yaw -90 --label "Ana, in a yellow raincoat"
    scene3d add film.json actor Ben --height 1.8 --color "#c85020" --at -0.4,0,-1.9 --yaw 90 --label "Ben, in a dark coat"
    scene3d hug film.json Ana Ben --start 2 --duration 2.2
    scene3d add film.json camera Stop --at 0.9,1.6,2.6 --aim 0,1.25,-2.4 --mm 32
    scene3d add film.json shot Hug --camera Stop --room Street --pixels 256,144
    scene3d move film.json Stop push-in --start 0 --duration 5 --by 0.6

Check: it says `Ana's face is turned out of view`. The prompt says `The weather: heavy rain`, `puts both arms round <Subject 2>`, `pushes in`.

### A waiter brings plates

Things on the palm: `hold --by palm`. `put` wants somebody who has arrived.

    scene3d new film.json --place restaurant --people yes --shots no
    scene3d add film.json actor Waiter --height 1.78 --color "#2a8c4a" --at 1.75,0,-1.15 --yaw -90 --label "the waiter, in a white shirt and black apron"
    scene3d add film.json meal "Left plate" --at 0,3,0
    scene3d add film.json meal "Right plate" --at 0,3,0
    scene3d set film.json Waiter --pose carry
    scene3d hold film.json "Left plate" Waiter --start 0 --duration 10 --hand left --by palm
    scene3d hold film.json "Right plate" Waiter --start 0 --duration 10 --hand right --by palm
    scene3d remove film.json Plate
    scene3d remove film.json "Plate 2"
    scene3d add film.json walk Waiter --start 0.2 --to Table.back --gap 0.28
    scene3d put film.json "Right plate" Waiter --time 4.4 --on Table --aside 0.2,-0.1
    scene3d put film.json "Left plate" Waiter --time 5.4 --on Table --aside -0.2,-0.1
    scene3d add film.json shot Service --camera "Camera the restaurant" --room Restaurant --frames 175

Check: nothing to warn about. The prompt says `carrying`, `down on`.

### A child runs through a park to a parent

A child: `--height 1.1`. The parent kneels, and the arms find the smaller back by themselves.

    scene3d new film.json --place park --shots no
    scene3d add film.json actor Mia --height 1.1 --label "Mia, a girl of five"
    scene3d add film.json actor Dad --height 1.82 --color "#c85020" --label "her father"
    scene3d place film.json Mia stand-at "Park.far left" --gap 0
    scene3d set film.json Dad --at 1.2,0,0.6 --yaw -90
    scene3d add film.json pose Dad --start 1 --duration 1 --pose kneel
    scene3d hug film.json Mia Dad --start 3.4 --duration 1.5 --pace run
    scene3d add film.json camera Path --at 0.3,1.1,4.9 --aim 0.1,0.75,0.4 --mm 24
    scene3d add film.json shot Run --camera Path --room Park

Check: nothing to warn about. The prompt says `runs into the frame from the left`, `kneels down`, `hugs them close`.

### A phone call, pacing in an office

The pose `phone` keeps that arm still while they walk. The first position is a mark of the room.

    scene3d new film.json --place office --shots no
    scene3d add film.json actor Ana --height 1.7 --label "Ana, in a dark suit"
    scene3d place film.json Ana stand-at "Office.mark 1" --gap 0
    scene3d add film.json phone Phone --at 0,3,0
    scene3d set film.json Ana --pose phone
    scene3d hold film.json Phone Ana --start 0 --duration 12 --by handle
    scene3d add film.json walk Ana --start 0.3 --to "Office.mark 2"
    scene3d say film.json Ana "No, it has to be today." --how firmly --start 1
    scene3d add film.json walk Ana --start 3 --to "Office.mark 1"
    scene3d add film.json camera Desk --at 0.5,1.5,-2.6 --aim 0.45,1.1,1.3 --mm 22
    scene3d add film.json shot Call --camera Desk --room Office

Check: nothing to warn about. The prompt says `holds a phone to the ear`, `walks toward the right`, `walks toward the left`.

### An interview with cuts between three cameras

Three cameras on one side of the two, three shots one after another, one prompt: `scene3d prompt film.json Wide,Answer,Listening`. Turn each single camera toward the other speaker with `--angle`.

    scene3d new film.json --place living-room --shots no
    scene3d add film.json actor Host --height 1.72 --label "the interviewer, a woman with short hair"
    scene3d add film.json actor Guest --height 1.8 --color "#c85020" --label "the guest, an old man"
    scene3d place film.json Host sit-on "Sofa.seat 3"
    scene3d place film.json Guest sit-on Armchair
    scene3d add film.json look Host --start 0 --to Guest
    scene3d add film.json look Guest --start 0 --to Host
    scene3d say film.json Host "When did you first know?" --start 0.3
    scene3d say film.json Guest "The day I left." --how slowly --start 2.6
    scene3d add film.json camera Two
    scene3d add film.json camera "On the guest"
    scene3d add film.json camera "On the host"
    scene3d add film.json shot Wide --camera Two --room "Living room" --start 0 --duration 2.2
    scene3d add film.json shot Answer --camera "On the guest" --room "Living room" --start 2.2 --duration 2.5
    scene3d add film.json shot Listening --camera "On the host" --room "Living room" --start 4.7 --frames 45
    scene3d frame film.json Two two-shot --on Host,Guest
    scene3d frame film.json "On the guest" medium --on Guest --angle -35
    scene3d frame film.json "On the host" medium --on Host --angle 35

Check with `--cut Wide,Answer,Listening`: nothing to warn about. The prompt says `in 3 shots`, `[Shot 2] At 00:02.208, a medium shot`, `says slowly: "The day I left."`.

### A rooftop talk with an orbit

`orbit` goes round what the camera looks at. 30 degrees in five seconds is plenty, and stays on one side of the two.

    scene3d new film.json --place rooftop --people yes --shots no
    scene3d note film.json scene "time of day" "a warm evening just before sunset"
    scene3d set film.json "Actor A" --label "Ana"
    scene3d set film.json "Actor B" --label "Ben"
    scene3d say film.json "Actor A" "I might stay another year." --start 0.8
    scene3d add film.json shot Talk --camera "Camera the terrace" --room "Rooftop terrace"
    scene3d move film.json "Camera the terrace" orbit --start 0 --duration 5 --by -30

Check: nothing to warn about. The prompt says `in an arc around them`, `just before sunset`.

### A bedroom wake-up

`lie-on`, then `get-up`: up, legs over the side, standing.

    scene3d new film.json --place bedroom --shots no
    scene3d note film.json scene "time of day" "early morning, first light through the curtains"
    scene3d add film.json actor Ana --height 1.68 --label "Ana, in pyjamas"
    scene3d place film.json Ana lie-on Bed --aside -0.35
    scene3d get-up film.json Ana Bed --start 1.2
    scene3d does film.json Ana "wakes and opens her eyes" --start 0.3
    scene3d add film.json camera Foot --at -0.2,1.5,2.2 --aim -0.7,0.8,-0.9 --mm 24
    scene3d add film.json shot Morning --camera Foot --room Bedroom --frames 141

Check: nothing to warn about. The prompt says `is lying on the back`, `swings the legs over the side of the bed`, `stands up`.

### A shop theft seen from above

Seen from straight above, in a wide picture. What nobody could see in blocks is said with `does`.

    scene3d new film.json --place shop --shots no
    scene3d add film.json actor Thief --height 1.75 --label "a young man in a cap"
    scene3d add film.json actor Clerk --height 1.68 --color "#c85020" --label "the shop assistant"
    scene3d place film.json Thief stand-at Shop.door --gap 0
    scene3d place film.json Clerk stand-at Shop.seller --gap 0
    scene3d add film.json cylinder Perfume --size 0.06,0.14,0.06 --at -0.2,1.42,-0.72 --label "a small bottle of perfume"
    scene3d add film.json walk Thief --start 0 --to -0.2,-0.3 --face 180
    scene3d take film.json Perfume Thief --start 3.2
    scene3d does film.json Thief "slips the bottle under his jacket and glances at the counter" --start 4.6 --duration 1
    scene3d add film.json camera Ceiling --at 0.2,4.6,1.6 --aim 0.2,0.5,0.25 --mm 24
    scene3d add film.json shot Theft --camera Ceiling --room Shop --frames 158 --pixels 256,144

Check: it says `Thief's face is turned out of view`. The prompt says `seen from straight above`, `picks up`, `slips the bottle under his jacket`.

### A car chase

`chase` sends the first one off and the others after it. `--start-speed` lets them come into the picture at full speed.

    scene3d new film.json --name "A chase"
    scene3d add film.json plane Ground --size 300,0,300 --checker 4
    scene3d add film.json car "Red car" --at 0,0,0 --label "a red car"
    scene3d add film.json car "Police car" --at 1,0,-12 --label "a police car"
    scene3d chase film.json "Red car" --after "Police car" --start 0 --through "0,55" --to 60,70 --speed 17 --start-speed 14 --gap 0.7
    scene3d add film.json camera Kerb --at 5.5,1.2,46 --aim -0.5,0.8,24 --mm 22
    scene3d add film.json shot Chase --camera Kerb --frames 124

Check: it says `say what the place looks like`, because nobody did. The prompt says `flees toward the camera`, `chases <Subject 2>`.

### Somebody rides a horse past

`carry` puts somebody on its back, for good. `walk`, `trot` or `run`; without a speed it takes the usual one.

    scene3d new film.json --place park --shots no
    scene3d add film.json horse Star --at -9,0,0.6 --yaw 90 --label "a brown horse"
    scene3d add film.json actor Ana --height 1.7 --label "Ana, in a riding jacket"
    scene3d move film.json Star carry --who Ana --start 0
    scene3d move film.json Star trot --start 0 --to 9,0.4
    scene3d add film.json camera Path --at 0.3,1.3,7.6 --aim 0,1.2,0 --mm 24
    scene3d add film.json shot Ride --camera Path --frames 124

Check: it says `say what the place looks like`, because nobody did. The prompt says `trots`, `ridden by <Subject 1>`.

### A bird lands beside somebody on a bench

    scene3d new film.json --name "A crow"
    scene3d add film.json plane Ground --size 80,0,80 --checker 1
    scene3d add film.json bench Bench
    scene3d add film.json actor Ana --height 1.68 --label "Ana, in a winter coat"
    scene3d place film.json Ana sit-on Bench
    scene3d add film.json bird Crow --at -5,2.6,3 --yaw 100 --label "a crow"
    scene3d move film.json Crow land --start 0.6 --to 1.25,0,1.1 --face 200
    scene3d move film.json Crow eat --start 3.6 --duration 1.6
    scene3d add film.json look Ana --start 1.6 --to 1.25,0.2,1.1
    scene3d add film.json camera Low --at 1.2,1.0,4.2 --aim 0.5,0.7,0.4 --mm 32
    scene3d add film.json shot Crow --camera Low --frames 158 --pixels 256,144

Check: it says `say what the place looks like`, because nobody did. The prompt says `comes flying in, spreads its wings and lands`, `pecks at the ground`.

### A busy street with a crowd

The crowd comes last, so that it keeps clear of everything else. It is one subject for the prompt.

    scene3d new film.json --name "A street"
    scene3d add film.json plane Ground --size 300,0,300 --checker 3
    scene3d add film.json actor Hero --height 1.75 --at 0,0,4 --label "a man in a red coat"
    scene3d traffic film.json Traffic --lanes "-80,-2;80,-2 | 80,-6;-80,-6" --count 9 --duration 9
    scene3d add film.json walk Hero --start 0.5 --duration 7 --path 7,4.4
    scene3d crowd film.json People --count 40 --area -14,1,14,9 --facing 90 --duration 9
    scene3d add film.json camera Kerb --at 3,2.2,12 --aim 1,1,0 --mm 24
    scene3d add film.json shot Street --camera Kerb --start 1.5 --frames 141 --pixels 256,144

Check: it says `say what the place looks like`, because nobody did. The prompt says `about 40 different people of all ages`, `the traffic`.

### A spaceship takes off

It rises on its jets, folds its gear and is off. The dust is only told; `--dust yes` lays low patches as well.

    scene3d new film.json --place landing-pad --shots no
    scene3d move film.json Spaceship take-off --start 0.8 --height 14 --weight 0.7
    scene3d add film.json camera Low --at 24,1.7,30 --aim 0,7,2 --mm 22
    scene3d set film.json Low --far 1500
    scene3d add film.json shot Off --camera Low --room "Landing pad" --frames 192 --pixels 256,144

Check: nothing to warn about. The prompt says `rises on its downward jets, blowing dust out over the ground, and folds its landing gear`.

## Pieces

### Someone comes in, sits down at a table and picks up a cup

`sit` finds the way round the furniture and comes in from the side of the chair. It prints when they sit.

    scene3d new film.json --place cafe --shots no
    scene3d add film.json actor Ana --height 1.7 --label "Ana, in a red scarf"
    scene3d place film.json Ana stand-at Cafe.door --gap 0
    scene3d sit film.json Ana Chair --start 0
    scene3d take film.json Mug Ana --start 5.8
    scene3d add film.json shot Sitting --camera "Camera the cafe" --room Cafe --frames 192

Check: nothing to warn about. The prompt says `sits down`, `picks up the mug`.

### Two people meet and shake hands

The first walks up to the second and is there at `--start`. Asked for too early, it says the earliest time.

    scene3d new film.json --place office --shots no
    scene3d add film.json actor Ana --height 1.7 --label "Ana, in a dark suit"
    scene3d add film.json actor Ben --height 1.82 --color "#c85020" --label "Ben, with a folder"
    scene3d place film.json Ana stand-at "Office.mark 1" --gap 0
    scene3d place film.json Ben stand-at "Office.mark 2" --gap 0
    scene3d shake-hands film.json Ana Ben --start 2.6 --duration 1.2
    scene3d say film.json Ben "Good to see you." --start 2.4
    scene3d add film.json camera Side
    scene3d add film.json shot Meeting --camera Side --room Office
    scene3d frame film.json Side two-shot --on Ana,Ben --time 3

Check: nothing to warn about. The prompt says `shakes hands with <Subject 2>`.

### One gives something to the other

`take` (or `hold`) comes first; `hand-over` lets both reach out and changes hands. What is held is worked out again when a motion is changed later.

    scene3d new film.json --place park --shots no
    scene3d add film.json actor Ana --height 1.7 --label "Ana"
    scene3d add film.json actor Ben --height 1.82 --color "#c85020" --label "Ben"
    scene3d place film.json Ana stand-at "Park.mark 1" --gap 0
    scene3d place film.json Ben stand-at "Park.mark 2" --gap 0
    scene3d add film.json handbag Bag --label "a brown leather bag"
    scene3d hold film.json Bag Ana --start 0 --duration 10 --by handle
    scene3d hand-over film.json Bag Ana Ben --start 1.5
    scene3d add film.json camera Path
    scene3d add film.json shot Giving --camera Path --room Park
    scene3d frame film.json Path two-shot --on Ana,Ben --angle 180

Check: nothing to warn about. The prompt says `holds out`, `takes <Subject`.

### Someone gets into a car and drives off

`get-in` walks to the door, opens it, steps in and shuts it; `drive` then takes them along. A `follow` camera keeps its distance to a person, wherever they are carried.

    scene3d new film.json --place street --shots no
    scene3d remove film.json Car
    scene3d add film.json car "Blue car" --at -2,-0.12,1.0 --yaw 90
    scene3d add film.json actor Ana --height 1.68 --at -3.6,0,-1.4 --yaw 90 --label "Ana"
    scene3d get-in film.json Ana "Blue car.seat" --start 0
    scene3d drive film.json "Blue car" --by 4.5 --start 5 --duration 2.8
    scene3d add film.json camera Across --at 2.8,1.7,-3.9 --aim -1.6,0.8,0.8 --mm 22
    scene3d add film.json shot Leaving --camera Across --room Street --frames 192

Check: nothing to warn about. The prompt says `gets into <Subject 2> and sits down`, `drives`, `inside`.

### A camera walks with somebody

Frame it at the start, then `follow`. Change the walk afterwards and the camera goes along with the new one.

    scene3d new film.json --place street --shots no
    scene3d add film.json actor Ben --height 1.82 --at -5,0,-2 --yaw 90 --label "Ben, with a rucksack"
    scene3d add film.json walk Ben --start 0 --to 4.4,-2
    scene3d add film.json camera Along
    scene3d add film.json shot Walking --camera Along --room Street
    scene3d frame film.json Along wide --on Ben --angle -35
    scene3d move film.json Along follow --who Ben --start 0 --duration 5.2
    scene3d add film.json look Ben --start 2 --to 0,1.6,-5

Check: nothing to warn about. The prompt says `walks`.

### A cup goes from the table to the shelf

`take`, walk, `put`. `put --at` is where the underside ends up; `--on` is the top of a thing.

    scene3d new film.json --name "A mug"
    scene3d add film.json room Room --size 5,2.6,4
    scene3d add film.json table Table --at -1,0,-1 --parent Room
    scene3d add film.json chest-of-drawers Drawers --at 1.4,0,-1.6 --parent Room
    scene3d add film.json mug Cup --at -1,0.75,-0.8 --label "a white cup"
    scene3d add film.json actor Ana --height 1.7 --label "Ana"
    scene3d place film.json Ana stand-at Table.front
    scene3d take film.json Cup Ana --start 0.4
    scene3d add film.json walk Ana --start 1.8 --to Drawers.front
    scene3d put film.json Cup Ana --time 5.4 --on Drawers
    scene3d add film.json camera A --at 0.2,1.5,1.7 --aim 0.2,0.9,-1.2 --mm 20
    scene3d add film.json shot One --camera A --room Room --frames 158 --pixels 256,144

Check: it says `Ana's face is turned out of view` and `say what the place looks like`. The prompt says `picks up <Subject`, `carrying`, `down on <Subject 2>`.
