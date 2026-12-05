# Classify wines with Maned's ML built-ins

*A tutorial in one notebook: take the classic UCI Wine dataset, train four classifiers
with `calc::ml::` built-ins, and look at what Maned guarantees along the way:
integer-only arithmetic, bit-identical results across threads and workers, and
refusals with the exact arithmetic before anything can overflow. Everything runs
locally, in Jupyter, inside a Python virtual environment. Every output shown here was
produced by running the code on this page with Maned 0.4.3 on Linux x86\_64.*

## What you build

|Part|What it does|
|-|-|
|Data step (Python)|loads UCI Wine from scikit-learn, splits it, writes headerless CSVs, and computes a float reference with scikit-learn|
|`wine\\\_classify.mnd`|three-class classification with `decision\\\_tree` (a depth sweep), `knn` and `naive\\\_bayes`|
|`wine\\\_routed.mnd`|"is it cultivar 0?" with `logistic\\\_regression`, trained on a Bark worker with `@device`, a learning-rate sweep and `--verify`|
|Plots (Python)|read only what `maned-run` printed and draw the results: accuracy, the learned tree, the confusion matrix, the tree's cuts, and the logistic training|

The results you will get:

|Model|Maned (integers)|scikit-learn (float)|
|-|-|-|
|Decision tree, depth 4|**98.1 %**|96.3 %|
|kNN, k = 5|94.4 %|94.4 %|
|Naive Bayes|100 %|100 %|
|Logistic regression, cultivar 0 vs rest|100 %, `verify: PASS`|100 %|

## The dataset

