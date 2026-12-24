# Characters: bones, skins, movements

Any tree of bones, surfaces that bend with it, poses, movements in layers, limbs that reach, and people to use them on.
It knows no windows and no scene. Everything is metres, Y up, a character stands on its origin and faces +Z.
Bones, skins, targets and keys are the same numbers as in a glTF file, so imported characters are not a special case.

## Files

| File | What |
|---|---|
| `skeleton.ai` | bones with ids, rest, tail, roll, hinge, joint limits, stretch; left and right by name |
| `pose.ai` | a skeleton in a position; turning in own and world directions, mixing, mirroring, kept poses |
| `skin.ai` | surfaces with weights and targets; bending linearly, by dual quaternions, or between |
| `mesh.ai`, `grid.ai` | questions about triangles: volume, neighbours, normals, nearest point; a shape as cubes, inside and outside |
| `weigh.ai` | automatic weights; smooth, limit, normalise, mirror, transfer, paint |
| `solve.ai` | chains that reach, looking, and the rules `reach look copy fence leash ride path floor` in a stable order |
| `clip.ai` | keys, layers over and on top of each other, speed, going round, travelling, fewer keys, less tremble |
| `retarget.ai` | a movement for another body, by the bones' names; feet stay where they stand |
| `character.ai` | all of it as one thing; `at` a moment, `show` it in a picture, `baked` into one plain movement |
| `edits.ai` | edits that keep skin, poses, movements and rules together with the bones; a document with undo |
| `who.ai` | who a person is: kind, build, skin, hair, beard, clothes, colours, a pattern number; from words or one by one |
| `crowd.ai` | the people of a scene, made in small steps, kept in memory and on disk; put where the figures' joints are |
| `form.ai`, `people.ai` | men, women, children and old people made from soft shapes, and 28 movements for them as clips (`people.clip_names`) |
| `locks.ai` | hair, beards and brows as tapered locks combed over a shape |
| `face.ai` | jaw, smile, lids, brows and eyes as targets; blinking, speaking, and a mouth that follows a recording |
| `muscles.ai`, `muscle_names.ai`, `muscle_words.ai` | muscles that swell as they shorten, pushed into the bent skin and clothes; their names; what a prompt says of them |
| `grip.ai` | where a hand goes that a reach brings to a thing which stays: around it, flat on it or at its edge |
| `touch.ai` | a thing as the solid parts it is drawn from, and how far a point is from them |
| `seat.ai` | which grip a thing asks for, by its shape, name and notes, and how it lies in a hand then |
| `fingers.ai` | fingers that fold joint by joint, within what they can, until their skin lies on the thing |
| `holding.ai` | the fingers of people who take, hold, put down and hand over; keeps what it worked out |
| `shine.ai` | what people are made of in the realistic renderer |
| `close.ai`, `closer.ai`, `complexion.ai` | people for close views: finer skin with creases, a place on a picture for each bit of it, and what is painted there; eyes with a cornea, tears and lashes |
| `fit.ai` | a human skeleton found in a bare upright shape, with doubts and guides |
| `bridge.ai`, `bvh.ai`, `file.ai` | glTF models, BVH motion files, and the character file |
| `commands.ai` | `scene3d rig help` |

## From a program

    var c: character.Character = try people.person("Ana", "woman", 1.68, 1.0)
    let walk: u64 = character.add_clip(c, option.unwrap(people.movement(c.bones, "walk", 1.68)))
    var l: clip.Layer = clip.layer(walk, 0.0)
    l.loops = true
    l.travels = true
    let _ = character.add_layer(c, l)
    var m: character.Moment = character.at(c, seconds)          // depends on nothing but the character and the time
    character.show(c, m, place_in_the_scene, object_id, 0, 0, picture)      // picture: frame.Frame

An editor changes a character through `edits.change(document, what, join, surfaces, state, edit)`: one step to undo, refused
as a whole when the character would not be sound. Dragging uses one `join` text and `edits.settle` at the end.
`people.like_actor` puts a person where a block figure's joints are (`motion.Figure.places`), so whatever the scene's
walks, reaches and looks make a block figure do, a person can do.

## People as actors

