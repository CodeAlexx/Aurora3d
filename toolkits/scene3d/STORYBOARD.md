# Storyboards: a whole film from one text

A storyboard is a text file with the people, the scenes and the shots of a film. One command makes everything from it:

    scene3d storyboard film.txt out          scenes, prompts, warnings and one sheet; no graphics card needed
    scene3d-film film.txt out                the same, and every clip as a finished shot package, and all of them as film.mp4

Work with the first until the sheet and the warnings are right, then run the second. `--replace yes` makes an existing folder anew.
`examples/last-bus.txt` is a film of one minute, `examples/the-way-home.txt` one in space.

## An example

    film "The last bus"
    hour "a grey evening, the street lamps are on"
    weather "heavy rain, wet ground with reflections"
    look "35 mm film, soft grain, muted colours"

    person Ana --height 1.66 --label "Ana, a woman of thirty in a yellow raincoat" --picture ana.png
    person Ben --height 1.82 --label "Ben, a man of thirty-five in a dark coat"
    prop "Old car" car --label "an old green saloon car"

    scene "At the stop" --place street
      add bus-stop "Bus stop" --at 0,0,-3.6
      with Ben --at -0.4,0,-1.9 --yaw 90
      with Ana --at 5.4,0,-1.7 --yaw -90
      shot "He waits" --seconds 5.2 --frame medium --on Ben --angle -35 --move "push-in --by 0.3"
        does Ben "looks at his watch" --start 0.8 --duration 2
      shot "Found" --seconds auto --at -0.2,1.5,1.6 --aim 0.3,1.2,-2 --mm 26
        add walk Ana --start 0.4 --to Ben --gap 0.75 --pace run
        hug Ana Ben --start then+0.8 --duration 2

    scene "He drives away" --place street
      with "Old car" --at -2,-0.12,1 --yaw 90
      with Ben sit-on "Old car.seat"
      shot "Away" --seconds auto --at 3.4,1.5,-3.2 --aim -1,0.8,0.8 --mm 22
        drive "Old car" --by 4 --start 1 --duration 3

## In the window

The page Storyboard (work area Shots, or File, "Storyboard of a film...") shows a film as cards. "Add this scene" takes the scene that is open
with all its shots; the people, look and hour of the film go for every card. Every change is a change of this text, "Undo in the film" takes it
back, and what you wrote by hand stays as it is. "Send all clips" makes the shot packages one after another, in the order of the film.

## The lines

Each line is one thing. Words with spaces go in "double quotes", `\"` is a quote inside them. A line that begins with `#` is a
remark. How far a line is set in does not matter.

**The film**, before the first scene:

| Line | |
|---|---|
| `film NAME` | its title |
| `look TEXT` | the look of the whole film; goes into each prompt once. The same line inside a scene or under a shot takes its place there: a fight in a fire does not look "quiet" |
| `hour TEXT`, `weather TEXT` | light and weather; a scene or a shot may have its own |
| `floor STYLE` | how floors with a checkerboard are drawn in the block clips: `checks`, `soft` (large squares, hardly darker), `specks` (strewn about, in no order) or `plain`. A model can take the checkerboard for real tiles |
| `weather-sound TEXT`, `sound TEXT` | how the weather and the place sound, when what follows from them by itself will not do |
| `profile NAME`, `pixels W,H` | the video model, and another size of the picture |
| `person NAME OPTIONS` | the options of `add actor` that belong to the person: `--height --label --color --picture --style`. Without a colour each gets one of their own |
| `prop NAME KIND OPTIONS` | a thing that is the same in every scene: a kind of `scene3d library` or a `box`, `--label --size --picture ...` |

People and props are written down once, so their label, colour and reference picture are the same in every shot. Pictures are looked for
beside the storyboard.

**A scene** is one place and one stretch of time. Its shots follow each other, and everybody stays where the shot before left them.

