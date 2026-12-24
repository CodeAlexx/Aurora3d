# Shot package: how the scene editor hands shots to any other program

The editor is its own program and knows nothing about who opened it. A host starts it as

    scene-director [SCENE.json] [--packages DIR] [--profile NAME]

and "Send shots" writes one folder per shot under DIR: `<scene>-<shot>-<time>/`. Every file is written first;
`shot.json` is written last, by atomic rename, so a folder that has `shot.json` is complete. The editor never
changes a finished package. Paths inside are relative to the folder. Unknown fields must be kept and ignored.

    {
      "schema": "air.scene3d.shot-package.v1",
      "scene": "absolute path of the scene file, or empty when the scene was never saved", "shot": "Shot 1", "camera": "Camera A",
      "clip": "clip.mp4",                          block-out RGB video, exact fps and frame count below
      "clip_shows": "blocks",                      or "realistic"; the prompt is worded for it
      "width": 144, "height": 256, "fps": 24, "frames": 124,
      "shots": [{"id": 12, "name": "Shot 1", "first": 0, "frames": 124}],   which pictures are which shot; the id stays when a shot is renamed
      "again": {"take": "20261223-141502-12045.mp4", "note": "her hand goes through the cup"},   only when a film of it was not right
      "empty_room": "room.png",                    same camera, first frame, actors hidden, large size
      "first_frame": "frame0.png",
      "actors": [{"name": "Ana", "colour": "navy blue", "rgb": [30, 40, 110], "picture": "absolute path or empty"}],
      "props": [{"name": "Table", "about": "a round oak table", "picture": "absolute path or empty"}],
      "room_picture": "absolute path of a realistic room picture, or empty",
      "references": [{"kind": "picture|video", "role": "actor|prop|room|blocking", "label": "<Picture 1>", "file": "..."}],
      "prompt": "editable text; labels match the order of references",
      "passes": [{"start_frame": 102, "frames": 124, "repeats": 22, "prompt": "..."}],     only for a shot longer than one pass
      "warnings": ["plain sentences"]
    }

`references` holds only files that exist, in the order the host must add them; labels are numbered per kind.
A profile is data (name, sizes, fps, allowed frame counts, length range, reference limits, prompt layout), so a
new video model needs a new profile and no new code. The first two are "MiniMax H3 reference" and "Plain video".

## Shots longer than one pass

A video program makes a long clip in passes and would act out the whole prompt in each. The profile says how long a pass is and how many
frames it shares with the one before (`pass_frames`, `pass_overlap`; 124 and 22 for "MiniMax H3 reference", 0 for "Plain video": any length).
"Send shots" hands a longer shot over in two ways:

- **Whole**, as ever, with the whole prompt. `passes` lists its passes: `start_frame` counts from the beginning of the clip, `repeats` is how
  many of its first frames the pass before shows too, `prompt` is told only what happens in that pass, with times from its own beginning. The
  labels are those of `references`. The passes begin at frame 0 and then every `pass_frames - pass_overlap` frames; the last one ends with the clip.
- **In parts**: one more package for each pass, "Shot 2 pass 1 of 2" and so on, each complete with its own clip, pictures and prompt. Any host
  can take these as they are. Two parts overlap by the frames their warning names.

A host that makes the whole clip and wants each pass to have its own words needs one change: where it encodes the prompt of a pass, take the
`prompt` of the entry in `passes` whose `start_frame` is the first frame of that pass, and the package's `prompt` when there is none (other
pass length or overlap, or a text somebody has changed since). Everything else stays the same for all passes.

A prompt written by hand is never divided: there is no `passes`, each part has the whole text, and a warning says so.

At most as many pictures are listed as the profile takes. People come before the room, the room before things; a warning names what was left
out, and the prompt tells of it in words.

## Blocks or realistic

`clip.mp4`, `room.png` and `frame0.png` show blocks unless the person chose "Realistic" beside "Clips show blocks" on the
Shot page. That choice is off whenever the editor opens. The prompt always speaks of the block figures.

## Films that come back

A host may put films it made from a package into the package's folder `takes`, any number of them, at any time:

    takes/<any new name>.mp4
    takes/<the same name>.json      written last, by rename; without it a film is not looked at

    {
      "schema": "air.scene3d.take.v1",
      "film": "20261223-141502-12045.mp4",         beside this file, or an absolute path
      "scene": "...", "shot": "...", "shots": [...],   copied unchanged from shot.json
      "send": "Cafe-Hello-20261223-083702",        the package's folder: which send it was made from
      "made": "2026-12-23T14:15:02",               local time
      "seed": "12045",                             text, because seeds can be larger than a JSON number holds
      "prompt": "as it was really used",
      "width": 832, "height": 480, "fps": 24, "frames": 124,   of the film
      "first": 0,                                  which picture of the film belongs to the first of the clip; may be left out
      "sound": true,                               may be left out
      "source": "where the host keeps the film", "settings": {}
    }

Nothing in `takes` is overwritten or changed later; the editor only reads it. Fields nobody knows are ignored. The page Film finds these films by scene and
shot id, and by the shot's name in packages from before there were ids. Films of a scene that was never saved cannot be matched.
