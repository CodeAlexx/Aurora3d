# Aurora 3D

Build a scene in 3D, put people in it, move the camera, and get a clip or a finished picture out of it. Everything here is written from scratch in one
language, AIR: the window, the renderers, the people, the water, the fire and the sound. No game engine and no 3D library is inside.

![Living room, cafe, bar and restaurant, ready made](pictures/rooms.png)

## What it does

- **Rooms, houses and streets** from a sentence, a plan or a click. Furniture, lamps, cars, animals and plants are in the library.
- **People** who walk, run, sit, talk, take things and drive. Walking, running, sitting and getting up were learned from recordings of real people.
- **People who fall.** Shove somebody: they take steps to keep their balance, or fall on their hands, and get up again.
- **Water, fire, smoke and cloth.**
- **Three views:** Blocks for quick work, Lit with materials and lamps, Realistic with traced light.
- **Shots, cameras and sound**, and clips that can guide a video model.
- **An MCP server**, so that an assistant can build scenes while you watch.

![Pushed, falling, and getting up again](pictures/falls.png)

## Get it

A ready Windows program will be offered here under **Releases**; it is not there yet.

- Lit and Realistic in it will need an **Intel Arc** card; it is tested on an Arc Pro B70 with Windows 11. Blocks works without a card.
- Clips need FFmpeg (`ffmpeg.exe` and `ffprobe.exe` beside the program, or named by `AIR_FFMPEG` and `AIR_FFPROBE`).
- On Linux with NVIDIA cards Aurora 3D is built and tested too, but there is no download yet.

## The source

It is in [`toolkits/scene3d`](toolkits/scene3d/README.md), with a page for every part. Building it needs the AIR compiler and its standard library, which
are not public yet. Until then the source is here to be read.

## What is not good yet

- A hard push straight back still lands people on the head first, and a walker pushed to the right falls too easily.
- Water in a scene stops the window for up to 0.3 s when Lit is first pressed.
- Faces and hands are plain from close by.
- Lit draws groups of people slowly.

## Licence

None has been chosen yet. Until there is one, no permission to use, change or pass on this work is given.
The recordings the movements were learned from have terms of their own: see [CREDITS.md](CREDITS.md).
