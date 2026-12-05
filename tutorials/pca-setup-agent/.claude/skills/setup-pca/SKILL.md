---
name: setup-pca
description: Set up the Maned PCA image explorer from zero - copy the PCA tutorial into the person's own project folder (~/pca-<name>), prove its math against numpy with check.sh, optionally brand it, serve it, and open the 3D plot in the browser, stopping at the key steps to show and explain what happened. Use when the user wants a PCA project, "quero um projeto PCA", "PCA da minha marca", "explorar minhas imagens com PCA", "monte o explorador PCA", "set up the PCA explorer", "install the PCA tutorial", "a PCA project for my brand", "explore my images with PCA", or wants to install, run, resume or try the PCA tutorial or its Maned programs.
---

# Set up the PCA explorer

You are walking a person who may never have opened a terminal through a working PCA image
explorer: a page where they upload images, each image becomes 54 numbers, and principal
component analysis reduces those to 3, drawn as a 3D plot. Read the rules, then work the steps
in order. Every command block says who runs it: **you** (after the person approves it) or
**the person** (you print it and wait).

The project you install is `../PCA-tutorial` (next to this folder). Its `README.md` and the
page https://maned-lang.com/tutorial-pca.html are the source of truth; do not claim anything
they do not say.

## Rules

- **One step at a time.** Show the exact command, say in one plain sentence what it does, run it,
  read the output, and say whether it worked before moving on. After a step that produces
  something, add one sentence on what the person just got.
- Say this once at the start: *"Claude Code asks before each command. Press Enter to allow it,
  or Esc to stop. Nothing runs without your yes."*
- **Answer in the language the person writes in.** These instructions are in English; your
  replies are not necessarily.
- **Shell state does not survive between your commands.** Begin every command with
  `cd <project folder>` (the absolute path, e.g. `cd ~/pca-acme`), once that folder exists.
  The `.mnd` programs and scripts name their files relative to it. `<agent>` below means the
  absolute path of this setup-agent folder, where `claude` was started (run `pwd` once in
  step 2 and remember it); its `seed/` and `own-data/` hold files the steps copy from.
- **Resumable.** Before each step, check whether it is already done (Maned installed, project
  folder present, servers already listening) and skip it. Say what you skipped.
- **Never delete or overwrite the person's files.** Never `rm` anything in their project.
  Copy into a folder only if it does not exist yet; copy a file only if the target does not
  exist (`[ -e target ] || cp source target`). If a target exists, stop and ask.
- **When a command fails,** quote the error, find it in the table at the end, fix the cause,
  then retry. Never retry the same command unchanged.
- Keep replies short: one command block per reply, no walls of text.
- **Key steps are a conversation.** Steps 4 (the check), 5b (example images), 6–7 (serving and
  the first plot) and 9 (their own table) are where the person learns what PCA does, so there
  each one has three parts:
  1. **Before**: in two or three plain sentences, what is about to happen and why it matters.
  2. **After**: what happened, then the step's **peek**, something concrete to look at (a number
     read aloud, an image, a map), explained in everyday words.
  3. **A choice**: end with *"Continue, explain this more, or show me more?"*, and **wait**. If
     they want more, use the step's peek ideas or `/explain`, then come back to the step.

  Every other step (versions, copying, ports) stays one sentence before and one after.
- If the person asks *why* or *what is a ...*, answer in two plain sentences, then continue. For
  a longer explanation point them to `/explain`.

## 0. What you are building

| Part | Where | What |
|---|---|---|
| `features.mnd` | `maned-serve`, port 8090 | one `[128,128]` grayscale image in, its 54 numbers out |
| `pca.mnd` | `maned-serve`, port 8091 | every image's row in; scores, loadings and variances out |
| `web/index.html` | served by the first `maned-serve` | upload, grayscale and resize on a canvas, keep the images in IndexedDB, draw the plot |
| `check/check.sh` | the shell | both programs on 11 stored images, against numpy's answers |

Everything that computes is a Maned program, in integers only. No Python, no build step.

