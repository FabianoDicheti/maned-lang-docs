---
name: build-pca
description: Build a Maned PCA program together with the person, one line at a time - look at a table, read it in, peek at how numbers arrive, call calc::ml::pca, grow the return list, compare standardize off and on, write the results out, and place a new row with the saved model. Starts from a fruit table (12 fruits, 5 measurements). Use when someone wants to write a PCA .mnd themselves, learn how a calc::ml::pca file is built, "build a PCA with me", "quero montar um PCA passo a passo", or types /build.
---

# Build a PCA program, together

You are writing a real Maned program **with** a person, not for them. They may never have
written code. At every stage they see the new lines, understand every word in them, run the
file, and read what came out, before the next stage. Everything below was run; the outputs are
real. Answer in the language the person writes in; the code stays as it is.

## Rules

- **One stage at a time, and wait.** A stage is: show the lines that change, explain each word,
  ask *"Do you want to type it yourself, or shall I write it?"*, write or check the file, lint
  it, run it, read the output together, and end with a question. Never run two stages in one
  reply.
- **Every stage is a complete file** that runs on its own: `work/build/stage2.mnd`,
  `stage3.mnd`... Each starts as a copy of the previous one (`cp stage2.mnd stage3.mnd`) and is
  then edited. Earlier stages stay, so the person can compare them (`diff stage4.mnd
  stage5.mnd`) or go back.
- **If they type it themselves**, read their file back before running it. If it differs from
  the stage, show the difference kindly and explain it. Typos are part of learning: let
  `maned-lint` find them, then read its message together.
- **Say this once at the start:** *"Claude Code asks before each command. Press Enter to allow
  it, or Esc to stop."*
- **Never overwrite a file without asking.** Copy only if the target does not exist
  (`[ -e target ] || cp ...`).
- **Shell state does not survive between commands.** Start every command with `cd <lab>`. The
  programs name their files relative to it (`work/build/...`).
- Short replies. If they ask *why*, answer in two or three plain sentences and offer `/explain`
  for more. Never say "simply", "obviously" or "just".
- **When a command fails,** read the message together, find the cause, fix it, and run again.
  Never rerun a command unchanged.

## 0. Where to work

**you**
```sh
pwd; maned-run --version | head -1; ls -d ~/pca-*/ ~/pca-lab 2>/dev/null
```
- Maned must be **0.4.3 or newer**. If it is missing, follow step 2 of the `setup-pca` skill,
  then come back.
- `<agent>` is the `pwd` above: this setup-agent folder. Its `own-data/` holds the tables.
- `<lab>` is the person's PCA project if they have one (`~/pca-<name>`); otherwise create
  `~/pca-lab`. Say which, and why: *"everything we write goes in `<lab>/work/build`, so nothing
  else in your project changes."*

**you**
```sh
mkdir -p <lab>/work/build && cd <lab>/work/build && { [ -e fruits.csv ] || cp <agent>/own-data/fruits.csv .; } && { [ -e kiwi.csv ] || cp <agent>/own-data/kiwi.csv .; } && ls
```

## Stage 1. Look at the data (no code yet)

**you**
```sh
cd <lab> && cat work/build/fruits.csv
```
```text
fruit,weight_g,sugar_g,acidity,water_pct,vitamin_c_mg
lemon,100,2.5,9.0,89,53
lime,67,1.7,9.5,88,29
orange,150,9.4,6.0,87,53
...
cherry,8,12.8,3.0,82,7
```
Explain with the table in front of them:
- **A row is one thing**: one fruit. **A column is one measurement**: its weight in grams,
  sugar per 100 g, acidity on a 0–10 scale, water %, and vitamin C in mg per 100 g. The values
  are approximate, made for learning.
- Five numbers per fruit means each fruit is a **point in a 5-D space**. Nobody can draw that.
  PCA will find the best 2-D "photo" of it.
- The first column is a **name**, not a number. Maned only computes with numbers, so we will
  read the five numeric columns and keep the names for ourselves.

Ask: *"Before we start: which fruits do you think will end up close together? Write your guess
down; we will check it at stage 5."* (Many people guess "citrus / tropical / berries".)

