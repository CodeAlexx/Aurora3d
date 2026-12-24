# Aurora 3D: a scene from a photo, a camera move from a film

Classical geometry only: no neural network, nothing to download, everything on the processor. What comes out is an
ordinary scene: blocks, cameras, keyframes and walks that can be changed like any other.

    scene3d match film cafe.jpg cafe.json --who "a woman in a red coat"          a photo in, a film out
    scene3d match photo cafe.jpg cafe.json --height 358,468,358,302,0.75 --mark "floor-back:603,283;corner-right:603,180"
    scene3d match stand cafe.json Table --kind cafe-table --feet 368,455 --middle yes
    scene3d match person cafe.json Ana --head 205,163 --seat 192,395 --feet 250,468 --facing Table --chair dining-chair
    scene3d match overlay cafe.json fit.png                       look at the fit
    scene3d match view cafe.json from-there.png --camera Other    the photo laid on the blocks, from another camera
    scene3d match track walk.mp4 walk.json --height 0.5,900,1010,905,300,2 --way walk.way.json
    scene3d match sheet walk.json fit.png
    scene3d match again walk.way.json kitchen.json --like "Camera the room"      film that shot again with this scene
    scene3d match path walk.json Ana --feet "0,410,900;1.2,700,930;2.5,1200,960" --head 415,420

`scene3d match help` has every option. Places are pixels from the top left. Clicks count in the photo as given for
`photo`, in the straightened copy that is kept beside the scene (`SCENE-photo.png`) for later commands, and in the
film as it is for `track` and `path`.

## What to give it

- **Photo**: walls and furniture with straight edges in at least two directions. A photo that says its lens (Exif) is
  asked. Size: one known length, such as a door (2 m), or the camera's height; else the size is a guess and is called one.
- **From a phone**: JPEG and HEIC, any turn, 12 megapixels. HEIC needs a recent FFmpeg; where it cannot be read, the program says what to do on the phone.
  Best from a corner or a doorway at the height of the eyes, with the floor, two walls and all lamps on.
- **What it says first**: the room is found, half found or not at all, why, and what to do next (`guide.ai`). With half a room the film has only its camera move until
  somebody says where to walk; a photo without a room is not filmed.
- **The room**: look at the overlay. Furniture hides where the floor meets the walls, so what comes by itself is
  often a few percent small. One place marked on that line (`--mark floor-back:X,Y`) settles it. Easier still: `--corner X,Y;X,Y`, or
  "Click the corners of the room" in the window, two or three places where walls meet the ceiling or the floor.
- **Film**: a camera that moves sideways, round or forward past things with some detail. Up to 1500 pictures at a time.
- Every number comes with how sure it is: good, fair, or a guess.

## Modules

| Module | What it is for |
|---|---|
| `numbers.ai` | Small systems, eigenvectors, roots, medians, seeded random numbers |
| `lens.ai` | Pixels to directions and back, with one number for how a lens bends lines |
| `picture.ai` | Reading and writing pictures, the lens a photo names, straightening |
| `lines.ai` | Straight edges to a fraction of a pixel |
| `photo.ai` | The camera of one photo: lens, turn, bend, height, and how sure |
| `room.ai` | Floor, walls, ceiling and openings in it |
| `guide.ai` | What to tell somebody who sees this for the first time |
| `doors.ai` | Doors and windows found by themselves |
| `zoom.ai` | Films whose lens zooms: the zoom of every picture, and tracks as one lens would have shown them |
| `rows.ai` | Films read row by row (rolling shutter): how long the reading takes, and tracks and edges put right |
| `coat.ai` | The photo painted onto every side of things, by the painting toolkit |
| `lane.ai` | Where nothing stands in a photo, for somebody to walk |
| `play.ai` | "Film this photo": the person, the walk and the camera's move, put into the scene |
| `reel.ai` | The film of it: the photo's own colours from the moving camera, people in the light of the place |
| `layer.ai` | Overlay, the photo laid on blocks, flat pictures of single sides |
| `build.ai` | Rooms, cameras and clicked things into a scene |
| `follow.ai` | Corners followed through a film, cuts |
| `pair.ai`, `bundle.ai` | The move between two pictures; many cameras and places put right together |
| `solve.ai` | The camera's way through one shot, or why there is none |
| `ground.ai` | Up, floor and size for it; calming |
| `people.ai` | Somebody who stands or sits, from head, seat, knees and feet; onto a seat of the scene |
| `shot.ai` | The way as keyframes, its file, filming again, people's paths |
| `film.ai` | All of tracking in one call |
| `words.ai`, `from_photo.ai`, `from_film.ai`, `from_clip.ai`, `commands.ai` | The command line |

## In the window

The page "From a photo" of the Aurora 3D window (work areas Scene and Shots; also File, Start from a photo or film). The picture lies under the 3D view: the
wheel zooms, points are clicked and dragged, and each has its numbers on the page. A photo is measured again after each mark; a film is followed
beside the window with a bar and Stop. Put it into the scene, a thing, a person and a walk are one step to undo each, and the blocks over the picture
follow every change of the scene, also Undo. "Film this photo" does everything at once: room, the photo on every block, somebody who walks through, a slow
camera move, and the film (beside the scene's file, or with the window's own files while there is none). "Go on with the one in the scene" brings the picture back in a scene that was saved.

