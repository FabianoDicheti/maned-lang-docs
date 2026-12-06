# .dqt tensor files

*Requires Maned 0.4.0 or newer. `maned-run --version` tells you what you have;
[Install](install.html) covers upgrading.*

Every tensor a Maned program touches is a decimal-scaled integer. The file
formats the ML world ships are not: floats in safetensors, `.npy`, `.gguf`.
[Packed weights](packed-weights.html) covers crossing that boundary for
compute. **`.dqt`** is the other half of the story: a tensor *container* that
is integer-native the way the language is — every stored value is already a
decimal-scaled integer at a per-tensor scale, so writing results and reading
them back never crosses a float boundary at all.

Four promises hold throughout this page:

- **Exact.** A `.dqt` file stores your integers and their decimal scale,
  nothing else. Reading at a different `quantres` rescales *exactly* —
  multiplying up refuses on int64 overflow rather than wrapping, dividing down
  rounds half-even with every inexact division counted in a note.
- **Verified.** Every read checks per-tile and per-tensor integrity. A file
  that is corrupt, truncated or not what it claims is refused with the
  precise reason ([E026](guides/diagnostics.html)) — never partially loaded.
- **Deterministic.** The writer is canonical: the same tensors produce the
  same bytes, every run, every platform. Files are safe to diff, hash,
  cache and compare.
- **Small.** Converted model weights typically land *smaller than the float
  source file* while carrying exact integers — and the conversion prints a
  receipt so the claim is measured on your data, not assumed.

Every program and output on this page was run with `maned-run` 0.4.3, in one
empty folder, in the order shown — later sections read the files earlier ones
write. The two Python scripts that make the float input files need only
Python 3.

## Writing results

An `out::` directive with `dqt(path, name)` exports a flow result or an
input. A file holds many tensors, so the name is never optional — and every
directive naming the *same* path collects into one multi-tensor file,
written once at the end of the run:

`roundtrip_write.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=2;

in::x = [150, -275, 42, 8];

calc::lambda_flow f(x) {
  x relu t =
} return t;

out::t = dqt("roundtrip.dqt", "demo.t");
out::x = dqt("roundtrip.dqt", "demo.x");
```

```text
$ maned-run roundtrip_write.mnd
flow 'f' outputs:
t : [4] = [150, 0, 42, 8]
note: dqt 'roundtrip.dqt': 2 tensor(s), 648 bytes at scale 10^-2
out::t -> roundtrip.dqt
out::x -> roundtrip.dqt
```

A relative path is resolved against the directory you run `maned-run` from.
The `note:` line is the writer's receipt: two tensors, one 648-byte file, and
the scale they were stored at.

Values are stored at the program's `quantres` — here `scale_pow10 = 2`, so
the stored integer 150 means the real value 1.50. Because same-path
directives deliberately collect rather than overwrite, lint's usual
"later write wins" warning (W009) does not apply to `dqt`. Two directives
exporting the same *tensor name* into one file refuse with
[E028](guides/diagnostics.html) instead of silently merging.

## Reading tensors

`in::` with the same two-argument shape loads one named tensor.
`roundtrip_read.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=2;

in::w = dqt("roundtrip.dqt", "demo.x");

calc::lambda_flow g(w) {
  w w add s =
} return s;
```

```text
$ maned-run roundtrip_read.mnd
flow 'g' outputs:
s : [4] = [300, -550, 84, 16]
```

The writer is canonical, so writing the same tensors again gives the same
bytes — the hash is a fair test of that:

```text
$ shasum -a 256 roundtrip.dqt
a017ed2791b5f82a2582669ff56d926eca5b0df29fbbe472c29027bfcbebfb9c  roundtrip.dqt
$ maned-run roundtrip_write.mnd > /dev/null && shasum -a 256 roundtrip.dqt
note: dqt 'roundtrip.dqt': 2 tensor(s), 648 bytes at scale 10^-2
a017ed2791b5f82a2582669ff56d926eca5b0df29fbbe472c29027bfcbebfb9c  roundtrip.dqt
```

(The `note:` survives `> /dev/null` because notes go to standard error.)

![Terminal: maned-run roundtrip_write.mnd prints t [4] = [150, 0, 42, 8] and writes 2 tensors, 648 bytes, to roundtrip.dqt; maned-run roundtrip_read.mnd prints s [4] = [300, -550, 84, 16]; shasum of roundtrip.dqt before and after rewriting it is the same a017ed27… hash](assets/img/screens/dqt-tensors/roundtrip.png "A round trip through a .dqt file, and the same bytes on a second write.")