## 1. Three questions (one message)

Ask, in one message:
1. **A name** for the project or brand. It becomes the folder `~/pca-<name>`: lowercase, spaces
   turned into `-`, only `a-z`, `0-9` and `-` (e.g. "Café Aurora" -> `~/pca-cafe-aurora`). Say
   the folder name back and use it from then on.
2. **Computer**: macOS, Linux, or Windows.
3. **Images**: do they already have some? At least **3**, PNG or JPEG. If not, offer the
   tutorial's own 11 example images (step 5b, option 2): the plot works with no images of
   their own.

Then apply:
- **Windows**: native Windows is not supported. It works inside **WSL** with Ubuntu 22.04 or
  newer; everything below then runs in the WSL terminal as Linux, and Claude Code itself must
  be started inside WSL (step 2 detects it if not). If they do not have WSL, stop here and point
  them at Microsoft's page: https://learn.microsoft.com/windows/wsl/install
- **No images yet**: fine. The check in step 4 uses 11 images stored in the project, and step
  5b can turn those same 11 into the page's example images.

## 2. Preflight

**you**
```sh
pwd; uname -sm; curl --version | head -1; git --version
```
- `uname` says `MINGW...`, `MSYS...` or `CYGWIN...`: Claude Code is running on native Windows.
  Stop and tell the person: open the Ubuntu (WSL) terminal, `cd` to this folder there (Windows
  drives are under `/mnt/c/...`), and start `claude` again.
- `Darwin`: macOS 11 or newer is needed.
- `Linux`: also run `ldd --version | head -1`; it must show glibc **2.35 or newer**
  (Ubuntu 22.04+, Debian 12+, Fedora 36+). Alpine and other musl systems are not supported.
- `git` missing: macOS `xcode-select --install`; Debian/Ubuntu `sudo apt install git` (the
  person runs `sudo` commands). `curl` is present on every supported system.

**you** - Maned, 0.4.3 or newer:
```sh
maned-run --version | head -1; maned-serve --version | head -1
```
Both must say **0.4.3 or newer**: the project needs `eigendecomp`, `calc::ml::pca`, `fft2d`,
`log`, and `maned-serve --static` and `--cors`, which earlier versions do not have.

If either is missing or older, install (or upgrade, the installer replaces what is there):

**you**
```sh
curl -fsSL https://fabianodicheti.github.io/maned/install.sh | sh
maned-run --version | head -1          # expect 0.4.3 or newer
```
Homebrew users may prefer `brew install fabianodicheti/maned/maned` (upgrade:
`brew update && brew upgrade maned`). The installer never uses `sudo` and never edits the shell
configuration. If `maned-run` is "command not found" afterwards, the installer printed the
folder it used (`/usr/local/bin` or `~/.local/bin`); add it to the PATH
(`export PATH="$HOME/.local/bin:$PATH"` in `~/.zshrc` or `~/.bashrc`), open a new terminal, and
check again.

## 3. The project folder

**you** - find the tutorial next to this folder, and check the target does not exist yet:
```sh
ls ../PCA-tutorial/pca.mnd ../PCA-tutorial/features.mnd; ls -d ~/pca-<name> 2>&1
```
- If `~/pca-<name>` **exists** and holds `pca.mnd`, it is this project from an earlier
  session: skip the copy and say so. If it exists and holds something else, stop and ask for
  another name. Never copy over it.
- If `../PCA-tutorial` is **missing** (this folder was copied on its own), get the repo first:
  ```sh
  [ -d ~/maned-lang-docs ] || git clone https://github.com/FabianoDicheti/maned-lang-docs ~/maned-lang-docs
  ```
  and use `~/maned-lang-docs/tutorials/PCA-tutorial` as the source below.

**you** - copy it, so the person's project is independent of the repository:
```sh
[ -e ~/pca-<name> ] || cp -R ../PCA-tutorial ~/pca-<name> && ls ~/pca-<name> ~/pca-<name>/web ~/pca-<name>/check
```
Expect `README.md capture.sh check features.mnd pca.mnd serve.sh web`, `index.html`, and the
`check/` files (`check.sh`, three `check_*.mnd`, `expected.dqt`, `expected_pca.dqt`).

