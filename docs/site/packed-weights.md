# Packed weights

*Requires Maned 0.2.0 or newer. `maned-run --version` tells you what you have;
[Install](install.html) covers upgrading.*

Maned is integer-only, and the weight files the ML world ships are float —
safetensors full of BF16, F16, F32. One global decimal scale cannot bridge
that gap: real models hold values spanning thirty orders of magnitude, and a
single scale that fits the largest value rounds almost everything else to
zero. **Packed weights** solve this the way quantized inference formats do:
values are grouped into blocks of 64, and *each block* carries its own decimal
exponent. A weight is stored as a small integer `q` plus its block's exponent
`s`, and its value is exactly `q · 10⁻ˢ` — still pure decimal fixed point,
still integers everywhere.

Three promises hold throughout this page:

- **Deterministic.** Packing the same shard produces the same bytes on every
  platform — the exponent fit and the rounding are pure integer arithmetic,
  with no dependence on the host's math library. (This is verified by
  byte-comparison across macOS/arm64 and Linux/x86-64 on every release gate.)
- **Lossy once, and counted.** Conversion loss can only happen at pack time,
  never during compute, and every collapsed, clamped or non-finite value is
  counted in the notes. Compute on packed weights is bit-exact everywhere.
- **Honest refusals.** Anything the format cannot represent is refused with
  the reason and the fix — never silently approximated.

## Getting weights in

Three surfaces, all coordinator-side batch actions (they run before your
flows; `maned-serve` refuses them at load). This block lists the forms side by
side; it is not one program — the complete, runnable versions follow below:

```mnd
in::w = safetensors("shard.safetensors", "tensor.name");   # one tensor, through the quantizer
tensor::profile("weights/");                               # statistics, writes nothing
tensor::ingestion("weights/", "weights_i64/", quantres=3); # whole tree -> I64 at one scale
tensor::pack("weights/", "weights_p/", bits=auto);         # -> the block-scaled compute format
```

A path ending in `/` is a folder, read recursively; a file path converts one
file. Every output on this page was produced with `maned-run` 0.4.3.

### A weight file to follow along with

Everything below runs against one small shard you can make yourself: a 2×3
F32 weight `w` and a 3-value F32 bias `b`. This script needs nothing but
Python 3 — a safetensors file is an 8-byte length, a JSON header and the raw
little-endian values:

```python
# make_weights.py - write weights/shard.safetensors: one F32 weight matrix
# "w" (2x3, the [in_features, out_features] layout) and one F32 bias "b".
# Standard library only: a safetensors file is an 8-byte little-endian
# header length, a JSON header, then the raw tensor bytes.
import json, os, struct

def write_safetensors(path, tensors):
    header, blob = {}, b""
    for name, (shape, values) in tensors.items():
        data = struct.pack("<%df" % len(values), *values)
        header[name] = {"dtype": "F32", "shape": shape,
                        "data_offsets": [len(blob), len(blob) + len(data)]}
        blob += data
    h = json.dumps(header, separators=(",", ":")).encode()
    h += b" " * (-len(h) % 8)                       # pad the header to 8 bytes
    with open(path, "wb") as f:
        f.write(struct.pack("<Q", len(h)) + h + blob)

os.makedirs("weights", exist_ok=True)
write_safetensors("weights/shard.safetensors", {
    "w": ([2, 3], [0.5, -1.25, 2.0,
                   0.75, 3.5, -0.125]),
    "b": ([3], [0.1, -0.2, 0.3]),
})
print("wrote weights/shard.safetensors")
```

```text
$ python3 make_weights.py
wrote weights/shard.safetensors
```

The weight is `W = [[0.5, -1.25, 2.0], [0.75, 3.5, -0.125]]`, stored in the
`[in_features, out_features]` layout this page expects. Any real
`.safetensors` file works the same way in the programs below; only the tensor
names change.

`tensor::profile` is where to start: it prints the ranges, the decimal places
the data actually needs, and — since the per-width preview below — what each
pack width would do to *your* values before you commit to one.

`tensor::ingestion` also takes `format="dqt"`, which writes the integer-native
[.dqt container](dqt-tensors.html) instead of the I64 safetensors twin —
typically smaller than the float source, with a printed receipt. That page
also covers `.npy` and `.gguf` inputs.

## The pack format, and choosing a width

