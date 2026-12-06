# Machine learning

Maned ships eleven named learning algorithms as a **language construct**, not a
library. You write the algorithm name, the data it learns from, and its
hyperparameters; the compiler writes the training program — the standardization,
the intercept column, the gradient-descent rounds, the fixed-point scale
management — and hands you back a **model** you can print, save, ship over the
wire, and predict with.

```mnd
calc::ml::linear_regression fit(X, y) {
    iters: 400,
    lr: 5,
    features: 2
} return model, loss;
```

That is the whole training program, and all eleven algorithms work the same way.
(The block above is the definition alone; the complete program it belongs to is
in the next section.)

Every algorithm below comes with a **complete program**: copy it into a file,
run `maned-run <file>.mnd`, and you get the output printed under it, which was
captured from Maned 0.4.3 on 2026-12-06. Nothing here needs a network, a
dataset, or a worker: the fixtures are inline literals, and each program runs
in a few milliseconds on a laptop. The same programs are kept in the Maned
workspace as `mnd_scripts/tutorials/ml_01` to `ml_11`, with longer comments.

When you are ready to spread the training across machines, continue to
[Training across Bark devices](guides/ml-parallel.html).

## The shape of every ML program

Three parts, and only the first is new:

1. a `calc::ml::` **definition** — the algorithm, the data, the hyperparameter block, the returns;
2. a normal `calc::lambda_flow` that calls the **`ml_predict`** op on the fitted model;
3. optionally, `out::model = model("file.mnm");` to persist it.

Here is a complete program. Save it as `linear.mnd`:

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

# 8 samples of y = 2*x1 - x2 + 3, pre-scaled (100 == 1.00).
in::X = [[100,200],[200,100],[300,500],[400,200],[500,800],[600,300],[0,100],[200,700]];
in::y = [[300],[600],[400],[900],[500],[1200],[200],[0]];

# New rows: (1,1) -> 4.00, (3,1) -> 8.00, (0,5) -> -2.00.
in::Xnew = [[100,100],[300,100],[0,500]];

calc::ml::linear_regression fit(X, y) {
    iters: 400,
    lr: 5,
    features: 2
} return model, loss;

