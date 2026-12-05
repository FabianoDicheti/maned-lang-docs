---
description: Walk me through setting up the Maned PCA image explorer from zero - my own project folder, the math checked against numpy, then the 3D plot in my browser.
---

Use the `setup-pca` skill and follow its rules and steps exactly, one step at a time.

Start by asking three things in one message: a name for the project or brand (it becomes
`~/pca-<name>`, lowercase, no spaces), my computer (macOS / Linux / Windows - Windows only
through WSL with Ubuntu 22.04 or newer), and whether I already have at least 3 PNG or JPEG
images (if not, offer the tutorial's own 11 example images). Then check the prerequisites,
copy `../PCA-tutorial` into my folder (cloning the repo if it is not a sibling), run
`check/check.sh` before anything else, offer the optional items one at a time (brand, example
images, `standardize`), serve it, and tell me how to use, stop and resume it. At the end, offer
PCA on a table: the fruit basket built together with me (`/build`), the students sample,
or my own CSV.

Show each command before running it, verify each step, explain in one plain sentence what each
step produced, and at the key steps (the check, the example images, serving, the first plot,
my own table) stop: tell me what is about to happen and why, show me something concrete
afterwards, and wait for me to choose to continue, hear more, or see more. Answer in the
language I write in, and never delete or overwrite my files.
