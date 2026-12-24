# Aurora 3D: text, titles and flat drawings

Words as solid letters from the fonts of the machine, still words afterwards; letters, words and lines that move; credits; flat drawings (SVG)
with depth.

    scene3d text fonts arial                                   which fonts there are
    scene3d text film.json add Title "THE WAY HOME" --font "Georgia Bold" --size 0.5 --depth 0.1 --edge 0.012 --at 0,1.5,0 --color "#d8b04a"
    scene3d text film.json move Title rise --toward 0,-0.6,0 --each 0.06 --long 0.7 --ease back_out
    scene3d text film.json words Title "THE LONG WAY HOME"      other words, all else as it was
    scene3d text film.json along Title arch --radius 3
    scene3d text film.json add Credits "the captain\nAna Lind\n\nthe pilot\nBen Okoro" --font Georgia --size 0.3
    scene3d text film.json move Credits roll --much 4 --long 20
    scene3d text film.json title ground "HELLO" --camera A      ready-made: ground, film, credits or plain
    scene3d text axes "Ubuntu Sans"                            what can be set of a font, and the names of its forms
    scene3d text film.json set Title --axes "wght=655,wdth=87.5"  anywhere between them; "Condensed Bold" and usual go too
    scene3d text film.json drawing Logo logo.svg --size 1 --depth 0.1 --edge 0.01

`scene3d text help` has every command and setting.

## In the scene

A text is an ordinary box with notes: `text.words`, `text.style`, `text.way`, `text.moves`, or `text.drawing` for a drawing. It fills its box, so
placing, turning, stretching, keyframes, carrying and copying work on it, and a program that does not know texts shows the box and keeps the
notes. `style.ai` says what may stand in them.

A font is never copied. The scene keeps its name, the file it was found in and the beginning of the SHA-256 of that file. When the font is not on
the machine, or another version of it is, `check` and every program that draws says so and the text is drawn as its box: no other font takes
its place. Usual font folders are tried too, so a scene goes from one machine to another that has the same font. To be free of the font
altogether, `scene3d text FILE shape NAME` makes the text a body.

A variable font has a weight, a width and whatever else its maker thought of: the note keeps `axes=wght=655,wdth=87.5`, an axis that is not named is
as the font has it (`axes2` to `axes5` for the fonts of `--more`, by hand). `colours=1` draws letters in the first set of colours the font has for them, 0 in the
colour of the text. A new text takes the colours when its font has some; texts from before stay as they were.

A letter no font of the text has is refused by name; `--more "FONT, FONT"` gives fonts for such letters.

## Use from a program

| Call | What for |
|---|---|
| `machine.list`, `machine.choose` | The fonts there are; the one somebody typed |
| `edit.make`, `set_words`, `set_style`, `set_way`, `add_move`, `take_out_move`, `set_moves`, `read`, `put` | Changes to a scene. Each does all of it or nothing; call `scene.remember` before for undo. `titles.hold` opens the fonts of a style first |
| `titles.fill`, `titles.problems` | Open the fonts of a scene (`gltf/store.fill` does it); what cannot be drawn |
| `titles.letters_at` | Every letter at a moment: its shape (`mesh_of`), place, colour, which letter, word and line it is. For effects that want to do more with letters |
| `ready.make`, `ready.view_of` | A ready-made title in front of a camera; `ready.move_of` has the eight ready-made movements |
| `telling.events` | What a text does and when, in words, without opening a font: the prompt uses it |
| `lay.written` | The words as flat outlines with kerning, no triangles: for whoever fills them in a picture |
| `region.clean`, `inset`, `less`, `sheet`; `solid.solid` | Flat regions and what they come to with depth and edges, for any outline |
| `titles.kind_of`, `forms.changed` | The axes, forms and colours of a font, and one of them changed |
| `svg_file.read` | A drawing for `edit.new_drawing`, and what of the file could not be used |
| `svg_letters.read`, `svg_file.read` | A drawing for `edit.new_drawing`, and what of the file could not be used; the second opens no fonts and leaves letters out |
| `to_body.turn_into_body` | A body for the shaping tools |

Drawing goes through `sample.ai` as for everything else. A frame follows from the scene and the time alone. Letters that are not there yet are
drawn at a ten-thousandth of their size, so that a shot keeps the same things in the same order from frame to frame.

## How letters are made

`region.ai` lays all outlines into one sheet of triangles with exact arithmetic (model/flat.ai), so outlines may overlap, cross and touch. An
edge is the rim moved inward step by step, and where a stroke is too thin for all of it its two sides meet in a ridge. Front, back and sides come
from the same sheet, so every letter is closed. Curves are cut finer where they bend more; `fine` 2 means twice as many pieces.

## Colours in a drawing

std.format.svg reads the file and says what is where; `svg_file.ai` makes the parts of it that a scene keeps as lines of a note (`drawing.ai`
has their form), `svg_letters.ai` sets letters. A frame carries a colour at each corner of a mesh, and every renderer blends between them. So a
part with a run of colour is cut into triangles along the lines of one colour (`tinted.ai`), at most 10 of 255 steps from line to line and
exactly where the colour bends or jumps; that keeps one solid with one rim, where bands as solids of their own would show steps and seams. A
half-clear part is cut along the outlines below it and has the mixed colour in each piece, also with runs of colour on either side.

## What works

