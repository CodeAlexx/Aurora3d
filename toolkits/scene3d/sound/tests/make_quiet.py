"""Silent stand-ins for the ready-made sounds, for window.txt: nobody has to hear a test.   python make_quiet.py FOLDER"""
import json
import os
import sys
import wave

folder = sys.argv[1]
os.makedirs(folder, exist_ok=True)
for name, seconds, joined in (("Footstep on a hard floor 1", 0.3, 0), ("Footstep on a hard floor 2", 0.31, 0), ("Ship engine, humming", 0.7, 0.2), ("Ship takes off", 3.0, 0), ("Ünglaublich långer Name für ein Gerausch, das niemand je gehört hat 7", 0.5, 0)):
    with wave.open(os.path.join(folder, name + ".wav"), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(32000)
        # Not two files alike, or they would be one.
        f.writeframes(bytes(4 * round(32000 * seconds)))
    json.dump({"schema": "air.scene3d.sound.v1", "title": name, "source": "make_quiet.py", "joined": joined}, open(os.path.join(folder, name + ".sound"), "w"))
