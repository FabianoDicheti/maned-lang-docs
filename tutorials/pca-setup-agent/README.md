# PCA explorer — setup agent

A Claude Code assistant that puts a working **PCA image explorer** on your computer, in a
folder of your own, and explains it to you in plain words. You upload images; each one becomes
54 numbers (brightness, edges, where the light sits, structure, frequency); principal component
analysis reduces them to 3, drawn as a 3D plot with the component values beside it. Everything
that computes is a Maned program, in integers only, behind `maned-serve`. The project it
installs is `../PCA-tutorial`, explained at https://maned-lang.com/tutorial-pca.html.

## Use it

```sh
git clone https://github.com/FabianoDicheti/maned-lang-docs
cd maned-lang-docs/tutorials/pca-setup-agent
claude
```
Start `claude` **inside this folder** (`tutorials/pca-setup-agent`): that is what loads the
assistant. On Windows, do this in the WSL (Ubuntu) terminal, not in PowerShell.

Then, inside Claude Code, say what you want ("I want a PCA project for my brand", "quero um
projeto PCA da minha marca") or type:

| type | what happens |
|---|---|
| `/setup` | asks three questions (a name for your project, your OS, do you have images), then walks you through it one command at a time: checks Maned, copies the project to `~/pca-<name>`, proves its math against numpy, offers to put your brand and example images on the page (yours, or the tutorial's 11), serves it, and opens http://localhost:8090; then, if you want, PCA on a table. At the key steps it stops to tell you what is about to happen, shows you something concrete afterwards (how the computer "sees" a duck photo, the map of your images), and waits for you to continue or ask. About fifteen minutes. |
| `/explain` | the friendly tour: PCA told as a story with a basket of 12 fruits, a tiny example you can check with a pencil, every word with an everyday comparison (loadings = the recipe of a direction), what happens when you upload an image, things to try, a short quiz. `/explain loadings` explains one word; `/explain` alone shows a menu. |
| `/build` | write a PCA program in Maned **with** the assistant, one line at a time: read the fruit table, call `calc::ml::pca`, see weight wrongly win, fix it with `standardize`, save the model, and place a kiwi it has never seen. You choose to type each line yourself or let it write. `/build students` or `/build path/to/your.csv` for another table. |
| "what is my status?" | the read-only `pca-doctor` check-up: what is installed, which project folders exist, whether the servers are up, and which step to resume. |

Claude Code asks before every command it runs. Press Enter to allow, Esc to stop. Nothing runs
without your yes. The assistant loads automatically when `claude` starts in this folder: the three
skills (`setup-pca`, `learn-pca`, `build-pca`), the three commands, and the doctor subagent. It answers in the
language you write in.

## What you need

- **Claude Code** and a Claude account. Install: https://claude.com/claude-code
- **macOS 11+ or Linux** (glibc 2.35+: Ubuntu 22.04, Debian 12, Fedora 36 or newer). Windows
  only through **WSL** with Ubuntu 22.04 or newer.
- **Maned 0.4.3 or newer** (`maned-run`, `maned-serve`); the assistant installs or upgrades it.
- A browser with **internet** access: the page loads Plotly and Bootstrap from a CDN.
- Images are optional. With at least **3** of your own (PNG or JPEG) the plot shows yours;
  without any, the assistant writes out the tutorial's 11 example images (the same ones the
  check uses), and the plot works anyway.
- About 10 minutes and under 1 MB of disk.

## What it will and won't do for you

- **Does:** check prerequisites and tell you how to install what is missing; install Maned;
  copy the project into `~/pca-<name>`, fixing Windows line endings in its scripts; run
  `check/check.sh`; put your brand name in the page's title and heading; wire up the **Load
  Example Images** button with your own images, or with the tutorial's 11 example images
  (written out of `check/expected.dqt`, so you get a plot with no images of your own); switch
  on `standardize: true` if you want it (after explaining the trade-off); lint any changed
  `.mnd`; start, check, stop and restart the two servers; run PCA on a table of your own (a
  CSV), starting with a small sample table, and read the result with you.
- **Won't:** delete or overwrite your files. It copies into a folder only if the folder does not
  exist yet, and copies your images without moving or renaming the originals. Commands that
  need `sudo` (installing `git`) are printed for you to run.
- **Keeps nothing on a server.** Your images, labels and numbers live in your browser's
  IndexedDB; `maned-serve` listens only on this computer (127.0.0.1) and has no login.

## Files

```
.claude/skills/setup-pca/SKILL.md   the runbook: 9 steps, who runs what, a failure table
.claude/skills/learn-pca/SKILL.md   the tour: a menu, the fruit basket, a tiny example by hand, words, upload, try this, quiz
.claude/skills/build-pca/SKILL.md   the build-along: 7 stages from a fruit table to a saved model
.claude/commands/setup.md           /setup
.claude/commands/explain.md         /explain
.claude/commands/build.md           /build
.claude/agents/pca-doctor.md        the read-only check-up
seed/export_examples.mnd            writes the tutorial's 11 example images as PNGs (see seed/README.md)
own-data/pca_table.mnd              PCA of any numeric CSV: explained, loadings, scores, and the model (.mnm)
own-data/sample.csv                 a small made-up table (10 students x 4 columns) to try it on
own-data/fruits.csv                 12 fruits x 5 measurements (approximate values), for /explain and /build
own-data/kiwi.csv                   one fruit the model has never seen, for /build's last stage
```

The project itself lives next to this folder, in `../PCA-tutorial` (`features.mnd`, `pca.mnd`,
`serve.sh`, `web/index.html`, `check/`). The assistant never changes it: your copy in
`~/pca-<name>` is the one you customize and run.