calc::lambda_flow infer(model, Xnew) {
    model Xnew ml_predict yhat =
} return yhat;
```

![A terminal running maned-run linear.mnd: flow fit outputs a 15-slot model starting 1296974925 and loss 16, then flow infer outputs yhat as a 3x1 tensor 401, 793, -192](assets/img/screens/machine-learning/linear-fit.png "The linear-regression program above, run as written.")

```text
$ maned-run linear.mnd
flow 'fit' outputs:
model : [15] = [1296974925, 1, 1, 2, 2, 1, 3, 7, 377, -251, 512, 287, 362, 189, 254]
loss : [1] = [16]
flow 'infer' outputs:
yhat : [3x1] = [401, 793, -192]
```

`yhat` is `[4.01, 7.93, -1.92]` at `quantres=2` — the model recovered
`y = 2·x₁ − x₂ + 3` to within a hundredth, in integers, with no float anywhere
in the runtime. Every flow prints its returns in order, under a
`flow '<name>' outputs:` line; `[15]` is a shape (a rank-1 vector of 15
values), `[3x1]` a 3-row, 1-column matrix.

The braces hold **hyperparameters**, not RPN statements: `key: value` pairs,
where a value is an integer in the scaled domain, `true`/`false`, or a flat
list (a [sweep](#sweeps-many-configurations-from-one-definition)). A float
literal there is refused (`E022`) rather than silently truncated to zero.

## Everything is a scaled integer

Maned has no floating point. `mnd::quantres=2` means every value in the program
is *real × 100*: the literal `300` means 3.00, and `lr: 5` means a learning rate
of 0.05. This is the first thing your file says, so "what does the integer 500
mean?" is never an implementation detail discovered later.

Three consequences worth internalizing before you fit anything:

| Fact | What follows from it |
|---|---|
| **Labels are scaled too** | For logistic and xgboost, class 1 is `10^q` (`100` at q=2) and class 0 is `0`. For `svm` they are `−10^q` and `+10^q`. For knn, naive Bayes and decision tree, labels pass through verbatim — whatever integers `y` holds are what comes back. |
| **`lr` scales the summed gradient** | There is no `1/n`. A larger dataset wants a smaller `lr`. |
| **Gradients can round to zero** | Below roughly `10^−quantres` of gradient resolution the update truncates to nothing and training stalls. `standardize: true` (the Tier A default) plus the reported `loss` are the guard rails — a stalled fit is visible in the loss, not silent. |

`features: <d>` is **required** for the gradient-descent family and for
xgboost: shapes are dynamic at compile time, and β₀, the divisor tensors and
the int32-overflow refusal all need the feature count.

## Choosing an algorithm

| Algorithm | Learns from | `ml_predict` returns | Tier |
|---|---|---|---|
| `linear_regression` | `fit(X, y)`, continuous `y` | scale-q predictions | A — routable |
| `logistic_regression` | `fit(X, y)`, `y ∈ {0, 10^q}` | scale-q probabilities | A — routable |
| `svm` | `fit(X, y)`, `y ∈ {−10^q, +10^q}` | the class, `±10^q` | A — routable |
| `kmeans` | `fit(X)` — unsupervised | cluster index `0..k−1`, raw | B — local only |
| `knn` | `fit(X, y)` | the stored labels, verbatim | B — local only |
| `naive_bayes` | `fit(X, y)` | the stored labels, verbatim | B — local only |
| `decision_tree` | `fit(X, y)` | the stored labels, verbatim | B — local only |
| `isolation_forest` | `fit(X)` — unsupervised | scale-q path length, **lower = anomalous** | B — local only |
| `xgboost` | `fit(X, y)`, `y ∈ {0, 10^q}` | scale-q probabilities | A — routable |
| `hmm` | `fit(O)` — unsupervised sequences | state ids `0..K−1`, `[sequences, steps]` | A — routable |
| `pca` | `fit(X)` — unsupervised | `[rows, components]` scores | B — coordinator only |

**Tier A** desugars into ordinary Maned flows built from wire-legal
primitives, so the training itself can be routed to a Bark worker with
`@device(alias)` and proved bit-for-bit with `--verify`. **Tier B** trains
through the native `ml_fit` kernel, which has no wire opcode; `@device` on one
is refused with a reason rather than silently ignored. That distinction, and
what to do with it, is the subject of
[Training across Bark devices](guides/ml-parallel.html).

## The eleven algorithms

Each section below ends with its complete program and the output it prints.
Six of them share one fixture — two well-separated clusters of four points,
lows around (1.5, 1.5) and highs around (7.5, 7.5) — so their outputs can be
compared directly.

### Linear regression

**Purpose.** Fit `y = w·x + b` by integer gradient descent. The workhorse for
continuous targets: demand, price, sensor calibration, any place a straight
line through scaled data is the honest model.

**Reach for it when** the relationship is roughly linear and you want a model
small enough to read: the descriptor holds the weights themselves, so you can
see what it learned.

The program is [`linear.mnd` above](#the-shape-of-every-ml-program). Its
definition, with every knob it accepts spelled out:

```mnd
calc::ml::linear_regression fit(X, y) {
    iters: 400,           # gradient steps, chunked to the register budget
    lr: 5,                # 0.05 at quantres=2
    features: 2,          # required
    fit_intercept: true,  # default
    standardize: true     # default - integer GD stalls on raw scales
} return model, loss;
```

**Reading the loss.** `loss` is the mean squared error of the fit at scale
**2 × quantres**, not quantres: at `quantres=2` the `16` above is 16 / 10⁴ =
0.0016. A loss is a residual, small by construction, and at scale q every
loss under 0.005 used to print as `0`. Two more returns are available per
configuration for the gradient-descent family (linear, logistic, svm):

```mnd
calc::ml::linear_regression fit(X, y) {
    iters: 400,
    lr: 5,
    features: 2
} return model, loss, loss_scale, loss_before;
```

```text
loss : [1] = [16]
loss_scale : [1] = [4]
loss_before : [1] = [393750]
```

`loss_scale` is the exponent the loss is reported at (here 4, so divide by
10⁴), and `loss_before` is the same measure for the starting weights: 39.375
before, 0.0016 after. If the two are equal the fit moved nothing — that is
the stall signal. A large `loss` with a `loss_before` barely above it means
the learning rate never bit.

### Logistic regression

**Purpose.** Binary classification, through the bit-exact integer sigmoid LUT —
the same table a bark worker uses, which is why the desugared rounds route and
`--verify` holds.

**Reach for it when** you want a *probability*, not just a side of a line, and
you want the decision boundary to be a linear function of the features.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

# Two well-separated clusters: lows around (1.5, 1.5), highs around (7.5, 7.5).
in::X = [[100,100],[100,200],[200,100],[200,200],[700,700],[700,800],[800,700],[800,800]];
in::y = [[0],[0],[0],[0],[100],[100],[100],[100]];   # 0 / 10^q

# Probe points: one per cluster plus two near the midpoint.
in::Xnew = [[150,150],[750,750],[400,400],[500,400]];

calc::ml::logistic_regression fit(X, y) {
    iters: 300,
    lr: 10,               # 0.10 - classification tolerates a hotter rate
    features: 2
} return model, loss;

calc::lambda_flow infer(model, Xnew, X) {
    model Xnew ml_predict prob =         # scale-q probabilities
    model X    ml_predict train_prob =   # the training rows themselves
} return prob, train_prob;
```

```text
$ maned-run logistic.mnd
flow 'fit' outputs:
model : [15] = [1296974925, 1, 2, 2, 2, 1, 3, 7, 224, 224, 0, 450, 450, 304, 304]
loss : [1] = [1]
flow 'infer' outputs:
prob : [4x1] = [1, 99, 33, 50]
train_prob : [8x1] = [1, 1, 1, 2, 98, 99, 99, 99]
```

`100` is certainty, `50` is the decision boundary, so "predicted class 1" is
`prob > 50`. The probe at exactly the midpoint, (5.00, 4.00), returns `50` — it
is on the line.