`tensor::pack` converts every float tensor to integer payloads plus one signed
byte of decimal exponent per 64-value block (stored as a companion
`<name>.pack_scale` tensor). Four payload widths exist, and every one of them
uses an odd saturation limit so rounding ties behave identically everywhere:

| `bits=` | payload | limit | precision per block | typical use |
|---|---|---|---|---|
| `8` | I8 | ±127 | ~2 digits | maximum compression |
| `16` | I16 | ±32767 | ~4.5 digits | the default |
| `32` | I32 | ±2147483647 | ~9.3 digits | **lossless for most real weight blocks** |
| `64` | I64 | ±(10¹⁸−1) | 18 digits | exact for anything a float file can express |
| `auto` | per tensor | — | — | smallest *lossless* width per tensor, else 64 |

You do not have to guess. Profile first — `profile.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=2;

tensor::profile("weights/");
```

A script may hold only `tensor::` actions; it needs no flow. The tail of the
report is the per-width preview:

```text
  pack preview (per-64-block scales, tensor::pack semantics):
    bits=8   collapsed 0            clamped 0            max err 0.05
    bits=16  collapsed 0            clamped 0            max err 0 (lossless)
    bits=32  collapsed 0            clamped 0            max err 0 (lossless)
    bits=64  collapsed 0            clamped 0            max err 0 (lossless)
    recommended: bits=16 (lossless)  - or bits=auto to pick per tensor
```

![Terminal: python3 make_weights.py writes weights/shard.safetensors; maned-run profile.mnd prints the tensor profile: 1 file, 2 tensors, 9 F32 values, min -1.25, max 3.5, 3 decimal places for full precision, an integer preview per int width, and the pack preview with bits=8 max err 0.05 and bits=16, 32, 64 lossless, recommending bits=16](assets/img/screens/packed-weights/profile-preview.png "The whole profile of the example shard. The pack preview at the bottom is what decides the width.")

Reading it from the top: the value statistics; *decimal places for full
precision*, the fewest decimals that reproduce every value exactly (here 3,
for `-0.125`); the *integer preview*, what one global scale per int width
would do; and the *pack preview*, what the per-block format would do. For this
shard 8 bits loses up to 0.05 and 16 bits loses nothing.

The preview is not an estimate — it runs the writer's own fit and rounding
over your data, so "lossless" is a promise. `bits=auto` simply applies that
recommendation per tensor and records each tensor's width in the file, so
mixed-width shards describe themselves. And if you pick a fixed width that
loses precision, the pack notes tell you what a wider one would have bought.
Packing the example shard at `bits=8`:

```text
note: pack: 1 float tensor(s) -> I8 blocks of 64, 0 integer tensor(s) copied, max reconstruction error 0.05
note: pack wrote 'weights_p8.safetensors'
note: pack: exempt: 1 rank<2 float tensor(s) stored exact I64 (0 value(s) inexact); pack_all=1 packs them like the rest
note: pack: hint: bits=16 would be lossless for 1 of 1 packed tensor(s) (bits=8: 0); tensor::profile prints the full per-width table
```

On a real model the hint counts across every packed tensor — for example
`bits=32 would be lossless for 41 of 43 packed tensor(s) (bits=16: 12)`.

Two more things the writer does for precision without being asked:

- **Rank-0/1 float tensors are exempt.** Biases and norm weights — a
  negligible fraction of bytes, a large fraction of numerical sensitivity —
  are not block-packed at all: they are stored as exact I64 at a per-tensor
  decimal scale, and the reader restores the same reals. `pack_all=1` turns
  this off.
- **Integer tensors are copied verbatim.** They were never at risk.

A real run, with `bits=auto` on the example shard — one weight matrix and one
bias. `pack.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=2;

tensor::pack("weights/shard.safetensors", "weights_p.safetensors", bits=auto, transpose=1);
```

```text
$ maned-run pack.mnd
note: pack: 1 float tensor(s) -> auto(I16x1) blocks of 64, 0 integer tensor(s) copied, max reconstruction error 0
note: pack wrote 'weights_p.safetensors'
note: pack: exempt: 1 rank<2 float tensor(s) stored exact I64 (0 value(s) inexact); pack_all=1 packs them like the rest
```

Line by line: one float tensor (`w`) was packed, and `auto` chose I16 for it;
the bias was *exempt* — rank 1, stored as exact I64 — and none of its values
was inexact; the maximum reconstruction error over everything packed is 0.
`transpose=1` is explained in the next section; it is needed for
`packed_matmul`.