| File | What |
|---|---|
| `window/state.ai` | what the page remembers, and the words for the work beside the window |
| `window/beside.ai` | that work: opening, measuring, making the room, following in turns, the overlay |
| `window/page.ai` | the page, the picture and what is pressed |

Stop is heard between two turns: at once while following, after some seconds during the solve at the end. A film is followed again from its beginning when
the lens, the camera's height or a place on the floor is changed; known lengths count without that.

## For an editor page

Everything that changes a scene does all of it or leaves the scene as it was and says why. Wrap a call in
`document.begin` and `document.finish` and it is one step to undo.

| Call | |
|---|---|
| `photo.edges_in(picture)`, `photo.solve_lines(edges, help, w, h)` | Find edges once (about a second), then solve again after each mark |
| `room.fit(photo, marks, high)`, `room.guess_size`, `room.with_ceiling`, `room.opening` | The room, again after each mark |
| `doors.find(photo, room, picture, known)`, `doors.add_to` | Openings to add, each `sure` or likely |
| `build.add_room(world, photo, room, openings, wish)` | Into the scene: room, camera, shot |
| `build.stand(world, view, wish)`, `build.top_of` | A thing by one to four clicks |
| `build.view_at`, `build.overlay`, `build.slide_of`, `build.seen_from`, `build.tint` | Looking, and tones from the photo |
| `film.open`, `film.track(reel, wish, folder)` | A film to a `shot.Way`; takes seconds to a minute, so run it beside the window |
| `shot.add`, `shot.beginning_like`, `shot.read_way`, `Way_encode` | The way into a scene, any scene |
| `people.measure`, `people.put`, `people.nearest_seat`, `people.yaw_to` | Somebody by clicks, as tall as they are, on their chair |
| `shot.on_floor`, `shot.walk_along`, `shot.tall` | Feet to floor, a walk, somebody's height |

## Tests

    airc run toolkits/scene3d/match/tests/numbers_test.ai --mode release
    airc run toolkits/scene3d/match/tests/pair_test.ai --mode release
    airc run toolkits/scene3d/match/tests/bundle_test.ai --mode release
    airc run toolkits/scene3d/match/tests/shot_test.ai --mode release
    airc run toolkits/scene3d/match/tests/people_test.ai --mode release
    airc run toolkits/scene3d/match/tests/hard_test.ai --mode release
    airc run toolkits/scene3d/match/tests/photo_test.ai --mode release -- 7 4
    airc run toolkits/scene3d/match/tests/coat_test.ai --mode release
    airc run toolkits/scene3d/match/tests/rows_test.ai --mode release
    airc run toolkits/scene3d/match/tests/zoom_test.ai --mode release
    airc run toolkits/scene3d/match/tests/play_test.ai --mode release
    airc run toolkits/scene3d/match/tests/doors_test.ai --mode release -- 1 4
    airc run toolkits/scene3d/match/tests/room_test.ai --mode release -- 1 3 floor
    airc run toolkits/scene3d/match/tests/follow_test.ai --mode release
    airc run toolkits/scene3d/match/tests/solve_test.ai --mode release -- all 640 48
    python toolkits/scene3d/match/tests/match_test.py SCENE3D_EXE MAKE_FILM_EXE COMPARE_WAYS_EXE FOLDER

Photos of a phone come from `make_photo.ai` and `phone.py` (turn marks, lens in the file, noise, blur, darkness, HEIC in tiles); `match_test.py` tries them when
`make_photo` is built beside `make_film`. They are blocks with a cloudy pattern, not real rooms.

The truth is the toolkit's own places seen by known cameras (`synth.ai`), with noise and bent lines. For films every surface carries
a cloudy pattern to follow; `make_film plain` leaves it out. `scene_way` writes the way of a scene's own camera, to
compare with one tracked from a rendered clip of it.

    drive toolkits/scene3d/match/tests/page.txt       (page_film.txt, page_phone.txt, page_shine.txt, page_stop.txt, page_small.txt; `editor/tests/drive.ai`; each names the file it needs)

## Not there

- A lens that zooms is found by itself and becomes keyframes of the camera's lens (`--zoom no` when it surely does not). From one spot a zoom and a camera that goes
  straight at a flat wall look the same; it is called a zoom then. A zoom together with a rolling shutter is not taken apart: only the zoom is.
- Doors and windows are found by themselves when their edges show nearly all round (`--find all` adds the likely ones, `--find no` none). About six in ten are; one
  whose foot is hidden, that is cut by the picture's edge or stands behind curtains needs two clicks. White boards and pictures are only ever `perhaps a window`.
- Rooms are boxes: no slanted ceilings, bays or walls that are not square to each other. Streets give a camera, but no room.
- Real phone films: rolling shutter, rotation flags and the lens named in a photo are handled, but tried on made-up films and files only; a hand's shake
  faster than about eight times a second is only partly put right. Photos cut so that the lens no longer looks at their middle, and photos of nature with nothing straight.
- In "Film this photo" nobody knows what a chair is: a free way is told by upright edges and by edges that join them. In rooms full of furniture it often says that
  something may stand in the way; `--walk` or two clicks set the way. A film is 1280 pixels wide in the window, and the camera should not go far: what stands in the
  photo without a block lies flat on floor and wall and leans when seen from elsewhere.
- `dress` paints with the photo's own light, which the realistic renderer lights once more.
- What the photo does not show is filled from around it; whatever stands in the room without a block for it is smeared
  over the wall and floor behind.
