# How to mock a mockingbird using Maned

*A tutorial in one idea, told in eight small programs: the combinator birds of
Raymond Smullyan's* To Mock a Mockingbird *written in Maned, from the first
line you read to the one bird the language refuses to let you write, and what
it gives you instead. Every program on this page is complete, and every
output was produced by running it.*

> **Everything is on this page.** Each program appears in full, under the file
> name it has in this folder, so you can read the whole tutorial without
> opening anything else. To run one, save it under that name and call
> `maned-run`, or clone the repository and let `sh check.sh` run them all
> against the recorded outputs. It needs Maned 0.4.3 or newer and nothing else.

## The forest

In Smullyan's book, a forest is full of birds. Call out the name of a bird
`x` to a bird `A`, and `A` answers with the name of some bird, written `A x`.
Each species answers by its own rule:

- the **kestrel** `K`, told `x` and then `y`, always answers `x`;
- the **identity** bird `I` answers whatever you called;
- the **mockingbird** `M`, told `x`, answers what `x` would answer if you called
  `x` to `x` itself: `M x = x x`.

The birds are **combinators**: functions whose only ingredients are their own
arguments. Written in the λ-calculus, `K = λx.λy. x` and `M = λx. x x`. A
handful of them is enough to express every computation there is, and the
mockingbird is the key to the most famous one: the sage bird `Y`, which gives
you recursion.