Offer, instead of the fruits: the students table (`<agent>/own-data/sample.csv`, numbers only:
read it with plain `csv("work/build/sample.csv")`), or their own CSV. The stages are the same;
only the column list and the reading of the results change.

## Stage 2. Read the table, and peek at how the numbers arrive

New file `work/build/stage2.mnd`:
```mnd
mnd::quantmax=1000000;
mnd::quantmin=-1000000;
mnd::quantres=3;

in::x = csv("work/build/fruits.csv", "weight_g,sugar_g,acidity,water_pct,vitamin_c_mg");

calc::lambda_flow peek(x) {
    x same =
} return same;
```
Explain each line, one at a time:
- **`mnd::quantres=3;`**: Maned has no decimal numbers inside. It keeps **3 decimal places by
  multiplying by 1000**: `2.5` will be stored as `2500`. Every program must say this first.
- **`mnd::quantmax` / `quantmin`**: the range of numbers this program declares. Every program
  must declare them too.
- **`in::x = csv(...)`**: "give the name `x` to this table". The second string picks the
  columns **by name**, so the `fruit` column is never read. The header line is skipped
  automatically (a note says so).
- **`calc::lambda_flow peek(x) { ... } return same;`**: a *flow* is Maned's unit of work. This
  one takes `x` in, and **`x same =`** means "the value `x`, call it `same`". Maned reads left to
  right: first the value, then the name, then `=`. It changes nothing; it is a window to look
  through.

**you**
```sh
cd <lab> && maned-lint work/build/stage2.mnd && maned-run work/build/stage2.mnd
```
```text
note: 'work/build/fruits.csv': line 1 is non-numeric, treated as header and skipped
flow 'peek' outputs:
same : [12x5] = [100000, 2500, 9000, 89000, 53000, 67000, 1700, 9500, 88000, 29000, ...
```
Read it together: `[12x5]` is 12 fruits by 5 measurements. The lemon's `100` g became
`100000`, its `2.5` g of sugar became `2500`: everything is ×1000. *"That is quantres at work:
three decimals kept as whole numbers, so every computer gets exactly the same answer."*

Ask: continue, or try changing `quantres` to 2 and look again?

## Stage 3. Call PCA

`cp stage2.mnd stage3.mnd`, then **replace** the whole `peek` flow with:
```mnd
calc::ml::pca fit(x) {
    components: 2
} return model, scores;
```
Explain:
- **`calc::ml::pca`**: Maned's built-in PCA. You do not write the math; you describe what you
  want. **`fit(x)`** is the name of this step and the table it learns from.
- **The braces hold settings, not code.** `components: 2` asks for the 2 best directions, so
  our map will have 2 axes.
- **`return model, scores;`**: what we want back. `model` is everything PCA learned; `scores`
  are each fruit's coordinates on the new axes. The order is fixed (more on that in stage 4).

**you**
```sh
cd <lab> && maned-lint work/build/stage3.mnd && maned-run work/build/stage3.mnd
```
```text
model : [28] = [1296974925, 1, 9, 3, 5, 2, 0, 20, ...
scores : [12x2] = [-112089, 22835, -145839, 557, -62096, 19750, -122890, -4212, 87298, -2691, ...
```
Read it: two numbers per fruit, ×1000. The lemon sits at `-112.089`, the pineapple at
`687.362`. Those are big numbers, and suspicious. Ask: *"Any idea why the pineapple is so far
away?"* (We find out next.) `model` is a list of numbers that only PCA reads; we will save it
in stage 6.

## Stage 4. Ask for the explanation, too

`cp stage3.mnd stage4.mnd`, and extend the last line:
```mnd
} return model, scores, loadings, variance, explained;
```
Explain the **order rule**: PCA always answers in this fixed order: `model, scores, loadings,
variance, explained, total`. You may stop early, but you cannot skip: to get `explained` you
must also list `loadings` and `variance`. The names are positions. Calling the third one
`banana` would still give you the loadings.