Reading a packed shard back with `in:: safetensors(...)` dequantizes through
`q · 10⁻ˢ` and your program sees the same reals whether the shard was raw,
ingested, or packed — the format is invisible to a script that does not opt
into it. One thing is not invisible: a tensor packed with `transpose=1` comes
back *as stored*, transposed. `readback.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=3;

in::w_raw    = safetensors("weights/shard.safetensors", "w");   # the float source
in::w_packed = safetensors("weights_p.safetensors", "w");       # packed, transpose=1

calc::lambda_flow same(w_raw, w_packed) {
    w_packed transpose w_back =
    w_raw w_back == equal =
} return w_raw, w_packed, equal;
```

```text
$ maned-run readback.mnd
note: safetensors 'w': packed tensor dequantized (block 64)
flow 'same' outputs:
w_raw : [2x3] = [500, -1250, 2000, 750, 3500, -125]
w_packed : [3x2] = [500, 750, -1250, 3500, 2000, -125]
equal : [2x3] = [1, 1, 1, 1, 1, 1]
```

The same six reals at `quantres=3` (500 is 0.500), with `w_packed` in the
`[3x2]` W^T layout; transposed back, every entry is equal. Comparing the two
directly fails with `== operands have incompatible shapes`.

## Multiplying without dequantizing

The point of the format is that the matmul kernel consumes it directly. Pack
with `transpose=1` (the kernel wants the weight stored as W^T so it walks
contiguous memory) — `pack.mnd` above did — load it with `packed()`, and
multiply. `proj.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=2;

in::w = packed("weights_p.safetensors", "w");   # loaded packed - never dequantized
in::x = [[100, 200]];                            # [1.00, 2.00] at quantres 2

calc::lambda_flow proj(x, w) {
    x pack_rows xp =
    xp w packed_matmul y =
} return y;
```

```text
$ maned-run proj.mnd
note: packed 'w': 3x2 I16 descriptor (19 slots), W^T
flow 'proj' outputs:
y : [1x3] = [200, 575, 175]
```

The note describes what `packed()` loaded: the stored W^T is 3×2, its payload
is I16, and the whole descriptor — header, block exponents and payload — is
19 int32 slots. `pack_rows` packs the activation `x` the same way, so this
multiply is packed × packed.

![Terminal: maned-run pack.mnd prints the three pack notes, auto(I16x1), wrote weights_p.safetensors, one exempt rank-1 tensor; cat proj.mnd shows the flow with pack_rows and packed_matmul; maned-run proj.mnd prints the packed descriptor note and y [1x3] = [200, 575, 175]](assets/img/screens/packed-weights/pack-and-multiply.png "Pack once, then multiply against the packed weight: [2.00, 5.75, 1.75], exactly.")

That is `y = x · W` for `W = [[0.5, -1.25, 2.0], [0.75, 3.5, -0.125]]` —
`[2.00, 5.75, 1.75]` at quantres 2, exactly the real-arithmetic answer,
computed without ever materializing a float. A weight costs one or two bytes
end to end; your program's `quantres` cancels out of the algebra, so the
result lands at your scale with no conversion step.

Orientation matters: pack expects the weight in the mathematical `y = x · W`
layout — `[in_features, out_features]` — and `transpose=1` stores W^T from
it. (A file in the `[out, in]` layer convention is the transpose of this;
row *n* of the stored W^T must be column *n* of W.)

Why the answer is bit-identical on every machine and any loop order: the
kernel rescales **per block partial** — each 64-term integer dot product is
divided by its block's `10ˢ`, rounding half to even, *before* accumulation.
Integer addition is associative, division is pinned to one rule, so there is
nothing left to vary.

## Packing activations too

`pack_rows` applies the same treatment to a tensor your flow computed —
activations, which are already integers at your `quantres`. Its fit *is* the
kernel's own rescale rule, so it involves no float arithmetic at all. Two
reasons to use it:

- **The size guard disappears.** `packed_matmul` with a raw integer left
  operand must bound the activation magnitude (a huge activation times a
  block of weights can overflow the accumulator, and this kernel divides, so
  overflow would not be the documented wrap — it would just be wrong; the
  kernel refuses instead). With *both* sides packed, 8/16-bit payloads make
  the partial small by construction, and no bound exists on that path at all.
- **Pack once, use three times.** In a transformer the same activation feeds
  the Q, K and V projections. A packed activation is a value like any other —
  reuse it.

