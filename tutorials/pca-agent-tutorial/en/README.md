# PCA setup agent — tutorial

🇧🇷 [Leia em português](../pt-BR/README.md)

A guide to the Claude Code assistant in [`tutorials/pca-setup-agent`](../../pca-setup-agent):
what it is for, what you need, and how to use each of its commands.

## What it is

The PCA setup agent is a **Claude Code assistant** that puts a working **PCA image explorer**
on your computer, in a folder of your own, and explains it to you in plain words.

The explorer is a web page. You upload images, and each one becomes **54 numbers**: brightness,
edges, where the light sits, structure and frequency. Principal component analysis (PCA)
reduces those 54 numbers to **3**, which are drawn as a 3D plot with the component values
beside it. Everything that computes is a Maned program that uses integers only and runs behind
`maned-serve`.

The project it installs is [`../../PCA-tutorial`](../../PCA-tutorial), explained step by step at
<https://maned-lang.com/tutorial-pca.html>. The agent never changes that folder. It copies it
to `~/pca-<name>`, and that copy is the one you customize and run.

## What it is for

| if you want to... | the agent... |
|---|---|
| see PCA working without ever having opened a terminal | runs every command for you, one at a time, asks before each one, and explains what happened |
| understand what PCA is | tells it as a story (a basket of 12 fruits), with a tiny example you can check with a pencil and a short quiz |
| have an image explorer with your brand | puts your brand name on the page and your own images (or the tutorial's 11) behind the **Load Example Images** button |
| trust the numbers | checks the integer-only PCA against numpy before you open the browser |
| run PCA on your own data (a CSV) | runs a ready-made template on your table and reads the result with you |
| write a PCA program yourself | builds it with you, one line at a time, from a fruit table to a saved model |

**What it does not do:**

- It never deletes or overwrites your files. It copies into a folder only if that folder does not
  exist yet, and it copies your images without moving or renaming the originals.
- It does not run `sudo`. Commands that need it, such as installing `git`, are printed for you
  to run yourself.
- It keeps nothing on a server. Your images, labels and numbers live in your browser's
  IndexedDB. `maned-serve` listens only on this computer (127.0.0.1) and has no login.

## What you need

- **Claude Code** and a Claude account. Install: <https://claude.com/claude-code>
- **macOS 11+ or Linux** with glibc 2.35+ (Ubuntu 22.04, Debian 12, Fedora 36 or newer).
  Windows works only through **WSL** with Ubuntu 22.04 or newer.
- **Maned 0.4.3 or newer** (`maned-run`, `maned-serve`). The agent installs or upgrades it.
- A browser with **internet access**: the page loads Plotly and Bootstrap from a CDN.
- Images are optional. With at least **3** of your own (PNG or JPEG), the plot shows yours.
  Without any, the agent writes out the tutorial's 11 example images and the plot works anyway.
- About 15 minutes and under 1 MB of disk.

## Quick start

```sh
git clone https://github.com/FabianoDicheti/maned-lang-docs
cd maned-lang-docs/tutorials/pca-setup-agent
claude
```

Start `claude` **inside the `tutorials/pca-setup-agent` folder**: that is what loads the
assistant (three skills, three commands and one subagent, all in `.claude/`). On Windows, do
this in the WSL (Ubuntu) terminal, not in PowerShell.

Then say what you want in your own words ("I want a PCA project for my brand", "explore my
images with PCA") or type one of the commands below.

> **Nothing runs without your yes.** Claude Code asks before every command. Press **Enter** to
> allow it, or **Esc** to stop. The agent answers in the language you write in.

## The commands

| type | what for | time |
|---|---|---|
| `/setup` | install and run the explorer, from zero | ~15 min |
| `/explain` | understand PCA and what you see on the screen | as long as you like |
| `/build` | write a PCA program in Maned, together with the agent | ~20 min |
| "what is my status?" | a read-only check-up of your setup | seconds |

### `/setup` — install the explorer

It starts with **three questions** in one message:

1. **A name** for the project or brand. It becomes the folder `~/pca-<name>`, in lowercase
   with no spaces ("Café Aurora" → `~/pca-cafe-aurora`).
2. **Your computer**: macOS, Linux or Windows (Windows only through WSL).
3. **Images**: do you have at least 3 PNG or JPEG images? If not, the agent offers the
   tutorial's 11 example images.

Then it works through these steps, one command at a time:

| step | what happens |
|---|---|
| 1. Three questions | name, OS, images |
| 2. Preflight | checks the system (glibc, macOS version, WSL), `git`, `curl`, and Maned 0.4.3+; installs Maned if it is missing |
| 3. Project folder | copies `../PCA-tutorial` to `~/pca-<name>` (only if it does not exist yet) and fixes Windows line endings in the scripts |
| 4. Prove the math | runs `check/check.sh`: both programs on 11 stored images, compared with numpy. Expect `RESULT: all checks passed` |
| 5. Make it yours *(optional)* | **a.** your brand name in the page's title and heading · **b.** example images (yours, or the tutorial's 11) · **c.** `standardize: true` in `pca.mnd`, after the trade-off is explained |
| 6. Serve it | starts two `maned-serve` servers: `features.mnd` on port **8090** and `pca.mnd` on port **8091** |
| 7. Use it | open **http://localhost:8090**, upload images (or click **Load Example Images**), and read the 3D plot together |
| 8. Stop and come back | `Ctrl+C` stops it; `cd ~/pca-<name> && sh serve.sh` brings it back |
| 9. PCA on a table *(optional)* | the fruit basket (`/build`), the students sample, or your own CSV |

At the **key steps** (4, 5b, 6–7 and 9), the agent stops and has a short conversation with you:

1. **Before**: what is about to happen, and why it matters.
2. **After**: what happened, plus a *peek* at something concrete. For example, how the computer
   "sees" a duck photo as 54 numbers, or which image sits at each end of PC1.
3. **A choice**: *"Continue, explain this more, or show me more?"* It waits for your answer.

`/setup` is **resumable**. If you stop in the middle and run it again, it detects what is
already done (Maned installed, folder copied, servers running) and skips it.

### `/explain` — understand PCA

`/explain` on its own shows a menu:

1. **The one-minute version**: PCA in one paragraph.
2. **The fruit basket**: PCA told as a story with 12 real fruits, step by step.
3. **A tiny example by hand**: four points you can check with a pencil.
4. **The words**: every term with an everyday comparison (loadings = the recipe of a direction).
5. **What happens when you upload an image**: the explorer, start to finish.
6. **Things to try**, and **a short quiz**.

With an argument, it explains just that: a word (`/explain loadings`), a number on the page, a
line of output, or a step. It always gives the concrete example before the abstract word, and
asks you to guess before it shows a result.

### `/build` — write PCA yourself

It builds a PCA program in Maned **with** you, one stage at a time. At each stage it shows the
new lines, explains every word, asks whether you want to type them yourself, runs the file, and
reads the result with you.

| stage | what you do |
|---|---|
| 1 | look at the fruit table (no code yet) |
| 2 | read the table, and peek at how the numbers arrive |
| 3 | call `calc::ml::pca` |
| 4 | ask for the explanation too (explained variance, loadings) |
| 5 | see weight wrongly win, and fix it with `standardize`: every column on the same ruler |
| 6 | write the results out and save the model (`.mnm`) |
| 7 | place a fruit it has never seen (the kiwi) |

Everything goes in `<lab>/work/build`, where `<lab>` is your `~/pca-<name>` (or `~/pca-lab` if
you do not have one). To use another table, pass it as an argument: `/build students` or
`/build path/to/your.csv`.

### "What is my status?" — the `pca-doctor` check-up

Ask "what is my status?", "what is missing?", "why does it fail?" or "is it running?", and a
**read-only** subagent checks the following:

- the system (native Windows, glibc, macOS version) and the Maned version;
- the `~/pca-*` folders, and whether every project file is present;
- Windows line endings (CRLF) in the scripts;
- your customizations (`standardize`, example images, own table, how far `/build` got);
- the servers on 8090 and 8091 (`/health`).

It replies with a table (item | state | evidence) and one line such as `Next: step 6 of /setup`.
It never installs, writes, starts or stops anything.

## A typical first session

```text
you    > /setup
agent  > A name for your project, your computer, and do you have 3+ images?
you    > Café Aurora, Linux, no images
agent  > Your folder will be ~/pca-cafe-aurora. ...checks Maned... copies the project...
agent  > Before we trust any picture, we check the arithmetic. [runs check/check.sh]
         RESULT: all checks passed. Continue, explain this more, or show me more?
you    > continue
agent  > Put "Café Aurora" on the page? Write out the tutorial's 11 example images?
...
agent  > Open http://localhost:8090 and click "Load Example Images".
```

## Using the explorer

Open **http://localhost:8090**. Use exactly `localhost`, not `127.0.0.1`: the PCA server only
accepts calls from that address. From the **third** image on, the 3D plot and the
**PCA Components** card appear.

- **PC1, PC2, PC3** are the three directions along which your images differ most. Each point is
  one image placed on them.
- **Explained** is how much of all the difference each direction holds, for example
  `PC1 (92.0%)`. With exactly 3 images, PC3 reads 0 %, because three points only span a plane.
- **Largest loadings** tell you what a component measures. On the tutorial's examples, PC1 is
  overall brightness.
- Images and numbers stay in **this browser** (IndexedDB). Clearing site data removes them.

**Stop:** press `Ctrl+C` in the terminal that runs `serve.sh`.
**Come back another day:**

```sh
cd ~/pca-<name> && sh serve.sh
```

Then open http://localhost:8090 again. Your images are still in the browser.

## PCA on your own table

PCA is not only for images. It works on any table with one row per thing and one column per
measurement. Step 9 of `/setup` runs it with `maned-run`, with no servers and no browser.

| file (in `own-data/`) | what |
|---|---|
| `pca_table.mnd` | PCA of any numeric CSV: explained, loadings, scores, and the model (`.mnm`) |
| `sample.csv` | a made-up table: 10 students × `study_hours`, `exam_grade`, `phone_hours`, `sleep_hours` |
| `fruits.csv` | 12 fruits × 5 measurements (weight, sugar, acidity, water, vitamin C), for `/explain` and `/build` |
| `kiwi.csv` | one fruit the model has never seen, for `/build`'s last stage |

Rules for your own CSV:

- numbers only, one row per thing (a first row of column names is skipped);
- at least as many rows as `components`;
- `standardize: true` stays on when columns use different units (hours, grades, euros).

## When something fails

| you see | do |
|---|---|
| `maned-run: command not found` | add the install folder to PATH (`export PATH="$HOME/.local/bin:$PATH"`) and open a new terminal |
| an unknown operation (`eigendecomp`, `fft2d`, `calc::ml::pca`) or option (`--static`, `--cors`) | Maned is older than 0.4.3: re-run the installer or `brew upgrade maned` |
| `uname` says `MINGW`/`MSYS`/`CYGWIN` | Claude Code is running on native Windows: start `claude` inside the WSL terminal |
| `Address already in use` on 8090/8091 | an old server is still running: stop it (step 8), do not change the port |
| `Could not reach ...` on the page | the servers are stopped, or the page was opened at `127.0.0.1`: run step 6, then open `http://localhost:8090` |
| `Add at least 3 images` | upload more images |
| no plot and no page styling | no internet for the CDN: connect and reload |
| `set: Illegal option -` or `\r` running a `.sh` | CRLF line endings: step 3 converts them |
| `FAIL PCA matches numpy` after `standardize: true` | this is expected (the check compares with center-only numpy) |

When in doubt, ask **"what is my status?"**. The full failure table is at the end of
[`setup-pca/SKILL.md`](../../pca-setup-agent/.claude/skills/setup-pca/SKILL.md).

## Inside the agent folder

```
.claude/skills/setup-pca/SKILL.md   the runbook: 9 steps, who runs what, a failure table
.claude/skills/learn-pca/SKILL.md   the tour: menu, fruit basket, tiny example, words, quiz
.claude/skills/build-pca/SKILL.md   the build-along: 7 stages, from a fruit table to a saved model
.claude/commands/setup.md           /setup
.claude/commands/explain.md         /explain
.claude/commands/build.md           /build
.claude/agents/pca-doctor.md        the read-only check-up
seed/export_examples.mnd            writes the tutorial's 11 example images as PNGs
own-data/                           pca_table.mnd and the sample tables
```

See also: the agent's own [README](../../pca-setup-agent/README.md), the project's
[README](../../PCA-tutorial/README.md), and the
[PCA explorer tutorial](https://maned-lang.com/tutorial-pca.html).