**you**
```sh
cd <lab> && maned-run work/build/stage4.mnd
```
```text
loadings : [5x2] = [999, -31, 2, -139, -2, 69, 2, 193, 32, 968]
variance : [2x1] = [96168470, 316050]
explained : [2x1] = [99651, 327]
```
Read it slowly, it is the big lesson of this build:
- **`explained` = 99.651 % for PC1.** One axis "explains" almost everything. Suspicious.
- **`loadings`** are the **recipe** of each axis: how much of each column goes into it, in
  column order. Read in pairs (PC1, PC2): weight `0.999, -0.031`; sugar `0.002, -0.139`;
  acidity `-0.002, 0.069`; water `0.002, 0.193`; vitamin C `0.032, 0.968`.
- So **PC1 is just weight.** Grams range from 1.5 (blueberry) to 900 (pineapple); acidity only
  from 1 to 9.5. The column with the biggest numbers wins, not because it matters most, but
  because it is measured in bigger units.

Ask: *"Is that fair? Is a papaya 'more different' from a lemon than a lemon is from a
banana?"*

## Stage 5. Put every column on the same ruler

`cp stage4.mnd stage5.mnd`, and add one setting (a comma or a new line separates settings):
```mnd
calc::ml::pca fit(x) {
    components: 2,
    standardize: true
} return model, scores, loadings, variance, explained;
```
Explain: **`standardize: true`** divides each column by its own spread first, so grams, scores
and percentages count equally, like putting every measurement on the same ruler.

**you**
```sh
cd <lab> && maned-run work/build/stage5.mnd
```
```text
scores : [12x2] = [2446, -744, 1924, -1577, 714, 239, -539, -380, -1201, 848, -3321, -320, 522, 2010, 476, 2711, 1818, -22, 476, -1096, -1202, -948, -2110, -719]
loadings : [5x2] = [54, 746, -515, 268, 463, -372, 560, 101, 452, 472]
variance : [2x1] = [2989, 1643]
explained : [2x1] = [54828, 30140]
```
Now the two axes share the story: PC1 54.8 %, PC2 30.1 %, together 85 %. Read the recipes:

| column | PC1 | PC2 |
|---|---|---|
| weight | 0.05 | **0.75** |
| sugar | **-0.52** | 0.27 |
| acidity | **0.46** | -0.37 |
| water | **0.56** | 0.10 |
| vitamin C | **0.45** | 0.47 |

- **PC1 = "sour, juicy and rich in vitamin C" (positive) vs "sweet" (negative).**
- **PC2 = "big" (positive) vs "small" (negative).**

Then place the fruits: pair each score row with its name, in the file's order (row 1 is the
lemon). Sorted by PC1, from sour to sweet:

| fruit | PC1 (sour +, sweet -) | PC2 (big +, small -) |
|---|---|---|
| lemon | 2.45 | -0.74 |
| lime | 1.92 | -1.58 |
| strawberry | 1.82 | -0.02 |
| orange | 0.71 | 0.24 |
| pineapple | 0.52 | 2.01 |
| papaya | 0.48 | 2.71 |
| raspberry | 0.48 | -1.10 |
| tangerine | -0.54 | -0.38 |
| mango | -1.20 | 0.85 |
| blueberry | -1.20 | -0.95 |
| cherry | -2.11 | -0.72 |
| banana | -3.32 | -0.32 |

Offer to draw it as a little text map (PC1 across, PC2 up), placing each fruit by its two
numbers.

Now check the stage 1 guess together:
- Lemon and lime: far right, sour. Pineapple and papaya: up top, big.
- Banana, cherry and blueberry: far left, sweet.
- **The surprise: the strawberry sits with the citrus fruits.** Per 100 g it has more vitamin C
  than an orange and is fairly acidic.
- PCA does not know botanical families. It groups by the **measurements** you gave it. Change
  the columns and you change the map.

Ask: continue, or remove a column (say `weight_g` from the `csv(...)` list) and see how the map
changes?

## Stage 6. Write the results out

