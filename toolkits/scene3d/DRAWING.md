# The drawing side: what it does, and where new things go

Files: `frame.ai` (what a picture is made of), `render.ai` (draws it), `render_air_kernels.ai` (the GPU code),
`clip.ai` (MP4 and PNG files). The drawing side knows nothing about scenes, people, timelines or any video model.

## What exists

- Triangles with position, normal and index arrays; one flat colour per instance.
- One directional light and an ambient level. Normals are interpolated, so round shapes already look smooth
  when their normals are; a triangle whose normals are zero uses its own.
- Perspective and parallel views (`Camera.flat_height`), 1 x 1, 3 x 3 or 5 x 5 points per pixel averaged in
  linear light, exact object ids, distances, editor lines on top.
- Meshes are uploaded once and kept. `Mesh.key` and `version` skip the per-frame comparison. A copy of a mesh
  costs 176 bytes and no upload of the mesh.

## What does not exist

Textures, materials beyond a colour, shadows, reflections, more than one light, point or spot lights,
transparency, picking through objects, skinning on the GPU, culling of what is out of view, level of detail.
Nothing below is started. The order of difficulty is roughly: materials, more lights, textures, shadows,
transparency.

## How a picture is drawn

1. **Host** (`draw`): checks the frame, uploads new meshes, writes one record per instance.
2. **clear**: empties the visibility buffer, one 64-bit value per point.
3. **setup**: per triangle, in batches of up to a million: camera space, bounds, edge and depth coefficients.
   Small triangles are drawn at once, larger ones are queued as 16 x 16 tiles.
4. **tiles**: draws the queue. One group of threads draws a run of 16 tiles, because starting a group costs more
   than drawing a tile.
5. **resolve**: per pixel, reads which triangle is nearest at each point, finds the exact place on it, shades,
   averages, and writes colour, id and distance.

Visibility and shading are separate. Steps 2 to 4 never look at colour, and step 5 runs once per point however
many triangles overlap there. So nearly everything about *looks* belongs in `resolve`, and costs nothing for
hidden surfaces.

## Adding things

Every change to `frame.ai` must be a new field with a literal default that means "as today": other programs
write these records.

**Materials.** Add `Material` and `Frame.materials`, and `material: u32 = 0` to `Instance`. The instance record
on the GPU has two unused words (`info[6]`, `info[7]`) for the number. Upload the materials as one more small
buffer and read it in `resolve` beside `looks`. Colour stays in the instance, so existing frames do not change.

**Smooth or faceted shading.** Smooth shading is there already. Faceted shading of a smooth mesh is a flag in
`info[5]` (bits 0 and 1 are used) that takes the branch `resolve` already has for zero normals.

**Textures.** Three parts. (a) `uvs` in `Mesh`, 2 numbers per vertex; put them after the indices so that existing
offsets hold, and add them to `words_of`, `send`, `inspect` and `same_numbers`. (b) `Frame.textures` with key and
version like meshes, kept in one buffer by the same method as `place_meshes`. (c) In `resolve`, weight the three
UVs with `w` exactly as the normals are: that weighting is perspective-correct. Read texels as linear light. A
texture seen from afar needs smaller copies of itself (mip levels) or it will flicker in video; the footprint
follows from evaluating the weights one point to the right and one down. Do not ship textures without that.

**More lights.** `Frame.lights`, an array beside today's `light`. `resolve` adds them up in linear light. Point
and spot lights need the position of the point: eye + ray x distance, all of which `resolve` has. Decide what
happens above full brightness first: today's single light cannot exceed 1, several can, and simply cutting off
turns bright areas flat.

**Shadows.** Draw the scene a second time from the light, into a second visibility buffer. `clear`, `setup` and
`tiles` can do this unchanged with another `View`: a sun is a parallel view (`flat` = 1). `resolve` then moves each
point into the light's view and compares distances. Expect work on two known problems: a surface shadowing
itself through rounding (needs an offset along the normal), and blocky edges (needs several reads averaged). The
buffers must be separate fields of `Renderer`, grown with `grow` and released in `trim`.