The file carries each tensor at its own scale; this program runs at the same
`quantres` the writer used, so the integers pass through untouched — zero
notes. At a *different* `quantres` the reader rescales exactly and tells you
what that cost. The `model.dqt` that
[Converting model files](#converting-model-files) writes stores its tensors at
`10^-5`; this program reads its bias at `quantres=2` (`read_bias.mnd`):

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=2;

in::bias = dqt("model.dqt", "model.bias");     # stored at 10^-5

calc::lambda_flow peek(bias) {
    bias tensor_max hi =
    bias tensor_min lo =
} return hi, lo;
```

```text
$ maned-run read_bias.mnd
note: dqt 'model.bias': rescaled from 10^-5 to the program 10^-2 (shift -3)
note: dqt 'model.bias': 236 value(s) rounded half-even in the down-rescale
flow 'peek' outputs:
hi : [1] = [251]
lo : [1] = [-144]
```

Shift −3 drops three decimal places; 236 of the 256 bias values had a nonzero
digit there and were rounded. `hi` is 2.507 rounded to 2.51.

Shifting up (a file coarser than your program) is always exact in 64 bits,
and refuses with [E027](guides/diagnostics.html) if a value would overflow
int64 rather than delivering a wrapped number. A shift beyond ±18 decimal
places refuses outright.

The value then enters your program as an int32, like every other value, and
there the language's usual wrap rule applies — with a note, not a refusal. A
file written at `quantres=0` holding 50000, read at `quantres=6`:

```text
$ maned-run coarse_read.mnd
note: dqt 'big': rescaled from 10^-0 to the program 10^-6 (shift 6)
note: dqt 'big': 1 value(s) outside int32 narrowed mod 2^32
flow 'up' outputs:
w : [2] = [5000000, -1539607552]
```

5·10¹⁰ does not fit int32, so it arrives wrapped. Read that note as an error in
your choice of `quantres`: pick one at which your values fit ±2³¹. `dqt` inputs resolve on the coordinator before dispatch, so they
work unchanged when the flow routes to a [remote worker](guides/remote-workers.html)
— and `--verify` covers them like any other input.

`safetensors(...)` and `packed(...)` remain the read-only float-shard
loaders; `.dqt` is the format your programs *write*, and the same file
round-trips bit-identically.

## Converting model files

You need a float file to convert. This script writes `model_f32.safetensors`,
an F32 shard the size of one small layer — a 256×256 weight and a 256-value
bias — with the spread of values real weights have:

```python
# make_model.py - write model_f32.safetensors, a stand-in for a real F32 shard:
#   model.weight  [256, 256]   65536 values
#   model.bias    [256]          256 values
# Every value has three decimal places and lies in [-1.5, 1.5], except one
# pinned at 2.507. The draws come from Python's seeded Mersenne Twister and use
# only + - * and round(), so every machine writes the same bytes.
# Standard library only: a safetensors file is an 8-byte little-endian header
# length, a JSON header, then the raw tensor bytes.
import json, random, struct

rng = random.Random(2026)

def values(n):
    # the sum of two uniforms: a bell-ish spread centred on 0, like real weights
    v = [round((rng.random() + rng.random() - 1.0) * 1.5, 3) for _ in range(n)]
    v[0] = 2.507                       # pin the largest magnitude
    return v

def write_safetensors(path, tensors):
    header, blob = {}, b""
    for name, (shape, vals) in tensors.items():
        data = struct.pack("<%df" % len(vals), *vals)
        header[name] = {"dtype": "F32", "shape": shape,
                        "data_offsets": [len(blob), len(blob) + len(data)]}
        blob += data
    h = json.dumps(header, separators=(",", ":")).encode()
    h += b" " * (-len(h) % 8)          # the header is padded to 8 bytes
    with open(path, "wb") as f:
        f.write(struct.pack("<Q", len(h)) + h + blob)

write_safetensors("model_f32.safetensors", {
    "model.weight": ([256, 256], values(256 * 256)),
    "model.bias":   ([256],      values(256)),
})
print("wrote model_f32.safetensors")
```

`tensor::ingestion` converts a weight file — or a folder tree, recursively —
into the integer world at one folder-wide decimal scale. `format="dqt"`
selects this container as the output:

`convert.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=2;

tensor::ingestion("model_f32.safetensors", "model.dqt", quantres=2, format="dqt");
```

```text
$ python3 make_model.py
wrote model_f32.safetensors
$ maned-run convert.mnd
note: ingestion scale: 10^-5 per unit (3 precision places + 2 quantres zeros), 1 file(s), 65792 float value(s), max |value| 2.507000
note: ingestion wrote 'model.dqt' (2 tensors): source 263168 B, I64-safetensors equivalent 526336 B, dqt 193550 B
note: ingestion dqt receipt: 193550 B written = 73% of the source, 36% of the I64-safetensors equivalent; peak in-memory payload 719886 B
```

The three notes, in order:

- **The scale.** Ingestion scans every value for the decimal places it needs
  for full precision (here 3: the values were written with three decimals),
  then adds the `quantres=2` you asked for as headroom zeros. The file stores
  every value at `10^-5`.
- **The sizes.** `source` is the float payload (65,792 × 4 bytes, the file
  minus its JSON header); the I64 equivalent is what the same integers cost as
  8-byte safetensors; `dqt` is what was written.
- **The receipt.** The ratios, plus the peak memory the conversion used.

![Terminal: python3 make_model.py writes model_f32.safetensors; maned-run convert.mnd prints the ingestion scale 10^-5, then model.dqt written at 193550 bytes against a 263168-byte source and a 526336-byte I64 equivalent, 73% of the source; ls -l shows the two files; maned-run read_bias.mnd prints the rescale notes and hi 251, lo -144](assets/img/screens/dqt-tensors/convert-receipt.png "Converting the F32 shard: the receipt, the files on disk, and the bias read back at a coarser scale.")

That is a real run over an F32 shard: the `.dqt` lands at **73% of the float
source** — carrying *exact* integers where the naive integer encoding
(`format="safetensors"`, the I64 twin) costs 2× the source. The receipt
prints every time, so "smaller" is a measurement, not a promise.

![Bar chart comparing on-disk size: I64 safetensors 526 KB, F32 source 263 KB, .dqt 193 KB](assets/img/dqt-sizes.png "The same 65,792 weights in the three containers — from the run above.")

The ratio depends on your data — values that need fewer decimal places, or
repeat more, compress further — which is why it is printed every time rather
than promised. On a tiny file the fixed header dominates: the 12-value `.npy`
below converts to 536 bytes, 1116% of its 48-byte source.

Input files are detected by their magic bytes, never by extension trust:

- **safetensors** — any float dtype through the exact decimal scan; integer
  dtypes pass through at scale 0.
- **`.npy`** — NumPy v1–v3, C-order little-endian numeric dtypes; the one
  tensor is named after the file's basename. Fortran order, big-endian and
  object dtypes refuse by name; `.npz` is skipped with the unzip workaround
  named.
- **`.gguf`** — llama.cpp model files, v2 and v3: unquantized tensors
  (F32/F16/BF16/F64, I8..I64) plus the quantized types Q4_0, Q4_1, Q5_0,
  Q5_1, Q8_0 and the Q4_K/Q6_K pair — the `Q4_K_M` family. Dequantization
  matches llama.cpp's own bit for bit, and every dequantized value is an
  exact binary rational, so the decimal scan loses nothing. Other quant
  types refuse by name, with the `llama-quantize` re-quantize workaround
  spelled out.

A `.npy` converts the same way. `make_npy.py` writes a 4×3 float32 array with
the standard library alone:

```python
# make_npy.py - write embed.npy (NumPy format v1.0, little-endian float32, C order)
import struct
shape, vals = (4, 3), [0.25, -1.5, 3.125, 0.0, 2.75, -0.5, 1.0, 0.125, -2.25, 0.5, 0.75, -3.0]
hdr = "{'descr': '<f4', 'fortran_order': False, 'shape': (4, 3), }"
hdr += " " * (-(10 + len(hdr) + 1) % 64) + "\n"            # pad to 64 bytes
with open("embed.npy", "wb") as f:
    f.write(b"\x93NUMPY\x01\x00" + struct.pack("<H", len(hdr)) + hdr.encode())
    f.write(struct.pack("<%df" % len(vals), *vals))
print("wrote embed.npy")
```

`npy.mnd` converts it and reads it back in one run — `tensor::` actions run
before any `in::` is loaded, so a script can read what it just converted:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=3;

tensor::ingestion("embed.npy", "embed.dqt", quantres=0, format="dqt");
in::e = dqt("embed.dqt", "embed");

calc::lambda_flow look(e) {
  e transpose et =
} return e, et;
```

```text
$ python3 make_npy.py
wrote embed.npy
$ maned-run npy.mnd
note: ingestion scale: 10^-3 per unit (3 precision places + 0 quantres zeros), 1 file(s), 12 float value(s), max |value| 3.125000
note: ingestion wrote 'embed.dqt' (1 tensors): source 48 B, I64-safetensors equivalent 96 B, dqt 536 B
note: ingestion dqt receipt: 536 B written = 1116% of the source, 558% of the I64-safetensors equivalent; peak in-memory payload 632 B
flow 'look' outputs:
e : [4x3] = [250, -1500, 3125, 0, 2750, -500, 1000, 125, -2250, 500, 750, -3000]
et : [3x4] = [250, 0, 1000, 500, -1500, 2750, 125, 750, 3125, -500, -2250, -3000]
```

The tensor is named `embed`, after the file. `quantres=0` in the ingestion
adds no headroom, so the file's scale (`10^-3`) equals the program's
`quantres=3` and the read needs no rescale note.

Tensor names are mangled to the `.dqt` charset (`A–Z a–z 0–9 _ . + -`,
anything else becomes `_`); if two names collide after mangling, the file is
refused rather than silently merged.

## When a read is refused

Each of these stops the run before any flow executes, with exit status 1.
A damaged file — here `roundtrip.dqt` cut short at 600 of its 648 bytes —
and a tensor name the file does not hold are both E026 (`truncated_read.mnd`
and `noname.mnd` are `roundtrip_read.mnd` with the path, or the name, changed):

```text
$ head -c 600 roundtrip.dqt > truncated.dqt
$ maned-run truncated_read.mnd
error: flow 'g' skipped: in::w: E026: 'truncated.dqt': DQT_E20 - demo.x: tile offset/extent outside file
$ maned-run noname.mnd
error: flow 'g' skipped: in::w: E026: 'roundtrip.dqt' has no tensor 'demo.nope'; available: demo.t, demo.x
```

`DQT_E20` is the container's own error code, passed through verbatim. On the
write side, `dup.mnd` is `roundtrip_write.mnd` with both directives exporting
`demo.t` into `dup.dqt`:

```text
$ maned-run dup.mnd
flow 'f' outputs:
t : [4] = [150, 0, 42, 8]
error: out:: -> 'dup.dqt': E028: 'dup.dqt': two out::dqt directives write tensor 'demo.t' - a canonical .dqt holds each name once
```

The flow ran; the file was not written.

![Terminal: a truncated copy of roundtrip.dqt is refused with E026 DQT_E20 tile offset/extent outside file; reading a tensor name that does not exist is refused with E026 listing the available names demo.t and demo.x; two out::dqt directives writing demo.t are refused with E028](assets/img/screens/dqt-tensors/refusals.png "The three refusals you are most likely to meet: a damaged file, a wrong tensor name, and a name exported twice.")

## The constraints, honestly

- **Reads always verify.** There is no fast-and-unchecked mode; a damaged
  file is a refusal ([E026](guides/diagnostics.html) carries the container's
  own error code verbatim), not a quiet wrong answer.
- **Rescale limits are refusals, not approximations.** Overflow on an
  up-shift is [E027](guides/diagnostics.html) naming the value; shifts
  beyond ±18 decimal places refuse; down-shifts round half-even and are
  counted in a note. A rescaled value that fits int64 but not int32 wraps
  into the program with a note, as shown above.
- **One canonical file per path, written at end of run.** Same-path `out::`
  directives collect; same-name exports refuse with
  [E028](guides/diagnostics.html). Exports are written at the program's
  `quantres`.
- **Names are constrained** to the charset above, 1–256 bytes, and
  post-mangle collisions refuse the conversion.
- **Quantized `.gguf` coverage is the list above.** A type outside it is a
  named refusal with a workaround, never a guess.
- **`tensor::` methods are batch actions** — `maned-run` executes them
  before flows; `maned-serve` refuses them at load.

## Next

- [Packed weights](packed-weights.html) — the block-scaled *compute* format,
  and how float files cross the quantization boundary exactly once.
- [Language guide](guides/language.html) — the full `in::`/`out::` surface,
  including where `dqt(...)` sits among csv, parquet, text and image.
- [Diagnostics reference](guides/diagnostics.html) — E026, E027 and E028 in
  full.