[UCI Wine](https://archive.ics.uci.edu/dataset/109/wine) ships with scikit-learn as
`load\\\_wine()`: 178 wines grown in the same region of Italy, from **3 cultivars** (grape
varieties, labelled 0, 1 and 2), with **13 chemical measurements** each: alcohol, malic
acid, ash, alcalinity of ash, magnesium, total phenols, flavanoids, nonflavanoid phenols,
proanthocyanins, color intensity, hue, OD280/OD315 and proline. The task is to tell the
cultivar from the chemistry.

## What you need

|Your system|What to do|
|-|-|
|**Windows 10 (2004 or later) or 11**|Maned ships for macOS and Linux only, so you run everything inside **WSL** (step 1)|
|**Linux** (x86-64 or ARM64)|skip to step 2|
|**macOS** (Apple Silicon or Intel)|skip to step 2|

You also need Python 3.10 or newer and about 500 MB of disk for the Python packages.

\---

## 1\. Windows only: set up WSL

WSL (Windows Subsystem for Linux) runs a real Linux system inside Windows. Maned runs
there exactly as on Linux.

1. Open **PowerShell as Administrator** (right-click the Start button → *Terminal (Admin)* or
*Windows PowerShell (Admin)*) and run:

```powershell
   wsl --install
   ```

This installs WSL 2 with Ubuntu.

2. **Restart** Windows when asked.
3. Ubuntu opens by itself after the restart (if it doesn't, open **Ubuntu** from the
Start menu). Choose a Linux user name and password. This is the password `sudo`
will ask for later.
4. Update the package list:

```sh
   sudo apt update \\\&\\\& sudo apt upgrade -y
   ```

From here on, **every command runs in the Ubuntu terminal**, not in PowerShell.

> \\\*\\\*Work in your Linux home, not on `C:`.\\\*\\\* Create the project under `\\\~` (for example
> `\\\~/maned-wine`). Paths like `/mnt/c/Users/...` work but are much slower. To see the
> project folder in Windows Explorer, run `explorer.exe .` from inside it.

## 2\. Install Maned

```sh
curl -fsSL https://fabianodicheti.github.io/maned/install.sh | sh
```

The installer downloads the build for your machine, checks its SHA-256, and installs
`maned-run`, `maned-serve`, `maned-lint`, `bark-vm` and `maned-bark-here`. It never uses
`sudo` and never edits your shell configuration. On macOS you can use Homebrew instead:
`brew install fabianodicheti/maned/maned`.

Check it:

```sh
maned-run --version
```

```
maned-run 0.4.3
build: 734ec0b (x86\\\_64-unknown-linux-gnu)
```

**`maned-run: command not found`?** The installer chose `\\\~/.local/bin` because it could
not write to `/usr/local/bin`. Add that folder to your PATH and open a new terminal:

```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> \\\~/.bashrc    # zsh (macOS default): \\\~/.zshrc
source \\\~/.bashrc
```

This tutorial needs **Maned 0.4.3 or newer**.

## 3\. Create the Python environment

The Python side prepares the data and draws the plots. It lives in a virtual
environment (venv) inside the project folder, so nothing is installed system-wide.

**Ubuntu / Debian / WSL:** install the venv module first.

```sh
sudo apt install -y python3-venv python3-pip
```

**macOS:** `python3` comes with the Xcode Command Line Tools (`xcode-select --install`)
or Homebrew (`brew install python`).

Then, on every system:

```sh
mkdir -p \\\~/maned-wine \\\&\\\& cd \\\~/maned-wine
python3 -m venv .venv
source .venv/bin/activate          # the prompt now starts with (.venv)
pip install --upgrade pip
pip install jupyterlab numpy scikit-learn matplotlib
```

Start Jupyter **from this same terminal**, so the notebook sees both the venv and the
PATH where Maned lives:

```sh
jupyter lab
```

On **WSL**, the browser may not open by itself. Run `jupyter lab --no-browser`
instead and paste the `http://localhost:8888/lab?token=...` address it prints into your
Windows browser.

In JupyterLab, create a notebook (**File → New → Notebook**, kernel *Python 3*) and save
it as `wine.ipynb`. Each step below is one cell: paste it and run it with
**Shift + Enter**. Lines starting with `!` run in the shell, and `%%writefile` saves a
cell as a file.

Check that the notebook sees Maned:

```python
!maned-run --version
```

If this prints *command not found* while it works in the terminal, see
[Troubleshooting](#troubleshooting).

Next time, you only need:

```sh
cd \\\~/maned-wine \\\&\\\& source .venv/bin/activate \\\&\\\& jupyter lab
```

## 4\. Prepare the data

Maned's `csv()` reads **headerless** numeric CSVs and converts every value by the
program's own quantization (with `quantres = 3`, `13.75` is read as `13750`). This cell
writes four pairs of files:

|Files|Contents|Read by|
|-|-|-|
|`wine\\\_X\\\_train.csv`, `wine\\\_X\\\_test.csv`|the 13 raw features|`wine\\\_classify.mnd`|
|`wine\\\_y\\\_train.csv`, `wine\\\_y\\\_test.csv`|the cultivar: 0, 1 or 2|`wine\\\_classify.mnd`|
|`wine\\\_Xz\\\_train.csv`, `wine\\\_Xz\\\_test.csv`|standardized features (z-scores)|`wine\\\_routed.mnd`|
|`wine\\\_ybin\\\_train.csv`, `wine\\\_ybin\\\_test.csv`|1 for cultivar 0, else 0|`wine\\\_routed.mnd`|

Two details matter:

* The split is **stratified 70/30** (`random\\\_state=42`): 124 wines to train, 54 to test,
with the same share of each cultivar on both sides.
* The z-scores use the mean and standard deviation of the **training split only**, so no
information from the test wines leaks into the preparation.

The cell also trains the same algorithms in scikit-learn, in floating point. Those
numbers are the yardstick for Maned's results.

```python
import numpy as np
from sklearn.datasets import load\\\_wine
from sklearn.model\\\_selection import train\\\_test\\\_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive\\\_bayes import GaussianNB
from sklearn.linear\\\_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make\\\_pipeline

X, y = load\\\_wine(return\\\_X\\\_y=True)
Xtr, Xte, ytr, yte = train\\\_test\\\_split(X, y, test\\\_size=0.3, stratify=y, random\\\_state=42)

def save(name, arr):
    """Headerless CSV: Maned's csv() reads numbers only."""
    arr = np.asarray(arr)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    np.savetxt(name, arr, delimiter=",", fmt="%.3f")

mu, sd = Xtr.mean(0), Xtr.std(0)            # statistics from the TRAIN split only
save("wine\\\_X\\\_train.csv", Xtr);              save("wine\\\_X\\\_test.csv", Xte)
save("wine\\\_Xz\\\_train.csv", (Xtr - mu) / sd); save("wine\\\_Xz\\\_test.csv", (Xte - mu) / sd)
save("wine\\\_y\\\_train.csv", ytr);              save("wine\\\_y\\\_test.csv", yte)
save("wine\\\_ybin\\\_train.csv", (ytr == 0).astype(int))
save("wine\\\_ybin\\\_test.csv", (yte == 0).astype(int))

print(f"train {Xtr.shape} | test {Xte.shape}")
print(f"largest raw feature: {np.abs(X).max():.0f} (proline) | largest |z|: {np.abs((Xtr - mu) / sd).max():.2f}\\\\n")

print("scikit-learn reference (float):")
ref = {
    "decision\\\_tree (max\\\_depth=4)": DecisionTreeClassifier(max\\\_depth=4, random\\\_state=0),
    "knn (k=5, standardized)":     make\\\_pipeline(StandardScaler(), KNeighborsClassifier(5)),
    "naive\\\_bayes":                 GaussianNB(),
}
for name, m in ref.items():
    m.fit(Xtr, ytr)
    print(f"  {name:30s} {(m.predict(Xte) == yte).mean():.1%}")
lr = make\\\_pipeline(StandardScaler(), LogisticRegression()).fit(Xtr, ytr == 0)
print(f"  {'logistic, cultivar 0 vs rest':30s} {(lr.predict(Xte) == (yte == 0)).mean():.1%}")
```

```
train (124, 13) | test (54, 13)
largest raw feature: 1680 (proline) | largest |z|: 4.08

scikit-learn reference (float):
  decision\\\_tree (max\\\_depth=4)    96.3%
  knn (k=5, standardized)        94.4%
  naive\\\_bayes                    100.0%
  logistic, cultivar 0 vs rest   100.0%
```

Keep the two numbers on the second line in mind. Proline reaches 1680, while after
standardization no value goes past 4.08 standard deviations. That difference decides
the quantization contract of the second program (step 6).

## 5\. Program 1: three-class classification

```python
%%writefile wine\\\_classify.mnd
# ============================================================================
# wine\\\_classify.mnd - three-class wine classification with calc::ml:: built-ins
#
# UCI Wine: 178 wines from 3 cultivars, 13 chemical measurements each.
# Stratified 70/30 split: 124 wines to train, 54 to test.
#
# Three multiclass built-ins, all Tier B (trained by the native ml\\\_fit
# kernel, on the coordinator only):
#   - decision\\\_tree  (with a depth sweep)
#   - knn
#   - naive\\\_bayes
#
# RUN:  maned-run wine\\\_classify.mnd
#       maned-run wine\\\_classify.mnd --threads 1   (must print exactly the same)
# ============================================================================

# --- Quantization contract ---------------------------------------------------
# quantres=3: every number is the real value x 1000, so 13.75 becomes 13750.
# quantmax/quantmin are in REAL units. The largest feature is proline (up to
# 1680), so the range must cover at least that; +-2 000 000 leaves room.
# Labels go through the quantizer too: class 0/1/2 becomes 0/1000/2000.
# decision\\\_tree, knn and naive\\\_bayes return labels exactly as they received
# them, so comparing predictions with yt stays on the same scale.
mnd::quantmax = 2000000;
mnd::quantmin = -2000000;
mnd::quantres = 3;

# --- Data --------------------------------------------------------------------
in::X  = csv("wine\\\_X\\\_train.csv");   # \\\[124, 13]
in::y  = csv("wine\\\_y\\\_train.csv");   # \\\[124, 1]
in::Xt = csv("wine\\\_X\\\_test.csv");    # \\\[54, 13]
in::yt = csv("wine\\\_y\\\_test.csv");    # \\\[54, 1]

# --- 1) Decision tree (CART) -------------------------------------------------
# A list as a hyperparameter is a SWEEP: one tree per value, one definition.
# The tree compares raw feature values, so it needs no standardization.
calc::ml::decision\\\_tree fit\\\_tree(X, y) {
    max\\\_depth: \\\[2, 4, 6],
    min\\\_samples: 2
} return tree2, tree4, tree6;

# --- 2) k nearest neighbours -------------------------------------------------
# Tier B defaults to standardize: false. For a Euclidean distance that is
# wrong here: proline (hundreds) would outweigh every other feature.
calc::ml::knn fit\\\_knn(X, y) {
    k: 5,
    standardize: true
} return knn5;

# --- 3) Gaussian naive Bayes -------------------------------------------------
# Standardized so the per-feature variances share one order of magnitude.
calc::ml::naive\\\_bayes fit\\\_nb(X, y) {
    standardize: true
} return nb;

# --- Evaluation on the test set ----------------------------------------------
# pred yt ==            -> 1 where the prediction is right, 0 where wrong
# 1000 mul tensor\\\_mean  -> accuracy in per mille (963 = 96.3 %)
# These flows do not depend on each other, so the runtime runs them in parallel.

calc::lambda\\\_flow score\\\_tree(tree2, tree4, tree6, Xt, yt) {
    tree2 Xt ml\\\_predict p2 =
    p2 yt == ok2 =
    ok2 1000 mul tensor\\\_mean acc\\\_tree2 =

    tree4 Xt ml\\\_predict pred\\\_tree =
    pred\\\_tree yt == ok4 =
    ok4 1000 mul tensor\\\_mean acc\\\_tree4 =

    tree6 Xt ml\\\_predict p6 =
    p6 yt == ok6 =
    ok6 1000 mul tensor\\\_mean acc\\\_tree6 =
} return acc\\\_tree2, acc\\\_tree4, acc\\\_tree6, pred\\\_tree;

calc::lambda\\\_flow score\\\_knn(knn5, Xt, yt) {
    knn5 Xt ml\\\_predict pred\\\_knn =
    pred\\\_knn yt == ok =
    ok 1000 mul tensor\\\_mean acc\\\_knn =
} return acc\\\_knn;

calc::lambda\\\_flow score\\\_nb(nb, Xt, yt) {
    nb Xt ml\\\_predict pred\\\_nb =
    pred\\\_nb yt == ok =
    ok 1000 mul tensor\\\_mean acc\\\_nb =
} return acc\\\_nb;

# --- Outputs -----------------------------------------------------------------
out::tree4     = model("wine\\\_tree.mnm");   # persisted model (int64 + checksum)
out::pred\\\_tree = csv("pred\\\_tree.csv");     # decoded back: 0.000 / 1.000 / 2.000
```

How to read it:

* **The quantization contract** is the first three lines. Maned has no floating point:
`quantres = 3` stores three decimals, so every number is its real value × 1000.
`quantmax` and `quantmin` are the range, in **real units**. Labels are quantized too,
so classes 0/1/2 arrive as 0/1000/2000; these three algorithms return labels exactly
as they received them, so predictions compare directly with `yt`.
* **`calc::ml::<algorithm> name(X, y) { ... } return ...;`** is a built-in. The braces
hold hyperparameters, not code: the compiler generates the training program.
* **`max\\\_depth: \\\[2, 4, 6]`** is a **sweep**. A list trains one independent model per
value, from one definition, and returns one model per value (`tree2`, `tree4`,
`tree6`).
* **`standardize: true`** on kNN and Naive Bayes. These are Tier B algorithms, which
default to `false`; without it, proline (hundreds) would dominate kNN's distances.
The tree compares raw values, so it needs none.
* **Decision** happens in `calc::lambda\\\_flow` with `model Xt ml\\\_predict pred =`. The rest
is written in reverse Polish notation: `pred yt ==` gives 1 where the prediction is
right and 0 where it is wrong, and `1000 mul tensor\\\_mean` turns that into accuracy
**per mille** (981 = 98.1 %).
* The three `score\\\_\\\*` flows do not depend on each other, so the runtime runs them in
parallel.

All three algorithms are **Tier B**: they train through the native `ml\\\_fit` kernel, on
the coordinator only. Putting `@device` on them is refused. Routing is what the second
program is for.

## 6\. Program 2: routed training, sweep and verification

The second program asks a binary question, *"is this wine from cultivar 0?"*, with
`logistic\\\_regression`. It is a **Tier A** algorithm: the compiler desugars its training
into ordinary flows (local init → gradient rounds → local epilogue), and those flows can
be sent to a Bark worker with `@device` and proven bit for bit with `--verify`.

```python
%%writefile wine\\\_routed.mnd
# ============================================================================
# wine\\\_routed.mnd - the same data, seen from the optimizations side
#
# Binary question: "is this wine from cultivar 0?" (one-vs-rest).
# Uses logistic\\\_regression, which is Tier A: the compiler desugars training
# into ordinary flows (local init -> gradient rounds -> local epilogue),
# and those flows can be routed to a Bark worker and proven bit for bit.
#
# RUN:
#   maned-run wine\\\_routed.mnd             # trains on the local worker (bark-vm)
#   maned-run wine\\\_routed.mnd --verify    # runs on the worker AND locally, compares exactly
#   maned-lint wine\\\_routed.mnd            # checks the register budget first
# ============================================================================

# Tier A checks for int32 overflow before training:
#   (features + intercept) x feature bound x (quantmax x 10^q) < int32 max
# quantmax is in REAL units. With raw features (proline up to 1680) the
# product overflows. The features therefore arrive pre-standardized
# (|z| <= 4.1), and a cap of 50 is enough: 14 x 1600 x 5000 = 112 million,
# well below 2 147 483 647.
mnd::quantmax = 50;
mnd::quantmin = -50;
mnd::quantres = 2;

in::X   = csv("wine\\\_Xz\\\_train.csv");     # \\\[124, 13] z-scores
in::yb  = csv("wine\\\_ybin\\\_train.csv");   # 0 / 100  (class 1 = 10^q)
in::Xt  = csv("wine\\\_Xz\\\_test.csv");      # \\\[54, 13] z-scores (train mean/std)
in::ybt = csv("wine\\\_ybin\\\_test.csv");    # 0 / 100

# --- Worker ------------------------------------------------------------------
# host = "local" is reserved: it starts bark-vm, the real worker execution
# core compiled for your machine (not a simulation).
device::vm { host = "local"; }

# --- Routed training + sweep -------------------------------------------------
# lr as a list = 3 independent configurations (0.01, 0.02, 0.05).
# lr scales the SUMMED gradient (there is no 1/n), hence the small values.
# iters is split into round flows that fit the register budget
# (they show up as fit\\\_logreg#c0#r0, fit\\\_logreg#c0#r1, ...).
# budget: 1024 makes each round smaller so it fits bark-vm's memory arena;
# the result is bit-identical to a run without it.
# loss\\\_before shows whether the fit moved: loss == loss\\\_before means stuck.
calc::ml::logistic\\\_regression fit\\\_logreg(X, yb) @device(vm) {
    iters: 300,
    lr: \\\[1, 2, 5],
    features: 13,
    budget: 1024,
    standardize: false     # the wine\\\_Xz\\\_\\\* CSVs are already standardized
} return m0, l0, s0, b0, m1, l1, s1, b1, m2, l2, s2, b2;

# --- Evaluation (local: ml\\\_predict does not cross the wire, by design) -------
calc::lambda\\\_flow score\\\_logreg(m0, m1, m2, Xt, ybt) {
    ybt 50 > truth =                   # true label as 0/1

    m0 Xt ml\\\_predict prob0 =           # probability at scale q (100 = 100 %)
    prob0 50 > cls0 =                  # the same literal 50: the optimizer keeps ONE value
    cls0 truth == ok0 =
    ok0 1000 mul tensor\\\_mean acc\\\_lr1 =

    m1 Xt ml\\\_predict prob1 =
    prob1 50 > cls1 =
    cls1 truth == ok1 =
    ok1 1000 mul tensor\\\_mean acc\\\_lr2 =

    m2 Xt ml\\\_predict prob2 =
    prob2 50 > cls2 =
    cls2 truth == ok2 =
    ok2 1000 mul tensor\\\_mean acc\\\_lr5 =

    prob1 tensor\\\_max debug\\\_pmax =      # read by nobody, returned by nobody: removed
} return acc\\\_lr1, acc\\\_lr2, acc\\\_lr5;
```

What each choice is for:

|Line|Why|
|-|-|
|`quantmax = 50`, `quantres = 2`, standardized inputs|Tier A checks, before training, that no intermediate can exceed int32: `(features + intercept) × feature bound × (quantmax × 10^q)`. With raw proline the product overflows (step 11 shows the refusal). On z-scores, 50 is plenty: `14 × 1600 × 5000 ≈ 112 million`|
|`standardize: false`|the inputs are already standardized, and `standardize: true` would add its own check on squared inputs|
|`device::vm { host = "local"; }` + `@device(vm)`|`local` is a reserved host: it starts `bark-vm`, the real worker core compiled for your machine, so no second machine is needed|
|`lr: \\\[1, 2, 5]`|a sweep: 0.01, 0.02 and 0.05 (at `quantres = 2`), three independent trainings. `lr` scales the **summed** gradient, hence the small values|
|`budget: 1024`|`iters: 300` is split into round flows that fit a register budget. With the default budget, one round needed \~18.7 MB against bark-vm's \~8.5 MB arena and was refused. Smaller rounds fit, and the result is bit-identical|
|`return m0, l0, s0, b0, ...`|per configuration: the model, the final loss, the loss's decimal scale, and the loss before training|
|`ybt 50 > truth =`|labels arrive as 0/100, so `> 50` turns them into 0/1. The same test turns each predicted probability into a class|
|`debug\\\_pmax`|deliberately dead: nothing reads it, so the optimizer drops it and the linter warns (step 7)|

Evaluation runs locally: `ml\\\_predict` does not cross the wire, by design.

## 7\. Check both programs statically

`maned-lint` checks syntax, the worker register budget (256 or 4096 values) and ops
that cannot run, without running anything.

```python
!maned-lint wine\\\_classify.mnd
!maned-lint wine\\\_routed.mnd
```

```
wine\\\_routed.mnd:70:5: warning\\\[W004]: unused variable 'debug\\\_pmax'
```

`wine\\\_classify.mnd` is clean. The one warning is the dead binding left in on purpose:
the optimizer removes bindings that nothing reads, and the linter reports them.
Parameters are never removed, so a worker's slot numbering never shifts.

## 8\. Run program 1 and prove determinism

Run it twice, once with the default threads and once with one thread, and compare:

```python
!maned-run wine\\\_classify.mnd > out\\\_classify.txt
!maned-run wine\\\_classify.mnd --threads 1 > out\\\_1thread.txt
!diff -q out\\\_classify.txt out\\\_1thread.txt \\\&\\\& echo "IDENTICAL output with default threads and --threads 1"
!grep -E "acc\\\_" out\\\_classify.txt
```

```
IDENTICAL output with default threads and --threads 1
acc\\\_tree2 : \\\[1] = \\\[888]
acc\\\_tree4 : \\\[1] = \\\[981]
acc\\\_tree6 : \\\[1] = \\\[981]
acc\\\_knn : \\\[1] = \\\[944]
acc\\\_nb : \\\[1] = \\\[1000]
```

Maned splits work into fixed row bands and never splits an accumulator, so the thread
count changes the time, never the result. In floating point, summing in a different
order can change the last bits.

|Model|Maned|scikit-learn|
|-|-|-|
|Tree, depth 2|88.8 %|not computed|
|Tree, depth 4|**98.1 %** (53 of 54)|96.3 %|
|Tree, depth 6|98.1 %|not computed|
|kNN, k = 5|94.4 %|94.4 %|
|Naive Bayes|**100 %**|100 %|

Depth 2 is too shallow. Depth 4 already gets 53 of 54 wines right, and depth 6 changes
nothing. The difference from scikit-learn comes from **fixed tie-breaks**: Maned picks
the lowest feature index and threshold, with no randomness.

The run also wrote two files: `wine\\\_tree.mnm`, the depth-4 model (int64 values plus a
checksum), and `pred\\\_tree.csv`, its 54 predictions decoded back to 0.000 / 1.000 / 2.000.

Every trained model prints as a vector of integers. Its first value, `1296974925`, is
the magic number `MNDM` of the model format, followed by the version, the algorithm
id, `quantres` and the shape.

## 9\. Run program 2 with verification

With `--verify`, the routed training runs on the worker **and** in the local
interpreter, and the outputs are compared bit for bit:

```python
!maned-run wine\\\_routed.mnd --verify | tee out\\\_routed.txt
```

```
flow 'fit\\\_logreg' outputs:
m0 : \\\[22] = \\\[1296974925, 1, 2, 2, 13, 1, 1, 14, 133, 24, 79, -145, 15, 35, 108, -14, -25, 20, 13, 58, 177, -145]
l0 : \\\[1] = \\\[47]
s0 : \\\[1] = \\\[4]
b0 : \\\[1] = \\\[2500]
m1 : \\\[22] = \\\[1296974925, 1, 2, 2, 13, 1, 1, 14, 155, 47, 110, -188, 14, 49, 136, -1, -40, 27, 10, 84, 219, -173]
l1 : \\\[1] = \\\[18]
s1 : \\\[1] = \\\[4]
b1 : \\\[1] = \\\[2500]
m2 : \\\[22] = \\\[1296974925, 1, 2, 2, 13, 1, 1, 14, 231, 75, 154, -265, 18, 89, 186, 17, -64, 43, 9, 129, 279, -231]
l2 : \\\[1] = \\\[3]
s2 : \\\[1] = \\\[4]
b2 : \\\[1] = \\\[2500]
flow 'score\\\_logreg' outputs:
acc\\\_lr1 : \\\[1] = \\\[1000]
acc\\\_lr2 : \\\[1] = \\\[1000]
acc\\\_lr5 : \\\[1] = \\\[1000]
verify: PASS (compared local interpreter vs routed targets)
```

|lr|Loss before|Loss after|Test accuracy|
|-|-|-|-|
|0.01|2500 (0.25)|47 (0.0047)|1000 (100 %)|
|0.02|2500 (0.25)|18 (0.0018)|1000 (100 %)|
|0.05|2500 (0.25)|3 (0.0003)|1000 (100 %)|

* Losses print at scale 10⁴ (`s0 = 4`). The starting loss of 0.25 is the squared error
of guessing 50 % for every wine. All three configurations converged, and the largest
rate went lowest.
* **`verify: PASS`**: the training routed to the worker gave exactly the same bits as
the local one.
* The model reads directly: `m2` is `MNDM`, version 1, algorithm 2 (logistic), quantres
2, 13 features, 1 output, flag 1 (with intercept), 14 values; then the 13 weights and
the intercept.

## 10\. See the training and the decisions

Every model went through two phases:

|Phase|In the code|What happens|
|-|-|-|
|**Training**|`calc::ml::<algorithm> { ... }`|the tree picks its cuts by Gini purity, kNN stores the standardized wines, Naive Bayes computes per-class means and variances, logistic regression runs gradient descent. The result is a **model**: a vector of integers|
|**Decision**|`model Xt ml\\\_predict pred =`|the tree walks its nodes down to a leaf, kNN takes a vote among the 5 nearest wines, Naive Bayes picks the class with the highest score, logistic regression gives a probability that `> 50` turns into a class|

The plots below read **only what Maned printed** (`out\\\_classify.txt`, `out\\\_routed.txt`,
`pred\\\_tree.csv`). Nothing is retrained in Python.

Parse the outputs:

```python
import re
import numpy as np
import matplotlib.pyplot as plt

FEATURES = \\\["alcohol", "malic acid", "ash", "alcalinity of ash", "magnesium", "total phenols",
            "flavanoids", "nonflavanoid phenols", "proanthocyanins", "color intensity",
            "hue", "OD280/OD315", "proline"]
CORES = \\\["#3b6fb6", "#e08a2e", "#4a9d5b"]          # cultivar 0, 1, 2

def read\\\_output(path):
    """Parse the 'name : \\\[shape] = \\\[v1, v2, ...]' lines that maned-run prints."""
    vals = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\\\\s\\\*(\\\\w+)\\\\s\\\*:\\\\s\\\*\\\\\\\[\\\[^\\\\]]\\\*\\\\]\\\\s\\\*=\\\\s\\\*\\\\\\\[(.\\\*)\\\\]\\\\s\\\*$", line)
        if m:
            vals\\\[m.group(1)] = \\\[int(v) for v in m.group(2).split(",")]
    return vals

s1 = read\\\_output("out\\\_classify.txt")     # program 1
s2 = read\\\_output("out\\\_routed.txt")       # program 2
y\\\_test = np.loadtxt("wine\\\_y\\\_test.csv", delimiter=",").astype(int)
X\\\_test = np.loadtxt("wine\\\_X\\\_test.csv", delimiter=",")
print("values read:", sorted(s1), sorted(s2))
```

**Accuracy.** Each Maned model next to the scikit-learn yardstick:

```python
# --- Chart 1: accuracy per model, Maned vs scikit-learn ---------------------
models = \\\["Tree d=2", "Tree d=4", "Tree d=6", "kNN k=5", "Naive Bayes", "Logistic\\\\n(cult. 0 vs rest)"]
maned = \\\[s1\\\["acc\\\_tree2"]\\\[0], s1\\\["acc\\\_tree4"]\\\[0], s1\\\["acc\\\_tree6"]\\\[0],
         s1\\\["acc\\\_knn"]\\\[0], s1\\\["acc\\\_nb"]\\\[0], s2\\\["acc\\\_lr5"]\\\[0]]
maned = \\\[v / 10 for v in maned]                       # per mille -> %
sk = \\\[np.nan, 96.3, np.nan, 94.4, 100.0, 100.0]       # float reference from step 4

x = np.arange(len(models))
fig, ax = plt.subplots(figsize=(10, 4.5))
b1 = ax.bar(x - 0.2, maned, 0.4, label="Maned (integers)", color="#3b6fb6")
ax.bar(x + 0.2, sk, 0.4, label="scikit-learn (float)", color="#b9c4d4")
ax.bar\\\_label(b1, fmt="%.1f%%", padding=2, fontsize=9)
ax.set\\\_xticks(x, models)
ax.set\\\_ylim(80, 103)
ax.set\\\_ylabel("test accuracy (%)")
ax.set\\\_title("Accuracy on the test set (54 wines)")
ax.legend(loc="lower right")
ax.spines\\\[\\\["top", "right"]].set\\\_visible(False)
plt.tight\\\_layout(); plt.show()
```

**The learned tree.** Drawn from the `tree4` model Maned returned. For `decision\\\_tree`,
the model is a table of nodes `(feature, threshold, left, right, label)`, and deciding
is just following `x\\\[feature] <= threshold` down to a leaf. The cell walks the tree
again in Python and checks that it reproduces Maned's 54 predictions exactly:

```python
# --- Chart 2: the tree Maned learned, read from the model itself ------------
# Descriptor: 8 header slots, then the payload. For decision\\\_tree the
# payload is \\\[n\\\_nodes, (feature, threshold, left, right, label) x n\\\_nodes].
# Leaf = feature -1. Decision rule: x\\\[feature] <= threshold -> left.
m = s1\\\["tree4"]
assert m\\\[0] == 1296974925 and m\\\[2] == 7, "not a decision\\\_tree model"
q = 10 \\\*\\\* m\\\[3]                                     # the model's quantres
pl = m\\\[8:]
nodes = \\\[pl\\\[1 + 5 \\\* i: 6 + 5 \\\* i] for i in range(pl\\\[0])]

def decide(x\\\_int):
    i = 0
    while nodes\\\[i]\\\[0] != -1:
        f, t, left, right, \\\_ = nodes\\\[i]
        i = left if x\\\_int\\\[f] <= t else right
    return nodes\\\[i]\\\[4]

# proof: walking the tree again in Python gives exactly Maned's predictions
pred\\\_maned = np.round(np.loadtxt("pred\\\_tree.csv") \\\* q).astype(int)
pred\\\_py = np.array(\\\[decide(xi) for xi in np.round(X\\\_test \\\* q).astype(int)])
print("Python walk == Maned predictions:", np.array\\\_equal(pred\\\_py, pred\\\_maned))

pos = {}
def layout(i, depth, x0, x1):
    pos\\\[i] = ((x0 + x1) / 2, -depth)
    f, t, left, right, \\\_ = nodes\\\[i]
    if f != -1:
        layout(left, depth + 1, x0, (x0 + x1) / 2)
        layout(right, depth + 1, (x0 + x1) / 2, x1)
layout(0, 0, 0, 1)

fig, ax = plt.subplots(figsize=(12, 5.5))
for i, (f, t, left, right, label) in enumerate(nodes):
    xi, yi = pos\\\[i]
    if f != -1:
        for child, txt in ((left, "yes"), (right, "no")):
            xf, yf = pos\\\[child]
            ax.plot(\\\[xi, xf], \\\[yi, yf], color="#999", lw=1, zorder=1)
            ax.text((xi + xf) / 2, (yi + yf) / 2, txt, fontsize=8, color="#666",
                    ha="center", backgroundcolor="white")
        ax.text(xi, yi, f"{FEATURES\\\[f]}\\\\n≤ {t / q:g} ?", ha="center", va="center", fontsize=9,
                bbox=dict(boxstyle="round", fc="#f2f2f2", ec="#888"), zorder=2)
    else:
        c = label // q
        ax.text(xi, yi, f"cultivar {c}", ha="center", va="center", fontsize=9, color="white",
                bbox=dict(boxstyle="round", fc=CORES\\\[c], ec="none"), zorder=2)
ax.set\\\_axis\\\_off()
ax.set\\\_title(f"Decision tree (max\\\_depth=4) learned by Maned: {sum(n\\\[0] != -1 for n in nodes)} questions, "
             f"{sum(n\\\[0] == -1 for n in nodes)} leaves")
plt.tight\\\_layout(); plt.show()
```

```
Python walk == Maned predictions: True
```

The first question is *color intensity ≤ 3.82?*, then flavanoids, proline and others:
7 questions and 8 leaves.

**Confusion matrix.** The diagonal is the correct predictions:

```python
# --- Chart 3: the tree's confusion matrix -----------------------------------
pred = pred\\\_maned // q
cm = np.zeros((3, 3), int)
for true, p in zip(y\\\_test, pred):
    cm\\\[true, p] += 1

fig, ax = plt.subplots(figsize=(4.8, 4.2))
ax.imshow(cm, cmap="Blues")
for i in range(3):
    for j in range(3):
        ax.text(j, i, cm\\\[i, j], ha="center", va="center", fontsize=14,
                color="white" if cm\\\[i, j] > cm.max() / 2 else "black")
ax.set\\\_xticks(range(3), \\\[f"cult. {k}" for k in range(3)])
ax.set\\\_yticks(range(3), \\\[f"cult. {k}" for k in range(3)])
ax.set\\\_xlabel("predicted by Maned"); ax.set\\\_ylabel("true")
ax.set\\\_title(f"Tree d=4: {np.trace(cm)}/{cm.sum()} correct")
plt.tight\\\_layout(); plt.show()
```

**The tree's cuts on the plane.** The test wines on the two features of the tree's
first questions, with the learned thresholds as lines and the one error circled. Those
two cuts alone separate almost everything:

```python
# --- Chart 4: the tree's first two questions on the plane ------------------
# Axes = the features used at the root and at its right child.
f\\\_root, t\\\_root = nodes\\\[0]\\\[0], nodes\\\[0]\\\[1] / q
f\\\_right, t\\\_right = nodes\\\[nodes\\\[0]\\\[3]]\\\[0], nodes\\\[nodes\\\[0]\\\[3]]\\\[1] / q

fig, ax = plt.subplots(figsize=(7, 5))
for c in range(3):
    sel = y\\\_test == c
    ax.scatter(X\\\_test\\\[sel, f\\\_root], X\\\_test\\\[sel, f\\\_right], s=45, color=CORES\\\[c],
               label=f"cultivar {c}", edgecolor="white", lw=0.5)
wrong = pred != y\\\_test
ax.scatter(X\\\_test\\\[wrong, f\\\_root], X\\\_test\\\[wrong, f\\\_right], s=160, facecolor="none",
           edgecolor="red", lw=1.8, label="tree error")
ax.axvline(t\\\_root, color="#555", ls="--", lw=1)
ax.axhline(t\\\_right, xmin=(t\\\_root - ax.get\\\_xlim()\\\[0]) / np.ptp(ax.get\\\_xlim()), color="#555", ls=":", lw=1)
ax.set\\\_xlabel(f"{FEATURES\\\[f\\\_root]}  (1st question: ≤ {t\\\_root:g})")
ax.set\\\_ylabel(f"{FEATURES\\\[f\\\_right]}  (2nd question: ≤ {t\\\_right:g})")
ax.set\\\_title("Test wines and the tree's cuts")
ax.legend(fontsize=8)
ax.spines\\\[\\\["top", "right"]].set\\\_visible(False)
plt.tight\\\_layout(); plt.show()
```

**Logistic training.** Left: loss before and after training for each sweep
configuration (log scale). Right: the weights of the best model. High proline, alcohol
and flavanoids push towards cultivar 0; high alcalinity of ash pushes against it.

```python
# --- Chart 5: logistic training (the lr sweep) ------------------------------
lrs = \\\["0.01", "0.02", "0.05"]
scale = 10 \\\*\\\* s2\\\["s0"]\\\[0]
before = \\\[s2\\\[f"b{i}"]\\\[0] / scale for i in range(3)]
after = \\\[s2\\\[f"l{i}"]\\\[0] / scale for i in range(3)]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec\\\_kw={"width\\\_ratios": \\\[1, 1.6]})
xx = np.arange(3)
a1.bar(xx - 0.2, before, 0.4, label="before training", color="#b9c4d4")
bb = a1.bar(xx + 0.2, after, 0.4, label="after (300 iterations)", color="#3b6fb6")
a1.bar\\\_label(bb, fmt="%.4f", fontsize=8, padding=2)
a1.set\\\_yscale("log"); a1.set\\\_ylim(1e-4, 3); a1.set\\\_xticks(xx, \\\[f"lr {v}" for v in lrs])
a1.set\\\_ylabel("mean squared error (log scale)")
a1.set\\\_title("Loss before vs after, per sweep configuration")
a1.legend(fontsize=8); a1.spines\\\[\\\["top", "right"]].set\\\_visible(False)

# --- and what the best model learned: weights on the standardized features --
m2 = s2\\\["m2"]
qq = 10 \\\*\\\* m2\\\[3]
weights = np.array(m2\\\[8:8 + 13]) / qq        # 13 weights, then the intercept
order = np.argsort(weights)
a2.barh(\\\[FEATURES\\\[i] for i in order], weights\\\[order],
        color=\\\["#c0504d" if w < 0 else "#3b6fb6" for w in weights\\\[order]])
a2.axvline(0, color="#555", lw=0.8)
a2.set\\\_xlabel("weight (positive pushes towards 'cultivar 0')")
a2.set\\\_title(f"Logistic weights, lr 0.05 (intercept {m2\\\[8 + 13] / qq:+.2f})")
a2.spines\\\[\\\["top", "right"]].set\\\_visible(False)
plt.tight\\\_layout(); plt.show()
```

## 11\. Refusals before running

Maned refuses, with the exact arithmetic, rather than let a number wrap silently. Run a
copy of program 2 with the range raw proline would need:

```python
!sed 's/quantmax = 50;/quantmax = 2000000;/; s/quantmin = -50;/quantmin = -2000000;/' wine\\\_routed.mnd > overflow\\\_demo.mnd
!maned-run overflow\\\_demo.mnd
```

```
ml error \\\[43:1] ml definition 'fit\\\_logreg' (logistic\\\_regression): a scale-2q intermediate can reach 14 (features+intercept) \\\* 200000000 (feature bound) \\\* 200000000 (coefficient bound, the declared quant cap) > int32 max 2147483647 - on a worker this wraps mod 2^32 silently and the model is garbage; tighten mnd::quantmax/quantmin, lower quantres, or reduce features (standardize: true also shrinks the feature bound)
```

Nothing was trained. With `standardize: false`, the feature bound is the declared cap
itself (2 000 000 × 10² = 200 000 000), and so is the coefficient bound. The message
ends with the possible fixes.

Building program 2 hit three refusals, each before execution:

|Refusal|Cause|Fix in `wine\\\_routed.mnd`|
|-|-|-|
|Coefficient overflow|`features × feature bound × quantmax·10^q` exceeded int32|standardized inputs and `quantmax = 50`|
|Variance overflow|`standardize: true` squares the centered inputs|`standardize: false`, since the inputs are already standardized|
|`ARENA` (worker memory)|one training round estimated at 18.7 MB against bark-vm's \~8.5 MB|`budget: 1024`: smaller rounds, same result|

In floating point, the first two would have passed silently and produced a corrupted
model.

## 12\. The optimizations, in this tutorial

|Optimization|Where you saw it|
|-|-|
|**Repeated literals collapse**|`50` and `1000` in `score\\\_logreg` take one register each|
|**Dead bindings are removed**|`debug\\\_pmax`, reported by the linter (W004) and dropped from the graph. Parameters are never removed|
|**Register budget checked before sending**|`maned-lint` and `maned-run` refuse with the measured number instead of truncating|
|**Training in rounds**|`iters: 300` becomes round flows (`fit\\\_logreg#c0#r0`, `#r1`, ...) that fit the budget; `budget:` sizes them|
|**Sweeps**|`max\\\_depth: \\\[2, 4, 6]` and `lr: \\\[1, 2, 5]`: N configurations from one definition|
|**Independent flows in parallel**|`score\\\_tree`, `score\\\_knn` and `score\\\_nb`|
|**Threads never change the result**|identical `diff` between default threads and `--threads 1`|
|**Per-flow routing (`@device`)**|logistic training runs on `bark-vm`; on a Tier B algorithm `@device` is refused|
|**Verifiable determinism**|`verify: PASS`|
|**Capacity checks before running**|the overflow and `ARENA` refusals of step 11|

**A note on speed:** routing a training chain to a worker is usually **slower**, not
faster. Gradient rounds are sequential barriers, and the worker does less work per unit
of time. `@device` here proves that the desugared training is legal on the wire and
frees the coordinator. The real speed-up comes from spreading a **sweep's configurations
across several workers**, since they have no barriers between them.

## Troubleshooting

|Symptom|Fix|
|-|-|
|`maned-run: command not found` in the terminal|add `\\\~/.local/bin` to PATH (step 2) and open a new terminal|
|Works in the terminal, `command not found` in the notebook|Jupyter was started from a shell without that PATH. Close it and start `jupyter lab` again from a terminal where `maned-run --version` works, or call `!\\\~/.local/bin/maned-run`|
|`No module named sklearn` (or numpy, matplotlib)|the notebook isn't using the venv: start Jupyter after `source .venv/bin/activate`|
|`ensurepip is not available` when creating the venv|`sudo apt install -y python3-venv`|
|WSL: the browser doesn't open|`jupyter lab --no-browser` and paste the printed `localhost` URL into a Windows browser|
|`pre-flight failed (ARENA)` on `wine\\\_routed.mnd`|lower `budget:` to `512`|
|`ml error ... > int32 max`|check that `wine\\\_routed.mnd` reads the `wine\\\_Xz\\\_\\\*` files and has `quantmax = 50`|
|Different accuracies from this page|a different split: keep `random\\\_state=42` and `stratify=y` in step 4|

## Where to go next

* [Machine learning](https://maned-lang.com/machine-learning.html): all 11 built-ins,
their hyperparameters and model formats.
* [ML in parallel](https://maned-lang.com/ml-parallel.html): sweeps across several
workers, and when routing pays off.
* [Bark machines](https://maned-lang.com/bark-machines.html): turn a real x86-64 machine
into a worker instead of `host = "local"`.
* Try another built-in on the same CSVs: `svm` (binary, labels `-100`/`+100` at
`quantres = 2`) or `xgboost` (binary, Tier A, can be routed like the logistic
regression).