**The loss is not log-loss.** Workers have no `log` op, so what
is reported is the mean squared error of the probabilities, at scale 2q like
every gradient-descent loss: same minimum, different units. `1` here is
0.0001.

### Support vector machine

**Purpose.** A linear maximum-margin classifier — hinge loss, optional L2,
integer subgradient descent.

**Reach for it when** you want the boundary itself rather than a calibrated
probability, and you want regularization you can dial.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::X = [[100,100],[100,200],[200,100],[200,200],[700,700],[700,800],[800,700],[800,800]];
in::y = [[-100],[-100],[-100],[-100],[100],[100],[100],[100]];   # signed!

in::Xnew = [[200,300],[600,700],[450,450]];

calc::ml::svm fit(X, y) {
    iters: 200,
    lr: 5,                # 0.05
    l2: 10,               # 0.10 - the soft margin
    features: 2
} return model, loss;

calc::lambda_flow infer(model, X, Xnew) {
    model X    ml_predict cls =       # the training rows: +-100
    model Xnew ml_predict cls_new =
} return cls, cls_new;
```

```text
$ maned-run svm.mnd
flow 'fit' outputs:
model : [15] = [1296974925, 1, 3, 2, 2, 1, 3, 7, 78, 78, 0, 450, 450, 304, 304]
loss : [1] = [0]
flow 'infer' outputs:
cls : [8x1] = [-100, -100, -100, -100, 100, 100, 100, 100]
cls_new : [3x1] = [-100, 100, -100]
```

**Labels are signed** here, unlike logistic: `−10^q` and `+10^q`. `ml_predict`
returns exactly those two values — the class, because a margin machine has no
probabilities to give. A `loss` of `0` means every training point is outside
the margin (the hinge is zero), at scale 2q.

**`l2` matters.** The hinge subgradient is zero for well-classified points, so
without it the weights only ever grow. The third probe above sits exactly on
the midline: `z = 0`, and `z > 0` is false, so the tie resolves to `−100` — the
boundary belongs to the negative class, spelled rather than left to chance.

### k-means

**Purpose.** Unsupervised clustering by Lloyd's algorithm, with deterministic
everything: the `k` initial centroids are rows spread evenly through the data
(no RNG), assignment ties break to the lowest centroid index, and centroid
updates are truncating integer means. Same data, same hypers → byte-identical
model on every platform.

**Reach for it when** you have no labels and want a small number of compact
groups — segmentation, vector quantization, a cheap codebook.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::X = [[100,100],[100,200],[200,100],[200,200],[700,700],[700,800],[800,700],[800,800]];

in::Xnew = [[300,300],[600,600]];

calc::ml::kmeans fit(X) {
    k: 2,
    iters: 10,
    standardize: true
} return model;

calc::lambda_flow infer(model, X, Xnew) {
    model X    ml_predict assign =      # cluster index per training row
    model Xnew ml_predict assign_new =
} return assign, assign_new;
```

```text
$ maned-run kmeans.mnd
flow 'fit' outputs:
model : [16] = [1296974925, 1, 4, 2, 2, 2, 2, 8, -98, -98, 98, 98, 450, 450, 304, 304]
flow 'infer' outputs:
assign : [8x1] = [0, 0, 0, 0, 1, 1, 1, 1]
assign_new : [2x1] = [0, 1]
```

**One input.** `fit(X)`, no `y`. `ml_predict` returns the nearest **centroid
index**, raw `0..k−1`, not scaled — an index is an index. Which cluster gets
which id depends on data order, so treat the ids as labels to compare, never as
meanings. The model's payload is the two standardized centroids
(`-98, -98` and `98, 98`) followed by the per-feature mean and spread it
standardizes with.

### k-nearest neighbours

**Purpose.** Classification with no training to speak of: the model *memorizes*
the standardized training rows and their labels, and `ml_predict` does the work
— exact integer squared distances, the `k` nearest by a total `(distance,
index)` order, then a majority vote with ties broken to the **smallest label**.

**Reach for it when** the decision boundary is irregular, the dataset is small,
and you would rather spend at predict time than at fit time.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::X = [[100,100],[100,200],[200,100],[200,200],[700,700],[700,800],[800,700],[800,800]];
in::y = [[0],[0],[0],[0],[100],[100],[100],[100]];

in::Xnew = [[250,250],[650,650]];

calc::ml::knn fit(X, y) {
    k: 3                  # pick k ODD for binary problems
} return model;