| Feature | State | Proof |
|---|---|---|
| TrueType letters: curves, holes, overlapping outlines | Works | `text_test` "shapes of known size", "letters of real fonts": areas and volumes by hand; 8, B, @, %, & and accents by their holes |
| OpenType fonts with cubic curves, collections | Works | `text_test` "cubic curves and collections", with a font made on the spot from another; no such font from a shop has been tried |
| OpenType fonts whose cubic letters are in groups (CID, the large Asian ones) | Works | `fonts_test` "cubic letters in groups": two groups with other subroutines by hand; Noto Sans CJK where it is there |
| Variable fonts: every axis as an exact number, forms by name, also cubic ones (CFF2) | Works | `fonts_test` "variable fonts" and "in a scene"; `tests/stdlib/font_variable.ai`: outlines, room, kerning, accents, signs that change. No cubic variable font of a shop has been tried |
| An axis that moves on the time line | Not yet | the axes are the same for a whole text at all times |
| Fonts of symbols | Works | `fonts_test` "fonts of symbols": by the letter one types and by their own numbers |
| Letters with colours of their own, in layers (COLR version 0) | Works | `fonts_test` "colours of their own"; what is half clear is drawn full. Made fonts only: no such font was on the machine |
| Letters painted in runs of colour (COLR version 1), letters that are pictures | Not yet | refused with a sentence |
| Edges: round, slanted, hollow, front only, ridges | Works | `text_test` "edges": frustum, pyramid, roof and quarter circle by hand |
| Kerning, ligatures, accents, joined and right-to-left writing, several fonts in a text | Works | `text_test` "words and lines"; the placing itself is std.font.layout, which has tests of its own |
| Lines, wrapping, alignment, spacing | Works | `text_test` "words and lines" |
| Round a drum outside and inside, on an arch, along a path flat or upright | Works | `text_test` "along a way" |
| Movements: rise, turn, grow, type, scatter, wave, roll, in and out | Works | `text_test` "movements" |
| Fade | Partly | the colour goes to that of the background; nothing is see-through |
| In the prompt: the words, where they are, that their shape stays, when and how they come and go; `check` tells letters that are hard to read | Works | `text_test` "told in words" |
| Editing with exact undo, stretched boxes, keyframes | Works | `text_test` "in a scene" |
| Missing and changed fonts are told | Works | `text_test` "in a scene", `command_test.py` |
| Damaged fonts, drawings and notes | Works | `text_stress`, many seeds |
| Drawings: fills, holes, strokes with their corners and ends, groups, transforms, styles | Works | `text_test` "drawings" |
| Drawings: `use` of anything in the file with symbols and transforms, broken lines, outlines that cut (clip-path) | Works | `drawing_test` "used again", "broken lines", "outlines that cut"; what is made of itself is left out and told |
| Drawings: runs of colour, straight and round, repeating, with jumps, turned and with a focus | Works | `drawing_test` "runs of colour": colours by hand at places inside, within 2 or 3 of 255 steps; more than 50 rounds on one shape become one colour, told |
| Drawings: half-clear parts, groups and runs that go clear | Partly | `drawing_test` "half-clear parts": mixed with what lies below in the same drawing; over nothing they are solid, told. Nothing is see-through: a frame cannot carry it |
| Drawings: letters, in the fonts of the machine the file names | Works | `drawing_test` "letters"; as outlines, so the font is not needed afterwards. Not places for single letters or letters on a path, told |
| Drawings: masks, patterns, filters, markers, blend modes, pictures, style sheets with more than plain names, a window (viewBox) of an svg in the svg | Not yet | each is told by name when a file has it |
| Out as a model (.glb), a node for each letter | Works | `text_test` "in a scene"; colours that fade go out as they are at rest |
| Places on a picture (UV) | Works | in metres, front as seen, sides along the rim. No unwrapping for painting: make it a body first |
| The page Text of the window: words, fonts by their looks, axes, forms and colours of a font, sizes, edges, colour, eight movements, line, four ready-made ones, drawings | Works | `tests/page.txt`, `page_small.txt`, `page_forms.txt` |

Joined letters (Arabic, Hindi) are separate solids that overlap a little; with a wide edge the joint can be seen.

## Wishes for the language

A function that hands back a borrow makes every parameter of its caller count as written to, whatever it does with them (seen 2026-12-22):

    type A = struct { w: array<u64>, n: array<u64>, t: array<string> }
    fn text_of(t: ref<array<string>>) -> ref<string> from t effects {} { array.borrow(t, 0) }
    fn look(w: ref<array<u64>>, n: ref<array<u64>>, t: ref<array<string>>) -> u64 effects {alloc} {
      let copy: string = string.copy(str.view(text_of(t)))      // with array.borrow(t, 0) here, all is well
      array.len(w) + array.len(n) + str.len(copy)
    }
    fn whole(a: ref<A>) -> ref<array<u64>> from a effects {} { struct.borrow(a, field=w) }
    pub fn f(a: ref<A>, t: ref<array<string>>) -> u64 effects {alloc} { look(whole(a), struct.borrow(a, field=n), t) }
    // AIR-E0310 at `n`: "ref is used while view derived through it is still live"

`w` and `n` are only read. The error stands in `f`, perhaps in another file, and names nothing of `text_of`. In titles.ai it stopped the window
from compiling through a call five functions down.

## Tests

    airc run toolkits/scene3d/text/tests/text_test.ai --mode release
    airc run toolkits/scene3d/text/tests/fonts_test.ai --mode release
    airc run tests/stdlib/font_variable.ai --mode release
    airc run toolkits/scene3d/text/tests/drawing_test.ai --mode release
    airc run toolkits/scene3d/text/tests/text_stress.ai --mode release -- SEED TRIALS
    python toolkits/scene3d/text/tests/command_test.py SCENE3D_EXE
    drive toolkits/scene3d/text/tests/page.txt --no-gpu --home DIR --size 1600 900
    drive toolkits/scene3d/text/tests/page_small.txt --no-gpu --home DIR --size 1280 720
    drive toolkits/scene3d/text/tests/page_forms.txt --no-gpu --home DIR --size 1600 900      with Ubuntu Sans on the machine

`drive` is `editor/tests/drive.ai`.
