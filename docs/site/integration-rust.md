# Rust — the maned crate

*The step-by-step guide to running `.mnd` scripts from Rust, in-process.
The crates are [`maned`](https://crates.io/crates/maned) and
[`maned-sys`](https://crates.io/crates/maned-sys) on crates.io, with API
docs on [docs.rs](https://docs.rs/maned); the wrapper source lives at
[github.com/FabianoDicheti/maned-rs](https://github.com/FabianoDicheti/maned-rs).
For the contract all three bindings share, start at the
[Integration overview](bindings.html).*

## 1. Install the engine library first

Unlike the Python wheel and the Kotlin classifier jar, the Rust crate does
not bundle the engine — it **links** `libmaned_c` at build time, the way a
-sys crate should. The library ships as `maned-capi-0.4.3-<target>.tar.gz`
on the [releases page](https://github.com/FabianoDicheti/maned/releases),
where `<target>` is `universal-apple-darwin` (macOS),
`x86_64-unknown-linux-gnu` or `aarch64-unknown-linux-gnu`. On a Mac,
from the directory that will hold your project:

```sh
curl -fsSLO https://github.com/FabianoDicheti/maned/releases/download/v0.4.3/maned-capi-0.4.3-universal-apple-darwin.tar.gz
curl -fsSLO https://github.com/FabianoDicheti/maned/releases/download/v0.4.3/SHA256SUMS
shasum -a 256 -c SHA256SUMS --ignore-missing    # Linux: sha256sum -c SHA256SUMS --ignore-missing
tar -xzf maned-capi-0.4.3-universal-apple-darwin.tar.gz

export MANED_LIB_DIR="$PWD/maned-capi-0.4.3-universal-apple-darwin/lib"
export MANED_INCLUDE_DIR="$PWD/maned-capi-0.4.3-universal-apple-darwin/include"
```

On Linux, swap `universal-apple-darwin` for your target in every line. The
tarball holds `lib/libmaned_c.dylib` (`.so` on Linux), `include/maned_c.h`
and a `maned_c.pc` for pkg-config. Keep the two `export` lines in the shell
you build from — or in your shell profile — because every `cargo` command
below reads them.

![A terminal: curl downloading maned-capi-0.4.3-universal-apple-darwin.tar.gz and SHA256SUMS from the v0.4.3 release, shasum -a 256 -c reporting the tarball OK, tar -xzf, ls showing include/maned_c.h and lib/libmaned_c.dylib, then the two export lines for MANED_LIB_DIR and MANED_INCLUDE_DIR](assets/img/screens/integration-rust/engine-library.png "Fetching, verifying and unpacking the engine library on macOS.")

`maned-sys`'s build script resolves the library through `MANED_LIB_DIR` →
`pkg-config` → the standard prefixes (`/usr/local/lib`,
`/opt/homebrew/lib`, `~/.local/lib`), and when it cannot, it refuses with
**every searched path named** — no silent miss.

This page was run end to end with `maned` 0.4.1 from crates.io, the 0.4.3
engine library and Rust 1.87 on macOS. The crate needs Rust 1.77 or newer;
`cargo new` on Rust 1.85 or newer writes `edition = "2024"`, which is what
the files below assume.

Only section 7 (routing to a Bark worker) needs anything else: the
[maned toolchain](install.html), which puts `bark-vm` on your `PATH`.

## 2. A project, from zero

```sh
cargo new scoring && cd scoring
cargo add maned serde_json
```

Every file on this page goes in this project, and every `cargo` command
runs from its top directory. When you are done it holds:

```text
scoring/
├── Cargo.toml   build.rs
├── scoring.mnd   pipeline.mnd   decimal.mnd   routed.mnd   data.csv
└── src/
    ├── main.rs        section 3
    └── bin/
        ├── errors.rs      section 4
        ├── files.rs       section 5
        ├── decimals.rs    section 6
        └── routed.rs      section 7
```

The crate links the library, but the program also has to *find* it when it
starts. On macOS the library's install name is `@rpath/libmaned_c.dylib`,
and the rpath that `maned-sys` sets up does not reach your binary: link
search paths propagate through the dependency graph, rpath link arguments
do not. Without help, `cargo run` builds and then dies at startup with
`dyld[…]: Library not loaded: @rpath/libmaned_c.dylib`. Your own crate's
`build.rs` fixes it — save this as `build.rs`, next to `Cargo.toml`:

```rust
// Embed the engine library's directory in this binary's rpath, so it
// starts without DYLD_LIBRARY_PATH / LD_LIBRARY_PATH.
fn main() {
    println!("cargo:rerun-if-env-changed=MANED_LIB_DIR");
    if let Ok(dir) = std::env::var("MANED_LIB_DIR") {
        println!("cargo:rustc-link-arg=-Wl,-rpath,{dir}");
    }
}
```

Save the script every page in this section shares as `scoring.mnd`, in the
project directory:

```mnd
mnd::quantmax=30000;
mnd::quantmin=-30000;
mnd::quantres=0;

in::w = [[1,2],[0,1]];

calc::lambda_flow scoring(x, w) {
    w x matmul y =
} return y;

out::y = csv("y.csv");
```

## 3. First run

`src/main.rs`:

```rust
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut script = maned::load("scoring.mnd")?;
    let result = script.run(&serde_json::json!({"x": [[2, 0], [0, 2]]}))?;
    let y = result.tensor("y")?;
    println!("y = shape {:?}, data {:?}", y.shape, y.data);
    println!("engine {}", maned::version());
    Ok(())
}
```

With `MANED_LIB_DIR` and `MANED_INCLUDE_DIR` exported as in section 1:

```text
$ cargo run -q
y = shape [2, 2], data [2, 4, 0, 2]
engine 0.4.3
```

`engine` is the version of the `libmaned_c` the binary loaded — the
tarball's, not the crate's.

![A terminal: cargo new scoring, cd scoring, cargo add maned serde_json adding maned v0.4.1 and serde_json, then cargo run compiling the dependencies, maned v0.4.1, maned-sys v0.4.1 and scoring, and printing y = shape 2, 2, data 2, 4, 0, 2 and engine 0.4.3](assets/img/screens/integration-rust/first-run.png "A real run of sections 2 and 3: the crate from crates.io, linked against the 0.4.3 engine library.")

`load` parses and validates the script once; `run` sends one payload
through it and returns the same document `maned-serve`'s HTTP API would,
byte for byte. `result.tensor(name)` hands back exact `i64` data with its
shape.

## 4. Payloads and errors

The payload is `serde_json` JSON: one key per `in::` you want to override,
tensors as nested arrays of integers. Inputs you omit keep their script
defaults — `w` above. A key that names no input is refused with the
message the HTTP API answers 400 — never silently ignored. Failures come
back as a typed `maned::Error` — `Load`, `Input`, `Route`, `Runtime` and
so on — carrying the status and the engine's own message, so `?`
propagates them like any other Rust error.

From here on each program is its own binary under `src/bin/`, so
`src/main.rs` stays the section 3 program. Save as `src/bin/errors.rs`:

```rust
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut script = maned::load("scoring.mnd")?;
    let payload = serde_json::json!({"x": [[2, 0], [0, 2]], "nope": 7});
    match script.run(&payload) {
        Err(e @ maned::Error::Input { .. }) => println!("refused, status {:?}: {e}", e.status()),
        Err(e) => return Err(e.into()),
        Ok(_) => println!("unexpected: the payload was accepted"),
    }
    Ok(())
}
```

```text
$ cargo run -q --bin errors
refused, status Some(400): input error (400): 'nope' names no request input
```

With more than one binary in the package, a bare `cargo run` asks which
one to run; the `default-run` line in section 6's `Cargo.toml` keeps it
pointed at `scoring`.

## 5. File routes: bytes in, file bytes back

A file-sourced input — `in::data = csv("data.csv")` — can be overridden by
name with raw bytes, and every `out::` comes back as the bytes of its
output file. Save as `pipeline.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=2;

in::data  = csv("data.csv");
in::scale = 100;

calc::lambda_flow gram(data, scale) {
    data transpose dT =
    dT data matmul raw =
    raw scale div g =
} return g;

out::g = csv("gram.csv");
```

The script reads `data.csv` when it loads, so the file has to exist even
though the program below sends its own bytes. Save as `data.csv`:

```text
1.5,2.0
0.5,1.0
2.5,0.0
```

`src/bin/files.rs`:

```rust
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut script = maned::load("pipeline.mnd")?;
    let csv_bytes = std::fs::read("data.csv")?;

    let out = script.run_files(&[("data", csv_bytes)])?;
    println!("outputs: {:?}", out.keys().collect::<Vec<_>>());
    print!("{}", String::from_utf8_lossy(&out["g"]));
    Ok(())
}
```

```text
$ cargo run -q --bin files
outputs: ["g"]
8.75,3.50
3.50,5.00
```

`g` is `dataᵀ·data` at two decimals: `1.5² + 0.5² + 2.5² = 8.75`.

One caution that saves an afternoon: a script's *own* `csv("data.csv")`
sources resolve against the **process working directory** — run from the
script's directory (or `std::env::set_current_dir` first), or use absolute
paths inside the `.mnd`.

## 6. Exact decimals, with async

![A maned wolf with a crab](assets/img/wolf-rust.png)

At `quantres > 0` the integers carry a decimal scale (`1999` means
`19.99`), and `result.decimal(name)` hands back the decoded decimal **as a
string** — never a float. A non-routed script promotes to a
`SharedScript` that answers from many threads without a lock, and the
`tokio` feature adds `run_async` on the blocking pool:

```sh
cargo add maned --features tokio
cargo add tokio --features macros,rt-multi-thread
```

After those two commands, and with the `default-run` line added by hand,
the complete `Cargo.toml` is:

```toml
[package]
name = "scoring"
version = "0.1.0"
edition = "2024"
default-run = "scoring"

[dependencies]
maned = { version = "0.4.1", features = ["tokio"] }
serde_json = "1"
tokio = { version = "1", features = ["macros", "rt-multi-thread"] }
```

(`cargo add` writes the exact versions it resolved, such as
`serde_json = "1.0.154"`; either form works.) Save as `decimal.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=2;

in::prices = [1999, 2550, 999];
in::three  = 3;

calc::lambda_flow avg(prices, three) {
    prices tensor_sum total =
    total three div mean =
} return total, mean;

out::total = csv("total.csv");
out::mean  = csv("mean.csv");
```

`src/bin/decimals.rs`:

```rust
use std::sync::Arc;

#[tokio::main(flavor = "multi_thread")]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let shared = Arc::new(maned::load("decimal.mnd")?.into_shared().expect("non-routed"));

    let result = Arc::clone(&shared).run_async(serde_json::json!({})).await?;
    println!(
        "total = {}  mean = {}",
        result.decimal("total")?,
        result.decimal("mean")?
    );

    let reference = result.body().to_vec();
    let mut tasks = Vec::new();
    for _ in 0..4 {
        let s = Arc::clone(&shared);
        tasks.push(tokio::spawn(s.run_async(serde_json::json!({}))));
    }
    let mut identical = true;
    for t in tasks {
        identical &= t.await??.body() == reference.as_slice();
    }
    println!("4 concurrent runs, byte-identical: {identical}");
    Ok(())
}
```

```text
$ cargo run -q --bin decimals
total = [55.48]  mean = [18.49]
4 concurrent runs, byte-identical: true
```

The four concurrent responses being byte-identical is not luck — it is the
language's determinism contract, and the crate's test suite asserts it.

## 7. Routing to a Bark worker

A script with a `device::` block dispatches its `@device` flows from
inside your process — to a [Bark machine](bark-machines.html) on your
network, or with `host = "local"` to the bundled local VM (the worker's
real compute core, spawned as a child process). The local case needs the
[maned toolchain](install.html) installed, which puts `bark-vm` on your
`PATH`. Save as `routed.mnd`:

```mnd
mnd::quantmax=30000;
mnd::quantmin=-30000;
mnd::quantres=0;

in::a = [[1,2],[3,4]];
in::b = [[5,6],[7,8]];

device::vm1 { host = "local"; }

calc::lambda_flow mm(a, b) @device(vm1) {
    a b matmul r =
} return r;

out::r = csv("r.csv");
```

`src/bin/routed.rs`:

```rust
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut script = maned::load("routed.mnd")?;
    let result = script.run(&serde_json::json!({}))?;
    let r = result.tensor("r")?;
    println!("r = shape {:?}, data {:?}", r.shape, r.data);
    Ok(())
}
```

```text
$ cargo run -q --bin routed
r = shape [2, 2], data [19, 22, 43, 50]
```

Swap `host = "local"` for a worker's address and nothing else changes —
same code, same integers back.

![A terminal running the four later binaries: cargo run -q --bin errors prints refused, status Some(400) and the input error; --bin files prints outputs "g" and the rows 8.75,3.50 and 3.50,5.00; --bin decimals prints total = 55.48 mean = 18.49 and 4 concurrent runs, byte-identical: true; --bin routed prints r = shape 2, 2, data 19, 22, 43, 50](assets/img/screens/integration-rust/examples.png "Sections 4 to 7, one binary each. The last one went through the local Bark VM.")

## 8. The API at a glance

| Call | What it does |
|---|---|
| `maned::load(path)` | parse + validate once → a `Script` |
| `script.run(&json)` | one JSON payload through → `Result` |
| `script.run_files(&[(name, bytes)])` | multipart twin: bytes in, map of bytes back |
| `result.tensor(name)` | exact `i64` data with its shape |
| `result.decimal(name)` | the decoded decimal, as a string |
| `script.into_shared()` | non-routed scripts → lock-free `SharedScript` |
| `shared.run_async(json)` | the `tokio`-feature async variant |
| `maned::version()` | the linked engine's version |

## 9. If something refuses to run

- **`failed to run custom build command for maned-sys`, with
  `libmaned_c was not found, so maned-sys cannot link`** — `MANED_LIB_DIR`
  is not set in this shell. Export it (and `MANED_INCLUDE_DIR`) as in
  section 1. The message lists every path it tried. Its suggested `curl`
  line points at `github.com/maned-lang/maned` and at an
  `aarch64-apple-darwin` asset, neither of which exists; use the URLs in
  section 1.
- **The binary builds, then dies at startup with
  `dyld[…]: Library not loaded: @rpath/libmaned_c.dylib`** — the binary has no
  rpath to the library. Add the `build.rs` from section 2 and build again
  with `MANED_LIB_DIR` set.
- **A `csv(...)` source is "not found"** — see the working-directory
  caution in section 5.
- **`cannot spawn the Bark VM ('bark-vm')`** — the routed example needs
  the [toolchain install](install.html), which provides `bark-vm` on
  `PATH`.

Runnable copies of the programs on this page ship in the repo —
`cargo run --example scoring`, `--example files`,
`--example decimals_tokio --features tokio`, `--example routed` — in
[maned-rs/maned/examples](https://github.com/FabianoDicheti/maned-rs/tree/master/maned/examples).

## Next

- [Integration overview](bindings.html) — the contract shared with Python
  and Kotlin, and the platform matrix.
- [Language guide](guides/language.html) — the `.mnd` you are calling.
- [Remote workers](guides/remote-workers.html) — the routing these scripts
  inherit.