**Transparent objects.** The one feature the present design does not carry: a point remembers only its nearest
surface. The simplest way is layers: draw the opaque objects, then repeat setup and tiles for the transparent
ones, each time keeping the nearest surface *behind* the layer before (one more comparison in `mark`), and blend
back to front. Cost grows with the number of layers, so cap it (4 is usual) and say so. The object id of a pixel
should remain that of the nearest surface whose opacity is above some limit; decide it before editors rely on it.

**Out-of-view culling.** `load_instances` knows each mesh's reach and the camera, so it can leave out instances
that cannot be seen before anything is uploaded. It matters from about ten thousand instances: with 83,521 boxes
at 1280x720 a frame takes 12 to 14 ms, mostly writing instance records, against 1.0 ms for one mesh of as many
triangles.

**Deforming meshes.** Works today by sending new numbers with a higher `version`; a mesh that keeps its size is
replaced in place. Skinning on the GPU would be a new kernel that writes positions into the mesh buffer before
`setup`.

## Rules that keep it correct

- The kernels are not compiled with `contract=true`. Two triangles that share an edge rely on computing exactly
  opposite numbers; a fused multiply-add in one of them opens gaps.
- `setup` works in f64, the per-point code in f32. Anything handed to f32 must be bounded first: that is what the
  limits in `draw` and `inspect` are for (a million million metres, a millionth of a metre).
- Whatever the GPU uses as an index must have been checked on the host, with an error that names the mesh or
  instance.
- The same frame must give the same bytes. No float atomics, nothing that depends on thread order.
- The bounds in `setup` are wider than the triangle by `slack`; without it points on edges get lost in wide
  pictures (`seams_shown` in the tests).

## Limits

16384 pixels per side. 2,147,483,647 triangles per frame, or as many as fit: 72 bytes each, so about 400 million
on a 32 GB card. Meshes together up to 16 GB. Points need 8 bytes each: 16384 x 16384 with 3 x 3 points is 19 GB.
`far / near` may be as large as 1e18; precision is relative, about one part in ten million of the distance.

Two surfaces at exactly the same distance: the triangle listed first wins. Surfaces that touch, such as a rug on a
floor, should be at least a hundred-thousandth of the viewing distance apart, or they show through each other.
A model squashed flat has its front and back at the same distance, with the same effect.

A scene of many triangles that each fill the picture is slow, though it finishes: 6000 of them at 1280x720 with
3 x 3 points take about half a second. There is no way to cancel inside one `draw`.

## Speed

Intel Arc Pro B70, 1280x720, time for one `draw` with a moving camera, median of 60 (`render_stress speed`):

| triangles | one named mesh, 1 point | 3 x 3 points | not named, 3 x 3 | copies of a box, 1 point | 3 x 3 points |
|---|---|---|---|---|---|
| 10 thousand | 0.21 ms | 0.59 ms | 0.62 ms | 0.37 ms | 1.0 ms |
| 100 thousand | 0.30 ms | 0.92 ms | 1.3 ms | 1.5 ms | 2.7 ms |
| 1 million | 0.98 ms | 1.7 ms | 5.1 ms | 14 ms | 21 ms |

The last row's copies are mostly processor time and vary with what else the PC does.

A live view also has to bring the picture back. For the editor's example scene (29 instances), 3 x 3 points:

| view | draw | `surface` | `surface_into` |
|---|---|---|---|
| 1900 x 1000 | 1.7 ms | 1.6 ms | 0.8 ms |
| 2560 x 1440 | 3.2 ms | 3.6 ms | 2.2 ms |

`surface_into` writes over a surface the caller keeps. A new block of memory for every picture costs more than the
copy itself, and now and then several milliseconds more.

## Tests

`tests/render_test.ai`: pictures worked out by hand. `tests/render_stress.ai`: seeded random scenes against
`tests/reference.ai`, a slow CPU ray caster that shares no method with the renderer, plus bad input, extremes,
large scenes and memory running out. `tests/clip_test.ai`: files, decoded again. When you change a kernel, run
`render_stress seed N 4000` with a new N. Colour rules you change must be changed in `reference.ai` too, written
separately from the kernel, or the comparison proves nothing.

Drawn and measured on Windows with an Intel Arc Pro B70 only. The kernels compile to NVIDIA machine code (sm_86
and sm_120) without a complaint, but have not run on an NVIDIA card, and nothing here has run on Linux.