So the title is a real question. Maned's
[lambda calculus page](https://maned-lang.com/guides/lambda-calculus.html) makes a striking claim:
*in a postfix language the stack operators are the combinators*. If that is
true, the whole forest should be writable in Maned. This tutorial writes it,
bird by bird, until it reaches the mockingbird, and the mockingbird is where
the language says no. The reason it says no is the most interesting thing on
the page.

## What you build

| File | Part | What it shows |
|---|---|---|
| `01_reading.mnd` | [Reading a line](#reading-a-line-of-maned) | how a line of Maned is read: values, then operation, then the new name |
| `02_stack.mnd` | [The stack](#the-stack-and-the-six-words-that-rearrange-it) | the six stack words, step by step |
| `03_birds.mnd` | [The birds](#the-birds-you-write-instead-of-call) | `I K KI W C B T` as the shape of an expression |
| `04_starling.mnd` | [The starling](#the-starling-derived) | `S`, which the documentation does not spell, derived and checked |
| `05_booleans.mnd` | [Booleans](#booleans-that-choose) | Church booleans as 0/1 masks; `NOT AND OR` as λ-terms |
| `06_numerals.mnd` | [Numerals](#numbers-that-repeat) | Church numerals as `repeat(n)` |
| `07_mockingbird.py` | [The mockingbird](#the-mockingbird) | the bird Maned refuses, in Python, and what it costs there |
| `08_fuel.mnd` | [Recursion with fuel](#recursion-with-fuel) | `@unroll(n)`: what Maned gives instead of `Y` |
| `refused/` | [What refuses](#everything-maned-refuses-and-why) | seven programs that must be refused |
| `check.sh` | | runs everything and compares with `expected/` |

## Run it

You need Maned 0.4.3 or newer ([install guide](https://maned-lang.com/install.html)):
`maned-run --version` should say so. Maned runs on Linux and macOS; on Windows,
use WSL. From a fresh clone:

```sh
git clone https://github.com/FabianoDicheti/maned-lang-docs.git
cd maned-lang-docs/tutorials/community/logica-do-calculo-lambda-combinadores/en
sh check.sh                          # every program, against expected/
```

Expected output:

```text
programs
  ok    01_reading
  ok    02_stack
  ok    03_birds
  ok    04_starling
  ok    05_booleans
  ok    06_numerals
  ok    08_fuel
  ok    06_numerals.x10
  ok    08_fuel.factorial_7
  ok    08_fuel.factorial_13
  ok    08_fuel.factorial_13_trap
  ok    08_fuel.direct_12
  ok    08_fuel.fibonacci_31
  ok    07_mockingbird
refused (each one MUST be refused, with the message on its first line)
  ok    refused/01_kestrel_by_name.mnd
  ok    refused/02_ycombinator.mnd
  ok    refused/03_anonymous_lambda.mnd
  ok    refused/04_mutual_recursion.mnd
  ok    refused/05_self_call_without_unroll.mnd
  ok    refused/06_repeat_zero.mnd
  ok    refused/07_mockingbird.mnd
21 ok, 0 failed
```

Any program also runs on its own:

```sh
maned-run 03_birds.mnd
maned-run 08_fuel.mnd --flow factorial --in n=7
```

The Python part of `check.sh` runs only where `python3` is installed; without
it, that line says `skip` and the count is 20.

## Reading a line of Maned

Before any bird, one habit has to become automatic, because every line in this
tutorial has the same shape:

```text
<values and operations, in postfix>   <new name>   =
```

Operands come first, then the operation, and the **name at the end is where the
result goes**. A word on its own is a value, either a parameter or an earlier
result. A word followed by `=` is a *new* name being bound. Nothing is ever a
"loose word": `x same =` does not call a function named `same`, it reads "take
`x`, and call it `same`".

`01_reading.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::x = [[10,20],[30,40]];
in::y = [[99, 1],[ 7,77]];

calc::lambda_flow reading(x, y) {
    x same =                          # one value, no operation: just a new name
    x y elemwise_add total =          # two values, then the op, then the name
    total 2 mul doubled =             # a result is a value like any other
    x y elemwise_add 2 mul in_one =   # the same thing without naming the middle
} return same, total, doubled, in_one;
```

```text
flow 'reading' outputs:
same : [2x2] = [10, 20, 30, 40]
total : [2x2] = [109, 21, 37, 117]
doubled : [2x2] = [218, 42, 74, 234]
in_one : [2x2] = [218, 42, 74, 234]
```

The three `mnd::` lines are the quantization preamble every program carries:
the range inputs may take and the number of decimal places (zero: these are
plain integers). The `in::` lines give the inputs. `calc::lambda_flow` is a
named function, the *flow*, and `return` lists what it outputs.

The last line is the one to dwell on. `doubled` and `in_one` are the same
number, because postfix needs no parentheses and no intermediate names: the
order you write the tokens in *is* the order things happen. Keep that in mind;
it is about to become the bluebird.

## The stack, and the six words that rearrange it

Reading left to right, every value is **pushed** onto a stack, and every
operation **pops** what it needs and pushes its result. A binary operation
takes the second-from-top as its left operand and the top as its right one, so
`a b elemwise_sub` is `a − b`.

Six words rearrange the stack without computing anything:

| Word | Before → after |
|---|---|
| `dup` | `a` → `a a` |
| `drop` | `a b` → `a` |
| `swap` | `a b` → `b a` |
| `over` | `a b` → `a b a` |
| `rot` | `a b c` → `b c a` (the third one comes to the top) |
| `-rot` | `a b c` → `c a b` (the top one goes to the third place) |

The documentation's example uses `a = 100`, `b = 20`, `c = 3`. Each line below
is independent and starts from an empty stack. **The first three lines push only
`a` and `b`; the last two push `a`, `b` and `c`.** That detail is easy to miss
and makes the table look inconsistent if you do.

`02_stack.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::a = 100;
in::b = 20;
in::c = 3;

calc::lambda_flow stack(a, b, c) {
    a b elemwise_sub plain =                            #  a b       -> a - b
    a b swap elemwise_sub with_swap =                   #  b a       -> b - a
    a b over elemwise_sub swap drop with_over =         #  a b a     -> a (b - a) -> b - a
    a b c rot elemwise_sub swap drop with_rot =         #  b c a     -> b (c - a) -> c - a
    a b c -rot elemwise_sub swap drop with_minus_rot =  #  c a b     -> c (a - b) -> a - b
} return plain, with_swap, with_over, with_rot, with_minus_rot;
```

```text
flow 'stack' outputs:
plain : scalar = 80
with_swap : scalar = -80
with_over : scalar = -80
with_rot : scalar = -97
with_minus_rot : scalar = 80
```

Follow the `rot` line one token at a time:

| Token | Stack after it |
|---|---|
| `a` | `100` |
| `b` | `100 20` |
| `c` | `100 20 3` |
| `rot` | `20 3 100` |
| `elemwise_sub` | `20 -97` (that is `3 − 100`) |
| `swap` | `-97 20` |
| `drop` | `-97` |

The `swap drop` at the end throws away the value left underneath, so that
exactly one value remains for the name. Look at that pair, *swap, then drop*,
because it is the next part's kite.

## The birds you write instead of call

Here is the claim made concrete. Every bird below is not a function you call
but a **shape** you write:

| Bird | λ-term | Maned postfix | In words |
|---|---|---|---|
| identity `I` | `λx. x` | `x` | the value itself |
| kestrel `K` | `λx.λy. x` | `x y drop` | keep the first |
| kite `KI` | `λx.λy. y` | `x y swap drop` | keep the second |
| warbler `W` | `λf.λx. f x x` | `x dup f` | feed `x` to `f` twice |
| cardinal `C` | `λf.λx.λy. f y x` | `x y swap f` | flip the arguments |
| bluebird `B` | `λf.λg.λx. f (g x)` | `x g f` | composition |
| thrush `T` | `λx.λf. f x` | `x f` | postfix itself |

`03_birds.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::x = [[10,20],[30,40]];
in::y = [[99, 1],[ 7,77]];

calc::lambda_flow birds(x, y) {
    x same =                                    # I  : the value itself
    x y drop kestrel_keeps_x =                  # K  : push both, drop the second
    x y swap drop kite_keeps_y =                # KI : swap first, then drop

    x dup elemwise_add warbler_doubles =        # W  : f = add,    x + x
    x dup matmul warbler_squares =              # W  : f = matmul, x . x

    x y elemwise_sub cardinal_before =          # f x y = x - y
    x y swap elemwise_sub cardinal_after =      # C  : f y x = y - x

    x transpose relu bluebird_composes =        # B  : g = transpose, then f = relu
    x transpose thrush_applies =                # T  : x f - postfix itself
} return same, kestrel_keeps_x, kite_keeps_y, warbler_doubles,
         warbler_squares, cardinal_before, cardinal_after, bluebird_composes,
         thrush_applies;
```

```text
flow 'birds' outputs:
same : [2x2] = [10, 20, 30, 40]
kestrel_keeps_x : [2x2] = [10, 20, 30, 40]
kite_keeps_y : [2x2] = [99, 1, 7, 77]
warbler_doubles : [2x2] = [20, 40, 60, 80]
warbler_squares : [2x2] = [700, 1000, 1500, 2200]
cardinal_before : [2x2] = [-89, 19, 23, -37]
cardinal_after : [2x2] = [89, -19, -23, 37]
bluebird_composes : [2x2] = [10, 30, 20, 40]
thrush_applies : [2x2] = [10, 30, 20, 40]
```

Three things to notice:

- **The bluebird costs nothing.** `x transpose relu` *is* `relu(transpose(x))`:
  writing `g` and then `f` is composition. `B`, `T` and `I` are not functions
  you apply; they are the notation.
- **The `f` in `W`, `C`, `B` is an operation written in the code**, not a value
  passed in. Maned is first-order: a value is an integer tensor, never a
  function. The combinator becomes the shape of the expression. Remember this
  sentence; it is the whole reason the mockingbird will fail.
- **You cannot call a bird by name.** The names are reserved, so even
  `kestrel =` as a result name is a redefinition error, and calling one is
  refused:

```text
parse error [9:9] combinator 'kestrel' in a flow body is not executable yet
(lambda expressions are not accepted inside a flow body). Use the postfix
stack-op spelling instead.
```

That last sentence is exactly right: `x y drop` *is* the kestrel. Nothing is
missing from your program.

## The starling, derived

The starling `S = λf.λg.λx. f x (g x)` is the other half of the famous pair:
`S` and `K` alone are enough to build every other bird. The documentation gives
no postfix spelling for it, so here is one, derived from what `S` does: **one
value, used twice, once as it is and once transformed by `g`, and the two
combined by `f`**.

```text
x dup g f
```

`dup` hands over `x` twice, `g` consumes the copy on top, and `f` receives `x`
and `g x`. For example, with `f = add` and `g = relu`, `z dup relu
elemwise_add` is `z + relu(z)`. And with `f = drop`, which is the kestrel, `g`
is computed and thrown away: `S K g = I`, the identity, built from the other two.

How do you check a law about functions without being able to compare functions?
**By computing.** `==` returns a 0/1 mask, so an output made only of 1s says the
law held for that input. It is a check, not a proof.

`04_starling.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::x = [[10,20],[30,40]];
in::y = [[99, 1],[ 7,77]];

calc::lambda_flow starling_at_work(x, y) {
    x y elemwise_sub z =                        # some negatives, so relu does something
    z dup relu elemwise_add starling_z =        # S : f = add, g = relu -> z + relu(z)
    z dup relu drop skk_is_identity =           # S K g = I : relu(z) is computed, dropped
} return z, starling_z, skk_is_identity;

calc::lambda_flow laws(x, y) {
    x y drop x == law_k =                                     # K x y = x
    x y swap drop y == law_ki =                               # KI x y = y
    x dup elemwise_add x 2 mul == law_w =                     # W (+) x = x + x
    x y swap elemwise_sub y x elemwise_sub == law_c =         # C f x y = f y x
    x dup relu elemwise_add x x relu elemwise_add == law_s =  # S f g x = f x (g x)
    x dup relu drop x == law_skk =                            # S K K = I
} return law_k, law_ki, law_w, law_c, law_s, law_skk;
```

```text
flow 'starling_at_work' outputs:
z : [2x2] = [-89, 19, 23, -37]
starling_z : [2x2] = [-89, 38, 46, -37]
skk_is_identity : [2x2] = [-89, 19, 23, -37]
flow 'laws' outputs:
law_k : [2x2] = [1, 1, 1, 1]
law_ki : [2x2] = [1, 1, 1, 1]
law_w : [2x2] = [1, 1, 1, 1]
law_c : [2x2] = [1, 1, 1, 1]
law_s : [2x2] = [1, 1, 1, 1]
law_skk : [2x2] = [1, 1, 1, 1]
```

`relu` leaves positives alone and turns negatives into 0, so `starling_z`
doubles the positive entries and keeps the negative ones. The flow is called
`starling_at_work` and not `starling` for the reason above: the bird's name is
reserved.

## Booleans that choose

In the λ-calculus, **true is the kestrel and false is the kite**. `if c then a
else b` is just `c a b`: the boolean chooses by *being* a function that returns
one of its two arguments.

A Maned value cannot be a function, so a predicate returns a **0/1 mask**
instead, and the choice becomes arithmetic with no branch:

```text
pick(c, a, b)  =  c*a + (1-c)*b        c = 1 behaves as K, c = 0 as KI
```

With `pick` as the IF, the logical operators are *literally* the classic
λ-terms, written in postfix:

| Operator | λ-term | Postfix |
|---|---|---|
| `NOT p` | `p FALSE TRUE` | `p 0 1 pick` |
| `AND p q` | `p q p` | `p q p pick` |
| `OR p q` | `p p q` | `p dup q pick` |

The `p p` of `OR` is the warbler's `dup`: the λ-term really does use `p` twice.
And since the inputs are vectors, the four rows of a truth table run at once.

`05_booleans.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::p = [1, 1, 0, 0];          # every combination of p and q at once:
in::q = [1, 0, 1, 0];          # the truth table is a vector
in::x = [[10,20],[30,40]];
in::y = [[99, 1],[ 7,77]];

# IF = λc.λa.λb. c a b
calc::lambda_flow pick(c, a, b) {
    c a elemwise_mul k_branch =               # the TRUE branch, switched on by c
    1 c sub b elemwise_mul ki_branch =        # the FALSE branch, switched on by 1-c
    k_branch ki_branch elemwise_add r =
} return r;

calc::lambda_flow truth_table(p, q) {
    p 0 1 pick not_p =                        # NOT p   = p FALSE TRUE
    p q p pick p_and_q =                      # AND p q = p q p
    p dup q pick p_or_q =                     # OR  p q = p p q
} return p, q, not_p, p_and_q, p_or_q;

calc::lambda_flow church_if(x, y) {
    1 x y pick one_picks_x =                  # K x y  = x
    0 x y pick zero_picks_y =                 # KI x y = y

    x y > c =                                 # a predicate: 1 where x > y
    c x y pick larger =                       # IF (x>y) x y = elementwise max
    c x y swap pick smaller =                 # C swaps the branches: min
} return one_picks_x, zero_picks_y, c, larger, smaller;

# The Church versions agree with Maned's native operators.
calc::lambda_flow laws(p, q, x, y) {
    p 0 1 pick p not == law_not =
    p q p pick p q and == law_and =
    p dup q pick p q or == law_or =
    1 x y pick x == law_true_is_k =
    0 x y pick y == law_false_is_ki =
    x y > x y swap pick  x y > not x y pick == law_cardinal_is_not =
} return law_not, law_and, law_or, law_true_is_k, law_false_is_ki,
         law_cardinal_is_not;
```

```text
flow 'truth_table' outputs:
p : [4] = [1, 1, 0, 0]
q : [4] = [1, 0, 1, 0]
not_p : [4] = [0, 0, 1, 1]
p_and_q : [4] = [1, 0, 0, 0]
p_or_q : [4] = [1, 1, 1, 0]
flow 'church_if' outputs:
one_picks_x : [2x2] = [10, 20, 30, 40]
zero_picks_y : [2x2] = [99, 1, 7, 77]
c : [2x2] = [0, 1, 1, 0]
larger : [2x2] = [99, 20, 30, 77]
smaller : [2x2] = [10, 1, 7, 40]
flow 'laws' outputs:
law_not : [4] = [1, 1, 1, 1]
law_and : [4] = [1, 1, 1, 1]
law_or : [4] = [1, 1, 1, 1]
law_true_is_k : [2x2] = [1, 1, 1, 1]
law_false_is_ki : [2x2] = [1, 1, 1, 1]
law_cardinal_is_not : [2x2] = [1, 1, 1, 1]
```

`pick` is called like any operation: its operands first, then its name. The
`swap` in the last line of `church_if` is the cardinal: it exchanges the two
branches, and max becomes min without touching the predicate. The `laws` flow
checks, by computing, that every Church operator here agrees with Maned's
native `not`, `and` and `or`.

**Keep one fact for later.** `pick` computes `c*a` *and* `(1-c)*b`, always. Both
branches are evaluated, whichever one is chosen. In most programs that is
harmless. In the mockingbird's story it decides everything.

## Numbers that repeat

A Church numeral is "do `f`, *n* times": `3 = λf.λx. f (f (f x))`. Maned has
exactly that construct, `repeat(n)`, so the bridge is direct:

| Church | Maned |
|---|---|
| `ZERO = λf.λx. x` | just `x` (`repeat(0)` is refused: the bound is 1..256) |
| `THREE f x = f (f (f x))` | `repeat(3): x f x = end` |
| `SUCC n = λf.λx. f (n f x)` | `x three plus_one` (the bluebird again: one after the other) |
| `ADD m n = λf.λx. m f (n f x)` | `x three two` |
| `MUL m n = λf. m (n f)` | `repeat(2): x three x = end` (repeat a block) |
| `POW m n = n m` | `repeat(3): u double u = end`, with `double = x dup add` (the warbler) |

`06_numerals.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::x = 0;
in::u = 1;

# The f for counting: "plus one". Doing it n times from 0 gives the integer n.
calc::lambda_flow plus_one(x) {
    x 1 add y =
} return y;

# The f for powers: the warbler applied to addition (x + x).
calc::lambda_flow double(x) {
    x dup add y =
} return y;

calc::lambda_flow one(x) {
    repeat(1):
      x plus_one x =
    end
} return x;

calc::lambda_flow two(x) {
    repeat(2):
      x plus_one x =
    end
} return x;

calc::lambda_flow three(x) {
    repeat(3):
      x plus_one x =
    end
} return x;

# MUL TWO THREE = TWO (THREE f): repeat twice the block "f, three times"
calc::lambda_flow two_times_three(x) {
    repeat(2):
      x three x =
    end
} return x;

# POW TWO THREE = THREE TWO: double, three times -> 2^3
calc::lambda_flow two_to_the_three(u) {
    repeat(3):
      u double u =
    end
} return u;

# The same THREE written as bounded recursion: @unroll(3) is the numeral 3.
@unroll(3)
calc::lambda_flow count(x) {
    x plus_one y =
    y count out =
} return out;

calc::lambda_flow numerals(x, u) {
    x zero =                                  # ZERO f x = x
    x one n1 =
    x two n2 =
    x three n3 =
    x three plus_one succ_three =             # SUCC 3 = 4
    x three two three_plus_two =              # ADD 3 2 = 5
    x two_times_three two_x_three =           # MUL 2 3 = 6
    u two_to_the_three power =                # POW 2 3 = 8
    x count unroll_3 =                        # @unroll(3) = 3
} return zero, n1, n2, n3, succ_three, three_plus_two, two_x_three,
         power, unroll_3;

# Laws that hold for ANY x (run with --in x=10 to see).
calc::lambda_flow laws(x, u) {
    x three plus_one x 4 add == law_succ =
    x three two x two three == law_add_commutes =
    x two_times_three x three three == law_mul_is_composition =
    x count x three == law_unroll_is_numeral =
    u two_to_the_three u 8 mul == law_pow =
} return law_succ, law_add_commutes, law_mul_is_composition,
         law_unroll_is_numeral, law_pow;
```

The `numerals` flow applies each numeral to `x`, and `laws` checks a few
identities between them:

```text
flow 'numerals' outputs:
zero : scalar = 0
n1 : scalar = 1
n2 : scalar = 2
n3 : scalar = 3
succ_three : scalar = 4
three_plus_two : scalar = 5
two_x_three : scalar = 6
power : scalar = 8
unroll_3 : scalar = 3
flow 'laws' outputs:
law_succ : scalar = 1
law_add_commutes : scalar = 1
law_mul_is_composition : scalar = 1
law_unroll_is_numeral : scalar = 1
law_pow : scalar = 1
```

Inside `repeat`, `x f x =` reads "apply `f` to `x` and call the result `x`
again": every name a `repeat` body assigns carries over to the next round.
Run it with `--in x=10` and every count moves by 10, because a numeral is the
*number of times*, not the starting point.

And here is the honest limit, the first hint of the mockingbird. A real Church
numeral **takes `f` as an argument**. In Maned `f` is fixed in the code and `n`
must be a literal known when the program compiles, so each numeral is its own
flow: a macro, not a value. There is no `PRED`, and no numeral computed while
the program runs. In exchange, everything always terminates.

## The mockingbird

Now the title. The mockingbird is `M = λx. x x`: take a bird and call it with
itself. In Maned, it is a reserved name, and it refuses:

```text
parse error [10:7] combinator 'mockingbird' in a flow body is not executable yet
(lambda expressions are not accepted inside a flow body). Use the postfix
stack-op spelling instead.
```

And this time there is no postfix spelling to use instead. Every bird so far was
a shape around operations fixed in the code. `x x` needs `x` to be a *function*
you can hand to itself, and a Maned value is always an integer tensor. **There is
nothing to apply.**

To see what the language is protecting you from, go to a language where the
mockingbird can be written. `07_mockingbird.py` is plain Python, standard
library only, and this is all of it:

```python
"""07_mockingbird.py - The mockingbird, where it CAN be written.

Maned refuses the mockingbird (see refused/07_mockingbird.mnd): its values are
integer tensors, never functions, so nothing can be applied to itself. Python
has functions as values, so here M can be written - and this file shows what
it costs. Standard library only:

    python3 07_mockingbird.py
"""

# --- The mockingbird: M x = x x ------------------------------------------------
I = lambda x: x                        # identity
M = lambda x: x(x)                     # mockingbird: answer as x would answer x


# --- The sage bird, built from the mockingbird's trick ------------------------
# Y f = (λx. f (x x)) (λx. f (x x))  - each x x is M in disguise.
Y = lambda f: (lambda x: f(x(x)))(lambda x: f(x(x)))

# Z: the same, with x x wrapped in a promise (λv. x x v).
Z = lambda f: (lambda x: f(lambda v: x(x)(v)))(lambda x: f(lambda v: x(x)(v)))


# A recipe with a hole: "factorial, if someone hands me factorial".
def fact_step(rec):
    return lambda n: 1 if n == 0 else n * rec(n - 1)


# --- Church numerals and booleans, to make the IF a function too ----------------
TRUE = lambda a: lambda b: a           # kestrel
FALSE = lambda a: lambda b: b          # kite
IF = lambda c: lambda a: lambda b: c(a)(b)                    # strict: a and b computed first
LAZY_IF = lambda c: lambda a: lambda b: c(a)(b)()             # a and b are thunks
ZERO = lambda f: lambda x: x
SUCC = lambda n: lambda f: lambda x: f(n(f)(x))
MUL = lambda m: lambda n: lambda f: m(n(f))
IS_ZERO = lambda n: n(lambda _: FALSE)(TRUE)
PRED = lambda n: lambda f: lambda x: n(lambda g: lambda h: h(g(f)))(lambda _: x)(lambda u: u)
to_int = lambda n: n(lambda k: k + 1)(0)
ONE = SUCC(ZERO)


def church(k):
    n = ZERO
    for _ in range(k):
        n = SUCC(n)
    return n


# Factorial on Church numerals, with the IF as an ordinary function...
strict_fact_step = lambda rec: lambda n: IF(IS_ZERO(n))(ONE)(MUL(n)(rec(PRED(n))))
# ...and with both branches wrapped in thunks.
lazy_fact_step = lambda rec: lambda n: LAZY_IF(IS_ZERO(n))(lambda: ONE)(lambda: MUL(n)(rec(PRED(n))))


def show(code):
    try:
        result = repr(eval(code))
    except RecursionError:
        result = "RecursionError (it never stops)"
    print(f"{code:<40} -> {result}")


if __name__ == "__main__":
    print("# 1. the mockingbird")
    show("M(I) is I")
    show("M(M)")
    print("# 2. the sage bird, under Python's strict evaluation")
    show("Y(fact_step)(5)")
    show("Z(fact_step)(5)")
    show("[Z(fact_step)(n) for n in range(7)]")
    print("# 3. Z again, but the IF is a function too")
    show("to_int(Z(strict_fact_step)(church(5)))")
    show("to_int(Z(lazy_fact_step)(church(5)))")
```

```text
# 1. the mockingbird
M(I) is I                                -> True
M(M)                                     -> RecursionError (it never stops)
# 2. the sage bird, under Python's strict evaluation
Y(fact_step)(5)                          -> RecursionError (it never stops)
Z(fact_step)(5)                          -> 120
[Z(fact_step)(n) for n in range(7)]      -> [1, 1, 2, 6, 24, 120, 720]
# 3. Z again, but the IF is a function too
to_int(Z(strict_fact_step)(church(5)))   -> RecursionError (it never stops)
to_int(Z(lazy_fact_step)(church(5)))     -> 120
```

Read the three groups in order.

**1. The mockingbird mocking itself never stops.** `M M = M M = M M = …`: the
bird calls its own name forever.

**2. That loop is exactly what recursion is made of, and it needs to be
lazy.** A recursive function names itself. The λ-calculus has no names, so
`fact_step` is written with a hole, `rec`, where "myself" should go. The sage
bird `Y` fills the hole: `Y f = f (Y f)`, a supply of copies of the recipe, each
holding the next. Every `x x` inside `Y` is a mockingbird. But Python, like
Maned, evaluates arguments **before** calling: to call `f(x(x))` it must first
compute `x(x)`, which is `f(x(x))` again, and it never gets to look at `n`. `Z`
is the same bird with one change: where `Y` passes `x(x)`, `Z` passes
`lambda v: x(x)(v)`, a **promise** to make the next copy *when it is called*.
Building a `lambda` computes nothing, so copies are made only while `n > 0`, and
at `n == 0` nobody calls the promise. This trick is called η-expansion.

**3. Even `Z` dies if the IF is strict.** In `fact_step`, Python's own
`1 if n == 0 else …` computes only the chosen side. Make the IF an ordinary
function, `IF(c)(a)(b)`, and Python computes **both** arguments first, so even at
zero it computes `n * rec(n - 1)`, calls the promise, and the copies never stop.
The cure, `LAZY_IF`, wraps both branches in `lambda: …` and calls only the
chosen one: the same promise trick again.

Now put Maned next to that third line. Its IF, `pick`, computes both branches,
always: it *is* a strict IF. And Maned has no promises, because a promise is a
function value and Maned values are integer tensors. So in Maned, a recursion
**could never stop on its own**. That is why `mockingbird` is reserved and
`ycombinator` refuses, and why the language's notes say plainly that `Y` cannot
simply be implemented under a strict evaluator.

## Recursion with fuel

So you cannot mock a mockingbird in Maned. What the language gives instead is
**`@unroll(n)`**: a flow may call itself only under a declared bound. At compile
time the body is expanded into exactly `n` copies, and the innermost self-call,
which has no copy left to call, returns its own arguments
(`returns[i] = args[i]`).

There is no branch at run time, so the base case has to be arithmetic, which
is the Church mask from the booleans part. **`@unroll(n)` plus a mask is a
fixed point with fuel**: the recursion runs at most `n` steps, and the mask makes
the extra steps do nothing.

This part builds one program, `08_fuel.mnd`, a piece at a time: its code
blocks, put together in order, are the whole file. It starts with the preamble,
the inputs every flow below uses, and its own copy of `pick`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::W = [[1,1],[0,1]];
in::h = [[0],[1]];
in::n = 6;
in::k = 20;

# IF of 05_booleans.mnd (each file stands alone)
calc::lambda_flow pick(c, a, b) {
    c a elemwise_mul k_branch =
    1 c sub b elemwise_mul ki_branch =
    k_branch ki_branch elemwise_add r =
} return r;
```

### The documentation's example

```mnd
# --- 1. The documentation's example: the unroll count shows in the answer ---
@unroll(5)
calc::lambda_flow power(h, W) {
    W h matmul h2 =
    h2 W power out =
} return out;

calc::lambda_flow guide(h, W) {
    h W power p =                        # W^5 . h = [5, 1]
} return p;
```

```text
flow 'guide' outputs:
p : [2x1] = [5, 1]
```

The fuel is visible in the answer: five copies, a 5 in the corner.

### Factorial, with a witness

The recursion state goes in the returned positions: `(n, acc)`. Each step
multiplies `acc` by `n` and lowers `n` *while* `n > 0`; once `n` reaches 0, the
mask freezes both:

```mnd
# --- 2. Factorial with an accumulator: the state is (n, acc) ---------------
# step: if n > 0 then (n-1, acc*n) else (n, acc)    <- base case by mask
@unroll(12)
calc::lambda_flow fact_step(n, acc) {
    n 0 > c =
    c n 1 pick factor =                  # factor = n if c, else 1 (acc freezes)
    acc factor mul acc2 =
    n c sub n2 =                         # n only goes down while c = 1
    n2 acc2 fact_step n3, acc3 =
} return n3, acc3;

# Fuel 12: exact for n <= 12. `left` is the n that was not consumed: if it is
# > 0 the fuel ran out and `fact` is wrong. The accumulator makes the error
# DETECTABLE; the direct style below does not.
calc::lambda_flow factorial(n) {
    n 1 fact_step left, fact =
} return fact, left;
```

`n2 acc2 fact_step n3, acc3 =` shows how a flow with two outputs is called: the
new names are separated by a comma. With `n = 6`:

```text
flow 'factorial' outputs:
fact : scalar = 720
left : scalar = 0
```

`left` is the part of `n` the fuel did not reach. If it is not 0, the fuel ran
out and `fact` is wrong, and the program **knows it**. That is the price of
`@unroll` stated honestly: if you choose a bound that is too small, the answer is
wrong *in silence*, unless the program carries a witness like `left`.

### Factorial, the textbook way

The style most books use is direct, `n * fact(n − 1)`, with no accumulator:

```mnd
# --- 3. "Direct" factorial, n * fact(n-1), the textbook style ---------------
# It needs n+1 copies, not n: the base case (n = 0 -> 1) takes one copy. With
# n = 12 and @unroll(12) the innermost copy returns its argument 0 where 0! = 1
# belongs, and the whole product becomes 0. Exact for n <= 11.
@unroll(12)
calc::lambda_flow direct_step(n) {
    n 0 > c =
    n c sub direct_step r0 =
    c n r0 mul 1 pick r =                # IF (n>0) (n * fact(n-1)) 1
} return r;

calc::lambda_flow factorial_direct(n) {
    n direct_step fact =
} return fact;
```

With `n = 6` it also gives 720. But its base case takes a copy of its own, so
it needs **n + 1** copies. With `@unroll(12)` and `n = 12`
(`--flow factorial_direct --in n=12`), the innermost copy returns the argument 0
where `0! = 1` belonged, and the whole product collapses, with no witness to
say so:

```text
flow 'factorial_direct' outputs:
fact : scalar = 0
```

### Fibonacci

The state is `(a, b, k)`, and each step moves it to `(b, a+b, k-1)` while
`k > 0`:

```mnd
# --- 4. Fibonacci: state (a, b, k) -> (b, a+b, k-1) while k > 0 -----------
@unroll(30)
calc::lambda_flow fib_step(a, b, k) {
    k 0 > c =
    c b a pick a2 =
    c a b add b pick b2 =
    k c sub k2 =
    a2 b2 k2 fib_step a3, b3, k3 =
} return a3, b3, k3;

# Fuel 30: exact for k <= 30 (k = 31 returns fib(30) without a word;
# `left` > 0 gives it away).
calc::lambda_flow fibonacci(k) {
    0 1 k fib_step fib, next, left =
} return fib, next, left;
```

With the default `k = 20` it gives `fib(20) = 6765`. Asked for `k = 31`
(`--flow fibonacci --in k=31`), one step more than the fuel, it returns
`fib(30)` without a word, and only `left` tells:

```text
flow 'fibonacci' outputs:
fib : scalar = 832040
next : scalar = 1346269
left : scalar = 1
```

### Running out of fuel

The last piece of the program runs the same two factorial styles with only
`@unroll(3)`, for `n = 6`, which needs six steps:

```mnd
# --- 5. Not enough fuel: wrong, in silence ----------------------------------
# The same steps with @unroll(3). For n = 6, three copies are missing.
@unroll(3)
calc::lambda_flow short_fact_step(n, acc) {
    n 0 > c =
    c n 1 pick factor =
    acc factor mul acc2 =
    n c sub n2 =
    n2 acc2 short_fact_step n3, acc3 =
} return n3, acc3;

@unroll(3)
calc::lambda_flow short_direct_step(n) {
    n 0 > c =
    n c sub short_direct_step r0 =
    c n r0 mul 1 pick r =
} return r;

# Both styles are wrong, and wrong DIFFERENTLY, because the innermost copy
# returns its arguments:
#   accumulator: returns (n=3, acc=6*5*4)            -> 120, and left = 3 tells
#   direct:      returns the argument n=3 for fact(3) -> 6*5*4*3 = 360
calc::lambda_flow out_of_fuel(n) {
    n 1 short_fact_step left, accumulator =
    n short_direct_step direct =
} return left, accumulator, direct;
```

```text
flow 'out_of_fuel' outputs:
left : scalar = 3
accumulator : scalar = 120
direct : scalar = 360
```

Both are wrong (6! is 720), and they are wrong *differently*, because the
innermost copy returns its arguments:

- the **accumulator** style stops at `n = 3, acc = 6·5·4`, gives 120, and
  `left = 3` gives the error away;
- the **direct** style, `n * fact(n − 1)`, gets the argument `3` back where
  `fact(3) = 6` belonged, gives `6·5·4·3 = 360`, and has no witness at all.

### A number too big

`13!` does not fit in an int32. Maned's arithmetic wraps modulo 2³²: that is
a documented contract, the same on every machine. So asking for `n = 13`
(`--flow factorial --in n=13`) returns 13! mod 2³²; the `left = 1` here only
says one multiplication by 1 was not done, which changes nothing:

```text
flow 'factorial' outputs:
fact : scalar = 1932053504
left : scalar = 1
```

The quantization preamble does not catch this, because it bounds *inputs*, not
intermediate results. `--trap-overflow` does:

```text
error: flow 'factorial': runtime error: overflow trap: op 'mul' (value v78 -> 'fact_step$47$fact_step$43$acc2') element 0 is 3113510400, outside int32 [-2147483648, 2147483647]; on a worker this wraps mod 2^32 silently - rescale an operand before this statement (the quant preamble bounds inputs, not intermediates)
```

## Everything Maned refuses, and why

`refused/` holds seven programs that **must** fail. Each one's first line names
the message it must fail with, and `check.sh` fails if any of them ever runs.

| Program | Message | Why |
|---|---|---|
| `x y kestrel` | `combinator 'kestrel' in a flow body is not executable yet` | birds are written, not called: `x y drop` |
| `x ycombinator` | `combinator 'ycombinator' in a flow body is not executable yet` | a fixed point diverges under strict evaluation; use `@unroll(n)` |
| `x => x` | `lambda expressions (x => body / lambda ... end) are retracted` | the anonymous lambda was specified, never implemented, and withdrawn (`E017`) |
| `is_even` calls `is_odd` calls `is_even` | `circular call between flows` | the call graph must be a DAG |
| `f` calls `f` | `in-body recursion requires a declared bound` | no bound, no recursion |
| `repeat(0)` | `repeat(0) is outside the macro-expansion bound 1..256` | Church `ZERO` is just `x` |
| `x mockingbird` | `combinator 'mockingbird' in a flow body is not executable yet` | values are tensors, never functions |

Here they are, each complete. The `# EXPECT:` line is not a comment for
you: `check.sh` reads it and demands that exact message.

`refused/01_kestrel_by_name.mnd`:

```mnd
# EXPECT: combinator 'kestrel' in a flow body is not executable yet
# The bird exists as a λ-term but cannot be called by name. Write it: x y drop.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x, y) {
    x y kestrel r =
} return r;
```

`refused/02_ycombinator.mnd`:

```mnd
# EXPECT: combinator 'ycombinator' in a flow body is not executable yet
# Y is reserved and refused: under strict evaluation a fixed point diverges.
# The substitute is @unroll(n) (08_fuel.mnd).
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    x ycombinator r =
} return r;
```

`refused/03_anonymous_lambda.mnd`:

```mnd
# EXPECT: lambda expressions (x => body / lambda ... end) are retracted
# The anonymous lambda was specified, never implemented, and retracted (E017).
# The abstraction that stayed is the named calc::lambda_flow.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    x => x r =
} return r;
```

`refused/04_mutual_recursion.mnd`:

```mnd
# EXPECT: circular call between flows
# Mutual recursion is always an error: the call graph must be a DAG.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow is_even(x) {
    x is_odd r =
} return r;

calc::lambda_flow is_odd(x) {
    x is_even r =
} return r;
```

`refused/05_self_call_without_unroll.mnd`:

```mnd
# EXPECT: in-body recursion requires a declared bound
# A flow may call itself only under @unroll(n): no bound, no recursion.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    x 1 add y =
    y f r =
} return r;
```

`refused/06_repeat_zero.mnd`:

```mnd
# EXPECT: repeat(0) is outside the macro-expansion bound 1..256
# Church ZERO (apply f zero times) is not repeat(0): it is just x.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    repeat(0):
      x 1 add x =
    end
} return x;
```

`refused/07_mockingbird.mnd`:

```mnd
# EXPECT: mockingbird
# M x = x x (self-application) is reserved with no implementation: a Maned
# value is an integer tensor, never a function, so nothing applies to itself.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    x mockingbird r =
} return r;
```

Read as a group, these say one thing. **Every program terminates, and its cost is
known before it runs.** No unbounded fixed point, no self-application, no cycle
in the calls, no loop without a count. That is what lets the same program run
identically on a CPU, on a [Bark worker](https://maned-lang.com/kernel.html) or on future hardware. And
the price is just as clear: the language is not Turing-complete, and the bound is
the programmer's choice, with a silently wrong answer if the choice was too
small.

## So, how do you mock a mockingbird?

You don't. In Maned you **write** the birds instead of calling them, and that
works for every bird whose `f` can be fixed in the code:

| Bird | λ-term | In Maned |
|---|---|---|
| `I` | `λx. x` | `x` |
| `K` | `λx.λy. x` | `x y drop` |
| `KI` | `λx.λy. y` | `x y swap drop` |
| `W` | `λf.λx. f x x` | `x dup f` |
| `C` | `λf.λx.λy. f y x` | `x y swap f` |
| `B` | `λf.λg.λx. f (g x)` | `x g f` |
| `T` | `λx.λf. f x` | `x f` |
| `S` | `λf.λg.λx. f x (g x)` | `x dup g f` (derived on this page) |
| `TRUE`, `FALSE`, `IF` | `K`, `KI`, `c a b` | masks 1 and 0, `c*a + (1-c)*b` |
| numeral `n` | `λf.λx. fⁿ x` | `repeat(n)` / `@unroll(n)` |
| `M` | `λx. x x` | **impossible**: a value is never a function |
| `Y` | `λf.(λx.f(x x))(λx.f(x x))` | **refused**; `@unroll(n)` plus a mask instead |

The mockingbird is the one bird that needs a value to *be* a function, and that is
the one thing Maned will not let a value be. Everything else in the forest is
already in your program, in the order you wrote the tokens.

## Next

- [Lambda calculus and the birds](https://maned-lang.com/guides/lambda-calculus.html): the reference this tutorial walks through, including the status of every reserved bird name.
- [Linear algebra](https://maned-lang.com/linear-algebra.html): bounded iteration on real matrices, and where a loop body lives.
- [RPN syntax specification](https://maned-lang.com/spec/rpn-syntax.html): normative, including the retraction notices in full.
- Raymond Smullyan, *To Mock a Mockingbird* (1985), where the forest comes from.
