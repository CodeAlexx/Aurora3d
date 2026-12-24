"""The command line of the outdoors: python nature_tool_test.py SCENE3D_EXE"""
import json
import pathlib
import struct
import subprocess
import sys
import tempfile
import zlib

EXE = sys.argv[1]
checks = 0


def run(*args, code=0):
    global checks
    done = subprocess.run([EXE, *map(str, args)], capture_output=True, text=True, timeout=300)
    checks += 1
    assert done.returncode == code, f"{args}: exit {done.returncode}, wanted {code}\n{done.stdout}{done.stderr}"
    return done.stdout + done.stderr


def expect(what, words):
    global checks
    checks += 1
    assert what in words, f"wanted {what!r} in {words!r}"


def note(path, name, owner=0):
    scene = json.loads(path.read_text(encoding="utf8"))
    return next((n["text"] for n in scene["notes"] if n["name"] == name and n["owner"] == owner), "")


def png_size(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    wide, high = struct.unpack(">II", data[16:24])
    at, packed = 8, b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at : at + 8])
        if kind == b"IDAT":
            packed += data[at + 8 : at + 8 + size]
        at += size + 12
    return wide, high, len(set(zlib.decompress(packed)))


with tempfile.TemporaryDirectory() as folder:
    here = pathlib.Path(folder)
    film = here / "film.json"
    expect("scatter FILE NAME", run("nature", "help"))
    expect("spruce", run("nature", "kinds", "needle"))
    run("new", film)
    run("nature", "ground", film, "Land", "--size", "200,200", "hills=3", "size=30", "seed=4", "road=4:-90,0;0,5;90,0")
    expect("on a road", run("nature", "at", film, "0,5"))
    expect("no ground", run("nature", "at", film, "500,0"))
    expect("cars can go", run("nature", "way", film, "-90,0;0,5"))
    run("nature", "plant", film, "oak", "Old oak", "--at", "-6,-12", "--high", "14", "--seed", "4")
    run("nature", "scatter", film, "Wood", "kind=spruce:3,birch:1", "box=-80,-80,80,-20", "spacing=5")
    run("nature", "water", film, "Pool", "--size", "12,9", "--at", "30,2,30", "kind=pond")
    expect("Pool stands at height", run("nature", "at", film, "30,30", "--time", "2"))
    run("add", film, "actor", "Ana", "--at", "3,0,-10")
    run("nature", "stand", film, "Ana")
    run("add", film, "car", "Car", "--at", "-60,0,0", "--yaw", "90")
    run("nature", "drive", film, "Car", "--along", "-60,2;0,5;60,2", "--duration", "6")
    run("add", film, "camera", "A", "--at", "4,6,12", "--aim", "0,2,-10")
    run("add", film, "shot", "One", "--camera", "A")
    expect("golden", run("nature", "sky", film, "date=2026-06-21", "time=20:40", "lat=48", "lon=11", "zone=2", "clouds=0.3"))
    expect("rain", run("nature", "weather", film, "wind=6", "rain=0.5"))
    assert "rain" in note(film, "weather")
    run("nature", "weather", film, "rain=")
    assert "rain" not in note(film, "nature.weather"), "NAME= takes a setting away"
    run("nature", "season", film, "autumn")
    expect("percent of the moon", run("nature", "sun", film))
    expect("nothing wrong", run("nature", "check", film))
    # Both forms, on a sheet; the detailed one has far more in it.
    run("nature", "look", film, here / "block.png", "--high", "96")
    run("nature", "look", film, here / "detailed.png", "--high", "96", "--form", "detailed")
    assert png_size(here / "block.png")[:2] == png_size(here / "detailed.png")[:2]
    assert png_size(here / "detailed.png")[2] > 40

    def triangles(form):
        words = run("nature", "count", film, "--form", form)
        return int(words.split(" triangles")[0].split()[-1])

    assert triangles("detailed") > 5 * triangles("block")
    # The sky for the realistic renderers.
    expect("written", run("nature", "light", film))
    look = json.loads((here / "film.look.json").read_text(encoding="utf8"))
    assert look["sky"]["kind"] == "picture" and look["sky"]["picture"] == "film.sky.hdr"
    assert (here / "film.sky.hdr").read_bytes().startswith(b"#?RADIANCE")
    expect("already", run("nature", "light", film, code=1))
    run("nature", "sky", film, "clouds=0", "time=12:00")
    run("nature", "light", film, "--out", here / "noon")
    # Over a ground the land beyond its end has to look like it, which takes a picture; a clear day without a ground needs none.
    assert json.loads((here / "noon.look.json").read_text(encoding="utf8"))["sky"]["kind"] == "picture"
    bare = here / "bare.json"
    run("new", bare)
    run("nature", "sky", bare, "clouds=0", "time=12:00")
    run("nature", "light", bare)
    assert json.loads((here / "bare.look.json").read_text(encoding="utf8"))["sky"]["kind"] == "physical"
    assert json.loads((here / "bare.look.json").read_text(encoding="utf8"))["sky"]["land_haze"] == 2.9
    assert not (here / "bare.sky.hdr").exists()
    # Refusals leave the file as it was.
    before = film.read_bytes()
    for args, code, words in [
        (("plant", film, "moonflower"), 1, "nothing grows"),
        (("ground", film, "More", "hills=-1"), 1, "hills"),
        (("ground", film, "More", "hils=1"), 1, "hils"),
        (("scatter", film, "More", "kind=oak"), 1, "box"),
        (("scatter", film, "More", "kind=oak", "box=0,0,1,1", "density=1", "clear=9999,1"), 1, "clear"),
        (("sky", film, "time=25:00"), 1, "time"),
        (("weather", film, "rain=2"), 1, "rain"),
        (("weather", film), 2, "missing"),
        (("season", film, "monsoon"), 1, "season"),
        (("stand", film, "Nobody"), 1, "Nobody"),
        (("plant", film, "oak", "--tall", "3"), 2, "--tall"),
        (("dance", film), 2, "dance"),
        (("at", film, "here"), 2, "numbers"),
    ]:
        expect(words, run("nature", *args, code=code))
        assert film.read_bytes() == before, args
    # Every place outdoors can be made from the command line and has nothing to complain about.
    for place in ["forest-path", "meadow", "beach", "mountain-view", "lake", "garden", "farm-track", "snowy-street", "desert-road", "riverside"]:
        run("new", here / f"{place}.json", "--place", place, "--people", "yes")
        expect("nothing wrong", run("nature", "check", here / f"{place}.json"))

print(f"nature command line: {checks} checks passed")
