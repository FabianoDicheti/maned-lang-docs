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
3. Fill in its `README.md` and `site.json`, and add your `.mnd` programs, scripts and apps.
4. Open a pull request against `main`.

A check called **community-guard** runs on every pull request. It fails if the
PR changes anything outside `tutorials/community/`. That is not a judgement on
the change; those files are mirrored, so edits to them cannot be merged here.

### `site.json`: your page on the site

Every project in `tutorials/community/` gets its own page in the **Community**
section of [maned-lang.com](https://maned-lang.com), in English and in
Brazilian Portuguese, built from a `site.json` file in your folder. Copy the one
in `_template/` and fill it in:

| field | what |
|---|---|
| `title` | `{"en": ..., "pt": ...}`: the page title in each language |
| `summary` | `{"en": ..., "pt": ...}`: one sentence for the project's tile on the Community page |
| `authors` | GitHub user names, the PR author first, then every co-author. They are shown as `By @user` links |
| `pr` | the number of your pull request (`null` until you know it) |
| `base` | the folder the `parts` are relative to, usually `"."` |
| `parts` | `{"en": [...], "pt": [...]}`: your Markdown files in reading order, one list per language. Several files are joined into one page |
| `thumb` | optional: a PNG in your folder for the tile, 16:10 (for example 640x400) |
| `diagram` | optional: `{"src": "a PNG in your folder", "alt": {"en": ..., "pt": ...}}`, shown at the top of your page |
| `shots` | optional: `[{"src": ..., "caption": {"en": ..., "pt": ...}}]`, screenshots of a real run, shown as a gallery |

Write the tutorial in both languages if you can. If you only write one, put the
same file in both lists, and the page says which language it is in. Images
stay small (PNG, at most 1600 px wide) and show a real run; no LAN addresses
in them either.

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
