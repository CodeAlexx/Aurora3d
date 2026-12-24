# The shaded view

A third look between the plain blocks of `render.ai` and the realistic pictures of `studio/`: the same materials, sun, lamps, sky,
exposure and film as the realistic renderer, fast enough to work in and for quick clips. Blocks stay what a program draws unless it asks
for this.

## From a program

    import "toolkits/scene3d/render.ai" as render
    import "toolkits/scene3d/shaded/shaded.ai" as shaded
    import "toolkits/scene3d/studio/film.ai" as film

    var context: GpuContext = try render.open_gpu()
    var r: render.Renderer = try render.open(context)         // the renderer the window already has
    var s: shaded.Shaded = try shaded.open(context)           // about a second: it compiles its kernels
    let windows: array<u64> = try film.fit(world, a_look)     // once per scene and look, on a copy of the look
    try shaded.draw(context, s, r, picture, a_look, array.view(windows), width, height, shaded.Options {})
    let image: draw.Surface = try render.surface(context, r)

The picture lands in the block renderer's own buffers. Everything that is asked of `r` after `render.draw` works after `shaded.draw`
as well: `surface`, `surface_into`, `object_at`, `object_ids`, `distances` and `overlay`. A window switches looks by calling the other draw.

| Function | What it does |
|---|---|
| `open`, `close`, `trim` | make, release, give back the memory of a hidden window |
| `draw` | one picture into `r` |
| `set_strands` | hair and rope as `sim/shared.ai` has them; stays until the next call |
| `set_smoke` | smoke and fire as `sim/shared.ai` has them; stays until the next call |
| `forget` | before another scene, or the same one opened again |
| `forget_exposure` | measure the light anew; otherwise the first picture's exposure is kept |
| `settled` | false while the bounced light is still being learned: a still picture gets a little better if drawn again |
| `light_of` | light before exposure, for tests |

`Options` has a value for everything: `points` 1, 3 or 5 per axis (1 while something is dragged), `sun_map`, `sun_points`, `light_rays`,
`corners`, `mirrors`, `glass`, `bounce`, `bloom` (off), `focus` and `blur` (the lens, off by default),
`show` (one part of the light alone), `timed` (fills `times`, one entry per step).

A clip: `clip.begin`, then for every frame `shaded.draw` and `clip.add_drawn`, then `clip.finish`. A still: `shaded.draw` until `settled`, then
`clip.save_png`.

## From a command line

    airc build toolkits/scene3d/shaded/shaded_shoot.ai -o shaded-shoot --mode release
    shaded-shoot kitchen.json 1 kitchen.png --size 1920x1080
    shaded-shoot kitchen.json 1 kitchen.mp4 --size 1280x720
    shaded-shoot kitchen.json 1 none --size 1920x1080 --speed

## How the light is found

`shaded_air_kernels.ai` tells it step by step, with sources. In short: a map of what the sun sees, with edges as soft as the distance makes
them; windows, sky and lamps worked out for one pixel in four, with a ray that asks what is in the way and smoothing that respects
edges; bounced light from a grid of probes that learn from picture to picture; short rays for dark corners; one ray for what smooth things
mirror; glass in its right order over the finished picture.

In a room the probes stand about half a metre apart in just that room, with any shaft above its ceiling, and a second, wider grid goes on for
six metres around it, so that a room seen through a door has its light too. The camera finds its room by itself: floor, ceiling and at least
two walls. Outdoors there is one grid. Each window has a small map of what lies beyond it, sky, land or a street, and lights the room from
there exactly; this needs the windows' ids, as `film.fit` gives them. At most eight windows, those that give the camera's room most; the
light of all others is carried by the probes, less finely. A scene of a building needs its look file (`scene3d build FILE look`): without
one its panes are solid boards and its rooms are dark.

A material that names a `surface` (`materials/`) is drawn from pictures of it, or worked out at every place that is seen: `live.dress` instead of
`pictures.dress`, its answer to `shaded.set_surfaces`; `--materials painted` on the command line. Colour, roughness, metal and bumps come from
there, the rest is the material's mean, also in mirrors and in bounced light.

No picture may take longer than `Options.most_ms`, half a second. When one does, it is finished without extras, the next are drawn with less, step by
step, and `trouble` says in words what took so long; `forget` tries everything again.

## What it does not do

- The lens blurs a point over at most 6 % of the picture's height. With a wide-open lens and something very near, the realistic picture is
  softer than this one. Glass is as sharp or soft as what stands behind it.
- Glass does not bend what is behind it, and throws tinted light instead of bright caustics.
- Skin is matte: light does not wander under it. Strands (`stretch`) of brushed metal are round. No motion blur.
- Mirrors do not show strands, smoke or lamps without a bulb; the shadows of windows and lamps do not know strands.
- Sun shadows reach 400 m around the camera, finest within 9 m of it. Bounced light is worked out within 24 m of the camera; beyond, the sky counts as open.
- On open ground a short ray from each spot asks what is close (`close`); the shaded side of a box still stays about 1.2 times too bright at its foot.
- Through a doorway by day the other room is about a fifth too bright, most where its far wall meets the floor (`shaded_test door`, known to fail).
- A dark room without windows beside a sunny lawn, a thousand times brighter, gets a trace of that light: seen through a door it is up to 3
  times too bright, though still dark. Rooms with windows are within 15 %, but for that doorway. `shaded_test door` measures both.
- On coarse round shapes the border of sunlight has notches along the flat facets, as in the realistic renderer.
- Strands in a rug do not shade each other: a deep rug is up to 1.6 times too bright. Sun through several panes counts the nearest only.
- Rooms that stand askew to the axes of the scene are taken for open ground, with wider probes.
- Everything the kernel `stand` of `studio/path_air_kernels.ai` learns, this view shows too; what is read per material there (metal, coat,
  glow) is per material here.

## Tests

    airc run toolkits/scene3d/shaded/tests/shaded_test.ai --mode release

compares with the realistic renderer and with answers known beforehand; `chance` draws many random scenes. Lines that begin with KNOWN LIMIT
are measured every time and count as neither passed nor failed. `tests/print_kernels.ai` prints all kernels, to compile them for other cards.
