# Aurora 3D: effects graph, design (2026-12-22, before the code)

Boxes and wires that make many copies and change them over time: scatter, copy along a line or over a surface, repeatable
chance, growing, dissolving, following music. Round one is built: `run.ai` (kinds, reading, running), `into.ai` (the picture), `set.ai` (changes to a scene), `commands.ai` (`scene3d effect help`), `tests/effects_test.ai`. The page is `window/page.ai`; the beats of a song go in as numbers (`window/beside.ai`). Not yet: copies on any surface.

## One kind of graph
The text form of `materials/graph.ai`: `NAME = KIND field=value ...`, controls to turn, sums over controls, `layout` and `groups` for the editor.
Effects have a list of kinds of their own, read by `graph.kinds_from`. Nothing of the reader is copied.

Example, a street of lamps that rise one after another on the beat:

    way  = line through=0,0;30,0;30,20 every=6
    late = order from=0 to=2.5
    up   = ease after=late over=0.8
    lamp = copy at=way of=12
    grow in=lamp by=up

## What runs through the wires
| Sort | What it is |
|---|---|
| p places | a list of spots: where, which way is out, turn, size, and a lasting number of its own (`id`) |
| r value | one number for each spot, worked out from the spot, its id, or the time |
| t thing | what is copied: an object with all it holds, a plain shape, a library model, a plant |
| o copies | things on spots, with tone and how much of each is there; the last one is the result |

A spot's id comes from the seed and its place (a cell, a face, a step on the line), never from its order, through `nature/chance.ai`. So an edit
moves no other copy, as in `nature/scatter.ai`.

## Round one (each with a test that breaks it on purpose)
| Kinds | |
|---|---|
| places | `scatter` (area or surface, density or spacing; calls `nature/scatter.ai`), `line` (points or a thing's path), `ring`, `grid` |
| values | `chance`, `clouds` (smooth noise), `near` (distance to a thing, also a moving one), `order`, `time`, `ease`, `add`, `multiply`, `ramp`, `music` |
| changes | `move`, `turn`, `size`, `tone`, `keep` (leave out by value), `join` (two lists) |
| result | `copy`, `grow` (from nothing to full size), `dissolve` (shrinks and drifts away by value) |

Later: breaking a thing into pieces, copies of copies, copies that push each other apart, people as things.

## Where it lives
- In the scene: a `group` object with a note `effects.graph`. Older programs keep the note and show nothing.
- In the picture: one call in `sample.ai` after `garden.dress`. Without such a note nothing changes, byte for byte.
- Copies share one mesh; each is one `frame.Instance` with the group's object id, so picking and the prompt see one thing.
- Pure: scene and time in, copies out. No state from picture to picture, so any frame can be made alone and in any order, on any machine.
  What does not depend on time is kept in the library and made again only when the note or something it names has changed.
- Music: beats are measured once by `camerawork/music.ai` and kept as numbers in the note. Pictures never read a sound file.

## Limits (refused with the box and field named, never cut silently)
200,000 copies for one effect, 256 boxes, 400 letters a box; no NaN or endless number can leave a box. To be raised when measured.

## For a program or the window
Document to document, like `materials/edit.ai`: `add_effect`, `add_box`, `connect`, `set_field`, `take_out`, `set_control`, each refusing or giving a whole new
graph; the scene's own history undoes it. Commands: `scene3d effect new | add | connect | set | out | show | kinds | check | count | look`.
Block form: copies of block things are block things, so a video model gets the same plain guide as always.

## Asked of others (small)
1. materials: may `edit.ai` and the graph view take the list of kinds as an argument? Then effects get the same editor, not a second one.
2. materials: `Graph.under` belongs to surfaces and has no usual value. Can it get one, so an effect need not carry it?
3. lead: one field in `library.Library` for what is kept, one line in `sample.ai`, one in `tool.ai`. I send them as one small commit.
4. camerawork: is `music.beats` meant to be called from other areas?
