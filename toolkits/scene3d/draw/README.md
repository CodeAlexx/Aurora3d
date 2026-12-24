# Aurora 3D: drawing in space

Lines drawn in the scene with the pointer: on the floor, a wall or a thing, or on a flat sheet in the air. For marks and arrows nobody else sees,
and for lines that belong in the film, such as chalk on a floor.

In the window: the page Draw (Shape and Animate), the tool Draw (Scene and Shape), Add > Draw lines. From the command line:

    scene3d draw film.json line Chalk --points "-0.8,0.803,0/0.8,0.803,0" --flat yes --width 0.05 --color "#c81e1e" --on Table
    scene3d draw film.json lines Chalk                                      its lines, numbered from 1
    scene3d draw film.json rub Chalk --at 0,0.8,0 --radius 0.1
    scene3d draw film.json film Chalk "a red chalk line on the table"       films and the prompt have it from now on
    scene3d draw film.json grow Chalk --start 1 --long 2                    it draws itself

`scene3d draw help` has every command.

## In the scene

A drawing is an ordinary box with notes: `draw.lines`, `draw.film`, `draw.grow` (`marks.ai`, `lines.ai` say what stands in them). So placing, turning,
stretching, keyframes, copying, saving and undo are those of every box, and a program that does not know drawings shows the box and keeps the notes.

- **Everything drawn stays where it is** when lines come and go: the box is made to fit, and the place of the thing and its keyframes move by as
  much as the middle of the box did. A drawing that turns by keyframes, or that other things belong to, keeps its middle, and its box grows to
  all sides alike.
- **A drawing on a thing belongs to that thing** and goes along. One drawing belongs to one thing, that of its first line; the window says so when a
  later line is on another one. On a person the line stays where it was drawn, since limbs bend and a line does not; the window says that too.
- **Only for me** is how every drawing begins: it has no note `draw.film`. `sample.ai` then leaves it out of every picture, and only
  `sample.window_frame`, which the window uses, puts it back. So whatever asks for a picture some new way gets none by mistake. An older program does not
  know this and shows the box, in its films as well.
- **For the film** it has words from the start ("thin lines drawn on the table"), and `check` asks until somebody has said what it really is.
- **Bit by bit** a drawing falls into pieces that are there from the beginning at a ten-thousandth of their size, so that a shot keeps the same
  meshes in the same order; the round end of each line is a surface that moves.
- Drawings are nothing to stand on, walk round or bump into, and do not make the thing they are on larger.
- At most 100000 places and 10000 lines in one drawing, within ten kilometres. More is refused, and a file that says so is damaged: the drawing is
  shown as its box, and `check` says which row is wrong.

## Use from a program

| Call | What for |
|---|---|
| `edit.make`, `add`, `take_out`, `change`, `rub`, `put`, `set_film`, `set_grow`, `read` | Changes to a scene, with places of the scene at a time. Each does all of it or nothing; call `scene.remember` before for undo |
| `lines.smoothed`, `thinned`, `rubbed`, `nearest` | Lines by themselves |
| `ribbon.whole` | The closed surface of a line |
| `drawn.dress`, `dress_mine` | Into a picture; `sample.ai` calls them |
| `marks.is_drawing`, `only_for_me` | For whoever goes through the things of a scene by their boxes |

## What works

| Feature | State | Proof |
|---|---|---|
| Round and flat lines, dots, round ends and corners, closed surfaces | Works | `draw_test` "surfaces of known size": volumes by hand |
| Smoothing, thinning | Works | `draw_test` "smoothing" |
| The rubber, one line out | Works | `draw_test` "the rubber", `page.txt` |
| The box grows, everything drawn stays, also with keyframes, turning and stretched | Works | `draw_test` "in a scene", "with keyframes" |
| Exact undo, one step for a line, a rub, a line out | Works | `draw_test` "in a scene", `page.txt` |
| On a thing: goes along | Works | `draw_test` "in a scene", `page.txt` |
| On a person: stays where it is, and that is said | Partly | no test draws on a person |
| On sheets: lying and facing the view | Works | `page.txt` |
| On a standing sheet, straight lines with Shift | Partly | `page.txt` draws straight with Shift; no test uses the standing sheet |
| Only for me: not in guide clips, finished pictures, the prompt, models for other programs | Works | `draw_test` "who sees it", `command_test.py` compares pictures byte for byte |
| For the film: in the prompt with its words; `check` asks for them | Works | `draw_test` "who sees it", `command_test.py` |
| Bit by bit, with constant surfaces, told in the prompt | Works | `draw_test` "bit by bit" |
| Damaged notes: a box, told by `check`; hostile sizes refused | Works | `draw_test` "what is refused", "damaged in many ways", "who sees it" |
| What is seen while the pointer is down, the rubber's ring, the piece of the sheet | Partly | needs the graphics card; not looked at yet |

## Not there

- The rubber takes what is under it, also lines behind a thing.
- Things moved by the physics page are drawn on where they stand without it.
- As a model for other programs a drawing goes out whole, not bit by bit.
- Lines do not bend with a person or a body that changes its shape.

## Tests

    airc run toolkits/scene3d/draw/tests/draw_test.ai --mode release
    python toolkits/scene3d/draw/tests/command_test.py SCENE3D_EXE
    drive toolkits/scene3d/draw/tests/page.txt --no-gpu --home DIR --size 1600 900
    drive toolkits/scene3d/draw/tests/page_small.txt --no-gpu --home DIR --size 1280 720

`drive` is `editor/tests/drive.ai`.