| Line | |
|---|---|
| `scene NAME --place PLACE` | a ready-made place, or without `--place` an empty one to `add room` to |
| `scene NAME --file SCENE.json` | a scene file as it is, made in the window or by commands. All its shots become clips in the order of their time; or write `shot "ITS NAME"` lines for the ones you want, in your order, and new shots of your own among them; `shot "Again" --of "Shot 1"` is a shot of the file under another name. Whoever in it has the name of a `person` line gets that label, height, colour and picture; an hour, weather or look of its own stays |
| `scene NAME --from OTHER` | begins as an earlier scene began: later that day, in the same room |
| `--room-picture FILE` | a realistic picture of the place for all its shots |
| `with NAME OPTIONS` | a person or prop comes in: `--at x,y,z --yaw A`, or `stand-at "Kitchen.mark 1"`, `sit-on Sofa`, `lie-on Bed`, `beside Ben`; a prop also `on Table` |
| `move SHIP take-off`, `fly`, `land`, `dock`, `jump`; `move CAR go`, `park` | ships and vehicles by themselves, everybody inside goes along; `move "Spaceship cockpit" shake` for a room. All of them: `scene3d move help` |
| `asteroids NAME`, `stars NAME` | what is round a ship; the place `deep-space` has its stars already |
| any command | `add`, `remove`, `open`, `hold`, `set`, `note` and so on as `scene3d help` has them, without the file name |

**A shot** and what happens in it:

| Option | |
|---|---|
| `--seconds N` | how long; it becomes the nearest length the model takes. `auto`: until what happens in it is over |
| `--frame KIND --on WHO[,WHO]` | a usual framing, with `--angle A`, and `--when T` for how they stand at that second of the shot |
| `--at P --aim P` | or a place of your own |
| `--camera NAME` | or a camera of the ready-made place |
| `--mm L`, `--shake M,A` | the lens; a hand-held camera |
| `--move "push-in --by 0.5"` | a move over the whole shot, or with its own `--start` and `--duration`; also `"follow --who Ana"` |
| `--cut yes` | in one clip with the shot before |
| `--room-picture FILE` | a realistic picture of the place from this camera |

Under it stand its commands. **Their times count from the beginning of the shot.** `then` is when the line before is over, and
`then+0.5` half a second later. In a camera command the word `camera` is the shot's own. `hour`, `weather` and `look` under a shot are for
this shot only.

## What comes out

    out/storyboard.png        three moments of every shot, with what happens in it
    out/storyboard.json       the clips in order, with their files, lengths and warnings; written last
    out/scenes/01-....json    every scene, to open in the editor
    out/prompts/01-....txt    every prompt
    out/clips/01-.../         with scene3d-film: a shot package for each clip (SHOT_PACKAGE.md) and its prompt.txt
    out/film.mp4              with scene3d-film: all block clips one after another

`storyboard.json`:

    {
      "schema": "air.scene3d.storyboard.v1",
      "film": "The last bus", "source": "absolute path of the text", "profile": "MiniMax H3 reference", "seconds": 64.6,
      "clips": [{"number": 1, "name": "The call", "scene": "scenes/01-at-the-office.json", "shots": ["The call"], "seconds": 5.875,
                 "frames": 141, "prompt": "prompts/01-the-call.txt", "folder": "clips/01-the-call, or empty", "warnings": []}],
      "notes": ["plain sentences about the whole film"]
    }

## Good to know

- A mistake is told with its line: `line 24: hug Ana Ben --start 8.4: ...`. The time there is that of the scene.
- Somebody who should stand elsewhere in the next shot walks there, or a new scene begins with `--from`. `place` in a later shot is
  refused, because it would move them in the earlier shots too.
- Keep all cameras of a talk on one side of the two; the warnings say when one is not. In an embrace the faces hide each other: have people
  speak before it.
- An imported model (`.glb`) cannot be a prop yet. Import it into the finished scene file.