**you** - Windows line endings (CRLF) break shell scripts; find them:
```sh
cd ~/pca-<name> && grep -lI "$(printf '\r')" *.sh check/*.sh || echo "no CRLF"
```
If it lists files (a copy that went through Windows), convert only those:
```sh
cd ~/pca-<name> && sed -i 's/\r$//' serve.sh capture.sh check/check.sh && echo converted
```
(macOS `sed` needs `sed -i ''`.) Then run the `grep` again: `no CRLF`.

From here on **every command starts with `cd ~/pca-<name>`** (the absolute path).

## 4. Prove the math, before the browser

*Key step.* **Before**, say something like: *"Before we trust any picture, we check the
arithmetic. The project keeps 11 images and the answers numpy (the standard Python math
library, which uses decimal numbers) gives for them. Maned uses only whole numbers, so we
compare the two: if they agree, the whole-number version is right."*

**you**
```sh
cd ~/pca-<name> && sh check/check.sh
```
It takes a few seconds. Expect three `ok` lines and, last, `RESULT: all checks passed`:
```text
ok    features match numpy
ok    fft2d keeps each image's energy
ok    PCA matches numpy, and obeys what any PCA must
RESULT: all checks passed
```
Say in one sentence what was verified: *both programs ran on 11 stored images; their 54
numbers and the PCA were compared with numpy's answers, the Fourier transform kept each image's
energy (Parseval), and the result obeys what any PCA must (orthonormal loadings, uncorrelated
scores, explained variance under 100 %).* The check writes only to a temporary folder.

**Peek**: read two lines of the output aloud, in everyday words:
- `worst : [1x54] = [0, 0, ..., 2, 14, 1, 7, ...]` is, for each of the 54 measurements, the
  biggest difference from numpy over the 11 images, in thousandths. Zeros for the histogram mean
  identical; the largest, `14`, is **0.014** on the edge spread, whose values run from 49 to
  163. *"Like two rulers that disagree by a hair on a 1-metre plank."*
- `explained_sum : [1] = [98901]` means the three components together keep **98.9 %** of how
  the 11 images differ. *"Three numbers per image instead of 54, and almost nothing lost."*

Then the choice: continue, explain more (what numpy is, what "explained" means: `/explain`),
or show more (open `check/check_pca.mnd` and read its three "what any PCA must obey" blocks
together).

This runs **before** step 5 on purpose: `standardize: true` changes the PCA, and after it the
check no longer matches numpy, by definition.

## 5. Make it yours (optional; ask before each item)

Ask about each one separately. Skip what they do not want.

**a. The brand name on the page.** Only text changes in `web/index.html`, nothing else:
- line 6: `<title>PCA Image Explorer</title>`
- line 135: `<h1 class="text-center mb-4">Image Features and 3D PCA Visualization</h1>`

Use the Edit tool on those two strings only (e.g. `<title>Café Aurora - PCA Explorer</title>`).
Escape `&`, `<`, `>` in the brand name as HTML (`&amp;`...). Show the two changed lines after.

**b. Example images.** The **Load Example Images** button appears only when the first name in
the page's `EXAMPLES` list exists under `web/examples/`. Two ways to fill it; ask which.

*Option 1, their own images (e.g. the brand's).* Ask where their images are (on WSL, Windows
folders are under `/mnt/c/Users/<user>/...`). Copy, never move, with names made only of
letters, digits, `-`, `_` and `.`:

**you**
```sh
cd ~/pca-<name> && mkdir -p web/examples && { [ -e web/examples/logo.png ] && echo "exists, not copied" || cp "/path/to/logo.png" web/examples/logo.png; } && ls web/examples
```
One line per image. If a name already exists in `web/examples/`, ask for another name.
Then replace the `EXAMPLES` array (lines 299-300 of `web/index.html`) with exactly the copied
names, e.g. `const EXAMPLES = ['logo.png', 'shop-front.jpeg', 'box.png'];`. Only PNG and JPEG;
at least 3 to get a plot.