An actor of the style "Person" is drawn by whoever has a filled `crowd.Crowd` (`gltf/library.Library.people`):

    lib.people = crowd.with_folder(crowd.usual_folder())
    let unmade: array<string> = crowd.fill(struct.borrow(lib, field=people), world)      // all at once: tools
    let ready: bool = crowd.go_on(struct.borrow(lib, field=people), world, work)         // a little at a time: windows
    let picture = sample.at_time_with(world, lib, shot, seconds, true, false)

Without it the Rounded figure stands in. `who.whole(line, description, height, colour, id)` says what somebody looks like,
`who.set` changes one word of an actor's `person` line. Files in the cache are named by the settings and `people.VERSION`, which
must go up when the shapes change; a missing or damaged file is made again.

A head is built on landmarks: how high the eyes are, where the nose ends, where the mouth lies (`people.Head`). They follow general anatomy and differ by
sex, age, build and pattern number. What moves a face, creases it and colours it is written once for a plain face; `face.plain` takes a place of somebody's
face to where it is there. `form.folds` lays cloth in folds.

For close views set `crowd.close` before anybody is made, and after `fill` call `crowd.paint(people, threads)`, which paints the skin of each once, on all
the threads given; `shine.wear` then hands the pictures to the realistic renderer. The skin is the material "complexion" of the
materials library with settings for each part of the body (`complexion.settings`). At most 12 such people are kept at a time: the pictures of one take 100 MB.

## Things to know

- **Bending.** Linear is thin at sharp bends and collapses when wrung; dual quaternions keep the volume and swell a little
  outside a bend. `Character.volume` goes from one to the other; our people use 0.7, imported models 0 as their files mean it.
- **Weights.** Parts that touch when the surface is weighed are one to the method. Model arms away from the body.
- **Fitting.** It wants an upright human, facing +Z, legs apart, arms off the body. It answers with doubts, not only with
  joints; `Found.trusted` is false when any joint is a guess. A child or an adult made here is met within 2.5 percent of the
  height; it has not been tried on scanned people or on models made by others.
- **Reaching.** Chains reach exactly when they can, without limits. With limits the limb swings as little as it must; about
  one in fifty targets that some pose could reach may be missed, and `miss` says by how much.
- **Limits** hold when a joint is posed and when a limb reaches; a played movement is shown as it was made
  (`pose.keep_limits` is there to put it within them, but nothing uses or tests it yet).
- **Retargeting** goes by bone names it knows (hips, spine, upper arm, thigh, LeftUpLeg ...). Hands are not brought to
  places, only feet. Fingers follow only when they have the same names.
- **BVH** has no unit; it is told from the skeleton's size unless given. Scale and bones outside the first tree are not written.
- **glTF** keeps no limits, layers, rules, stretch or `volume`; the character file keeps all.
- Rules hold on to points in the character's own space, not the scene's.
- Clothes are close to the body and bend with it; nothing swings. Hair is stiff with the head; long hair follows the chest below the chin.
- **Folds.** Bending turns some triangles over where a surface is pressed together; a renderer shows them as black specks.
  `skin.unfold` puts them right after `skin.bent`; a handful in a raised arm's fold stay.
- **Hands.** What is held (`library/held.ai`) lies in the hand by one of six grips, and thumb and fingers lie on it to about a millimetre, whoever holds it.
  They close on the plain parts of a thing; a body whose corners were moved, or a model from a file, counts as the box, cylinder or ball it was made from. As a hand
  unhooks from the handle of a cup, fingertips pass up to 13 mm through it for a moment. On the way to something high on a table the arm may pass through it. The arm follows `inhand.ai`, for block people as well;
  their hand is one box, so a thing lies against it and no finger closes.
- **Round fingers.** `scene3d note FILE WHO hands fine` makes the hands of one person from steps less than half as long; whoever is made for close views (`crowd.close`) has them
  anyway, unless the note says `usual`. Everybody else has the hands they had. It costs 1 s more once and, with bare arms, about 7 ms more a frame.
- **Stairs.** Feet find plain boxes, planes and cylinders at least 18 cm wide, up to a quarter of the height above the last step. The
  step length stays the walk's own, so short stairs are taken two at a time. Somebody who runs does not look for steps.
