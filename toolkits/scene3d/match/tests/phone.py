"""Files as a phone writes them, from the pictures of make_photo: 12 megapixels, soft, noisy, turned by a mark in the file, as JPEG or HEIC.
  python phone.py IN.png OUT.jpg|OUT.heic [--turn 0|90|180|270] [--dark K] [--blur PIXELS] [--no-exif] [--tiles]
--turn: how the sensor lay; the file holds the picture turned the other way and a mark that puts it right. --dark 0.05: that much of the light. --tiles: a HEIC in tiles
of 512, as phones write it; --one-tile: only one comes out, though the file says more, as with an FFmpeg that knows nothing of tiles. HEIC needs FFmpeg with libx265 (AIR_FFMPEG); the container is written here after ISO/IEC 23008-12."""
import argparse, io, os, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageFilter

p = argparse.ArgumentParser()
p.add_argument("source"); p.add_argument("out")
p.add_argument("--turn", type=int, default=0); p.add_argument("--dark", type=float, default=1.0); p.add_argument("--blur", type=int, default=0)
p.add_argument("--no-exif", action="store_true"); p.add_argument("--tiles", action="store_true"); p.add_argument("--one-tile", action="store_true"); p.add_argument("--seed", type=int, default=3)
a = p.parse_args()

im = Image.open(a.source).convert("RGB")
long = 4032 / max(im.size)
im = im.resize((round(im.width * long / 8) * 8, round(im.height * long / 8) * 8), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.1))
x = np.asarray(im).astype(np.float32) / 255
light = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) * a.dark
if a.blur > 1:  # the hand moved sideways while the picture was taken
    c = np.cumsum(np.pad(light, ((0, 0), (a.blur, 0), (0, 0)), mode="edge"), axis=1)
    light = (c[:, a.blur:] - c[:, :-a.blur]) / a.blur
r = np.random.default_rng(a.seed)
# Noise of light and of the sensor; a little of it stays together over a few pixels, as after a phone's own cleaning.
full = 1500.0
light = light + r.normal(size=light.shape).astype(np.float32) * np.sqrt(np.maximum(light, 0) / full + 2e-6)
light = np.clip(light, 0, 1)
if a.dark < 1: light = np.clip(light * min(3.0, 0.3 / a.dark), 0, 1)  # the phone brightens as far as it dares
y = np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055)
im = Image.fromarray((np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8))
mark = {0: 1, 90: 6, 180: 3, 270: 8}[a.turn]
im = im.rotate(a.turn, expand=True)

exif = Image.Exif()
exif[0x010F] = "Phone"; exif[0x0110] = "Test"; exif[0x0112] = mark
sub = exif.get_ifd(0x8769); sub[0xA405] = 26; sub[0x920A] = 5.7; sub[0x9003] = "2026:12:23 19:00:00"
said = b"" if a.no_exif else exif.tobytes()
if not a.out.lower().endswith(".heic"):
    im.save(a.out, quality=88, **({} if a.no_exif else {"exif": said})); sys.exit()

# ---------------------------------------------------------------- HEIC
def box(kind, *parts): d = b"".join(parts); return struct.pack(">I", len(d) + 8) + kind + d
def full_box(kind, version, flags, *parts): return box(kind, struct.pack(">I", version << 24 | flags), *parts)
def coded(tile):
    """One picture as HEVC: its configuration record and its data with four-byte lengths."""
    ffmpeg = os.environ.get("AIR_FFMPEG", "ffmpeg")
    raw = subprocess.run([ffmpeg, "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tile.width}x{tile.height}", "-i", "-", "-frames:v", "1", "-pix_fmt", "yuv420p", "-c:v", "libx265",
        "-x265-params", "log-level=none:keyint=1:info=0:repeat-headers=1", "-crf", "20", "-f", "hevc", "-"], input=tile.tobytes(), capture_output=True, check=True).stdout
    units = [u.rstrip(b"\0") if i else u for i, u in enumerate(raw.replace(b"\0\0\0\1", b"\0\0\1").split(b"\0\0\1"))][1:]
    heads = {k: [u for u in units if u[0] >> 1 & 63 == k] for k in (32, 33, 34)}
    data = b"".join(struct.pack(">I", len(u)) + u for u in units if u[0] >> 1 & 63 < 32)
    sps = heads[33][0].replace(b"\0\0\3", b"\0\0")
    record = b"\1" + sps[3:15] + b"\xf0\0\xfc\xfd\xf8\xf8\0\0\x0f" + bytes([3]) + b"".join(bytes([0x80 | k]) + struct.pack(">HH", 1, len(heads[k][0])) + heads[k][0] for k in (32, 33, 34))
    return record, data