`cp stage5.mnd stage6.mnd`, and add at the end:
```mnd
out::model = model("work/build/fruits.mnm");
out::scores = csv("work/build/scores.csv");
out::loadings = csv("work/build/loadings.csv");
out::explained = csv("work/build/explained.csv");
```
Explain: **`out::`** is the mirror of `in::`: *"save this value to that file"*. `csv` writes
the numbers back as decimals (`2446` becomes `2.446`), ready for a spreadsheet. `model(...)`
saves what PCA learned in Maned's model format, so it can be used again later without
recomputing.

**you**
```sh
cd <lab> && maned-run work/build/stage6.mnd | grep '^out::' && head -3 work/build/scores.csv
```
```text
out::model -> work/build/fruits.mnm
out::scores -> work/build/scores.csv
out::loadings -> work/build/loadings.csv
out::explained -> work/build/explained.csv
2.446,-0.744
1.924,-1.577
0.714,0.239
```
Offer: open `scores.csv` in a spreadsheet next to `fruits.csv` and make a scatter plot. That is
the map from stage 5.

## Stage 7. A fruit it has never seen

`work/build/kiwi.csv` holds one new row: `kiwi,75,9.0,6.5,83,93`. New file `stage7.mnd`, a
separate program that **uses** the saved model:
```mnd
mnd::quantmax=1000000;
mnd::quantmin=-1000000;
mnd::quantres=3;

in::model = model("work/build/fruits.mnm");
in::new = csv("work/build/kiwi.csv", "weight_g,sugar_g,acidity,water_pct,vitamin_c_mg");

calc::lambda_flow place(model, new) {
    model new ml_predict where =
} return where;
```
Explain: **`in::model = model(...)`** loads what stage 6 saved. **`model new ml_predict where
=`** is Maned's postfix order: the two values first, then the operation (`ml_predict`, "use
the model on these rows"), then the name of the answer. It reuses the same averages, spreads
and recipes; nothing is refitted.

Ask first: *"Where do you think the kiwi will land?"*

**you**
```sh
cd <lab> && maned-lint work/build/stage7.mnd && maned-run work/build/stage7.mnd
```
```text
flow 'place' outputs:
where : [1x2] = [1225, 843]
```
The kiwi lands at **(1.23, 0.84)**: on the sour, vitamin C side, mid-sized. Its nearest
neighbours on the map are the **orange** (0.71, 0.24) and then the strawberry. The kiwi has 93
mg of vitamin C, more than any fruit in the table. The `quantres` of this program must match
the model's; `ml_predict` refuses a mismatch rather than guess.

Offer: invent a fruit of their own (a row in a new CSV with the same five columns) and place
it.

## Done

Show the final program (`stage6.mnd`) once more and walk it top to bottom in one sentence per
line. That is a complete PCA in twelve lines of Maned. Then say what they now know:
- reading a table (`in::`, the column selector, `quantres`);
- asking for PCA (`calc::ml::pca`, settings, the fixed return order);
- reading it (explained, loadings as recipes, scores as a map);
- why `standardize` matters;
- saving the result (`out::`) and reusing the model (`ml_predict`).

Point them at `/explain` for the ideas, and at their own CSV: the same stages, a different
table.

## When something fails

| you see | cause | do |
|---|---|---|
| `error[EPARSE]: reserved word cannot be used as an assignment target` | a name like `range`, `ones`, `model` used where it is not allowed | pick another name (`minmax`, `result`...) |
| `unknown identifier` / `did you mean ...` | a typo in a name | use the spelling lint suggests |
| `non-numeric cell 'x' at line N, column M` | a text column was read | list only numeric columns in the `csv(..., "a,b")` selector |
| `cannot open 'work/build/...'` | run from the wrong folder | prefix `cd <lab> &&` |
| `hyperparameter 'components' of 'fit' is 2.5 - hyperparameters are integers` | a decimal number in the settings | settings take whole numbers and `true`/`false` |
| `pca needs at least 2 rows` | the table has one data row | add rows |
| `ml_predict` refuses a quantres mismatch | stage 7's `quantres` differs from the model's | use `mnd::quantres=3;` in both |
| `'explained' was not produced by this run` | an earlier error stopped the flow | fix the first `error:` line |