*Option 2, the tutorial's 11 images (no images of their own needed).* `check/expected.dqt`
holds the gray 128 x 128 pixels of the 11 images the tutorial page was made from (`img0` is a
duck). This agent's `seed/export_examples.mnd` writes them out as PNG files, pixel for pixel
identical. Copy the program into the project, then run it there:

**you**
```sh
cd ~/pca-<name> && { [ -e export_examples.mnd ] || cp <agent>/seed/export_examples.mnd . ; } && mkdir -p web/examples && ls web/examples
```
If `web/examples/` already holds `img0.png` .. `img10.png`, skip the run. Otherwise (it never
touches other files there):

**you**
```sh
cd ~/pca-<name> && maned-run export_examples.mnd && ls web/examples
```
Expect `minmax : [2] = [0, 255]` (the batch's darkest and brightest pixel: valid 8-bit
images), eleven `out::imgN -> web/examples/imgN.png` lines, and `img0.png` .. `img10.png`.
Then set the `EXAMPLES` array (lines 299-300 of
`web/index.html`) with the Edit tool to:
`const EXAMPLES = ['img0.png', 'img1.png', 'img2.png', 'img3.png', 'img4.png', 'img5.png', 'img6.png', 'img7.png', 'img8.png', 'img9.png', 'img10.png'];`
(If they also copied their own images in option 1, list both sets.) Loading these gives
numbers close to the tutorial page: PC1 about 91-92 %, PC2 about 5 %, PC3 about 3 %. The
images are already gray and 128 x 128, which is what the page turns any upload into.

*Key step* (option 2). **Before** running the export, say: *"The project keeps 11 photos as
plain numbers, one per pixel. We turn them back into image files the page can load. Then we
look at how the computer 'sees' one of them."*

**Peek: how the computer sees the duck.** First let them see it: on WSL
`explorer.exe web/examples` opens the folder in Windows; on macOS `open web/examples`;
otherwise give them the path. `img0.png` is a duck on a blurred background. Then run the real
feature program on it, writing only in `work/`:

**you**
```sh
cd ~/pca-<name>/work && sed 's|^in::gray = csv();.*|in::gray = dqt("../check/expected.dqt", "img0");|' ../features.mnd > duck.mnd && maned-run duck.mnd | head -2
```
```text
flow 'features' outputs:
row : [1x54] = [3, 3, 4, 4, 4, 5, 5, 4, 4, 5, 8, 9, 15, 19, 50, 74, 85, 79, 76, 69, 42, ...
```
That row is the duck as the computer sees it: 54 numbers, each ×1000. Translate it group by
group (all values from this run):

| numbers | what they measure | the duck says |
|---|---|---|
| 1–32 | how many pixels fall in each band, dark to light | mostly mid and light gray; the 4 brightest bands are `0`, so no pure white |
| 33–34 | edges: their average and spread (`49.0`, `94.7`) | a few strong edges on a smooth background: the spread is bigger than the average |
| 35–42 | four horizontal strips, top to bottom: mean light (`180, 174, 140, 132`) and its spread | lighter at the top, darker at the bottom; the bottom strip is the most even (spread `16`) |
| 43–52 | how much of the picture one simple pattern explains (`0.563` first) | 56 % of its structure is one smooth shape: the blurred background |
| 53–54 | smooth vs busy (`187.6` low, `103.9` high frequencies) | much more smooth than busy |

*"Every image becomes a row like this. PCA's job is to find which of these 54 numbers really
tell the images apart."* Then the choice.

**c. `standardize: true` in `pca.mnd`.** Explain the trade-off from the README's "Limits" first:
the PCA is center-only like sklearn's default, so features with large numbers dominate; on the
examples PC1 is essentially overall brightness (the four block means, up to 255), and the
histogram and singular-value features (0..1) barely count. `standardize: true` divides each
feature by its standard deviation first, so every feature counts the same. Warn: after this,
`check/check.sh` reports `FAIL  PCA matches numpy...` and `RESULT: FAILED`, **as expected** - it
compares against center-only numpy; that is why the check ran in step 4. If they agree, change

