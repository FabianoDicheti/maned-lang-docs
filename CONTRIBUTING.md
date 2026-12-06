# Contributing

This repository is mostly a **mirror**. Almost every file is copied in from a
private workspace, and the next sync overwrites anything edited here. There is
one exception:

## `tutorials/community/` is yours

Pull requests that add or change files under `tutorials/community/` are
welcome. That folder is never touched by the sync, so your work stays as it was
merged.

1. Fork this repository and create a branch.
2. Copy `tutorials/community/_template/` to
   `tutorials/community/<your-project-name>/` (lowercase, hyphens, no spaces).
3. Fill in its `README.md` and add your `.mnd` programs, scripts and apps.
4. Open a pull request against `main`.

A check called **community-guard** runs on every pull request. It fails if the
PR changes anything outside `tutorials/community/`. That is not a judgement on
the change; those files are mirrored, so edits to them cannot be merged here.

### What a good contribution looks like

- **It runs from zero.** Someone with a fresh Maned install
  ([install guide](https://maned-lang.com/install.html)) can follow your README
  top to bottom and get the output you show.
- **It is small.** Keep binaries, datasets and model weights out of git. If
  your project needs them, add a download script and say where they come from
  and under what licence.
- **It is yours to publish.** Only commit code, text, and data you wrote or
  are allowed to redistribute. By opening a PR you agree that your contribution
  is published in this public repository.
- **It is self-contained.** Everything stays inside your own folder. Do not
  edit other contributors' projects unless you are fixing a bug they would want
  fixed. If you do, say so in the PR.
- **No secrets, no private addresses.** No API keys or tokens. No LAN IPs:
  write `<worker-ip>` and explain it in the README.

## Errors in the documentation

Do not open a pull request against `docs/` or the other tutorials. Open an
**issue** instead. That is the channel that reaches the source, and the fix
lands in the next sync.
