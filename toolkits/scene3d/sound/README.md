# 3D toolkit: sound

Sounds in a scene, heard from its camera, in step with its pictures. The sounds themselves come from files: recordings, music, or pieces cut out of
clips a model made with picture and sound together. Nothing here makes a sound of its own.

`scene3d sound help` lists every command.

    scene3d sound find h3.mp4                                               the events and even stretches in a clip's sound
    scene3d sound take h3.mp4 engine.wav --from 1.3 --to 3.6 --loop yes --model "MiniMax H3" --seed 42
    scene3d sound add film.json engine.wav --on "Red car" --when engine --made-at 12
    scene3d sound add film.json step.wav --when step --only "snow" --vary 0.5
    scene3d sound add film.json song.wav --loudness -18 --fade-in 2
    scene3d sound heard film.json "Shot 1"                                  every step, door, engine and blow, with its time
    scene3d sound mix film.json film.wav
    scene3d sound clip film.json shot1.mp4 shot1-sound.mp4 --shots "Shot 1"

**Clips that guide a video model stay silent.** No program of the toolkit puts sound into a clip by itself; only `sound clip` does, into a new file.

## Files

| File | What |
|---|---|
| `data.ai` | What a scene says about its sounds, kept in notes; every change one step, with undo |
| `store.ai` | The sound files beside the scene file and where each is from; reading any file |
| `heard.ai` | What is to be heard and when, read off the scene: feet, doors, engines, blows; the same in words |
| `mix.ai` | The mix from the camera of one or more shots |
| `room.ai` | What stands in between; how a room rings |
| `tap.ai` | Reading between samples; the filter that dulls |
| `guard.ai`, `wave.ai` | Keeping peaks below what a file holds; writing a WAV of any length piece by piece |
| `track.ai` | Two channels in memory, for programs that lay sounds after one another themselves |
| `cut.ai` | Finding and cutting pieces, and loops that join without a click |
| `clip.ai` | The mix into a finished clip; its pictures are copied, not made again |
| `commands.ai` | The command line |
| `player.ai` | A program of its own, `scene-director-sound`, that plays a sound for the window |
| `window/` | The page Sounds: `page.ai`, what it remembers, its work beside the window |

## In the scene

A sound is a note `audio.NUMBER` on what it belongs to: a thing, a person, a camera, or the scene. It is saved with the scene, goes and is copied with
its owner, and comes back with undo. Old scenes load as they were, older programs keep the notes, and no picture changes.
`data.ai` explains every setting.

The files lie in `scene3d-assets` beside the scene, each named after its content, with a `.sound` file that says where it is from: title, clip, model,
prompt, seed, and which piece. Saving a scene elsewhere takes them along (`gltf/store.ai`, `carry`).

A sound with `when` follows what happens instead of having a time: change the walk, and its steps are heard where the feet come down now.

## In the window

The page Sounds adds ready-made sounds and files of one's own to what is chosen, at the marker; changes loudness, times, fades and when a sound is heard;
shows the sounds with a time as rows in the time line; and plays the shot with the mix of its camera. Nothing of it goes into a clip.

Three things lie beside the window's program, and it does without them when they are missing, but says so:

- `scene-director-sound` from `player.ai`, on Windows with `editbin /SUBSYSTEM:WINDOWS`, so that no console appears. It is a program of its own so that the
  window neither waits for it nor falls with it. It holds the loudspeakers only while it plays, never plays above full scale, and ends when Stop is
  pressed or the window is gone.
- `air-pcm-output`, the library of `toolkits/pcm-output` that talks to the loudspeakers.
- `sounds`, a folder of ready-made pieces: each a .wav with the .sound that `sound take` writes beside it. NAME 1, NAME 2 are one sound that differs from time to
  time; one whose name begins with Footstep goes on a person's every step. `AIR_SCENE3D_SOUNDS` names another folder.

## The rules of the mix

- As many samples as the pictures last, also at 23.976 a second. A sound that starts at a time begins on the sample of that time.
- `loudness` is as heard a metre away; every doubling of the distance takes 6 decibels.
- Left and right by the sine of the angle, with the same power all round. Two channels do not tell front from back.
- The pitch bends as `f (c + ear) / (c - source)`, c = 343 metres a second, by the speeds at that picture.
- **A sound is not late for being far away.** It is in step with its picture; thunder that comes late is given a later start.
- Things in between muffle by their weight and by how far the way round them is. What a shot leaves out of the picture does not muffle.
- A room rings by its size and walls. Out of doors, and where more than half of the sides are open, nothing does.
- A camera that goes from one room into another, or outside, hears the new one within a tenth of a second while the old one rings out. A shot with a
  room of its own keeps to that.
- Shots that are cut together are blended for ten milliseconds.
- Above 0.98 the mix is turned down for that moment, and the command says by how much. Below, no bit is touched: music alone comes out as it went in.

## From a program

    let number: u64 = try data.add(world, owner, sound)                 // call scene.remember before it
    let found: heard.Heard = heard.all(world, scene_file, from, to)
    var bank: mix.Bank = mix.bank()
    var missing: array<string> = mix.fill(bank, world, scene_file, 48000)
    var plan: mix.Plan = try mix.of_shots(world, shots, 48000)          // or of_camera
    var m: mix.Mixer = try mix.open(world, scene_file, plan)
    loop { if mix.next(world, bank, m) == 0 { break } ... m.out ... }     // a tenth of a second at a time, so a window can show progress and stop

## Limits

- Models and shaped bodies muffle only when somebody says how much (`sound wall`): their holes are not known here. A thing is taken for a box of
  500 kilograms a cubic metre.
- Hidden people are not heard. People whose place is moved by keyframes slide and make no steps.
- Animals make no steps yet.
- Something that comes at more than half the speed of sound is read so fast that its highest notes fold back.
- A blow is found from the kept frames of the simulation; things that roll or slide make none.
- The same bits on every machine: checked on one Windows machine, with and without the compiler's optimisation (the sum `mix_test` prints). Linux has
  not run it yet.
- One WAV holds 4 gigabytes: about 6 hours with 16 bits.

## Tests

    airc run toolkits/scene3d/sound/tests/mix_test.ai --mode release -- [SECONDS]
    airc run toolkits/scene3d/sound/tests/heard_test.ai --mode release -- [SEED]
    python toolkits/scene3d/sound/tests/commands_test.py SCENE3D_EXE [CLIP_WITH_SOUND]

    python toolkits/scene3d/sound/tests/player_test.py FOLDER_WITH_THE_PLAYER
    drive toolkits/scene3d/sound/tests/window.txt --no-gpu ...           its first lines say how; it plays silence

What they measure: levels, sides, pitches, moments, lengths, seams, how long and how loudly a room rings. What they cannot say is whether it sounds good:
the echo's colour, how much echo is pleasant, and whether a piece out of a clip is a clean step need somebody who listens.