items, props, uses, refs = [], [], {}, b""      # items: id, kind, data
def prop(b):
    if b not in props: props.append(b)
    return props.index(b) + 1
turned = prop(box(b"irot", bytes([{1: 0, 6: 3, 3: 2, 8: 1}[mark]])))
if a.one_tile:
    c, d = coded(im.crop((0, 0, 512, 512))); main = 1
    items.append((1, b"hvc1", d)); uses[1] = [prop(box(b"hvcC", c)) | 128, prop(full_box(b"ispe", 0, 0, struct.pack(">II", *im.size))), turned | 128]
elif a.tiles:
    side = 512; cols, rows = -(-im.width // side), -(-im.height // side)
    sheet = Image.new("RGB", (cols * side, rows * side)); sheet.paste(im)
    for k in range(cols * rows):
        c, d = coded(sheet.crop((k % cols * side, k // cols * side, (k % cols + 1) * side, (k // cols + 1) * side)))
        items.append((k + 1, b"hvc1", d)); uses[k + 1] = [prop(box(b"hvcC", c)) | 128, prop(full_box(b"ispe", 0, 0, struct.pack(">II", side, side)))]
    main = cols * rows + 1
    items.append((main, b"grid", struct.pack(">BBBBHH", 0, 0, rows - 1, cols - 1, im.width, im.height)))
    refs = box(b"dimg", struct.pack(">HH", main, main - 1), *[struct.pack(">H", k + 1) for k in range(main - 1)])
    uses[main] = [prop(full_box(b"ispe", 0, 0, struct.pack(">II", *im.size))), turned | 128]
else:
    c, d = coded(im); main = 1
    items.append((1, b"hvc1", d)); uses[1] = [prop(box(b"hvcC", c)) | 128, prop(full_box(b"ispe", 0, 0, struct.pack(">II", *im.size))), turned | 128]
if said:
    items.append((main + 1, b"Exif", struct.pack(">I", 6) + (said if said.startswith(b"Exif") else b"Exif\0\0" + said)))
    refs += box(b"cdsc", struct.pack(">HHH", main + 1, 1, main))
def meta(at):
    places = b""
    for i, _, d in items: places += struct.pack(">HHHII", i, 0, 1, at, len(d)); at += len(d)
    return full_box(b"meta", 0, 0, full_box(b"hdlr", 0, 0, b"\0\0\0\0pict" + b"\0" * 13), full_box(b"pitm", 0, 0, struct.pack(">H", main)),
        full_box(b"iloc", 0, 0, b"\x44\0", struct.pack(">H", len(items)), places),
        full_box(b"iinf", 0, 0, struct.pack(">H", len(items)), *[full_box(b"infe", 2, 1 if a.tiles and k == b"hvc1" else 0, struct.pack(">HH", i, 0), k, b"\0") for i, k, _ in items]),
        full_box(b"iref", 0, 0, refs) if refs else b"",
        box(b"iprp", box(b"ipco", *props), full_box(b"ipma", 0, 0, struct.pack(">I", len(uses)), *[struct.pack(">HB", i, len(u)) + bytes(u) for i, u in sorted(uses.items())])))
head = box(b"ftyp", b"heic\0\0\0\0mif1heic")
at = len(head) + len(meta(0)) + 8
with open(a.out, "wb") as f: f.write(head + meta(at) + box(b"mdat", *[d for _, _, d in items]))