calc::lambda_flow infer(model, X, Xnew) {
    model X    ml_predict cls =
    model Xnew ml_predict cls_new =
} return cls, cls_new;
```

```text
$ maned-run knn.mnd
flow 'fit' outputs:
model : [34] = [1296974925, 1, 5, 2, 2, 2, 0, 26, 3, 8, 100, 100, 100, 200, 200, 100, 200, 200, 700, 700, 700, 800, 800, 700, 800, 800, 0, 0, 0, 0, 100, 100, 100, 100]
flow 'infer' outputs:
cls : [8x1] = [0, 0, 0, 0, 100, 100, 100, 100]
cls_new : [2x1] = [0, 100]
```

Look at the descriptor length compared with the gradient-descent models (15
slots): knn is the one whose model grows with the data, because the data *is*
the model — after the header come `k` (3), the row count (8), the 16
coordinates and the 8 labels. Labels pass through verbatim — knn never does
arithmetic on them beyond counting.

### Naive Bayes

**Purpose.** Gaussian naive Bayes — per class, per feature, a mean and a
variance; prediction is the argmax of an integer log-space score. The kernel
is native, so it uses a hand-rolled fixed-point `ln` internally: integer in, integer out, deterministic,
without a float ever entering the runtime.

**Reach for it when** you want a calibrated-ish multi-class classifier in one
pass over the data, with nothing to tune.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::X = [[100,100],[100,200],[200,100],[200,200],[700,700],[700,800],[800,700],[800,800]];
in::y = [[0],[0],[0],[0],[100],[100],[100],[100]];

in::Xnew = [[150,250],[800,600]];

calc::ml::naive_bayes fit(X, y) {} return model;

calc::lambda_flow infer(model, X, Xnew) {
    model X    ml_predict cls =
    model Xnew ml_predict cls_new =
} return cls, cls_new;
```

```text
$ maned-run naive_bayes.mnd
flow 'fit' outputs:
model : [22] = [1296974925, 1, 6, 2, 2, 2, 0, 14, 2, 8, 0, 4, 150, 150, 2501, 2501, 100, 4, 750, 750, 2501, 2501]
flow 'infer' outputs:
cls : [8x1] = [0, 0, 0, 0, 100, 100, 100, 100]
cls_new : [2x1] = [0, 100]
```

The empty block is legitimate: features are treated as independent given the
class, so fitting is a single pass of counts, means and variances — no
iterations, no learning rate. Only `standardize` exists as a knob, defaulting to
`false`. The payload reads per class: label `0`, 4 rows, means `150, 150`,
variances `2501, 2501`; then label `100`, 4 rows, means `750, 750`, the same
variances.

**Variance smoothing** is the entire regularization story: each variance gets
`+1` raw integer unit — the `1` in `2501` — so a constant feature cannot
divide by zero or take `ln(0)`.

### Decision tree

**Purpose.** CART classification — greedy binary splits maximizing a Gini-style
purity score, integer thresholds at value midpoints, majority leaves.

**Reach for it when** you need to *explain* the classifier. The fitted model is
the node table itself: `(feature, threshold, left, right, label)` per node, and
`ml_predict` just walks it — `x[feature] <= threshold` goes left.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::X = [[100,100],[100,200],[200,100],[200,200],[700,700],[700,800],[800,700],[800,800]];
in::y = [[0],[0],[0],[0],[100],[100],[100],[100]];

in::Xnew = [[300,100],[500,800]];

calc::ml::decision_tree fit(X, y) {
    max_depth: 3,
    min_samples: 2
} return model;

calc::lambda_flow infer(model, X, Xnew) {
    model X    ml_predict cls =
    model Xnew ml_predict cls_new =
} return cls, cls_new;
```

```text
$ maned-run decision_tree.mnd
flow 'fit' outputs:
model : [24] = [1296974925, 1, 7, 2, 2, 2, 0, 16, 3, 0, 450, 1, 2, -1, -1, 0, -1, -1, 0, -1, 0, -1, -1, 100]
flow 'infer' outputs:
cls : [8x1] = [0, 0, 0, 0, 100, 100, 100, 100]
cls_new : [2x1] = [0, 100]
```

The payload is `3` nodes of five slots each, read straight off the output:
node 0 is `(feature 0, threshold 450, left 1, right 2, label -1)` — "is
x₁ ≤ 4.50?"; nodes 1 and 2 are leaves (`feature -1`) with labels `0` and
`100`.

Determinism is spelled into every rule: candidate splits are scanned
lowest-feature-then-lowest-threshold first, only a *strictly* better score
replaces the incumbent, leaf ties break to the smallest label, and the purity
comparison runs in a 2²⁰ fixed-point scale so no float enters the comparison.

Thresholds compare in **raw feature units**, which makes the decision tree the
one classifier here that does not care about standardization at all.

### Isolation forest

**Purpose.** Anomaly detection by isolation. Grow random binary trees (random
feature, random threshold inside its range); points that are easy to isolate —
few cuts suffice — are anomalous. No labels anywhere: the signal is structural.

**Reach for it when** you have unlabelled data and want a ranking of "how odd
is this row" — fraud triage, sensor faults, log outliers.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

# Two clusters of four, plus one intruder at (15.00, 1.00).
in::X = [[100,100],[100,200],[200,100],[200,200],[700,700],[700,800],[800,700],[800,800],[1500,100]];

calc::ml::isolation_forest fit(X) {
    trees: 50,
    max_depth: 8,
    seed: 7
} return model;

calc::lambda_flow infer(model, X) {
    model X ml_predict score =     # expected path length, LOWER = anomalous
} return score;
```

The model is 4,300 slots — fifty trees of node tables — so this run cuts each
output line at 80 characters:

```text
$ maned-run isolation_forest.mnd | cut -c1-80
flow 'fit' outputs:
model : [4300] = [1296974925, 1, 8, 2, 2, 50, 0, 4292, 50, 9, 17, 1, 404, 1, 2, 
flow 'infer' outputs:
score : [9x1] = [366, 354, 380, 370, 382, 366, 382, 368, 196]
```

**Read the output carefully.** `ml_predict` returns the expected **path
length** at scale q (tree depth plus the `c(m)` correction for the leaf's
population, averaged over the forest). **Lower means more anomalous.** The
ninth row — the intruder at (15.00, 1.00) — scores `196` against a cluster
floor of `354`. It is a ranking statistic: compare rows against each other, or
threshold it yourself; there is no built-in cutoff.

**"Random", deterministically.** The randomness is a private splitmix64 stream
under *your* seed — bit-identical on every platform, and the same seed always
grows the same forest. Sweep `seed:` to check your anomalies are not one
forest's opinion.

### XGBoost

**Purpose.** Gradient-boosted trees with the logistic objective — real XGBoost
math (second-order gradients, the exact split gain, `lambda` and
`min_child_hess` regularization, shrinkage) expressed as dense integer linear
algebra, because that is the shape Maned runs: a split *is* a matmul.

**Reach for it when** the relationship is non-linear and interacting, and a
single tree underfits. This is the strongest tabular classifier in the set.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::X = [[100,100],[100,200],[200,100],[200,200],[700,700],[700,800],[800,700],[800,800]];
in::y = [[0],[0],[0],[0],[100],[100],[100],[100]];

in::Xnew = [[150,150],[650,650]];

calc::ml::xgboost fit(X, y) {
    rounds: 4,            # one tree each, fit to the current residual
    depth: 2,             # 1..6, perfect binary trees
    bins: 4,              # 2..16 equal-width thresholds per feature
    eta: 30,              # shrinkage 0.30 - each tree's say
    l2: 100,              # lambda 1.00 in the gain denominator
    min_child_hess: 75,   # 0.75 - both children must carry this much hessian
    features: 2,          # required
    rows: 8               # optional - makes the int32 guard an exact refusal
} return model, loss;

calc::lambda_flow infer(model, X, Xnew) {
    model X    ml_predict prob =
    model Xnew ml_predict prob_new =
} return prob, prob_new;
```

```text
$ maned-run xgboost.mnd
flow 'fit' outputs:
model : [72] = [1296974925, 1, 10, 2, 2, 1, 0, 64, 4, 2, 4, 30, 240, 380, 520, 660, 240, 380, 520, 660, 0, 240, 1, 0, 0, 0, 0, 0, 0, 0, 240, 1, 0, 0, 0, 0, 0, 0, 0, 240, 1, 0, 0, 0, 0, 0, 0, 0, 240, 1, 0, 0, 0, 0, 0, 0, -30, 30, 0, 0, -26, 26, 0, 0, -22, 22, 0, 0, -20, 20, 0, 0]
loss : [1] = [7]
flow 'infer' outputs:
prob : [8x1] = [27, 27, 27, 27, 73, 73, 73, 73]
prob_new : [2x1] = [27, 73]
```

Labels are `0 / 10^q` like logistic; predictions are scale-q probabilities
(walk every tree, sum the leaf logits, sigmoid), so class 1 is `prob > 50`.
The xgboost `loss` is the mean squared error of the training probabilities at
scale **q** (here 0.07), not 2q as for the gradient-descent family, and only
`return model, loss;` is accepted per configuration — the extra
`loss_scale` and `loss_before` returns are not implemented for xgboost.

**Where is the boundary?** Wherever the *tree* put it — not the midline. On the
fixture above all four bin thresholds between the clusters (2.40, 3.80, 5.20,
6.60) produce the identical perfect split, so the gain ties, and Maned's exact
integers break the tie to the lowest candidate index: the learned boundary is
`x ≤ 2.40`. You can see it in the model: the bin thresholds `240, 380, 520,
660` per feature, then four trees that each split on `240`, with leaf logits
`-30/30`, `-26/26`, `-22/22`, `-20/20` shrinking round by round. That is the
same documented tie-break real XGBoost uses — visible here because integer
gains tie *exactly* where float ones differ by rounding noise.

**Rounds are chunked**: one flow per boosting round, chained through wire
values, so `rounds:` is unbounded by the register file.

### Hidden Markov model

**Purpose.** Unsupervised sequence modelling — Baum-Welch (EM) training by
scaled integer forward-backward, then posterior decoding of the hidden states.
The whole algorithm is matmuls over a *batch* of sequences: batch them as rows
and the three-dimensional ξ table never has to exist, because `uᵀ·w` contracts
it.

**Reach for it when** your data is sequences over a small symbol alphabet and
you believe an unobserved regime drives them — activity segmentation, regime
detection, tokenized telemetry.

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

# [6, 8]: regime A emits symbols 0/1, regime B emits symbol 2 (with noise).
in::O = [[0,100,0,100,200,200,200,200],
         [100,0,100,0,200,200,100,200],
         [0,0,100,200,200,200,200,200],
         [100,100,0,0,0,200,200,200],
         [0,100,100,0,200,100,200,200],
         [100,0,0,100,200,200,200,0]];

calc::ml::hmm fit(O) {
    states: 2,            # K, the hidden alphabet
    symbols: 3,           # V - required, shapes the emission matrix
    steps: 8,             # T - required, the time axis unrolls at compile time
    iters: 3              # EM iterations, one chunked flow each
} return model, score;

calc::lambda_flow infer(model, O) {
    model O ml_predict states =    # [sequences, steps], raw 0..K-1
} return states;
```