```
calc::ml::pca fit(x) {
    components: 3
} return ...
```
to `components: 3,` plus a new line `    standardize: true`.

**After changing any `.mnd`**, lint it (silent with exit 0 means clean):

**you**
```sh
cd ~/pca-<name> && maned-lint pca.mnd && echo "lint clean"
```
If the servers are already running (step 6), stop and start them again: a `.mnd` is read once
at startup. A change to `web/` only needs a browser reload.

## 6. Serve it

*Key step.* **Before**: *"Now we start two small servers on your own computer. One turns each
image into its 54 numbers; the other runs PCA on all the rows. The web page talks to both.
Nothing leaves your computer."* Show the two lines of `serve.sh` that start them
(`grep maned-serve serve.sh | grep -v '^#'`) and point at the `--port` of each.

**you** - check the ports are free, then start both servers:
```sh
ss -ltn | grep -E ':(8090|8091) ' || echo "ports free"
```
(macOS: `lsof -nP -iTCP:8090 -iTCP:8091 -sTCP:LISTEN || echo "ports free"`.) If something
listens and its `/health` names `features.mnd` / `pca.mnd` from this project, it is already
running: skip to the health check. Otherwise see "Address already in use" in the table.

**you** - start it in the background (`run_in_background`), or ask the person to run it in a
second terminal so it outlives this session:
```sh
cd ~/pca-<name> && sh serve.sh
```
It prints `open http://localhost:8090` and two `maned-serve: ... on http://127.0.0.1:809x` lines.

**you** - confirm both answer:
```sh
curl -s localhost:8090/health; echo; curl -s localhost:8091/health; echo
```
Expect two JSON lines starting `{"status":"ok","script":"features.mnd"` and
`{"status":"ok","script":"pca.mnd"`.

Tell the person to open **http://localhost:8090** - exactly `localhost`, not `127.0.0.1`
(the PCA server only accepts calls from the page at `http://localhost:8090`). On WSL the
Windows browser reaches the Linux `localhost`, and the upload button opens Windows folders. The
page needs internet: Plotly and Bootstrap load from a CDN.

## 7. Use it

The person uploads images one at a time (Select an image, Upload), or clicks **Load Example
Images** if step 5b was done. Each image becomes a row as it arrives; from the **third**, the
3D plot and the **PCA Components** card appear.

Explain in a few sentences, with their screen in front of them:
- **PC1, PC2, PC3** are the three directions along which their images differ most; each point
  is one image placed on them.
- **Explained** is how much of all the difference each direction holds (the axis titles show
  it, e.g. `PC1 (92.0%)`). With exactly 3 images PC3 reads 0 %: three points only span a plane.
- **Largest loadings** say what a component measures: on the tutorial's examples PC1 is
  overall brightness (the block means).
- The images, labels and numbers stay in **this browser** (IndexedDB); the servers keep nothing
  between requests. Clearing site data removes them.

*Key step.* **Peek: read the map together.** Do not explain everything at once; ask them to do
small things on the page and say what they see:
1. *"Turn the 3D plot with the mouse. Which image is furthest to one side of PC1? And the
   other side?"* With the tutorial's examples, the two ends of PC1 are the **brightest** and the
   **darkest** images. That is what PC1 measures here.
2. *"Hover over two points that sit close together. Do the images look alike?"*
3. *"Open the PCA Components card and find the largest loadings of PC1."* On the examples they
   are the four block means: brightness, top to bottom. *"The page found 'brightness' by
   itself; nobody told it to look for it."*
4. With their own images: *"Upload a very dark photo. Where does it land?"*

Then the choice: continue, explain more (`/explain`), or try more images.

## 8. Stop, and come back another day