- **Close views** are for the realistic renderer. The shaded view and the block view draw the same people as before. Hair stays locks, not single hairs.
- **Faces** speak by loudness only, not by sounds: there are no shapes for single letters.
- `pose.keep_limits`, `only_under` and `turn_more_in_world`, `retarget.taught_pose`, `edits.paint_weights` and `copy_weights` are tested, and wait for an editor to use them.
- **Muscles** are off until a person has `muscles` above 0 (`who.ai`; 1 is somebody who trains). Then `muscles.push` runs after `skin.bent`; it
  changes neither the surfaces that are kept nor the weights. In the resting pose, standing, and between, they do nothing, to the last bit.
  `tension:left_biceps` and so on, and `tension:all`, are keyframes from 0 to 1. The neck, the face and the seat have none. A model file and `baked`
  carry bones and weights only, so a person goes out without muscles. Fists do not tense the forearm by themselves.
- Not built here: cloth (it is in `sim/`).

## Speed

One picture of a 137 thousand triangle person (71 thousand vertices, 4 holds, 40 percent of it hair) on one core of the B70 machine:
pose 0.1 ms, linear 6.0 ms, dual quaternions 5.1 ms, mixed, as people are drawn, 7.2 ms (vertices held by one bone alone go the short way). So one or two people play at 60
pictures a second and more do not: the bending runs on one core.
Making that person takes 1.4 s in one go; reading two from disk about 0.03 s.
Muscles that show add 2.2 to 2.9 ms to a person's picture (9.0 to 11.9, 11.8 to 14.5 and 9.3 to 11.6 ms for three people); the first picture with them takes 21 to 25 ms.
Such a person is bent on one core where he is drawn, not by `work_ahead`; everybody else stays as quick as before.

## What works

| Feature | State | Proof, or what is missing |
|---|---|---|
| Muscles of arms, shoulders, chest, back and legs keep their volume | Works | `rig_muscles` by hand, at given angles, volume |
| Tension by hand and on keyframes, files, undo, any moment alone | Works | `rig_muscles` in a scene |
| No folds by muscles, clothes over the skin, thin, broad, old and young | Works | `rig_muscles` no folds, clothes over the skin |
| The same shape with muscles on one core, beside people bent on several, and from close by | Works | `rig_muscles` the same by every way |
| The same in the lit and realistic views | Partly | they get the finished shapes the test compares; no picture of it from a card yet |
| Muscles of the neck and seat, and in model files | Not yet | |

## Tests

    airc run toolkits/scene3d/tests/rig_test.ai  --mode release -- SEED      bones, skins, weights, reaching, rules
    airc run toolkits/scene3d/tests/rig_moves.ai --mode release -- SEED      layers, people, walking, retargeting
    airc run toolkits/scene3d/tests/rig_fit.ai   --mode release              fitting, and shapes that are no people
    airc run toolkits/scene3d/tests/rig_files.ai --mode release -- SEED N    files, N damaged ones, undo, BVH, glTF
    airc run toolkits/scene3d/tests/rig_crowd.ai --mode release -- SEED [all]   people as actors: looks, cache, damage, export
    airc run toolkits/scene3d/tests/rig_acts.ai  --mode release -- SEED [all]   activities, moods, stairs, carrying, holding, clips, faces
    airc run toolkits/scene3d/tests/rig_close.ai --mode release              people for close views; with `picture` it draws portraits without a GPU
    airc run toolkits/scene3d/tests/rig_muscles.ai --mode release -- SEED    muscles; `-- speed` measures them
    airc run toolkits/scene3d/tests/rig_speed.ai --mode release
    python toolkits/scene3d/tests/rig_tool.py SCENE3D_EXE
    airc build toolkits/scene3d/tests/hands_test.ai -o hands_test --mode release      then hands_test [say]: grips on people of six sizes, in millimetres
    hand_lab OUT.png, hand_scene and hand_pictures       hands that hold things, from close by, without a GPU
    rig_pictures people|folk|faces|shows|clothes|fists|heads|hands|bends|moves|walk|steps|learnt OUT.png [1 quick]
                                             sheets to look at; quick draws them without a GPU