```text
$ maned-run hmm.mnd
flow 'fit' outputs:
model : [22] = [1296974925, 1, 11, 2, 3, 2, 0, 14, 2, 3, 84, 14, 71, 28, 8, 90, 43, 38, 17, 17, 17, 65]
score : [1x1] = [355]
flow 'infer' outputs:
states : [6x8] = [0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1]
```

`states` prints row-major; split into its six rows of eight it reads:

```text
0 0 0 0 1 1 1 1
0 0 0 0 1 1 1 1
0 0 0 1 1 1 1 1
0 0 0 0 0 1 1 1
0 0 0 0 1 1 1 1
0 0 0 0 1 1 1 1
```

Each decoded row switches state once, roughly where its symbols shift from
{0,1} to {2} — EM found the regime change without ever being told there was one.

**The input shape** is one matrix `O` of `[sequences, steps]`: each row is an
observation sequence, each cell a symbol id `0..symbols−1` at scale q (at
quantres=2 the literal `200` means symbol 2 — the same convention a `csv()`
column arrives in).

**`score`** is the final mean scale factor: monotone non-decreasing over EM
iterations, so raising `iters` and watching it climb is a fit-quality trace. It
is one worker-side `log` op short of the true log-likelihood, so it is reported as what it
is rather than mislabelled. Like xgboost, `hmm` accepts only `model, score` per
configuration.

**Labels are identifiable only up to a permutation** — which hidden state got
called "0" is the fit's choice, not a meaning. And since EM converges to a fixed
point *of its start*, `seed:` is part of the model's provenance: sweep
`seed: [1, 2, 3]` to see how stable your fit really is.

`hmm` needs `quantres` 2..3 — the α/β renormalization scale `10^(q+1)` must
square inside int32, and the construct refuses otherwise, with your numbers:

```text
ml error [13:1] ml definition 'fit' (hmm): quantres = 4 is outside 2..3: the scaled forward-backward renormalizes alpha/beta to SCALE = 10^(quantres+1) every step and its numerator peaks at SCALE^2, which must fit int32 (SCALE <= 46340); quantres 4 would need SCALE = 100000
```

### Principal component analysis

**Purpose.** Find the few directions that hold most of a dataset's variance, and
place each row on them. It is how you plot a 54-column table in 3D, or see which
columns actually vary together.

```mnd
mnd::quantmax=2000000;
mnd::quantmin=-2000000;
mnd::quantres=3;

# Ten rows of two correlated features, at scale 3 (2500 == 2.500).
in::X = [[2500,2400],[500,700],[2200,2900],[1900,2200],[3100,3000],
         [2300,2700],[2000,1600],[1000,1100],[1500,1600],[1100,900]];

in::Xnew = [[3000,3000]];

calc::ml::pca fit(X) {
    components: 2
} return model, scores, loadings, variance, explained, total;

calc::lambda_flow infer(model, Xnew) {
    model Xnew ml_predict projected =
} return projected;
```

```text
$ maned-run pca.mnd
flow 'fit' outputs:
model : [19] = [1296974925, 1, 9, 3, 2, 2, 0, 11, 677873399, 735178656, 735178656, -677873399, 1810, 1910, 1284, 49, 96318, 3682, 1333]
scores : [10x2] = [828, 175, -1778, -143, 992, -384, 274, -130, 1676, 209, 913, -175, -99, 350, -1145, -46, -438, -18, -1224, 163]
loadings : [2x2] = [678, 735, 735, -678]
variance : [2x1] = [1284, 49]
explained : [2x1] = [96318, 3682]
total : [1] = [1333]
flow 'infer' outputs:
projected : [1x2] = [1608, 136]
```

The first component is `(0.678, 0.735)` — the two features rising together —
and carries 96.318 % of the variance (`explained` is a percentage at scale q);
the second carries the remaining 3.682 %. `projected` places the new row
(3.0, 3.0) at 1.608 along the first component.

The recipe is sklearn's: center the columns, take the eigenvectors of the
covariance, and sign each so its largest loading is positive. Inside it is integers
only: the covariance is computed exactly, with no rounded mean, and solved by the
integer eigensolver, so a given dataset gives the same bits on arm64 and x86_64.

The return list is any prefix of these six, all from one flow:

| Name | Shape | Meaning |
|---|---|---|
| `model` | descriptor | The fit. `model X ml_predict` projects new rows. |
| `scores` | `[rows, k]` | Each row on each component, at scale q |
| `loadings` | `[d, k]` | Each component as a unit vector, at scale q |
| `variance` | `[k, 1]` | Variance along each component, at scale q |
| `explained` | `[k, 1]` | Its **percentage** of the total, at scale q |
| `total` | `[1]` | The variance of all the data, at scale q |

