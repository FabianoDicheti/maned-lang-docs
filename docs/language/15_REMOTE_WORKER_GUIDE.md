# Remote Worker Guide

Maned programs can declare outside workers, embed their inputs, and route
complete flows without command-line connection arguments. This guide progresses
from one remote matrix multiplication to large jobs and multi-worker dataflow.

Every program in this guide is printed in full: save it under the name given,
change the `device::` block to your worker, and run it. The outputs and
screenshots were captured on 2026-12-06 with Maned 0.4.3 against a Bark 0.4.3
worker (4 cores, AVX2) at `192.0.2.10`, user `maned`. If you have no
worker yet, [Set up a Bark machine](bark-machines.html) makes one; every
program here also runs against the local Bark VM — replace the device block
with `device::bob { host = "local"; }` (see [section 14](#14-the-bark-vm-a-worker-without-hardware)).

## 1. The controller/worker model

**Learning objectives**

- Know which work stays on the controller.
- Distinguish job concurrency from physical compute parallelism.
- Understand how values move between flows.

The controller running `maned-run`:

1. parses the `.mnd` script;
2. reads `in::` values and `device::` definitions;
3. builds a dependency graph between flows;
4. serializes each remote flow into binary IR and MNPK;
5. authenticates, submits, polls when necessary, and decodes MNRS;
6. moves returned values into dependent flows;
7. executes undecorated flows locally.

Workers never communicate directly. For Bob → Alice, the controller receives
Bob's output and includes it in Alice's next request.

| Situation | What overlaps? |
|---|---|
| Independent flows sent to different workers | Network requests and physical computation can overlap. |
| Independent flows sent to one worker | Nothing: the controller keeps one job in flight per device, so they run one after another, in dependency level then script order. |
| Dependent flows | The consumer starts when its producer's output arrives. |
| Remote flow followed by local flow | The controller decodes the remote value and runs the consumer locally. |

A worker's `/api/status` reports `jobs_capacity` (4 on current Bark): that is
how many submitted jobs the worker will hold, not how many CPUs one
controller keeps busy. Inside a job, Bark splits a large matmul across its
cores.

## 2. Remote script anatomy

Save as `remote_01_offload_matmul.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=0;

in::a = [[1,2],[3,4]];
in::b = [[5,6],[7,8]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

calc::lambda_flow multiply(a, b) @device(bob) {
    a b matmul result =
} return result;
```

| Construct | Role |
|---|---|
| `in::name = literal;` | Supplies a scalar or rectangular tensor without `--in`. |
| `device::bob { ... }` | Resolves an alias to a worker and authentication method. The alias is your name for it; it does not have to match the worker's own. |
| `@device(bob)` | Routes that entire flow to the named worker. |
| `@device(bob, rex)` | Legal only on a `calc::ml::` hyperparameter sweep: configuration *i* runs its round chain on alias *i* mod N. On a plain flow it is refused — a flow runs on one worker (the old behavior silently dropped every alias after the first). |
| No `@device` | Leaves the flow on the controller's local interpreter. |

An explicit CLI `--device` overrides script routing and selects the older
single-flow remote path. A matching CLI `--in` overrides an embedded input.

Every example in this guide reads its password from the environment:

```mnd
pass = env("BARK_PASS");
```

`env("NAME")` is resolved at run time, never at parse time, and the resolved
value never appears in a diagnostic. Export it in the process environment
only:

```sh
BARK_PASS=... maned-run remote_01_offload_matmul.mnd
```

(`...` stands for your worker's password.) A literal `pass = "..."` is legal,
and convenient on a private bench where zero setup matters more than hygiene.
It is deliberately noisy: the linter emits a plaintext-password warning for it
every time. Do not copy that form into anything shared.

Before the first run, check the worker answers on its HTTP port:

```sh
curl -s http://192.0.2.10:4780/api/status
```

It returns one JSON line: `alias`, `jobs_capacity`, the `ops` it executes,
`max_payload` (16 MiB), `ir` (the wire IR version, 3) and `rf_slots` (the
register file, 4096). The screenshot in [section 12](#12-discovery-and-troubleshooting)
shows a full reply.

## 3. Example 01: smallest offload

The program is the one in [section 2](#2-remote-script-anatomy).

```bash
BARK_PASS=... maned-run remote_01_offload_matmul.mnd
BARK_PASS=... maned-run remote_01_offload_matmul.mnd --verify
```

```text
$ BARK_PASS=... maned-run remote_01_offload_matmul.mnd --verify
flow 'multiply' outputs:
result : [2x2] = [19, 22, 43, 50]
verify: PASS (compared local interpreter vs routed targets)
```

`--verify` executes the same plan locally and compares every decoded remote
output exactly. Use it for new examples when every operation also has a local
evaluator. A warm run takes about 0.1 s; the first after the worker has been
idle took up to 9 s on the test network (connection set-up, not compute).

## 4. Example 02: offload a pipeline

Save as `remote_02_remote_pipeline.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=0;

in::x = [[1,2],[3,4]];
in::weights = [[5,6],[7,8]];
in::bias = [[0,0],[-100,0]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

calc::lambda_flow pipeline(x, weights, bias) @device(bob) {
    x weights matmul product =
    product bias elemwise_add shifted =
    shifted relu activated =
    activated transpose result =
} return result;
```

The worker executes:

```text
matmul → elemwise_add → relu → transpose
```

```text
$ BARK_PASS=... maned-run remote_02_remote_pipeline.mnd --verify
flow 'pipeline' outputs:
result : [2x2] = [19, 0, 22, 50]
verify: PASS (compared local interpreter vs routed targets)
```

Sending one graph avoids returning intermediate tensors after every operation.
Only the declared flow output returns in MNRS.

## 5. Example 03: remote producer, local consumer

Save as `remote_03_remote_to_local.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=0;

in::a = [[1,2],[3,4]];
in::b = [[5,6],[7,8]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

calc::lambda_flow offload(a, b) @device(bob) {
    a b matmul remote_matrix =
} return remote_matrix;

calc::lambda_flow postprocess(remote_matrix) {
    remote_matrix tensor_sum total =
} return total;
```

The routed `offload` flow returns `remote_matrix`. The undecorated `postprocess`
flow has a parameter with the same name, which creates a dependency:

```text
Bob: matmul → remote_matrix
controller: decode remote_matrix → tensor_sum → total
```

![A terminal running examples 01 and 03 with --verify against a live worker: result 19, 22, 43, 50 and verify PASS; then remote_matrix 19, 22, 43, 50, total 134, verify PASS](assets/img/screens/remote-workers/offload-verify.png "Examples 01 and 03 against a Bark worker. The local postprocess flow consumes the worker's output.")

```text
$ BARK_PASS=... maned-run remote_03_remote_to_local.mnd --verify
flow 'offload' outputs:
remote_matrix : [2x2] = [19, 22, 43, 50]
flow 'postprocess' outputs:
total : [1] = [134]
verify: PASS (compared local interpreter vs routed targets)
```

This pattern is useful when a worker accelerates a large kernel but the final
operation is cheaper or available only in the local interpreter.

## 6. Example 04: chained remote jobs

Save as `remote_04_remote_dependency_chain.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=0;

in::a = [[1,2],[3,4]];
in::b = [[5,6],[7,8]];
in::bias = [[0,0],[-100,0]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

calc::lambda_flow produce(a, b) @device(bob) {
    a b matmul intermediate =
} return intermediate;

calc::lambda_flow consume(intermediate, bias) @device(bob) {
    intermediate bias elemwise_add shifted =
    shifted relu result =
} return result;
```

Both flows target Bob, but they remain separate jobs:

1. `produce` returns `intermediate`.
2. The controller decodes it.
3. `consume(intermediate, bias)` becomes ready.
4. The controller encodes `intermediate` into the second MNPK.

The worker keeps no state between the two: everything `consume` needs travels
in its own request.

```text
$ BARK_PASS=... maned-run remote_04_remote_dependency_chain.mnd --verify
flow 'produce' outputs:
intermediate : [2x2] = [19, 22, 43, 50]
flow 'consume' outputs:
result : [2x2] = [19, 22, 0, 50]
verify: PASS (compared local interpreter vs routed targets)
```

Use separate flows when orchestration, placement, or reuse matters. Keep a
straight-line pipeline in one flow when no such boundary is needed.

## 7. Example 05: large jobs and the async path

A request whose MNPK envelope is 64 KiB or more is not sent synchronously: the
client submits it as a job, polls the worker with backoff (50 ms doubling to
1 s), then fetches the result. This example makes four such jobs.

The script is too large to type — four 192×192 tensors and a dense one — so a
short Python program writes it. Save as `gen_async.py`:

```python
#!/usr/bin/env python3
"""Write async_slots.mnd: four independent flows, each sending a 192x192
tensor of five-digit values plus a 192x192 permutation matrix (~110 KiB)."""
HOST, SIZE, CHAIN = "192.0.2.10", 192, 24

def lit(m):
    return "[" + ",".join("[" + ",".join(map(str, r)) + "]" for r in m) + "]"

# Values up to 29401 need 16 bits on the wire; quantmax must stay in i16.
dense = [[1 + (r * 31 + c * 17) % 99 * 300 for c in range(SIZE)] for r in range(SIZE)]

def perm(shift):
    return [[1 if c == (r + shift) % SIZE else 0 for c in range(SIZE)] for r in range(SIZE)]

out = ["mnd::quantmax=30000;", "mnd::quantmin=-30000;", "mnd::quantres=0;", "",
       "device::bob {", f'    host = "{HOST}";', "    port = 4780;",
       '    user = "maned";', '    pass = env("BARK_PASS");', "}", "",
       f"in::A = {lit(dense)};"]
for i, shift in enumerate((1, 7, 19, 37), start=1):
    out.append(f"in::P{i} = {lit(perm(shift))};")
for i in range(1, 5):
    # A permutation only reorders columns, so 24 chained products stay bounded.
    out += ["", f"calc::lambda_flow job_{i}(A, P{i}) @device(bob) {{"]
    prev = "A"
    for k in range(1, CHAIN + 1):
        cur = f"result_{i}" if k == CHAIN else f"r{i}_{k}"
        out.append(f"    {prev} P{i} matmul {cur} =")
        prev = cur
    out.append(f"}} return result_{i};")
open("async_slots.mnd", "w").write("\n".join(out) + "\n")
print("wrote async_slots.mnd")
```

Set `HOST` to your worker, then generate and run. Each result is a 192×192
tensor printed in full, 36,864 values, so the run below cuts each line at 72
characters:

![A terminal: python3 gen_async.py writes async_slots.mnd, 506227 bytes; the run with --verify piped through cut prints four flows job_1 to job_4, each a 192x192 result, then verify PASS; real time 1.110 s](assets/img/screens/remote-workers/async-slots.png "Four 185 KB jobs on one worker, verified. This run took 1.1 s; the same command ranged from 1.1 s to 32 s on the test network.")

```text
$ python3 gen_async.py
wrote async_slots.mnd
$ wc -c async_slots.mnd
  506227 async_slots.mnd
$ time BARK_PASS=... maned-run async_slots.mnd --verify | cut -c1-72
flow 'job_1' outputs:
result_1 : [192x192] = [25201, 601, 5701, 10801, 15901, 21001, 26101, 15
flow 'job_2' outputs:
result_2 : [192x192] = [3601, 8701, 13801, 18901, 24001, 29101, 4501, 96
flow 'job_3' outputs:
result_3 : [192x192] = [18001, 23101, 28201, 3601, 8701, 13801, 18901, 2
flow 'job_4' outputs:
result_4 : [192x192] = [10801, 15901, 21001, 26101, 1501, 6601, 11701, 1
verify: PASS (compared local interpreter vs routed targets)

real	0m1.110s
user	0m0.171s
sys	0m0.016s
```

What to know about this example:

- **Each job's envelope is 185,202 bytes** (the client reports it with
  `MANED_PROBE_UPLOAD=1` in the environment), above the 64 KiB threshold, so
  all four go through submit/poll/fetch.
- **The four flows are independent but share a device**, so the controller
  sends them one at a time. To run them at the same time, give them
  different workers (example 06).
- **Narrow values shrink the envelope.** An earlier version of this example
  sent two 96×96 tensors of values under 100; the wire carries those at 8 bits,
  the envelope was 19 KB, and every job went synchronously. Size the threshold
  by the envelope, not by the tensor count.
- **`quantmax` must fit in 16 bits** on a routed flow. With
  `mnd::quantmax=1000000` the run stops with *quant directives do not fit the
  MNPK quant block (quantmin/quantmax must be in i16 to cross the wire)*.
- **Timing.** Five runs of the four jobs on the test network took 1.1 s to
  32 s; one job alone (`--flow job_1`, three runs) took 0.2 s to 15 s. The arithmetic is
  24 matmuls of 192×192 per job, a fraction of a second on the worker, so the
  spread is transfer time. Jobs of a few hundred bytes (examples 01–04) stay
  at about 0.1 s.

## 8. Example 06: two workers at once

Two flows with no dependency between them, on two different workers. The
second worker here is the local Bark VM, so the example runs with one Bark
machine; with two machines, give `alice` a `host` like `bob`'s. Save as
`remote_06_two_workers_parallel.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=0;

in::a = [[1,2],[3,4]];
in::b = [[5,6],[7,8]];
in::x = [[2,0],[0,2]];
in::y = [[3,4],[5,6]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

device::alice { host = "local"; }

calc::lambda_flow bob_job(a, b) @device(bob) {
    a b matmul bob_result =
} return bob_result;

calc::lambda_flow alice_job(x, y) @device(alice) {
    x y matmul alice_result =
} return alice_result;
```

```text
$ BARK_PASS=... maned-run remote_06_two_workers_parallel.mnd --verify
flow 'bob_job' outputs:
bob_result : [2x2] = [19, 22, 43, 50]
flow 'alice_job' outputs:
alice_result : [2x2] = [6, 8, 10, 12]
verify: PASS (compared local interpreter vs routed targets)
```

`bob_job` and `alice_job` are independent, so the controller sends them
concurrently: each device has its own job in flight. Do **not** declare one
worker under two aliases to get this effect — the two jobs collide on the one
worker and fail with `worker has no free job slots (BUSY)`.

A worker can also be found by discovery instead of an address. This form (a
fragment: it replaces the `alice` block above) matches the alias the worker
*advertises*, not a local nickname, and needs UDP broadcast to reach it — see
[section 12](#12-discovery-and-troubleshooting):

```mnd
device::alice {
    discover = true;
    user = "maned";
    pass = env("ALICE_PASS");
}
```

## 9. Example 07: cross-worker pipeline

Save as `remote_07_cross_worker_pipeline.mnd`:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=0;

in::a = [[1,2],[3,4]];
in::b = [[5,6],[7,8]];
in::bias = [[0,0],[-100,0]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

device::alice { host = "local"; }

calc::lambda_flow produce(a, b) @device(bob) {
    a b matmul intermediate =
} return intermediate;

calc::lambda_flow consume(intermediate, bias) @device(alice) {
    intermediate bias elemwise_add shifted =
    shifted relu result =
} return result;
```

```text
Bob produce(a,b) → intermediate
controller transfer
Alice consume(intermediate,bias) → result
```

![A terminal running remote_07_cross_worker_pipeline.mnd --verify: produce returns intermediate 19, 22, 43, 50 from the worker; consume returns result 19, 22, 0, 50 from the Bark VM; verify PASS](assets/img/screens/remote-workers/cross-worker.png "A tensor computed on a Bark machine, decoded by the controller, and sent on to a second worker (here the local Bark VM).")

```text
$ BARK_PASS=... maned-run remote_07_cross_worker_pipeline.mnd --verify
flow 'produce' outputs:
intermediate : [2x2] = [19, 22, 43, 50]
flow 'consume' outputs:
result : [2x2] = [19, 22, 0, 50]
verify: PASS (compared local interpreter vs routed targets)
```

The two jobs do not overlap because the second depends on the first. The benefit
is placement: each stage can run on the worker best suited to it.

## 10. Functional numerical algorithms

Maned's functional character is visible when computation is expressed as
immutable bindings and composition: every step consumes values and produces a new
value, with no hidden mutation. The worker graph does not yet execute a general
recursive list fold, so finite sequences are unrolled into explicit dataflow. The
complete graph is still offloaded as one remote job.

### Example 08: Markov-chain evolution

Save as `remote_08_markov_chain_forecast.mnd`:

```mnd
mnd::quantmax=30000;
mnd::quantmin=-30000;
mnd::quantres=0;

in::initial = [[10,0,0]];
in::transition = [[1,1,0],[0,1,1],[1,0,1]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

calc::lambda_flow forecast(initial, transition) @device(bob) {
    initial transition matmul state_1 =
    state_1 transition matmul state_2 =
    state_2 transition matmul state_3 =
    state_3 transition matmul state_4 =
    state_4 transition matmul state_5 =
} return state_1, state_3, state_5;
```

The transition function is applied five times:

```text
state_(t+1) = state_t matmul transition
```

Bindings `state_1` through `state_5` are immutable snapshots: a finite explicit
fold over the transition function. The example uses integer weights rather than
normalized floating-point probabilities.

```text
$ BARK_PASS=... maned-run remote_08_markov_chain_forecast.mnd --verify
flow 'forecast' outputs:
state_1 : [1x3] = [10, 10, 0]
state_3 : [1x3] = [20, 30, 30]
state_5 : [1x3] = [110, 100, 110]
verify: PASS (compared local interpreter vs routed targets)
```

### Example 09: Hidden Markov Model forward algorithm

Save as `remote_09_hidden_markov_forward.mnd`:

```mnd
mnd::quantmax=30000;
mnd::quantmin=-30000;
mnd::quantres=0;

in::initial = [[6,3,1]];
in::transition = [[2,1,1],[1,2,1],[1,1,2]];
in::emission_0 = [[2,1,1]];
in::emission_1 = [[1,2,1]];
in::emission_2 = [[2,1,2]];
in::emission_3 = [[1,2,1]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

calc::lambda_flow forward(initial, transition, emission_0, emission_1,
                          emission_2, emission_3) @device(bob) {
    initial emission_0 elemwise_mul alpha_0 =
    alpha_0 transition matmul predicted_1 =
    predicted_1 emission_1 elemwise_mul alpha_1 =
    alpha_1 transition matmul predicted_2 =
    predicted_2 emission_2 elemwise_mul alpha_2 =
    alpha_2 transition matmul predicted_3 =
    predicted_3 emission_3 elemwise_mul alpha_3 =
} return alpha_0, alpha_1, alpha_2, alpha_3;
```

For each observation:

```text
predicted_t = alpha_(t-1) matmul transition
alpha_t = predicted_t elemwise_mul emission_t
```

The initial state is multiplied by `emission_0`; three later observations apply
the transition/emission composition. Scores remain unnormalized integer weights,
preserving exact worker/local comparison without unsupported normalization.

```text
$ BARK_PASS=... maned-run remote_09_hidden_markov_forward.mnd --verify
flow 'forward' outputs:
alpha_0 : [1x3] = [12, 3, 1]
alpha_1 : [1x3] = [28, 38, 17]
alpha_2 : [1x3] = [222, 121, 200]
alpha_3 : [1x3] = [765, 1328, 743]
verify: PASS (compared local interpreter vs routed targets)
```

For Baum-Welch training and decoding rather than one forward pass, use
`calc::ml::hmm` ([Machine learning](guides/machine-learning.html#hidden-markov-model)).

### Example 10: Kalman prediction

Save as `remote_10_kalman_prediction.mnd`:

```mnd
mnd::quantmax=30000;
mnd::quantmin=-30000;
mnd::quantres=0;

in::x_0 = [[0,1]];
in::F = [[1,1],[0,1]];
in::u = [[1,0]];
in::P_0 = [[1,0],[0,1]];
in::Q = [[1,0],[0,1]];

device::bob {
    host = "192.0.2.10";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

calc::lambda_flow predict(x_0, F, u, P_0, Q) @device(bob) {
    F transpose F_t =

    x_0 F matmul x_1_raw =
    x_1_raw u elemwise_add x_1 =
    F P_0 matmul FP_1 =
    FP_1 F_t matmul P_1_raw =
    P_1_raw Q elemwise_add P_1 =

    x_1 F matmul x_2_raw =
    x_2_raw u elemwise_add x_2 =
    F P_1 matmul FP_2 =
    FP_2 F_t matmul P_2_raw =
    P_2_raw Q elemwise_add P_2 =
} return x_1, P_1, x_2, P_2;
```

The example composes two pure state/covariance prediction steps:

```text
x' = x F + u
P' = F P F^T + Q
```

Every predicted state and covariance receives a new binding. Measurement
correction is intentionally omitted because Bark does not advertise matrix
inverse.

```text
$ BARK_PASS=... maned-run remote_10_kalman_prediction.mnd --verify
flow 'predict' outputs:
x_1 : [1x2] = [1, 1]
P_1 : [2x2] = [3, 1, 1, 2]
x_2 : [1x2] = [2, 2]
P_2 : [2x2] = [8, 3, 3, 3]
verify: PASS (compared local interpreter vs routed targets)
```

Choose algorithms whose primitives exist in both the local evaluator and target
worker, then use `--verify` as an executable equivalence check.

## 11. Sync, async, and capability checks

Before sending work, Maned queries `/api/status`, checks protocol compatibility,
payload limits, the register file, and required operation mnemonics.

| Request size | Client path |
|---|---|
| Envelope below 64 KiB | Synchronous `/api/execute?mode=sync` |
| 64 KiB or above | Async submission, job polling, then result fetch |

The threshold is a client policy, not a language semantic, and it applies to
the encoded envelope, after narrow values are packed (example 05). A worker
can still reject an unsupported operation or oversized payload. The binary IR
remote set covers matrix multiplication, arithmetic, comparisons and logic,
activations, convolution and pooling, normalization, reshape/split/concat,
transpose and the packed matmul — the `ops` list in the worker's
`/api/status` response is the final capability check.

## 12. Discovery and troubleshooting

Workers answer a UDP broadcast on port 4781. On a LAN that passes broadcast,
list them with:

```bash
maned-run devices
maned-run devices --probe 192.0.2.10 --timeout 2000
```

`--probe HOST` adds a unicast probe to that host; it goes to the **discovery
port, 4781**, not the HTTP port. Writing `--probe HOST:4780` sends the probe to
the HTTP port, where nothing answers it.

Discovery is a convenience, not a requirement. Where UDP does not reach the
worker — another subnet, a VPN, a virtual machine behind a TCP port forward,
as for the worker used on this page — `devices` finds nothing, but naming the
host in a `device::` block works, because routed jobs use HTTP only:

![A terminal: curl to the worker's /api/status returns its JSON (alias bark, jobs_capacity 4, the list of ops, max_payload 16777216, ir 3, rf_slots 4096, brand Intel Core 7 240H); maned-run devices --probe 192.0.2.10 then prints no devices found](assets/img/screens/remote-workers/status-and-probe.png "The worker answers HTTP but not discovery: its UDP port is not forwarded. Every example on this page ran against it by address.")

When the worker does not answer at all, a routed flow falls back to the local
Bark VM and says so; `--no-vm-fallback` turns that into the error. `offline.mnd`
is example 01's program with `port = 4799`, where nothing listens:

![A terminal: maned-run offline.mnd prints r 19, 22, 43, 50, then notice: device bob unreachable, executed on local Bark VM (results exact); with --no-vm-fallback it prints error: flow mm: GET /api/status on 192.0.2.10:4799 failed: connect_failed](assets/img/screens/remote-workers/unreachable.png "An unreachable worker: fallback to the Bark VM by default, an error with --no-vm-fallback.")

| Failure | Meaning/action |
|---|---|
| `connect_failed` during status | Worker is offline, service stopped, host changed, or network is unavailable. `curl -s http://HOST:4780/api/status` tells you which side the problem is on. |
| `notice: device ... unreachable - executed on local Bark VM` | The same, with the fallback on: the results are exact, but they did not come from the worker. Pass `--no-vm-fallback` when they must. |
| `assuming ABI v1 (256 registers)` then `compiles to N values, but the target register file has 256 slots` | The worker did not answer, and a large flow (a routed `calc::ml::` fit, for one) was refused against the old 256-slot limit before the fallback could run. Fix reachability, not the flow. |
| No worker with alias | Discovery received no matching `alias`; check the worker's advertised name, and that UDP 4781 reaches it. |
| `worker rejected the credentials (AUTH_FAILED)` | Check `user`, and that the password variable is exported in this shell. A `401 AUTH_REQUIRED` on every authenticated route from a worker whose login succeeded used to mean a header-name mismatch: kernels built from bark master match `X-Caramel-Token`, the coordinator sent `X-Maned-Token`. Since lang_128 the coordinator sends both (transitional — removed once rex and bob run kernels rebuilt from a bark that carries the rename). |
| `worker has no free job slots (BUSY)` | Another job holds the worker — another controller, or a second alias for the same worker in your script. |
| `quant directives do not fit the MNPK quant block` | `quantmin`/`quantmax` must be in 16-bit range on a routed flow. |
| Unsupported operation | Split the pipeline, use a local flow, or deploy compatible worker support. |
| Payload too large | Reduce inputs or adapt the worker's advertised limit. |
| Poll timeout | Inspect worker job state and workload size. |
| Verification mismatch | Compare quantization, dtype, operation semantics, and output ordering. |

Do not edit computation logic in response to `connect_failed`: first rerun
example 01, a program known to work, and probe `/api/status`, to distinguish
a worker outage from a script regression.

## 13. Validation record

Run on **2026-12-06** with Maned 0.4.3 (`maned-run --version`: build
734ec0b) against one Bark 0.4.3 worker, 4 cores, AVX2, reached by address
(UDP discovery not forwarded), and the Bark VM 0.4.3.

| Example | Result |
|---|---|
| 01 | `--verify` PASS, `[19,22,43,50]`; 0.1 s warm |
| 02 | `--verify` PASS, `[19,0,22,50]` |
| 03 | Remote → local; total `134`; `--verify` PASS |
| 04 | Both remote jobs; final `[19,22,0,50]`; `--verify` PASS |
| 05 | Four 185,202-byte async jobs; `--verify` PASS; 1.1–32 s |
| 06 | Worker + Bark VM concurrently; `--verify` PASS |
| 07 | Worker → controller → Bark VM; `--verify` PASS |
| 08 | `--verify` PASS |
| 09 | `--verify` PASS |
| 10 | `--verify` PASS |

Examples 06 and 07 were run with the Bark VM as the second worker; with two
Bark machines they are unchanged except for `alice`'s device block.

## 14. The Bark VM: a worker without hardware

When no bark machine is on the network, the same programs run on the
**Bark VM** — a hosted build of the worker's real compute core
(`bark/kernel/ir_exec.c` + the MNPK codec + the scalar kernels), so results
are bit-identical to hardware by construction (it byte-matches the same
golden fixtures firmware must match).

The VM ships **inside the Maned toolchain** as of 0.2.1 — `bark-vm` lands in
`bin/` next to `maned-run` (the release tarballs also carry a
`maned-bark-here` alias; the Homebrew install has `bark-vm` only, and
`bark-vm --here` is the same thing), so a plain install has everything
`host = "local"` needs. Two ways to use it:

1. **Interactive** — run `bark-vm --here` (or `maned-bark-here`) in a
   terminal. You get the bark machine console (status faceplate, [R]eboot /
   [P] setup / [L]og action keys, live job log; identity persists to
   `~/.maned/bark-vm-identity`) and it listens on
   `~/.maned/bark-vm.sock`. Any `host = "local"` flow connects there and
   its jobs appear on the console as they execute.
2. **Headless** — do nothing: maned-run spawns a private `bark-vm` child
   per run when no instance is listening. Point it at the binary with the
   device's `vm` field, `$MANED_BARK_VM`, or `PATH`. Without one you get
   *cannot spawn the Bark VM ('bark-vm'): No such file or directory*.

Routing and verification are the standard forms. `--device local` sends every
flow of a script to the VM, whatever its `device::` blocks say:

```text
$ maned-run remote_02_remote_pipeline.mnd --device local --verify
flow 'pipeline' outputs:
result : [2x2] = [19, 0, 22, 50]
verify: PASS (compared local interpreter vs Bark VM)
```

An unreachable network worker auto-falls back to the VM with a notice
([section 12](#12-discovery-and-troubleshooting); `--no-vm-fallback` to
disable). The VM is deliberately scalar and single-threaded: it is the
reference oracle, and `--verify` against it is an exact-equality check, the
same as against hardware.
