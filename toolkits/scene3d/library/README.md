# Adding things and places to the library

A thing is a small recipe of blocks, made by code here, never a file. Write it with the builders of `draft.ai`, put it into the module
of its kind (`home.ai`, `small.ai`, `outside.ai`, `venue.ai`, or a new module of your own), and give it one line in `catalog.ai`. The
tests in `tests/library.ai` then cover it without another word. It tries 32 sizes of each,
all the corners of what `least` and `most` allow among them; `tests/library.ai -- 7 your-thing 3000` tries many more of one. A round thing that
is no longer itself when it is squeezed gets a line `even(o, 2.5)` below its `put`: its sides may then be stretched at most 2.5 times as
much as each other, and other sizes are refused.

## What makes a good one

1. **It is told from its outline.** A video model sees it small, in greys, from any side. Draw it at 60 pixels: if you have to know what
   it is, change the outline, not the details. Exaggerate the one part that says it (the sign on a bus shelter, the spout of a kettle).
2. **Its greys differ inside, and from what stands behind it.** Tones run from 0 to 255 and are drawn between 107 and 217. Walls are about 185,
   a floor 245. Glass is dark (about 95), not light: light panes vanish before a wall. Leave 40 or more between parts that touch.
3. **Real sizes in metres**, `size` as people know it, and `least` and `most` as factors between which it still looks right. When it grows,
   parts that have a natural size (handles, cushions, steps, planks) keep it and there are more of them: `draft.fit` and
   `draft.slot`.
4. **It stands on the ground at height 0**, middle at x = z = 0, its front toward +Z, and fills exactly the box of its size. What hangs on
   a wall has its back at -Z.
5. **Blocks do not share a plane.** Two faces in the same plane flicker. Let one stand out by at least 2 millimetres.
6. **Spots where people need them.** `seat` for each seat, `handle` where a hand takes it, `spot` for where one stands to use it, the floor
   height for something one steps up into. People of 1.5 to 2.0 metres must reach and fit; the tests try.
7. **What moves is a part of its own**: `enter` a group with its hinge at its origin, `leave`, then `turns`, `slides` or `rolls` with the name
   a person would say (`door`, `lid`, `wheels`).
8. **Words**: a plain name of small letters, a title, and one sentence that a video model can draw from: material, form, the parts one sees
   ("a bus shelter with a flat roof on posts, a glass back wall, a bench and a lit poster at its end"). No brands. Other names people
   search for go into `words`.
9. **Few blocks.** Most things have 5 to 40. Over 100 only for something that fills the picture.

10. **How a hand holds it**, when neither its shape nor its name says so. The place where a hand takes it is the spot `handle`. The note
   `grip` on the thing names the grip, and after it, each only if wanted, the place, the side that is shown to whoever holds it, and its upper side, in the thing's own axes and metres:

        scene3d note film.json Phone grip "cradle; at=0,0.005,0; face=0,1,0; up=0,0,-1"

   Grips: `pinch` thumb and forefinger (key, letter, card), `cradle` in the palm with its face free (phone), `handle` the fingers round a bar (cup, bag, door handle), `round` the
   whole hand (glass, bottle, rim, ball), `flat` on the palm (plate, book), `pen`. For a grip `handle` the spot must lie on the bar itself. A sheet is
   held at its lower edge, so for a key that is to be held by its bow `up` points from the bow to the tip. What a person chooses for a hold (`--grip`) is stronger than the note.
   In code: `scene.set_note(world, id, "grip", "pinch; up=0,0,1")` after the thing is added, as `inserts/plain.ai` does.
   Fingers close on the blocks of the thing: let these follow what is drawn to a millimetre where hands go. `tests/hands_test.ai` shows how to measure it.

Then look at it, small and large, from the front and behind, at `least` and at `most` size:

    library_pictures things OUT.png 8 240            tests/library_pictures.ai, all things on a sheet
    scene3d look FILE OUT.png                        in a scene, without a graphics card

and in a scene with other things ask `scene3d check`: "nobody can tell what it is" is meant literally.

## Places

A place is a function in `places.ai`: floor, walls with openings, things from the catalog, a few marks, two people who are likely there
(`cast`), and two to four cameras. All cameras stand on one side of the line between the two people. There is clear floor from the
first mark to the second. `named` is only for the few things a prompt should speak of. Give it a sound and a ground in `heard_at`. The
tests in `tests/library_places.ai` ask all of this, upright and wide.