Use a `quantres` of at least 3, or `loadings` have too few digits to read. A variance
too wide for int32 at your `quantres` refuses rather than wrapping.

**Features on very different scales?** The largest one takes over the first component.
`standardize: true` puts every column on equal footing first.

**Limits.** At most 1024 features, and `components` up to the smaller of rows and
features. A sweep over `components` returns the models only. `pca` needs Maned
0.4.3 or later; 0.4.2 refuses it with *pca is deferred behind a symmetric
eigensolver*.

## What a fitted model is

One rank-1 integer vector. Eight header slots, then the payload:

| Slot | Meaning |
|---|---|
| 0 | magic `1296974925` = `0x4D4E444D` ("MNDM") |
| 1 | format version (`1`) |
| 2 | algorithm id |
| 3 | `quantres` the model was fitted at |
| 4 | feature count |
| 5 | output count |
| 6 | flags — bit 0 `fit_intercept`, bit 1 `standardized` |
| 7 | payload length |
| 8.. | the payload: weights, centroids, node tables, transition matrices |

Algorithm ids: `1` linear, `2` logistic, `3` svm, `4` kmeans, `5` knn, `6`
naive Bayes, `7` decision tree, `8` isolation forest, `9` pca, `10` xgboost,
`11` hmm.

So the linear-regression model above —

```text
model : [15] = [1296974925, 1, 1, 2, 2, 1, 3, 7, 377, -251, 512, 287, 362, 189, 254]
```

— reads as: MNDM, v1, linear regression, quantres 2, 2 features, 1 output,
flags 3 (intercept + standardized), 7 payload slots, then the standardized
weights, the intercept, and the standardization statistics the model carries so
`ml_predict` can reproduce them.

It prints, it ships over MNPK, and `ml_predict` refuses a `quantres` mismatch
rather than quietly predicting nonsense.

## Saving and loading a model

Write it with `out::`, read it back with `in::`. Two complete programs —
`fit.mnd`, which trains and saves:

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::X = [[100,200],[200,100],[300,500],[400,200],[500,800],[600,300],[0,100],[200,700]];
in::y = [[300],[600],[400],[900],[500],[1200],[200],[0]];

calc::ml::linear_regression fit(X, y) {
    iters: 400,
    lr: 5,
    features: 2
} return model, loss;

out::model = model("linear_fit.mnm");
```

and `predict.mnd`, which loads and predicts, with no training code at all:

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::m    = model("linear_fit.mnm");
in::Xnew = [[100,100],[300,100],[0,500]];

calc::lambda_flow infer(m, Xnew) {
    m Xnew ml_predict yhat =
} return yhat;
```

![A terminal: maned-run fit.mnd prints the model and loss 16, then out::model -> linear_fit.mnm; wc -c shows the file is 144 bytes; maned-run predict.mnd prints yhat 401, 793, -192](assets/img/screens/machine-learning/save-load.png "Train and save in one program, load and predict in another.")

```text
$ maned-run fit.mnd
flow 'fit' outputs:
model : [15] = [1296974925, 1, 1, 2, 2, 1, 3, 7, 377, -251, 512, 287, 362, 189, 254]
loss : [1] = [16]
out::model -> linear_fit.mnm
$ wc -c linear_fit.mnm
     144 linear_fit.mnm
$ maned-run predict.mnd
flow 'infer' outputs:
yhat : [3x1] = [401, 793, -192]
```

Same three numbers as the in-memory run. The `.mnm` format is raw
little-endian int64 slots plus a checksum — never quantizer-encoded, so a model
file means the same thing whatever the reading program's `quantres` is, and
`ml_predict` checks. The path is relative to the directory you run `maned-run`
from. Writing validates the descriptor first, so a non-model tensor cannot be
saved under the model format by accident.

## Sweeps: many configurations from one definition

A list-valued hyperparameter trains **one configuration per value**. The
complete program:

```mnd
mnd::quantmax=100;
mnd::quantmin=-100;
mnd::quantres=2;

in::X = [[100,200],[200,100],[300,500],[400,200],[500,800],[600,300],[0,100],[200,700]];
in::y = [[300],[600],[400],[900],[500],[1200],[200],[0]];

in::Xnew = [[100,100],[300,100],[0,500]];

calc::ml::linear_regression fit(X, y) {
    iters: 400,
    lr: [2, 5, 10],       # three configurations: 0.02, 0.05, 0.10
    features: 2
} return m0, l0, m1, l1, m2, l2;

calc::lambda_flow infer(m1, Xnew) {
    m1 Xnew ml_predict yhat =
} return yhat;
```

```text
$ maned-run sweep.mnd
flow 'fit' outputs:
m0 : [15] = [1296974925, 1, 1, 2, 2, 1, 3, 7, 370, -244, 508, 287, 362, 189, 254]
l0 : [1] = [153]
m1 : [15] = [1296974925, 1, 1, 2, 2, 1, 3, 7, 377, -251, 512, 287, 362, 189, 254]
l1 : [1] = [16]
m2 : [15] = [1296974925, 1, 1, 2, 2, 1, 3, 7, 379, -253, 513, 287, 362, 189, 254]
l2 : [1] = [3]
flow 'infer' outputs:
yhat : [3x1] = [401, 793, -192]
```

