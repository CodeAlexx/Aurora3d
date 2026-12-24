# Aurora 3D for an assistant: `aurora-mcp`

An MCP server: a program such as Claude Code starts it and talks to it over stdin and stdout, one JSON-RPC message in a line. With it
an assistant builds a scene from words, looks at it, mends it, and makes pictures and guide clips. All of it is our own code; there is
no network in it.

## Set up

It needs `scene3d` beside it. Realistic pictures need `studio-shoot`, guide clips `scene3d-shoot`, the window `scene-director`. A tool
whose program is missing says so; the others work.

    aurora-mcp [--folder DIR] [--also DIR]... [--programs DIR]

| Word | |
|---|---|
| `--folder` | Where the scenes are. Without it `AURORA_FOLDER`, else `Documents/Aurora 3D`. It is made when it is not there. |
| `--also` | A folder that commands may name as well, such as one with photos or models. Can be given again. |
| `--programs` | Where the other programs are; without it beside this one. |

For Claude Code: `claude mcp add aurora -- C:/path/aurora-mcp.exe --folder C:/path/scenes`

## The tools

| Tool | |
|---|---|
| `aurora_help` | The commands, or those of one area |
| `aurora_scenes` | The scenes in the folder |
| `aurora_run` | Up to 200 commands of `scene3d` in one call, one after another, up to the first that is refused |
| `aurora_look` | The shots as block figures, some moments of each, as a picture. No graphics card |
| `aurora_map` | The floor from above with a grid of metres, as a picture. No graphics card |
| `aurora_picture` | A realistic picture of a shot; `save_as` keeps it. Graphics card |
| `aurora_clip` | The guide clip of a shot. Graphics card |
| `aurora_back` | Takes the last `aurora_run` that changed a scene back; again for the one before, up to 50 |
| `aurora_open` | Opens a scene in the window, which then follows what `aurora_run` changes |
| `aurora_show` | Directs that window: blocks, lit or realistic, a shot, through its camera, the whole scene, play or stop, a line of words |

## What it may touch

- Every word of every command is looked at before the first one runs. A place outside the scenes folder and the `--also` folders is
  refused, however it is written: whole, with `..`, with another drive, or on another computer. Then nothing of that call is done.
- This is a guard against mistakes, not a wall: links inside the folder are followed, and a scene that names a file elsewhere
  still reads it.
- `.aurora-back` in the scenes folder keeps the versions for `aurora_back`: the scene and its `.look.json`. Other files beside a scene,
  such as a bake or painted pictures, are not kept there.
- `.aurora-seen` holds pictures while they are looked at; they are taken away again.
- `aurora_show` writes `SCENE.live.json` beside the scene; the window reads it (`editor/live.ai` says what may stand in it).

## A scene that grows while somebody watches

For showing or recording. Begin small, open the window early, then add things one by one:

1. `aurora_run` with `new`, a `room`, a `camera` and a `shot`
2. `aurora_open`; the window needs some seconds
3. `aurora_run` in steps. Between them it waits 0.7 seconds for a scene opened that way; `pause` sets another time, from 0 to 5 seconds. What is new appears, is outlined for a
   moment and named at the bottom, and the view turns to it. Much at once, such as a furnished room, appears one after another within three seconds
4. `aurora_show` with `view` lit, then with `shot`, `camera` and `play`

Every step can be undone in the window. While something is unsaved there, the window follows nothing, so no work is lost. A window that was opened by hand
follows when **File > Follow changes from outside** is ticked.

## Limits

One call is worked on at a time, and a long one cannot be stopped from outside; it ends by itself after 10 minutes for a command and 25
for a picture or clip.

## Test

    python tests/mcp_test.py AURORA_MCP PROGRAMS_DIR [--card PICTURE.jpg]
