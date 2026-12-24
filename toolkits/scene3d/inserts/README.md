# Aurora 3D: things for close shots

What the camera goes close to when somebody touches it. They are in the library under **close-ups** (Add page, or `scene3d add FILE phone-close Phone`):
a smartphone, a coffee cup, a house key, a letter in its envelope, a door handle with a lock, and the driver's place of a car with steering wheel, dials
and gear stick. All of them are shapes of our own, without brands or readable logos.

    scene3d add film.json handle-close Handle --at 0,0.95,-0.5
    scene3d open film.json Handle lever --to 1 --start 1 --duration 0.4        the lever goes down; `Drive wheel` and `Drive "gear stick"` move too
    scene3d add film.json reach Ana --start 0 --duration 1 --to "Handle-steel 2" --hold 5        her hand closes around the lever

- They are always drawn finely, in every view and in clips; there is no note to set. In the scene each is a few blocks, named by what they are made of.
- Materials of the realistic view stand on those blocks (`Cup-cup`, `Phone-frame`) and may be changed like any other.
- They are built when a picture first shows them. The driver's place has 314000 triangles, the others 11000 to 119000.

| Works | How it is known |
|---|---|
| Closed surfaces, inside their size, a material for every part, wheel and lever turn | `tests/inserts_test.ai` |
| A hand on the cup and on the door handle | looked at, realistic |

Not yet: a hand that holds the phone without covering its screen (`rig/grip.ai` puts the fingers across it); another picture on the screen; a screen that
gives light of its own; these dials, wheel and stick inside the sports car, whose cabin is the plainer one of `cars/`.

`shape.ai` has the plates with rounded edges and holes, paper, figures and handwriting; `things.ai` and `drive.ai` build the things at their natural size;
`plain.ai` has their blocks, spots and materials; `coat.ai` puts them into a picture.
