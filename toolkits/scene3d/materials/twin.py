# Writes run.ai, the processor's copy of what ops_air_kernels.ai does on the card, from the part that is the same on both.
# Run it after changing that file:  python twin.py       Is the copy up to date?  python twin.py --check
import os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
text = open(os.path.join(here, "ops_air_kernels.ai"), encoding="utf-8").read()
body = text.split("// ==== the same on both ====\n")[1].split("// ==== only on the card ====")[0]
HEAD = '''// Made by twin.py from ops_air_kernels.ai: the same steps on the processor. Do not change it here.
module toolkit.scene3d.materials.run

pub type V2 = struct { x: f32, y: f32 }
pub type V4 = struct { x: f32, y: f32, z: f32, w: f32 }
fn v2(x: f32, y: f32) -> V2 effects {} { V2 {x: x, y: y} }
pub fn v4(x: f32, y: f32, z: f32, w: f32) -> V4 effects {} { V4 {x: x, y: y, z: z, w: w} }
fn least(a: f32, b: f32) -> f32 effects {} { if a < b or b != b { a } else { b } }
fn most(a: f32, b: f32) -> f32 effects {} { if a > b or b != b { a } else { b } }
fn pick(yes: bool, a: f32, b: f32) -> f32 effects {} { if yes { a } else { b } }
fn pick_u(yes: bool, a: u32, b: u32) -> u32 effects {} { if yes { a } else { b } }
fn pick_i(yes: bool, a: i32, b: i32) -> i32 effects {} { if yes { a } else { b } }
fn of_u(a: u32) -> f32 effects {} { cast.float(a) }
fn of_i(a: i32) -> f32 effects {} { cast.float(a) }
fn to_u(a: f32) -> u32 effects {} { cast.sat(a) }
fn number_of(bits: u32) -> f32 effects {} { cast.bits(bits) }
fn whole(x: f32) -> i32 effects {} { cast.sat(float.floor(least(most(x, -500000000.0), 500000000.0))) }
fn cell_after(cell: i32, step: u32) -> i32 effects {} {
  let s: i32 = cast.wrap(step)
  cell + s
}
fn hashed(x: i32, y: i32, z: i32, seed: u32) -> u32 effects {} {
  let ux: u32 = cast.bits(x)
  let uy: u32 = cast.bits(y)
  let uz: u32 = cast.bits(z)
  var h: u32 = mul.wrap(ux, 1597334677) ^ mul.wrap(uy, 3812015801) ^ mul.wrap(uz, 2798796415) ^ mul.wrap(seed, 2654435769)
  h = h ^ (h >> 16)
  h = mul.wrap(h, 2246822507)
  h = h ^ (h >> 13)
  h = mul.wrap(h, 3266489909)
  h ^ (h >> 16)
}
fn word(code: view<u32>, at: u32) -> u32 effects {} { view.get(code, cast.wrap(at)) }
fn reg_get(r: ref<array<V2>>, i: u32) -> V2 effects {} { array.get(r, cast.wrap(i & 15)) }
fn reg_set(r: ref<array<V2>>, i: u32, a: V2) -> unit effects {} { array.set(r, cast.wrap(i & 15), a) }
fn place_get(p: ref<array<V4>>, i: u32) -> V4 effects {} { array.get(p, cast.wrap(i & 3)) }
fn place_set(p: ref<array<V4>>, i: u32, a: V4) -> unit effects {} { array.set(p, cast.wrap(i & 3), a) }
fn out_get(o: ref<array<f32>>, i: u32) -> f32 effects {} { array.get(o, cast.wrap(i)) }
fn out_set(o: ref<array<f32>>, i: u32, a: f32) -> unit effects {} { array.set(o, cast.wrap(i), a) }

// Room to work in, to be made once and used for many places.
pub type Room = struct { r: array<V2>, places: array<V4>, o: array<f32>, sum: array<f32> }
pub fn room() -> Room effects {alloc} {
  var made: Room = Room {r: array.new(), places: array.new(), o: array.new(), sum: array.new()}
  var i: u64 = 0
  loop {
    if i == 24 { break }
    if i < 16 { array.push(struct.borrow(made, field=r), v2(0.0, 0.0)) }
    if i < 4 { array.push(struct.borrow(made, field=places), v4(0.0, 0.0, 0.0, 0.0)) }
    array.push(struct.borrow(made, field=o), 0.0)
    array.push(struct.borrow(made, field=sum), 0.0)
    i += 1
  }
  made
}
// The answer is in room.o; surface_with says what each number is.
pub fn surface(code: view<u32>, start: u32, p: V4, n: V4, low: V4, high: V4, world: V4, grain: u32, seed: u32, tint: V4, flags: u32, room: ref<Room>) -> unit effects {} {
  surface_with(code, start, p, n, low, high, world, grain, seed, tint, flags, struct.borrow(room, field=r), struct.borrow(room, field=places), struct.borrow(room, field=sum), struct.borrow(room, field=o))
}

'''
b = body
# Functions without an answer say so and end with one.
b = re.sub(r"\) effects \{gpu\} \{", ") -> unit effects {} {", b)
b = b.replace("effects {gpu}", "effects {}").replace("device fn", "fn")
b = b.replace("cptr<u32>", "view<u32>").replace("ptr<f32x2>", "ref<array<V2>>").replace("ptr<f32x4>", "ref<array<V4>>").replace("ptr<f32>", "ref<array<f32>>")
b = b.replace("f32x4", "V4").replace("f32x2", "V2")
for name in ("log2", "sin", "cos", "sqrt", "floor", "pow"):
    b = re.sub(r"(?<![\w.])" + name + r"\(", "float." + name + "(", b)
b = re.sub(r"(?<![\w.])fabs\(", "float.abs(", b)
# u32 sums that may run over: seeds.
b = re.sub(r"\bseed \+ i \* 7919", "add.wrap(seed, i * 7919)", b)
b = re.sub(r"\b((?:own_)?seed) \+ (own_seed|pick_u\([^)]*\)|\w+)", r"add.wrap(\1, \2)", b)
out = HEAD + b.strip() + "\n"
target = os.path.join(here, "run.ai")
if "--check" in sys.argv:
    same = os.path.exists(target) and open(target, encoding="utf-8").read() == out
    print("run.ai is up to date" if same else "run.ai is NOT up to date: python twin.py")
    sys.exit(0 if same else 1)
open(target, "w", encoding="utf-8", newline="\n").write(out)
print("run.ai written,", out.count("\n"), "lines")