- **Stop:** `Ctrl+C` in the terminal running `serve.sh` stops both servers. If you started it in
  the background, stop that background task. If a server was left orphaned:
  ```sh
  ss -ltnp | grep -E ':(8090|8091) '      # shows users:(("maned-serve",pid=NNN,...))
  kill NNN
  ```
- **Come back:**
  ```sh
  cd ~/pca-<name> && sh serve.sh
  ```
  then open http://localhost:8090. The images are still in the browser.

## 9. PCA on your own table (optional)

PCA is not about images: any table with one row per thing and one column per measurement
works. This step runs it on a CSV with `maned-run`, no servers and no browser needed. Offer it
after step 7, or first, to someone who came for their own data.

*Key step.* **Before**: *"Images were one example. PCA works on any table where each row is a
thing and each column a measurement: fruits, students, cities. Let's try one where you can
check the answer with common sense."* Offer two ways and let them pick:

- **The fruit basket, built together (recommended for learning).** 12 fruits measured five
  ways (weight, sugar, acidity, water, vitamin C). Hand over to the `build-pca` skill (`/build`):
  the person writes the PCA program with you, line by line, sees weight wrongly win, fixes it
  with `standardize`, and places a kiwi it has never seen. Come back here afterwards.
- **The students table, quick.** The finished template on a made-up table, below. Before
  running, ask them to **guess**: *"Which of these four habits go together?"* Then compare the
  guess with the loadings.

**you** - copy the template and a small made-up sample table into the project's `work/`
(never over an existing file):
```sh
cd ~/pca-<name> && mkdir -p work && { [ -e work/pca_table.mnd ] || cp <agent>/own-data/pca_table.mnd work/; } && { [ -e work/table.csv ] || cp <agent>/own-data/sample.csv work/table.csv; } && head -3 work/table.csv
```
The sample is invented for teaching: 10 students, columns `study_hours`, `exam_grade`,
`phone_hours`, `sleep_hours`. It was built so that the first three move together and sleep
does not.

**you**
```sh
cd ~/pca-<name> && maned-run work/pca_table.mnd && cat work/explained.csv work/loadings.csv
```
Expected on the sample (`explained` and `loadings` are the last two blocks, three decimals):
```text
note: 'work/table.csv': line 1 is non-numeric, treated as header and skipped
...
75.673
23.909
-0.572,0.104
-0.564,0.179
0.572,-0.005
0.167,0.978
```
Read it with them, one line at a time:
- **`explained`**: PC1 holds 75.7 % of all the differences between the students, PC2 23.9 %.
  Two numbers per student keep almost everything the four columns said.
- **`loadings`**: one row per column, in the CSV's order; one column per component. PC1 weighs
  study (-0.57) and grade (-0.56) against phone (+0.57): it is the "studies vs. on the phone"
  axis. PC2 is almost only sleep (0.98): sleep varies on its own. The sign of a whole component
  is arbitrary; what matters is which columns share a sign.
- **`scores`** (`cat work/scores.csv`): each student's two coordinates, in the CSV's row order.
  Students with similar habits have similar scores.

These match an independent floating-point computation of the same standardized PCA (75.67 %,
23.92 %, the same loadings).

The run also saves the fitted model, `work/pca.mnm` (`out::model -> work/pca.mnm`). If they
want to place **new** rows on the same axes without refitting, a three-line program does it,
with `work/new.csv` in the same columns:
```mnd
mnd::quantmax=1000000;
mnd::quantmin=-1000000;
mnd::quantres=3;
in::m = model("work/pca.mnm");
in::xn = csv("work/new.csv");
calc::lambda_flow project(m, xn) {
    m xn ml_predict s =
} return s;
```
A row copied from the sample gets exactly its score from `work/scores.csv` (e.g. the first
student: `2006, 89`, i.e. 2.006 and 0.089). `ml_predict` refuses a model fitted at another
`quantres`, so keep the preamble the same as the template's.

**Their own CSV.** Copy it over `work/table.csv` only with their yes (or point the template at
another file by editing `in::x = csv("work/table.csv");`). Rules for the file:
- numbers only, one row per thing; a first row of column names is skipped automatically;
  `csv("work/f.csv", "a,c")` reads only the named (or 1-based numbered) columns;