When both sides are packed, each block pair rescales by the *sum* of its two
exponents in a single half-even rounding (never two chained divisions, which
would round twice and drift by one).

## The constraints, honestly

- **One packed operand on the wire.** `packed_matmul` with a *plain*
  activation routes to a worker: the descriptor travels as one ordinary
  rank-1 int32 tensor. `pack_rows`, and so the packed × packed path, is
  local only, and a routed flow using it is refused before dispatch, naming
  the fix. Both cases are run against the Bark VM below the list; without
  `pack_rows` the raw-activation limits further down apply.
- **Blocks are 64 values** along the last dimension and never cross rows.
  Block exponents live in `[-18, +18]` — a block whose largest value needs
  more than 18 decimal places of shift quantizes to zero, and the collapse
  is counted.
- **Packing is lossy once.** The notes carry the exact accounting: collapsed,
  clamped, non-finite counts and the maximum reconstruction error — itself
  tracked in exact integers, so even the note is platform-fixed.
- **What gets quantized is the value's shortest decimal form** — pack `12.7`
  and the format faithfully stores 12.7, not the float artifact
  12.6875-and-change the file encoded it as. This is deliberate: it is the
  same decimal contract the rest of the language keeps.
- **`transpose=1` needs the tensor's bytes in memory** and refuses above
  4 GiB per tensor, with the message naming the fix.
- **Raw-activation limits** (only when the left operand is *not* packed):
  at 16-bit payloads `|x|` may not exceed ~4.4·10¹²; at 8-bit, ~1.1·10¹⁵;
  at 64-bit, ~2.6·10¹⁸. At 32-bit payloads no bound is needed, and with
  `pack_rows` none exists at any width.
- **`tensor::` methods are batch actions** — `maned-run` executes them before
  flows; `maned-serve` refuses them at load. Packed and safetensors inputs
  read from their declared paths and cannot be overridden per request.
- Little-endian hosts only (the payload rides byte lanes by design).

Routing both forms to the Bark VM. `proj_vm.mnd` is `proj.mnd` with
`device::vm { host = "local"; }` and `@device(vm)` on the flow:

```text
$ maned-run proj_vm.mnd
note: packed 'w': 3x2 I16 descriptor (19 slots), W^T
error: flow 'proj': IR serialization failed: 'pack_rows' packs ACTIVATIONS, and a packed x carries its own header and block-exponent planes that the wire's packed_matmul (one packed operand, lang_089) has nowhere to put - so packed x packed runs LOCALLY ONLY; drop @device for this flow, or feed packed_matmul a plain activation tensor (packed x on the wire is the follow-on lang_100)
$ maned-run proj_raw.mnd --verify
note: packed 'w': 3x2 I16 descriptor (19 slots), W^T
flow 'proj' outputs:
y : [1x3] = [200, 575, 175]
verify: PASS (compared local interpreter vs routed targets)
```

The routable projection, `proj_raw.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=2;

device::vm { host = "local"; }    # the Bark VM: a real worker executor, no network

in::w = packed("weights_p.safetensors", "w");
in::x = [[100, 200]];

calc::lambda_flow proj(x, w) @device(vm) {
    x w packed_matmul y =          # a plain activation times the packed weight
} return y;
```

![Terminal: maned-run proj_vm.mnd is refused because pack_rows output cannot travel on the wire, packed x packed runs locally only; maned-run proj_raw.mnd --verify routes a plain activation times the packed weight to the Bark VM and prints y [1x3] = [200, 575, 175] and verify: PASS](assets/img/screens/packed-weights/routed.png "Routing packed_matmul: packed x packed is refused before dispatch, a plain activation times a packed weight routes and verifies.")

`--verify` runs the flow on the worker and on the local interpreter and
compares the outputs exactly. Replace `host = "local"` with a worker's
address to send the same job to a Bark machine; its firmware has to be recent
enough to carry the packed opcode (`0x44`).

## Next

- [.dqt tensor files](dqt-tensors.html) — the integer-native container:
  exporting results, verified reads, and converting whole model trees
  (safetensors, `.npy`, `.gguf`) with a compression receipt.
- [Linear algebra](linear-algebra.html) — the scale arithmetic these formats
  plug into, and the matmul idioms.
- [Language guide](guides/language.html) — the full operation table,
  including where `packed_matmul` and `pack_rows` sit.
- [How Maned runs your program](under-the-hood.html) — why bit-exactness is
  the load-bearing property everywhere, not just here.