The return list takes one output set per configuration, in value order, so
comparing the losses is reading down the page (scale 2q, so divide by 10⁴):
`lr: 0.02` ends at 0.0153, `0.05` at 0.0016, `0.10` at 0.0003. All three
converge; the slowest rate is ten times further from the line after the same
400 steps. Any of the models can feed a later flow by name — here `m1`.

Only the numeric tuning knobs sweep — `lr`, `l2`, `iters`, `k`, `max_depth`,
`trees`, `seed`, `rounds`, `eta`, `min_child_hess`. The keys that shape the
generated program — `features`, `fit_intercept`, `standardize`, `budget`,
`depth`, `bins`, `states`, `symbols`, `steps`, `rows` — are refused as lists.

Configurations share nothing, which makes the sweep the parallelism that
actually pays: see
[Fanning a sweep across workers](guides/ml-parallel.html#fanning-a-sweep-across-workers).

## Hyperparameters at a glance

| Key | Applies to | Default | Sweeps |
|---|---|---|---|
| `features` | GD family, xgboost | **required** | no |
| `iters` | GD family, kmeans, hmm | `200` (GD), `20` (kmeans), `4` (hmm) | yes |
| `lr` | GD family | `10^quantres / 20` (0.05 real, floored at 1) | yes |
| `l2` | GD family, xgboost | `0` (GD), `10^q` (xgboost) | yes |
| `fit_intercept` | GD family | `true` | no |
| `standardize` | GD family / kmeans, knn, naive_bayes, pca | `true` / `false` | no |
| `k` | kmeans, knn | `3` | yes |
| `components` | pca | `2` | yes |
| `max_depth` | decision_tree, isolation_forest | `8` / `10` | yes |
| `min_samples` | decision_tree | `2` | yes |
| `trees` | isolation_forest | `50` | yes |
| `seed` | isolation_forest, hmm | `42` / `0` | yes |
| `rounds` | xgboost | `8` | yes |
| `depth` | xgboost | `3` (1..6) | no |
| `bins` | xgboost | `8` (2..16) | no |
| `eta` | xgboost | `0.3·10^q` | yes |
| `min_child_hess` | xgboost | `0.75·10^q` | yes |
| `rows` | xgboost, hmm | optional — exact overflow refusal | no |
| `states` | hmm | `2` (2..16) | no |
| `symbols`, `steps` | hmm | **required** | no |
| `budget` | Tier A | worker register budget (4096; `256` for ABI v1) | no |

The "GD family" is `linear_regression`, `logistic_regression` and `svm`.
`{}` is a legal block — everything defaults, except the required keys.

## When Maned refuses

| Situation | What you see |
|---|---|
| Unknown algorithm name | `E021` — the set is closed; the eleven names are listed in the message |
| Float in a hyperparameter, or a missing return clause | `E022` — floats would silently truncate, so they are refused |
| A list on a key that shapes the program (`features`, `fit_intercept`, ...) | *expects a flat integer list* — those keys cannot sweep |
| `@device` on a Tier B algorithm | *is coordinator-only (`ml_fit` has no binary-IR opcode, it cannot cross the wire); drop the `@device` decorator* |
| `ml_predict` with a model fitted at another `quantres` | refused — the scale is part of the model's contract |
| A fit too large for int32 at this `quantres` | refused **before** training, with your numbers, when you supply `rows:` |
| `hmm` outside `quantres` 2..3 | refused, with the scale arithmetic spelled out |

`maned-run` prints these as `parse error [line:col] ...` or `ml error [line:col] ...`;
`maned-lint` prints the same message with its code. Two of them, the first
from [`linear.mnd`](#the-shape-of-every-ml-program) with `lr: 0.05`, the
second from `predict.mnd` with its preamble changed to `quantres=3`:

![A terminal: maned-lint e22.mnd prints error E022, hyperparameter lr of fit is 0.05, hyperparameters are integers in the scaled domain; maned-run predict_q3.mnd prints ml_predict: the model was fitted at quantres 2 but this script runs at 3](assets/img/screens/machine-learning/refusals.png "A float hyperparameter, caught by the linter, and a model loaded at the wrong scale, caught at predict time.")

The `xgboost` overflow guard, from the xgboost program above with `rows: 200000000`:

```text
ml error [10:1] ml definition 'fit' (xgboost): rows = 200000000 at quantres 2: the gain term ((10^q*rows)/8)^2 = (2500000000)^2 exceeds int32 max 2147483647 - on a worker it wraps mod 2^32 silently; lower quantres or rows (a shrink of s = 524288 would fit, at the cost of gain resolution)
```

Every code is in the [Diagnostics reference](guides/diagnostics.html).

## Next

- [Training across Bark devices](guides/ml-parallel.html) — routing fits to workers, fanning sweeps, and what actually gets faster.
- [Language guide](guides/language.html) — the RPN model, the op set, and `calc::ml::` in its full reference form.
- [Remote workers](guides/remote-workers.html) — declaring devices, the CDP wire protocol, and the Bark VM.