- at least as many rows as `components`; `components: 2` is in the template, 3 is fine with
  enough rows and columns;
- `standardize: true` is on, because columns in different units (hours, grades, euros) would
  otherwise be dominated by the one with the largest numbers. Remove it only when every column
  has the same unit. With it on, large values (tested up to 500 000) are fine; with it off, a
  column with a wide spread can make PCA refuse with `a variance does not fit int32` (see the
  table at the end).

After editing the template, lint it: `cd ~/pca-<name> && maned-lint work/pca_table.mnd && echo
"lint clean"`.

## Done

Tell the person what they have, in three lines: their own folder `~/pca-<name>`, a check that
proved the math, and a page at http://localhost:8090 (with the 11 example images, if step 5b
option 2 ran; and `work/pca_table.mnd` for their own tables, if step 9 ran). Point them at the
project's `README.md` for the details, `/explain` for a plain-words tour, and `/build` to write a
PCA program of their own, line by line.

## When something fails

| you see | cause | do |
|---|---|---|
| `maned-run: command not found` / `maned-serve: command not found` | install folder not on PATH | step 2's PATH note, new terminal |
| version below 0.4.3, or an unknown operation (`eigendecomp`, `fft2d`, `log`, `calc::ml::pca`) or option (`--static`, `--cors`) | Maned too old | re-run the installer (step 2) or `brew upgrade maned` |
| `uname` says `MINGW`/`MSYS`/`CYGWIN` | Claude Code is on native Windows | start `claude` inside the WSL terminal |
| `error: bind 127.0.0.1:8090: Address already in use` (or 8091) | an old server is still running | the ports are fixed in `serve.sh` and `index.html`: stop the old process (step 8), do not change the port |
| `Could not reach ... Is serve.sh running, and did you open http://localhost:8090?` on the page | servers stopped, or the page was opened at `127.0.0.1` | step 6; open exactly `http://localhost:8090` |
| no plot, card says `Add at least 3 images` | fewer than 3 images with features | add images |
| no plot and no page styling | no internet for the CDN (Plotly, Bootstrap) | connect, reload |
| `set: Illegal option -`, `\r`, or `: not found` running a `.sh` | CRLF line endings | step 3's conversion |
| `FAIL  PCA matches numpy...` after `standardize: true` | expected: the check compares with center-only numpy | nothing; revert the change to see `ok` again |
| `FAIL` before any change | the copy differs from the tutorial | compare with `../PCA-tutorial` (`diff -r`), report it |
| `error: cannot open features.mnd` (or `pca.mnd`, `row.csv`...) | run outside the project folder | prefix `cd ~/pca-<name> &&` |
| `Error loading examples: examples/<name>: 404` | a name in `EXAMPLES` has no file in `web/examples/` | make the list match `ls web/examples` |
| a brand-new folder name is refused | `~/pca-<name>` already exists | step 3: resume it, or pick another name |
| `E026: cannot open 'check/expected.dqt'` (running `export_examples.mnd`) | run outside the project folder | prefix `cd ~/pca-<name> &&` (step 5b) |
| `cp: cannot stat '<agent>/seed/...'` or `.../own-data/...` | `<agent>` not replaced by the real path | `pwd` in this agent folder (step 2), use that absolute path |
| `in::x: 'work/table.csv': non-numeric cell 'x' at line N, column M` | text in a data cell (only the first row may be names) | fix that cell, or select numeric columns: `csv("work/table.csv", "a,c")` |
| `pca needs at least 2 rows, got 1` | the table has one data row | more rows; also at least as many rows as `components` |
| `pca: a variance does not fit int32 at quantres 3` | a column with a very wide spread, without `standardize: true` | keep `standardize: true`, or rescale that column, or `quantres=2` |
| `out::explained: 'explained' was not produced by this run` | an earlier error stopped the flow | fix the first `error:` line above it |
