"""aurora-mcp the way an assistant's program uses it: a conversation over stdin and stdout, without the graphics card.

  python mcp_test.py AURORA_MCP_EXE PROGRAMS_DIR [--card PICTURE.jpg]

PROGRAMS_DIR holds scene3d. With --card also studio-shoot and scene3d-shoot; then one realistic picture and one clip are made.
"""
import base64
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path


class Server:
    def __init__(self, *words):
        self.child = subprocess.Popen([sys.argv[1], *words], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.number = 0

    def line(self, words):
        self.child.stdin.write((words + "\n").encode())
        self.child.stdin.flush()

    def ask(self, method, params=None, number=None):
        self.number += 1
        number = self.number if number is None else number
        self.line(json.dumps({"jsonrpc": "2.0", "id": number, "method": method, "params": params or {}}))
        got = json.loads(self.child.stdout.readline())
        assert got["jsonrpc"] == "2.0" and got["id"] == number, got
        return got

    def tool(self, name, wrong=False, **given):
        result = self.ask("tools/call", {"name": name, "arguments": given})["result"]
        words = "\n".join(c["text"] for c in result["content"] if c["type"] == "text")
        assert result["isError"] is wrong, (name, given, words)
        pictures = [base64.b64decode(c["data"]) for c in result["content"] if c["type"] == "image"]
        assert all(p[:3] == b"\xff\xd8\xff" and p[-2:] == b"\xff\xd9" for p in pictures), name
        return words, pictures


card = sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == "--card" else None
checks = 0


def check(good, what):
    global checks
    checks += 1
    assert good, what


with tempfile.TemporaryDirectory() as made:
    root = Path(made).resolve()
    scenes, photos, outside = root / "scenes", root / "photos", root / "outside"
    photos.mkdir()
    outside.mkdir()
    server = Server("--folder", str(scenes), "--also", str(photos), "--programs", sys.argv[2])

    # Greeting, list, and what the protocol asks for.
    hello = server.ask("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}})["result"]
    check(hello["protocolVersion"] == "2025-03-26" and hello["serverInfo"]["name"] == "aurora-3d" and "tools" in hello["capabilities"], hello)
    check(server.ask("initialize", {"protocolVersion": "1999-01-01"})["result"]["protocolVersion"] == "2025-06-18", "an unknown version gets ours")
    server.line('{"jsonrpc":"2.0","method":"notifications/initialized"}')
    check(server.ask("ping", number="a \"word\"")["result"] == {}, "an id may be a text, and a notice is not answered")
    tools = {t["name"]: t for t in server.ask("tools/list")["result"]["tools"]}
    check(set(tools) == {"aurora_" + n for n in ("help", "scenes", "run", "look", "map", "picture", "clip", "back", "open", "show")}, sorted(tools))
    check(all(t["inputSchema"]["type"] == "object" and set(t["inputSchema"]["required"]) <= set(t["inputSchema"]["properties"]) for t in tools.values()), "schemas")
    check(server.ask("nothing/here")["error"]["code"] == -32601, "unknown method")
    check(server.ask("tools/call", {"name": "aurora_delete"})["error"]["code"] == -32602, "unknown tool")
    server.line("this is not JSON")
    check(json.loads(server.child.stdout.readline())["error"]["code"] == -32700, "not JSON")
    server.line("")

    # Help, and a scene from nothing.
    check("add FILE actor" in server.tool("aurora_help")[0], "help")
    check("camera COMMAND" in server.tool("aurora_help", topic="camera")[0], "help for one area")
    check("none yet" in server.tool("aurora_scenes")[0], "no scene yet")
    said, _ = server.tool("aurora_run", steps=[["new", "cafe.json", "--place", "cafe", "--people", "yes"], ["list", "cafe.json"], ["check", "cafe.json"]])
    check("1. new:" in said and "Counter" in said and "3. check:" in said, said)
    check("cafe.json" in server.tool("aurora_scenes")[0], "the scene is listed")
    (scenes / "notes.json").write_text('{"schema":"other"}')
    check("notes.json" not in server.tool("aurora_scenes")[0], "other files are not scenes")

    # Seeing it.
    _, seen = server.tool("aurora_look", scene="cafe.json", count=2)
    check(len(seen) == 1 and len(seen[0]) > 5000, "look")
    _, floor = server.tool("aurora_map", scene="cafe.json", pixels=600)
    check(len(floor) == 1 and len(floor[0]) > 5000, "map")
    check(not list((scenes / ".aurora-seen").iterdir()), "pictures that are only looked at do not stay")

    # Changing it, taking it back, more than once.
    first = (scenes / "cafe.json").read_bytes()
    server.tool("aurora_run", steps=[["add", "cafe.json", "actor", "Zoe \"Zee\" Åberg", "--height", 1.7, "--at", "0,0,1"]])
    second = (scenes / "cafe.json").read_bytes()
    check(first != second and "Zee" in server.tool("aurora_run", steps=[["list", "cafe.json"]])[0], "a name with quotes and a letter from far away")
    server.tool("aurora_run", steps=[["remove", "cafe.json", "Counter"]])
    check("Further steps back: 1" in server.tool("aurora_back", scene="cafe.json")[0] and (scenes / "cafe.json").read_bytes() == second, "one back")
    check("Further steps back: 0" in server.tool("aurora_back", scene="cafe.json")[0] and (scenes / "cafe.json").read_bytes() == first, "two back")
    check("nothing to take back" in server.tool("aurora_back", wrong=True, scene="cafe.json")[0], "no more")

    # A refusal in the middle: what came before stays, what follows is not done, and all of it can be taken back.
    said, _ = server.tool("aurora_run", wrong=True, steps=[["set", "cafe.json", "Table", "--about", "of dark oak"], ["remove", "cafe.json", "No such thing"], ["remove", "cafe.json", "Counter"]])
    check("Refused at step 2 of 3" in said and "Counter" in server.tool("aurora_run", steps=[["list", "cafe.json"]])[0], said)
    server.tool("aurora_back", scene="cafe.json")
    check((scenes / "cafe.json").read_bytes() == first, "the half-done call is taken back")

    # Nothing outside the folder, however it is written; and nothing is done when one step of the call asks for it.
    away = str(outside / "x.json")
    for word in (away, away.replace("\\", "/"), "../outside/x.json", "a/../../outside/x.json", "..\\outside\\x.json", "\\\\server\\share\\x.json", "//server/share/x.json", "C:x.json", "\\x.json", "/x.json"):
        said, _ = server.tool("aurora_run", wrong=True, steps=[["new", "sneaky.json"], ["new", word]])
        check("nothing was done" in said and not (scenes / "sneaky.json").exists(), (word, said))
    server.tool("aurora_look", wrong=True, scene=away)
    server.tool("aurora_help", wrong=True, topic="../x")
    server.tool("aurora_picture", wrong=True, scene="cafe.json", shot=1, save_as="../x.png")
    server.tool("aurora_clip", wrong=True, scene="cafe.json", shots="1", save_as=str(outside / "x.mp4"))
    check(not list(outside.iterdir()), "the folder outside is empty")
    # A folder beside it whose name begins the same way is outside as well.
    server.tool("aurora_run", wrong=True, steps=[["new", str(root / "scenes-2" / "x.json")]])
    check("nothing was done" not in server.tool("aurora_run", steps=[["set", "cafe.json", "Table", "--picture", str(photos / "table.png")]])[0], "a folder given with --also")
    server.tool("aurora_run", steps=[["note", "cafe.json", "scene", "words", "Wait... what?"]])

    # The window that watches: what it shall show is written beside the scene, and the steps can be slowed down.
    check("Written down" in server.tool("aurora_show", scene="cafe.json", view="lit", shot="The room", camera=True, play=True)[0], "a wish for the window")
    wish = json.loads((scenes / "cafe.live.json").read_text(encoding="utf-8"))
    check(wish["schema"] == "air.scene3d.live" and wish["view"] == "lit" and wish["camera"] == "yes" and wish["play"] == "yes" and "all" not in wish, wish)
    server.tool("aurora_show", wrong=True, scene="cafe.json")
    server.tool("aurora_show", wrong=True, scene="cafe.json", view="pretty")
    check("cafe.live.json" not in server.tool("aurora_scenes")[0], "a wish is no scene")
    began = time.monotonic()
    server.tool("aurora_run", pause=0.5, steps=[["list", "cafe.json"], ["list", "cafe.json"], ["list", "cafe.json"]])
    check(0.95 < time.monotonic() - began < 4, "two pauses")
    server.tool("aurora_run", wrong=True, pause=9, steps=[["list", "cafe.json"]])

    # What is not understood is said, never guessed.
    for steps in ([], [[]], ["list cafe.json"], [["list", None]], [["list", ["cafe.json"]]], "list"):
        server.tool("aurora_run", wrong=True, steps=steps)
    server.tool("aurora_run", wrong=True)
    check("there is no such scene" in server.tool("aurora_look", wrong=True, scene="nowhere.json")[0], "no scene")

    if card:
        server.tool("aurora_run", steps=[["new", "small.json", "--place", "cafe", "--people", "yes"]])
        _, real = server.tool("aurora_picture", scene="small.json", shot=1, size="640x360")
        check(len(real) == 1 and len(real[0]) > 5000, "a realistic picture")
        Path(card).write_bytes(real[0])
        said, _ = server.tool("aurora_clip", scene="small.json", shots="1", save_as="guide.mp4")
        check((scenes / "guide.mp4").stat().st_size > 5000, said)
        server.tool("aurora_clip", wrong=True, scene="small.json", shots="1", save_as="guide.mp4")

    server.child.stdin.close()
    check(server.child.wait(20) == 0 and server.child.stdout.read() == b"" and server.child.stderr.read() == b"", "it ends with the conversation")

print(checks, "checks passed")
