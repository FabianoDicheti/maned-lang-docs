#!/usr/bin/env python3
# ---------------------------------------------------------------------------
# render_html.py - build the Maned documentation site.
#
#   python3 docs/site/render_html.py --out _site
#
# Standard library only; the Pages runner installs nothing. The markdown
# grammar and the syntax highlighter come from maned_md.py, shared with
# render_pdf.py so the site and the PDF cannot disagree.
#
# THE ALLOWLIST IS A PRIVACY BOUNDARY. The workspace docs/ tree holds session
# handoffs, superseded gap analyses with internal ticket numbers, and lab
# worker IPs. PAGES is the complete list of what may be published; a file not
# named there is not built, not copied, and not linkable. Adding a page is a
# deliberate edit here, never a glob.
#
# Two link failure modes, deliberately distinguished:
#   * a link to a file that does not exist        -> FATAL, the build stops
#   * a link to a real doc that is not published  -> rendered as plain text
# The second keeps the source documents honest for local readers (00_README
# legitimately indexes the *_PLAN.md design notes) without either leaking them
# or shipping a dead link.
# ---------------------------------------------------------------------------

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import hashlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from maned_md import (  # noqa: E402
    CODE_COLORS,
    CODE_TOKEN,
    MANED_FENCE_TAGS,
    document_title,
    heading_slug,
    looks_like_maned,
    scan_blocks,
)

SITE_DIR = Path(__file__).resolve().parent
DOCS_DIR = SITE_DIR.parent
SITE_TITLE = "Maned"
SITE_TAGLINE = "An integer-only dataflow language for linear algebra and small ML workloads"
# Absolute base for og: tags, which crawlers cannot resolve relatively.
SITE_URL = "https://maned-lang.com"

# The page chrome in each language a page can be written in. Everything else
# on a page is its markdown.
UI = {
    "en": {"toc": "On this page", "skip": "Skip to content",
           "problem": "Found a problem on this page?", "issue": "Open an issue",
           "community": "Community", "projects": "Projects",
           "all_projects": "Community projects", "index": "community/index.html"},
    "pt-BR": {"toc": "Nesta página", "skip": "Pular para o conteúdo",
              "problem": "Encontrou um problema nesta página?", "issue": "Abra uma issue",
              "community": "Comunidade", "projects": "Projetos",
              "all_projects": "Projetos da comunidade",
              "index": "community/index.pt.html"},
}

# ---------------------------------------------------------------------------
# The published set, in navigation order.
#
#   (section, source path relative to docs/, output path, nav label)
#
# A section with no pages is not rendered at all - no empty heading, no dead
# nav entry. That is what keeps the Examples slot below inert until the pages
# behind it exist.
# ---------------------------------------------------------------------------

PAGES = [
    # AUDIENCE: people writing Maned programs. Not contributors - the compiler
    # source is not published, so a page that says "see src/net/dispatch.cpp"
    # sends the reader somewhere they cannot go. The workspace's 01-11
    # reference chapters, the compiler-development guide, the build-from-source
    # guide and the project scorecards are all maintenance documentation and
    # are deliberately absent; site/under-the-hood.md covers the same machinery
    # from the outside, in terms of what it costs and buys the reader.
    ("", "site/home.md", "index.html", "Home"),

    ("Getting started", "site/install.md", "install.html", "Install"),
    # The positioning page: what a Bark fleet buys (determinism, commodity
    # hardware, verified speedups) and the honest FPGA future-work story.
    # Benefits and contracts only - no internals, by the same rule that keeps
    # the maintenance docs out of PAGES entirely. The page introduces the
    # kernel CONCEPT before the name Bark - hence the label.
    ("Getting started", "site/kernel.md", "kernel.html", "Kernel"),
    ("Getting started", "language/12_MANED_LANGUAGE_GUIDE.md",
     "guides/language.html", "Language guide"),
    # Written FOR the site: the workspace has the op TABLE (language guide §6)
    # and a corpus of example scripts, but nothing that teaches the integer
    # linear algebra itself - the scale arithmetic, the exact solvers, and the
    # matmul idioms that stand in for the loops the language does not have.
    ("Getting started", "site/linear-algebra.md",
     "linear-algebra.html", "Linear algebra"),
    # synth / profile:: / profile_vector - the two-directional half of the
    # algebraic story (properties -> matrix -> algebra -> matrix -> properties).
    # Its own page rather than a section of linear-algebra.md: the vocabulary
    # table alone is longer than most sections, and this is the feature with no
    # equivalent in the array languages a reader is arriving from.
    ("Getting started", "site/properties.md",
     "properties.html", "Properties and profiles"),
    # lang_084-092: importing float weight files into the integer language.
    # Written FOR the site: the workspace has the review/plan documents and
    # the op-table row, but nothing that teaches a user the width choice, the
    # per-block format, or the pack_rows story. Every code block and output
    # on the page was produced by a real run.
    ("Getting started", "site/packed-weights.md",
     "packed-weights.html", "Packed weights"),
    # lang_110-118: the .dqt container as the integer-native tensor file -
    # in::/out:: dqt(), ingestion format="dqt", and the .npy/.gguf input
    # story. Written FOR the site like packed-weights.md; every code block
    # and output produced by a real run of the roundtrip demos.
    ("Getting started", "site/dqt-tensors.md",
     "dqt-tensors.html", ".dqt tensor files"),
    ("Getting started", "site/under-the-hood.md",
     "under-the-hood.html", "How Maned runs your program"),
    # Written FOR the site from maned-bark/docs/operations/OPERATOR_GUIDE.md,
    # which is an internal field document: it carries ticket numbers, file:line
    # citations, lab machine names and the `make usb` build. This page keeps the
    # facts and drops all of that - it starts from a reader who was handed a
    # .img and has never seen the repo.
    ("Getting started", "site/bark-machines.md",
     "bark-machines.html", "Set up a Bark machine"),

    # The ML pages are written FOR the site (site/*.md) rather than lifted
    # from the workspace chapters: the workspace's calc::ml:: reference lives
    # inside 12_MANED_LANGUAGE_GUIDE.md section 9.4 and is written for someone
    # who already knows the language. These teach it, and every code block and
    # output in them is copied from a tutorial script in mnd_scripts/tutorials/
    # that was run to produce it.
    ("Machine learning", "site/machine-learning.md",
     "guides/machine-learning.html", "The calc::ml:: algorithms"),
    ("Machine learning", "site/ml-parallel.md",
     "guides/ml-parallel.html", "Training across Bark devices"),

    # The embedding story: manedpy / maned-rs / maned-kotlin, published to
    # PyPI, crates.io and Maven Central at engine-aligned versions. The
    # overview keeps its pre-section URL (bindings.html was live and linked
    # before the section existed); each language page is the step-by-step
    # guide. Every output on all four pages is from a real run of the
    # examples shipped in the binding repos.
    ("Integration", "site/bindings.md",
     "bindings.html", "Overview"),
    ("Integration", "site/integration-python.md",
     "integration/python.html", "Python"),
    ("Integration", "site/integration-kotlin.md",
     "integration/kotlin.html", "Kotlin"),
    ("Integration", "site/integration-rust.md",
     "integration/rust.html", "Rust"),

    ("Going further", "language/15_REMOTE_WORKER_GUIDE.md",
     "guides/remote-workers.html", "Remote workers"),
    # The combinator/lambda story. Section 11 of the language guide is a
    # status TABLE (what is implemented, reserved, retracted); this page is
    # the part a reader needs first - that the stack operators ARE the birds,
    # so nothing is missing from a program that never names one.
    ("Going further", "site/lambda-calculus.md",
     "guides/lambda-calculus.html", "Lambda calculus and the birds"),

    ("Going further", "language/16_DIAGNOSTICS.md",
     "guides/diagnostics.html", "Diagnostics reference"),

    ("Specification", "spec/RPN_SYNTAX_SPECIFICATION.md",
     "spec/rpn-syntax.html", "RPN syntax (normative)"),

    # ── Examples ────────────────────────────────────────────────────────────
    # Reserved slot, owned by a separate work stream. It is generated from the
    # headers of mnd_scripts/examples/*.mnd plus their captured output. To
    # light it up, append rows here in the form:
    #
    #   ("Examples", "site/generated/examples/<name>.md",
    #    "examples/<name>.html", "<label>"),
    #
    # Nothing else in this file needs to change: an empty section is skipped,
    # and a populated one renders like any other.
    #
    # The pages below are generated by tools/gen_example_pages.py, which also
    # RERUNS every script - regenerate there, never edit the .md by hand.
    ("Examples", "site/generated/examples/rpn-postfix.md",
     "examples/rpn-postfix.html", "Postfix basics"),
    ("Examples", "site/generated/examples/matrix-ops.md",
     "examples/matrix-ops.html", "Matrix operations"),
    ("Examples", "site/generated/examples/tensor-literals.md",
     "examples/tensor-literals.html", "Tensor literals"),
    ("Examples", "site/generated/examples/quantization.md",
     "examples/quantization.html", "Quantization in practice"),
    ("Examples", "site/generated/examples/neural-layer.md",
     "examples/neural-layer.html", "A neural layer"),
    ("Examples", "site/generated/examples/axis-reductions.md",
     "examples/axis-reductions.html", "Per-axis reductions"),
    ("Examples", "site/generated/examples/conv-pool.md",
     "examples/conv-pool.html", "Convolution and pooling"),
    ("Examples", "site/generated/examples/repeat-loops.md",
     "examples/repeat-loops.html", "Bounded repetition"),
    ("Examples", "site/generated/examples/stack-ops.md",
     "examples/stack-ops.html", "Stack operators"),
    ("Examples", "site/generated/examples/lambda-birds.md",
     "examples/lambda-birds.html", "The combinator birds"),

    # ── Tutorial ────────────────────────────────────────────────────────────
    # Last in the nav on purpose: one project, start to finish, read after
    # the reference. A "System One" decision layer - a memory that answers in
    # 8 ms and learns from an XLM-R worker the reader sets up from a USB
    # stick - with consumers in three languages. ONE page, ONE GENERATED
    # file: tools/gen_tutorial_pages.py splices the project files of
    # mnd_scripts/tutorials/system_one/ and the outputs it captured into the
    # part templates under site/tutorial-src/ and concatenates them. Edit the
    # templates or the project, never tutorial.md. Every output on the page
    # is from a real run of that folder.
    ("Tutorial", "site/tutorial.md", "tutorial.html", "Build a System One"),
    # The accuracy-first edition of the same project: `gen_tutorial_pages.py --tutorial
    # system-one-accurate` splices mnd_scripts/tutorials/system_one_accurate/ into the
    # templates under site/tutorial-accurate-src/.
    ("Tutorial", "site/tutorial-accurate.md", "tutorial-accurate.html", "System One, accuracy-first"),
    # The second project, built the same way: `gen_tutorial_pages.py --tutorial pca`
    # splices mnd_scripts/tutorials/pca/ and the outputs its capture.sh wrote into
    # the templates under site/tutorial-pca-src/. An image explorer whose 54
    # features and PCA are two programs behind maned-serve, integer-only throughout.
    ("Tutorial", "site/tutorial-pca.md", "tutorial-pca.html", "Build a PCA explorer"),
]

# Docs that exist in the workspace but are deliberately NOT published. Linking
# to one is not an error - the link is flattened to plain text. Anything not in
# this set and not in PAGES is a genuine broken link and fails the build.
UNPUBLISHED = {
    # Maintenance and project documentation - see the note on PAGES.
    "README.md",
    "language/00_README.md",
    "language/01_PROJECT_STRUCTURE.md",
    "language/02_LANGUAGE_FRONTEND.md",
    "language/03_IR_AND_PROTOCOLS.md",
    "language/04_INTERPRETER_AND_QUANTIZATION.md",
    "language/05_MLIR_COMPILER.md",
    "language/06_NETWORK_AND_DISPATCH.md",
    "language/07_CLI_AND_SCRIPTS.md",
    "language/08_BUILD_AND_ARTIFACTS.md",
    "language/09_TESTING.md",
    "language/10_BENCHMARKS_AND_EXAMPLES.md",
    "language/11_EDITOR_INTEGRATION.md",
    "language/13_MANED_USAGE_GUIDE.md",
    "language/14_MANED_COMPILER_DEVELOPMENT_GUIDE.md",
    "language/17_OBJECTIVES.md",
    "spec/GRAMMAR_NOTES.md",
    "contracts/INTEGRATION_CONTRACT.md",

    # Directories the docs index but the site does not carry. These are
    # listed BY NAME rather than detected on disk on purpose: the mirror does
    # not contain them at all, so a filesystem check would resolve one way in
    # the workspace and another in CI - and CI's answer is the one that ships.
    "capability",
    "history",
    "scripts",

    "language/AULA_MANED.md",
    "language/DATAFRAME_PLAN.md",
    "language/FILE_IO_PLAN.md",
    "language/LANGUAGE_IMPROVEMENTS_2026-09-14.md",
    "language/NESTED_FLOWS_PLAN.md",
    "language/NESTED_FLOWS_REQUIREMENTS.md",
    "language/SERVE_PLAN.md",
    "language/render_pdf.py",
    "CAPABILITY_REVIEW.md",
    "GAP_ANALYSIS.md",
    "GAP_ANALYSIS_2026-09-16.md",
    "GAP_VERIFICATION_2026-09-17.md",
    "QUANTIZATION_REVIEW_2026-09-18.md",
    "capability/language_surface.md",
    "capability/ops_and_execution.md",
    "capability/tooling_io_distribution.md",
    "scripts/EXAMPLES_VERIFICATION.md",
    "scripts/OBJECTIVES_VERIFICATION.md",
    "scripts/RUN_LOG.md",
    "scripts/runlog_A_examples_benchmarks.md",
    "scripts/runlog_B_demos_remote.md",
    "scripts/runlog_C_demos_verify_serve.md",
    "scripts/runlog_D_ml14sep.md",
    "history/2026-07-21_checkpoint.md",
    "history/2026-07-21_current_state.md",
    "history/review.md",
    "history/task_14_sep.md",
    "history/todo.md",
}

SOURCE_TO_OUTPUT = {src: out for _, src, out, _ in PAGES}
OUTPUTS = {out for _, _, out, _ in PAGES}

# Small icons rendered inside the page's h1, left of the title - not in the
# markdown body, where an image is laid out as an illustration. Keyed by
# output path; assets generated at 120px by tools/build_assets.sh.
# Pages that are a book rather than an article: the whole tutorial on one
# page. Two layout consequences, both decided here so the markdown stays free
# of layout hints: every illustration runs the full measure as a block of its
# own (a diagram that floats beside a 60-line program is unreadable), and the
# "On this page" list stops at h2 - the parts - since the h3 steps of nine
# parts would not fit the viewport.
BOOK_PAGES = {"site/tutorial.md", "site/tutorial-accurate.md", "site/tutorial-pca.md"}

PAGE_ICONS = {
    "integration/python.html": "assets/img/icon-python.png",
    "integration/kotlin.html": "assets/img/icon-kotlin.png",
    "integration/rust.html": "assets/img/icon-rust.png",
    "dqt-tensors.html": "assets/img/icon-dqt.png",
}


def png_size(path: Path):
    """(width, height) from a PNG's IHDR, or None.

    Emitting intrinsic dimensions stops the page reflowing when the artwork
    finishes loading - the illustrations are large enough that the jump is
    the difference between a readable page and one that moves under you.
    """
    try:
        with path.open("rb") as handle:
            header = handle.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return (
            int.from_bytes(header[16:20], "big"),
            int.from_bytes(header[20:24], "big"),
        )
    except OSError:
        return None


class BuildError(Exception):
    """A problem the author must fix; aborts the build with a located message."""


# ---------------------------------------------------------------------------
# Inline markup
# ---------------------------------------------------------------------------

# Alt text may hold balanced brackets two deep (a screenshot's alt describes
# output like [[2, 4], [0, 2]]); a bare [^\]]* dropped such an image silently.
_IMAGE = re.compile(r"!\[((?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")
# An image whose target is a YouTube URL renders as an embedded player
# instead of an <img>. Accepts watch, share (youtu.be) and embed URLs; the
# page always embeds via the nocookie host regardless of which was written.
_YOUTUBE = re.compile(
    r"^https://(?:www\.)?(?:youtube(?:-nocookie)?\.com/(?:watch\?v=|embed/)"
    r"|youtu\.be/)(?P<id>[\w-]{6,})"
)
_LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
_CODE = re.compile(r"`([^`]+)`")
_BOLD = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC = re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])")
_PLACEHOLDER = re.compile(r"\x00(\d+)\x00")


def _resolve_link(target: str, src: str, where: str) -> str | None:
    """Rewrite a doc-relative markdown link to its site URL.

    Returns None when the target is a real but unpublished document, which the
    caller renders as plain text. Raises BuildError for a target that does not
    exist at all.
    """
    if target.startswith(("http://", "https://", "mailto:", "#")):
        return target

    path, _, anchor = target.partition("#")
    if not path:
        return target

    # A ".html" target is already a site URL, written site-root-relative.
    # Pages authored FOR the site (site/home.md) link to output paths rather
    # than to markdown sources, because the page they point at may have no
    # one-to-one source - so resolve it against the site root, not the disk.
    if path.endswith(".html"):
        # Validate it: these are hand-written in site/*.md and point at output
        # paths, so removing a page from PAGES silently turns every link to it
        # into a 404. The markdown-source links are checked against the
        # allowlist; these have to be checked against the built page set.
        if path not in OUTPUTS:
            raise BuildError(
                f"{where}: link to '{target}' names no published page.\n"
                f"        Published pages: {', '.join(sorted(OUTPUTS))}"
            )
        depth = SOURCE_TO_OUTPUT[src].count("/")
        return "../" * depth + target

    # Resolve relative to the SOURCE document, then express relative to docs/.
    src_dir = (DOCS_DIR / src).parent
    resolved = (src_dir / path).resolve()
    try:
        rel = resolved.relative_to(DOCS_DIR.resolve()).as_posix()
    except ValueError:
        # Points outside docs/ (e.g. ../../maned-bark/...). Those targets are
        # not part of this site and are not ours to verify; flatten them.
        return None

    if rel in SOURCE_TO_OUTPUT:
        out = SOURCE_TO_OUTPUT[rel]
        depth = SOURCE_TO_OUTPUT[src].count("/")
        prefix = "../" * depth
        return prefix + out + (f"#{anchor}" if anchor else "")

    if rel in UNPUBLISHED:
        return None

    # Any other directory link: never a site page, since only the files in
    # PAGES are published. Flatten rather than fail.
    if resolved.is_dir():
        return None

    if not resolved.exists():
        raise BuildError(
            f"{where}: link to '{target}' does not exist.\n"
            f"        Resolved to: {resolved}\n"
            f"        Fix the link, or - if the file was renamed - update the source."
        )

    raise BuildError(
        f"{where}: link to '{target}' points at '{rel}', which is neither\n"
        f"        published (PAGES) nor listed as deliberately unpublished\n"
        f"        (UNPUBLISHED). Add it to one of the two lists in render_html.py."
    )


def inline(text: str, src: str, where: str, state=None) -> str:
    """Markdown inline -> HTML. Code spans are masked so their contents are
    never re-parsed as markup (several docs contain `**` inside backticks)."""
    if state is None:
        state = {"images": 99}   # non-first: callers without page state
    spans: list[str] = []

    def stash(match: re.Match) -> str:
        spans.append(html.escape(match.group(1), quote=False))
        return f"\x00{len(spans) - 1}\x00"

    text = _CODE.sub(stash, text)
    text = html.escape(text, quote=False)

    def link(match: re.Match) -> str:
        label, target = match.group(1), html.unescape(match.group(2))
        if state.get("passthrough_links"):
            # --single renders a document this site does not own (the dist
            # repo's landing page). Its links point into ITS repo, so the
            # allowlist does not apply - emit them unchanged and let the
            # caller report anything suspicious.
            external = target.startswith(("http://", "https://", "mailto:"))
            if not external and not target.startswith("#"):
                state.setdefault("foreign_links", []).append(target)
            extra = ' target="_blank" rel="noopener"' if external else ""
            return f'<a href="{html.escape(target, quote=True)}"{extra}>{label}</a>'
        resolver = state.get("resolve_link")
        href = resolver(target) if resolver else _resolve_link(target, src, where)
        if href is None:
            return label  # real but unpublished, or outside this site
        external = href.startswith(("http://", "https://"))
        extra = ' target="_blank" rel="noopener"' if external else ""
        return f'<a href="{html.escape(href, quote=True)}"{extra}>{label}</a>'

    def image(match: re.Match) -> str:
        alt, asset = match.group(1), html.unescape(match.group(2))
        caption = match.group(3)

        # A YouTube target becomes an embedded player, not an illustration:
        # class "video" keeps it out of the illus float logic, and the iframe
        # is lazy because the player is never the first paint on a page.
        video = _YOUTUBE.match(asset)
        if video:
            embed = ("https://www.youtube-nocookie.com/embed/"
                     + video.group("id"))
            frame = (
                f'<iframe src="{html.escape(embed, quote=True)}" '
                f'title="{html.escape(alt, quote=True)}" loading="lazy" '
                f'allow="accelerometer; clipboard-write; encrypted-media; '
                f'gyroscope; picture-in-picture; web-share" '
                f'referrerpolicy="strict-origin-when-cross-origin" '
                f'allowfullscreen></iframe>'
            )
            tail = (f"<figcaption>{html.escape(caption)}</figcaption>"
                    if caption else "")
            return f'<figure class="video">{frame}{tail}</figure>'

        # Image sources are written site-root-relative, like .html links. A
        # community page resolves its own (its images live in the project
        # folder, not under assets/): the hook returns the URL and the file.
        resolver = state.get("resolve_image")
        if resolver:
            url, fs_path = resolver(asset)
            asset_file = fs_path
        else:
            url = "../" * SOURCE_TO_OUTPUT[src].count("/") + asset
            asset_file = SITE_DIR / asset

        # Serve WebP where a sibling exists and fall back to the PNG. Both are
        # generated from the originals in IMAGENS/ by tools/build_assets.sh.
        # The first image on a page is above the fold; lazy-loading it only
        # delays the thing the reader is looking at.
        state["images"] += 1
        eager = state["images"] == 1
        load = (' loading="eager" fetchpriority="high"' if eager
                else ' loading="lazy"')
        size = png_size(asset_file) if asset_file else None
        dims = f' width="{size[0]}" height="{size[1]}"' if size else ""

        webp = asset_file.with_suffix(".webp") if asset_file else None
        if asset.endswith(".png") and webp and webp.is_file():
            webp_url = url[:-4] + ".webp"
            img = (
                f'<picture><source srcset="{html.escape(webp_url, quote=True)}" '
                f'type="image/webp">'
                f'<img src="{html.escape(url, quote=True)}" '
                f'alt="{html.escape(alt, quote=True)}"{dims}{load} '
                f'decoding="async"></picture>'
            )
        else:
            img = (
                f'<img src="{html.escape(url, quote=True)}" '
                f'alt="{html.escape(alt, quote=True)}"{dims}{load} decoding="async">'
            )
        if caption:
            return f'<figure class="illus">{img}<figcaption>{html.escape(caption)}</figcaption></figure>'
        return f'<figure class="illus">{img}</figure>'

    text = _IMAGE.sub(image, text)
    text = _LINK.sub(link, text)
    text = _BOLD.sub(r"<strong>\1</strong>", text)
    text = _ITALIC.sub(r"<em>\1</em>", text)
    text = _PLACEHOLDER.sub(lambda m: f"<code>{spans[int(m.group(1))]}</code>", text)
    return text


# ---------------------------------------------------------------------------
# Highlighting for non-Maned fences. Same token categories - and therefore
# the same generated tokens.css palette - as the Maned highlighter in
# maned_md.py; these exist so the Integration pages' Python/Kotlin/Rust/shell
# blocks are not walls of plain text. Deliberately small: comments, strings,
# numbers, keywords and annotations buy the readability; nobody is parsing.
# ---------------------------------------------------------------------------

LANG_TOKEN = {
    "python": re.compile(
        r"(?P<comment>#[^\n]*)"
        r"|(?P<string>(?:[rbfuRBFU]{1,2})?(?:\"\"\"(?:\\.|[^\\])*?\"\"\""
        r"|'''(?:\\.|[^\\])*?'''"
        r"|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'))"
        r"|(?P<number>\b(?:0x[0-9A-Fa-f]+|\d+(?:\.\d+)?)\b)"
        r"|(?P<directive>@\w[\w.]*)"
        r"|(?P<keyword>\b(?:def|return|import|from|as|with|for|in|if|elif"
        r"|else|try|except|finally|raise|class|lambda|while|pass|and|or|not"
        r"|is|True|False|None)\b)"
        r"|(?P<builtin>\b(?:print|open|len|list|dict|range|str|int|type)\b)"
        r"|(?P<operator>==|!=|<=|>=|->|[=+*/%<>(){}\[\],.:-])"
    ),
    "rust": re.compile(
        r"(?P<comment>//[^\n]*|(?s:/\*.*?\*/))"
        r"|(?P<string>\"(?:\\.|[^\"\\])*\")"
        r"|(?P<directive>#!?\[[^\]\n]*\]|\b\w+!)"
        r"|(?P<number>\b\d[\d_]*(?:\.\d+)?(?:[iu](?:8|16|32|64|size)|f32|f64)?\b)"
        r"|(?P<keyword>\b(?:fn|let|mut|pub|use|mod|struct|enum|impl|trait"
        r"|for|in|if|else|match|return|async|await|move|loop|while|const"
        r"|static|ref|dyn|where|unsafe|type|crate|super|self|Self|as)\b)"
        r"|(?P<builtin>\b(?:String|Vec|Arc|Box|Result|Option|Ok|Err|Some|None"
        r"|i8|i16|i32|i64|u8|u16|u32|u64|usize|f32|f64|bool|str)\b)"
        r"|(?P<operator>::|->|=>|==|!=|<=|>=|&&|\|\||[=&?+*/<>(){}\[\],.;:-])"
    ),
    "kotlin": re.compile(
        r"(?P<comment>//[^\n]*|(?s:/\*.*?\*/))"
        r"|(?P<string>\"\"\"(?s:.*?)\"\"\"|\"(?:\\.|[^\"\\\n])*\")"
        r"|(?P<number>\b\d[\d_]*(?:\.\d+)?[fL]?\b)"
        r"|(?P<directive>@\w+)"
        r"|(?P<keyword>\b(?:fun|val|var|import|package|class|object|interface"
        r"|return|if|else|when|for|in|while|suspend|override|data|sealed"
        r"|null|true|false|is|as)\b)"
        r"|(?P<builtin>\b(?:println|use|it|to|listOf|mapOf|plugins"
        r"|repositories|dependencies|implementation|runtimeOnly|application"
        r"|mavenCentral)\b)"
        r"|(?P<operator>==|!=|<=|>=|->|\?\.|!!|[=+*/<>(){}\[\],.:-])"
    ),
    "sh": re.compile(
        r"(?P<comment>#[^\n]*)"
        r"|(?P<string>\"(?:\\.|[^\"\\])*\"|'[^']*')"
        r"|(?P<directive>\$\{?\w+\}?)"
        r"|(?P<keyword>\b(?:export|cd|if|then|else|fi|for|do|done|source"
        r"|until|while)\b)"
        r"|(?P<builtin>\b(?:pip|pip3|python3|python|cargo|gradle|curl|mkdir"
        r"|git|gh|sh|brew|tar|cp|ls)\b)"
        r"|(?P<number>\b\d+\b)"
        r"|(?P<operator>&&|\|\||[|;<>=\\])"
    ),
}
# One tokenizer per family; the tags authors actually type are aliases.
LANG_TOKEN["py"] = LANG_TOKEN["python"]
LANG_TOKEN["rs"] = LANG_TOKEN["rust"]
LANG_TOKEN["kt"] = LANG_TOKEN["kts"] = LANG_TOKEN["kotlin"]
LANG_TOKEN["bash"] = LANG_TOKEN["shell"] = LANG_TOKEN["zsh"] = LANG_TOKEN["sh"]


def highlight(source: str, token_re=CODE_TOKEN) -> str:
    """Colour a snippet with the shared tokenizer (Maned by default)."""
    out: list[str] = []
    cursor = 0
    for match in token_re.finditer(source):
        if match.start() > cursor:
            out.append(html.escape(source[cursor:match.start()]))
        category = match.lastgroup or "plain"
        out.append(
            f'<span class="t-{category}">{html.escape(match.group(0))}</span>'
        )
        cursor = match.end()
    if cursor < len(source):
        out.append(html.escape(source[cursor:]))
    return "".join(out)


# ---------------------------------------------------------------------------
# Block rendering
# ---------------------------------------------------------------------------

def render_blocks(blocks, src: str, extra_state=None):
    """Return (html, toc) where toc is a list of (level, slug, text) for h2/h3."""
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    seen: dict[str, int] = {}
    first_h1 = True
    state = dict(extra_state or {})
    state["images"] = 0

    for block in blocks:
        kind = block[0]
        where = f"docs/{src}"

        if kind == "heading":
            _, level, text = block
            rendered = inline(text, src, where, state)
            if level == 1 and first_h1:
                first_h1 = False
                continue  # the page header already shows the title
            slug = heading_slug(text)
            if slug in seen:
                seen[slug] += 1
                slug = f"{slug}-{seen[slug]}"
            else:
                seen[slug] = 0
            if level in (2, 3):
                toc.append((level, slug, re.sub(r"<[^>]+>", "", rendered)))
            out.append(
                f'<h{level} id="{slug}">{rendered}'
                f'<a class="anchor" href="#{slug}" aria-label="Link to this section">#</a>'
                f"</h{level}>"
            )

        elif kind == "para":
            rendered = inline(block[1], src, where, state)
            if rendered.startswith("<figure") and rendered.endswith("</figure>"):
                out.append(rendered)
            else:
                out.append(f"<p>{rendered}</p>")

        elif kind == "code":
            _, lang, body = block
            maned = lang in MANED_FENCE_TAGS or (not lang and looks_like_maned(body))
            if maned:
                inner = highlight(body)
            elif lang in LANG_TOKEN:
                inner = highlight(body, LANG_TOKEN[lang])
            else:
                inner = html.escape(body)
            label = lang or ("mnd" if maned else "")
            attr = f' data-lang="{html.escape(label, quote=True)}"' if label else ""
            out.append(f'<pre class="code"{attr}><code>{inner}</code></pre>')

        elif kind == "quote":
            body = inline(block[1], src, where, state)
            # A "**Role:**" opener is the precedence marker from
            # docs/README.md; give it a callout of its own so the rule a
            # document lives under is visible at a glance on the web too.
            cls = "callout role" if block[1].lstrip().startswith("**Role:**") else "callout"
            out.append(f'<blockquote class="{cls}">{body}</blockquote>')

        elif kind == "table":
            rows = block[1]
            head = "".join(f"<th>{inline(c, src, where, state)}</th>" for c in rows[0])
            body = "".join(
                "<tr>" + "".join(f"<td>{inline(c, src, where, state)}</td>" for c in r) + "</tr>"
                for r in rows[1:]
            )
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead>'
                f"<tbody>{body}</tbody></table></div>"
            )

        elif kind == "list":
            _, ordered, items = block
            tag = "ol" if ordered else "ul"
            lis = "".join(f"<li>{inline(i, src, where, state)}</li>" for i in items)
            out.append(f"<{tag}>{lis}</{tag}>")

        elif kind == "rule":
            out.append("<hr>")

    if extra_state is not None:
        extra_state.update(state)
    body = "\n".join(out)
    # The first illustration on a page is the hero and runs the full measure;
    # any later one floats beside the prose. Deciding by position keeps the
    # markdown free of layout hints - an author writes ![alt](src) and nothing
    # else.
    # On a book page (BOOK_PAGES) every figure is a block at the full measure.
    if src in BOOK_PAGES:
        body = body.replace('<figure class="illus">', '<figure class="illus wide">')
        toc = [entry for entry in toc if entry[0] == 2]
        return body, toc
    first = body.find('<figure class="illus">')
    if first != -1:
        head, tail = body[: first + 1], body[first + 1 :]
        body = head + tail.replace('<figure class="illus">',
                                   '<figure class="illus side">')
    # A screenshot (anything under assets/img/screens/) is only useful at a size
    # where its text reads, so it always runs the full measure, wherever it sits.
    body = re.sub(r'<figure class="illus(?: side)?">(?=(?:(?!</figure>).)*assets/img/screens/)',
                  '<figure class="illus wide">', body, flags=re.S)
    return body, toc


# ---------------------------------------------------------------------------
# Page shell
# ---------------------------------------------------------------------------

def nav_rows():
    """PAGES with the Community rows (discovered at build time) placed right
    after the last Tutorial row."""
    rows = list(PAGES)
    if COMMUNITY_ROWS:
        last = max((i for i, r in enumerate(rows) if r[0] == "Tutorial"), default=len(rows) - 1)
        rows[last + 1:last + 1] = COMMUNITY_ROWS
    return rows


def nav_html(current_out: str) -> str:
    depth = current_out.count("/")
    prefix = "../" * depth
    parts: list[str] = []
    section = None
    # A Portuguese twin (x.pt.html) lights up its English entry.
    current_out = current_out.replace(".pt.html", ".html")
    for sec, _src, out, label in nav_rows():
        if sec != section:
            if section is not None:
                parts.append("</ul>")
            if sec:
                parts.append(f'<h2 class="nav-section">{html.escape(sec)}</h2>')
            parts.append("<ul>")
            section = sec
        active = ' class="active"' if out == current_out else ""
        parts.append(f'<li><a href="{prefix}{out}"{active}>{html.escape(label)}</a></li>')
    parts.append("</ul>")
    return "\n".join(parts)


def page_icon(current_out: str, prefix: str) -> str:
    """The h1's leading icon, or nothing - most pages have none."""
    asset = PAGE_ICONS.get(current_out)
    if not asset:
        return ""
    size = png_size(SITE_DIR / asset)
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
    return (f'<img class="page-icon" src="{prefix}{asset}" alt=""{dims} '
            f'decoding="async">')


# The stylesheet's content hash, appended to its URL so a deploy that changes
# it is seen at once instead of after the host's cache max-age.
CSS_VERSION = hashlib.sha256(
    (Path(__file__).resolve().parent / "assets" / "site.css").read_bytes()).hexdigest()[:10]


def page_html(title: str, body: str, toc, current_out: str, source_rel: str,
              lang: str = "en", alternates=None, description: str | None = None) -> str:
    depth = current_out.count("/")
    prefix = "../" * depth
    # "Maned · Maned" on the landing page reads like a bug, because it is one.
    page_title = title if title == SITE_TITLE else f"{title} · {SITE_TITLE}"
    page_title = html.escape(page_title)

    toc_html = ""
    if len(toc) > 1:
        items = "".join(
            f'<li class="lv{level}"><a href="#{slug}">{text}</a></li>'
            for level, slug, text in toc
        )
        toc_html = (f'<nav class="toc"><h2>{UI[lang]["toc"]}</h2>'
                    f'<ul>{items}</ul></nav>')
    rail = toc_html + community_rail(prefix, lang)
    if rail:
        rail = f'<aside class="rail">{rail}</aside>'
    # hreflang twins: the same page in the other language (community pages).
    alt_links = "".join(
        f'\n<link rel="alternate" hreflang="{hl}" href="{html.escape(href, quote=True)}">'
        for hl, href in (alternates or [])
    )
    desc = html.escape(description or SITE_TAGLINE)

    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<meta name="description" content="{desc}">{alt_links}
<link rel="stylesheet" href="{prefix}assets/site.css?v={CSS_VERSION}">
<link rel="stylesheet" href="{prefix}assets/tokens.css">
<link rel="icon" href="{prefix}assets/img/favicon.ico" sizes="any">
<link rel="icon" href="{prefix}assets/img/mark-512.png" type="image/png">
<link rel="apple-touch-icon" href="{prefix}assets/img/apple-touch-icon.png">
<meta name="theme-color" content="#A95F2A">
<meta property="og:title" content="{page_title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{SITE_URL}/assets/img/hero.png">
<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
</head>
<body>
<a class="skip" href="#content">{UI[lang]["skip"]}</a>
<input type="checkbox" id="nav-toggle" hidden>
<header class="topbar">
  <label for="nav-toggle" class="burger" aria-label="Toggle navigation">☰</label>
  <a class="brand" href="{prefix}index.html">
    <img src="{prefix}assets/img/mark-64.png" alt="" width="26" height="26">{SITE_TITLE}</a>
</header>
<div class="shell">
  <aside class="sidebar">
    <a class="brand desktop" href="{prefix}index.html">
      <img src="{prefix}assets/img/mark-64.png" alt="" width="34" height="34">{SITE_TITLE}</a>
    <p class="tagline">{html.escape(SITE_TAGLINE)}</p>
    <nav>{nav_html(current_out)}</nav>
  </aside>
  <main id="content">
    <article>
      <h1>{page_icon(current_out, prefix)}{html.escape(title)}</h1>
      {body}
      <footer class="src">© 2026 Fabiano Dicheti ·
        {UI[lang]["problem"]}
        <a href="https://github.com/FabianoDicheti/maned-lang-docs/issues">{UI[lang]["issue"]}</a></footer>
    </article>
  </main>
  {rail}
</div>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def standalone_html(title: str, body: str, docs_url: str) -> str:
    """A one-page shell: same stylesheet, no sidebar.

    The dist repo (FabianoDicheti/maned) needs exactly one rendered page - its
    landing page - and rendering it here rather than with a second tool is
    what keeps that page and this site looking like the same product.
    """
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(SITE_TAGLINE)}">
<link rel="stylesheet" href="assets/site.css">
<link rel="stylesheet" href="assets/tokens.css">
<link rel="icon" href="assets/img/favicon.ico" sizes="any">
<link rel="icon" href="assets/img/mark-512.png" type="image/png">
<link rel="apple-touch-icon" href="assets/img/apple-touch-icon.png">
<meta name="theme-color" content="#A95F2A">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(SITE_TAGLINE)}">
<meta property="og:type" content="website">
</head>
<body class="standalone">
<main id="content">
  <article>
    <header class="hero">
      <img src="assets/img/mark-512.png" alt="" width="72" height="72">
      <h1>{html.escape(title)}</h1>
      <p class="tagline">{html.escape(SITE_TAGLINE)}</p>
    </header>
    {body}
    <footer class="src">
      Full documentation: <a href="{html.escape(docs_url, quote=True)}">{html.escape(docs_url)}</a>
    </footer>
  </article>
</main>
</body>
</html>
"""


def build_single(source: Path, out_dir: Path, docs_url: str) -> None:
    """Render ONE markdown file plus the stylesheet and icons into out_dir."""
    blocks = scan_blocks(source.read_text(encoding="utf-8"))
    state = {"passthrough_links": True}
    body, _toc = render_blocks(blocks, "site/home.md", state)
    title = document_title(source)

    # Relative links in a foreign page are worth naming: GitHub Pages serves
    # this file's own directory as the site root, so a link to a file that
    # lives above it resolves on github.com and 404s on the published site.
    for target in state.get("foreign_links", []):
        candidate = (source.parent / target.split("#")[0]).resolve()
        if not candidate.exists():
            print(
                f"  warning: '{target}' is not next to {source.name}; "
                f"it will 404 on the published site",
                file=sys.stderr,
            )

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(
        standalone_html(title, body, docs_url), encoding="utf-8"
    )
    assets = out_dir / "assets"
    assets.mkdir(exist_ok=True)
    for name in ("site.css",):
        shutil.copy(SITE_DIR / "assets" / name, assets / name)
    write_tokens_css(assets)
    img_out = assets / "img"
    img_out.mkdir(exist_ok=True)
    for name in ("favicon.ico", "mark-512.png", "apple-touch-icon.png",
                 "mark-64.png"):
        shutil.copy(SITE_DIR / "assets" / "img" / name, img_out / name)


def write_tokens_css(assets_dir: Path) -> None:
    """Token colours, generated from CODE_COLORS so nothing is hand-copied."""
    rules = "\n".join(
        f".t-{name} {{ color: {value}; }}" for name, value in CODE_COLORS.items()
    )
    (assets_dir / "tokens.css").write_text(
        "/* Generated by render_html.py from CODE_COLORS in maned_md.py.\n"
        "   Do not edit - edit the palette there and rebuild. */\n"
        + rules
        + "\n",
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Community tutorials
#
# The one part of the site whose content is NOT in the workspace: the public
# mirror owns tutorials/community/ (outside contributors send it pull
# requests, see tools/sync_docs.sh), so its pages are discovered at build
# time from tutorials/community/<project>/site.json - in the mirror and in the
# Pages workflow, where that folder exists. Elsewhere pass --community DIR (a
# checkout of the mirror's folder) to preview it; without one the section is
# an empty index and the build still succeeds.
#
# Each project becomes two pages, community/<slug>.html (English) and
# community/<slug>.pt.html (Brazilian Portuguese), linked by a language
# switch, plus the index pair community/index(.pt).html. The contributors'
# markdown is rendered as written; the header (credits, switch, summary,
# diagram) and the screenshot gallery come from site.json.
# ---------------------------------------------------------------------------

MIRROR_REPO = "https://github.com/FabianoDicheti/maned-lang-docs"
COMMUNITY_DIR = DOCS_DIR.parent / "tutorials" / "community"
COMMUNITY_ROWS: list[tuple[str, str, str, str]] = []
COMMUNITY_PEOPLE: list[str] = []   # every project's authors, first appearance wins
COMMUNITY_COUNT = 0
LANGS = (("en", "en", "English"), ("pt", "pt-BR", "Português"))
COMMUNITY_TEXT = {
    "en": {"title": "Community", "by": "By", "and": ", ",
           "pr": "pull request #{n}", "commit": "commit {c}", "source": "Source",
           "shots": "Screenshots", "people": "Contributors", "empty": "No community tutorials yet.",
           "lede": "Maned projects written by the community, each runnable from a fresh "
                   "install, in English and Brazilian Portuguese. The screenshots and "
                   "diagrams are from our own runs of each project.",
           "write": "Write one: fork the docs repository, copy "
                    "<code>tutorials/community/_template/</code> and open a pull request "
                    "(<a href=\"{repo}/blob/main/CONTRIBUTING.md\">how</a>)."},
    "pt": {"title": "Comunidade", "by": "Por", "and": ", ",
           "pr": "pull request #{n}", "commit": "commit {c}", "source": "Código",
           "shots": "Capturas de tela", "people": "Colaboradores", "empty": "Ainda não há tutoriais da comunidade.",
           "lede": "Projetos em Maned escritos pela comunidade, cada um executável a partir "
                   "de uma instalação nova, em inglês e em português. As capturas de tela e "
                   "os diagramas são das nossas próprias execuções de cada projeto.",
           "write": "Escreva um: faça um fork do repositório da documentação, copie "
                    "<code>tutorials/community/_template/</code> e abra um pull request "
                    "(<a href=\"{repo}/blob/main/CONTRIBUTING.md\">como</a>)."},
}


def _avatars(prefix: str) -> str:
    """Every contributor's avatar as a <ul class="avatars">, linking the profile."""
    tiles = []
    for login in COMMUNITY_PEOPLE:
        name = html.escape(login, quote=True)
        local = f"assets/img/community/avatars/{login}.png"
        # Vendored by tools/fetch_avatars.py; a login added since then still
        # shows, straight from GitHub.
        if (SITE_DIR / local).is_file():
            src = prefix + html.escape(local, quote=True)
            if (SITE_DIR / local).with_suffix(".webp").is_file():
                src = src[:-4] + ".webp"
        else:
            src = f"https://github.com/{name}.png?size=96"
        tiles.append(f'<li><a href="https://github.com/{name}" title="@{name}">'
                     f'<img src="{src}" alt="@{name}" width="96" height="96" '
                     f'loading="lazy" decoding="async"></a></li>')
    return f'<ul class="avatars">{"".join(tiles)}</ul>' if tiles else ""


def community_rail(prefix: str, lang: str) -> str:
    """The right column's block under "On this page": every contributor's
    avatar, then the way to the projects. Empty when no project was found."""
    if not COMMUNITY_COUNT:
        return ""
    ui = UI[lang]
    people = _avatars(prefix)
    return (f'<section class="community-rail"><h2>{ui["community"]}</h2>{people}'
            f'<h2>{ui["projects"]}</h2><a class="rail-link" href="{prefix}{ui["index"]}">'
            f'{ui["all_projects"]} →</a></section>')


def community_projects(root: Path) -> list[dict]:
    """Every tutorials/community/<slug>/site.json, sorted by folder name."""
    projects = []
    if not root.is_dir():
        return projects
    for meta_file in sorted(root.glob("*/site.json")):
        folder = meta_file.parent
        if folder.name.startswith(("_", ".")):
            continue
        where = f"tutorials/community/{folder.name}/site.json"
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
        except ValueError as error:
            raise BuildError(f"{where}: not valid JSON ({error})")
        for key in ("title", "authors", "parts"):
            if key not in meta:
                raise BuildError(f"{where}: missing \"{key}\"")
        base = (folder / meta.get("base", ".")).resolve()
        for code, _hl, _name in LANGS:
            parts = meta["parts"].get(code) or []
            if not parts:
                raise BuildError(f"{where}: \"parts\" has no \"{code}\" list")
            for part in parts:
                if not (base / part).is_file():
                    raise BuildError(f"{where}: part '{part}' not found under {base}")
        meta.update(slug=folder.name, folder=folder.resolve(), base=base, where=where)
        projects.append(meta)
    return projects


def _loc(value, code: str) -> str:
    """A {"en":..,"pt":..} field in one language (a plain string is both)."""
    if isinstance(value, dict):
        return value.get(code) or value.get("en") or ""
    return value or ""


def _page_out(slug: str, code: str) -> str:
    return f"community/{slug}.html" if code == "en" else f"community/{slug}.pt.html"


def _meta_asset(meta: dict, asset: str | None, out_dir: Path):
    """An image named in site.json, as (URL relative to community/, file).

    `assets/...` is one of the site's own images (our screenshots and
    diagrams); anything else is a path inside the project folder - what a
    contributor ships - copied next to the pages. None when it is missing."""
    if not asset:
        return None
    if asset.startswith("assets/"):
        path = SITE_DIR / asset
        return ("../" + asset, path) if path.is_file() else None
    path = (meta["folder"] / asset).resolve()
    if not path.is_file() or not path.is_relative_to(meta["folder"]):
        return None
    dest = out_dir / "community" / meta["slug"] / "site" / asset
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(path, dest)
    if path.suffix == ".png" and path.with_suffix(".webp").is_file():
        shutil.copy(path.with_suffix(".webp"), dest.with_suffix(".webp"))
    return f'{meta["slug"]}/site/{asset}', dest


def _picture(found, alt: str, eager: bool = False) -> str:
    """<picture> for a (url, file) pair, WebP first when a twin exists."""
    url, path = found
    size = png_size(path)
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
    load = ' loading="eager"' if eager else ' loading="lazy"'
    img = (f'<img src="{html.escape(url, quote=True)}" alt="{html.escape(alt, quote=True)}"'
           f'{dims}{load} decoding="async">')
    if url.endswith(".png") and path.with_suffix(".webp").is_file():
        return (f'<picture><source srcset="{html.escape(url[:-4] + ".webp", quote=True)}" '
                f'type="image/webp">{img}</picture>')
    return f"<picture>{img}</picture>"


def _byline(meta: dict, code: str) -> str:
    people = COMMUNITY_TEXT[code]["and"].join(
        f'<a href="https://github.com/{html.escape(login, quote=True)}">@{html.escape(login)}</a>'
        for login in meta["authors"]
    )
    return f'{COMMUNITY_TEXT[code]["by"]} {people}'


def _lang_switch(current: str, href_for) -> str:
    links = []
    for code, hl, name in LANGS:
        cls = ' class="active" aria-current="page"' if code == current else ""
        links.append(f'<a href="{html.escape(href_for(code), quote=True)}" hreflang="{hl}" '
                     f'lang="{hl}"{cls}>{name}</a>')
    return f'<nav class="lang-switch" aria-label="Language">{"".join(links)}</nav>'


_RAW_IMG = re.compile(r'<img\s[^>]*?src="([^"]+)"[^>]*>', re.I)


def _raw_images(text: str, part: Path) -> str:
    """Contributors sometimes write <img src="..."> (GitHub renders it; this
    site escapes raw HTML). Turn each into a markdown image when the file is
    in the repository, and drop it when it is not - an image the repository
    does not carry would be a broken box on the page."""
    def swap(match: re.Match) -> str:
        src = match.group(1)
        if src.startswith(("http://", "https://")) or (part.parent / src).is_file():
            alt = re.search(r'alt="([^"]*)"', match.group(0))
            return f"![{alt.group(1) if alt else ''}]({src})"
        return ""
    return _RAW_IMG.sub(swap, text)


def _demote(blocks):
    """A later part's headings go one level down, so its # is an h2 of the page."""
    out = []
    for block in blocks:
        if block[0] == "heading":
            out.append(("heading", min(block[1] + 1, 6), block[2]))
        else:
            out.append(block)
    return out


def render_community_page(meta: dict, code: str, out_dir: Path, all_projects) -> str:
    slug, base = meta["slug"], meta["base"]
    out = _page_out(slug, code)
    other = "pt" if code == "en" else "en"
    parts = [(base / p).resolve() for p in meta["parts"][code]]
    other_parts = [(base / p).resolve() for p in meta["parts"][other]]
    repo_root = DOCS_DIR.parent.resolve()
    folder = meta["folder"]
    files_dir = out_dir / "community" / slug

    def first_heading(path: Path) -> str | None:
        for block in scan_blocks(path.read_text(encoding="utf-8")):
            if block[0] == "heading":
                return heading_slug(block[2])
        return None

    def github(path: Path) -> str | None:
        for root in (folder.parent.parent.parent.resolve(), repo_root):
            try:
                rel = path.relative_to(root).as_posix()
            except ValueError:
                continue
            kind = "tree" if path.is_dir() else "blob"
            return f"{MIRROR_REPO}/{kind}/main/{rel}"
        return None

    def resolve_link(target: str, part: Path):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            return target
        path, _, anchor = target.partition("#")
        if not path:
            return target
        resolved = (part.parent / path).resolve()
        if resolved in parts:
            return "#" + (anchor or (first_heading(resolved) or "content"))
        if resolved in other_parts:
            return f"{slug}.html" if other == "en" else f"{slug}.pt.html"
        if resolved.exists():
            return github(resolved)
        return None

    def resolve_image(asset: str, part: Path):
        if asset.startswith(("http://", "https://")):
            return asset, None
        if asset.startswith("assets/"):
            return "../" + asset, SITE_DIR / asset
        resolved = (part.parent / asset).resolve()
        if not resolved.is_file():
            raise BuildError(f"{meta['where']}: image '{asset}' in {part.name} not found")
        rel = resolved.relative_to(folder.parent.parent.parent.resolve()) \
            if resolved.is_relative_to(folder.parent.parent.parent.resolve()) else Path(resolved.name)
        dest = files_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(resolved, dest)
        if resolved.suffix == ".png" and resolved.with_suffix(".webp").is_file():
            shutil.copy(resolved.with_suffix(".webp"), dest.with_suffix(".webp"))
        return f"{slug}/{rel.as_posix()}", dest

    # Render part by part (links resolve against each part's own folder), then
    # stitch: one TOC, headings of later parts demoted.
    src_key = f"community/{slug}/{code}"
    BOOK_PAGES.add(src_key)
    bodies, toc = [], []
    state = {"images": 1}
    for index, part in enumerate(parts):
        blocks = scan_blocks(_raw_images(part.read_text(encoding="utf-8"), part))
        if index:
            blocks = _demote(blocks)
        state["resolve_link"] = lambda t, part=part: resolve_link(t, part)
        state["resolve_image"] = lambda a, part=part: resolve_image(a, part)
        body, part_toc = render_blocks(blocks, src_key, extra_state=state)
        bodies.append(body)
        toc.extend(part_toc)

    text = COMMUNITY_TEXT[code]
    origin = ""
    if meta.get("pr"):
        origin = (f' · <a href="{MIRROR_REPO}/pull/{int(meta["pr"])}">'
                  f'{text["pr"].format(n=int(meta["pr"]))}</a>')
    elif meta.get("commit"):
        commit = html.escape(str(meta["commit"]))
        origin = (f' · <a href="{MIRROR_REPO}/commit/{commit}">'
                  f'{text["commit"].format(c=commit)}</a>')
    source = github(folder) or MIRROR_REPO
    head = [
        '<header class="community-head">',
        _lang_switch(code, lambda c: f"{slug}.html" if c == "en" else f"{slug}.pt.html"),
        f'<p class="byline">{_byline(meta, code)}{origin}</p>',
    ]
    summary = _loc(meta.get("summary"), code)
    if summary:
        head.append(f'<p class="lede">{html.escape(summary)}</p>')
    head.append(f'<p class="source">{text["source"]}: <a href="{source}">'
                f'tutorials/community/{html.escape(slug)}</a></p>')
    head.append("</header>")
    diagram = meta.get("diagram") or {}
    found = _meta_asset(meta, diagram.get("src"), out_dir)
    if found:
        alt = _loc(diagram.get("alt"), code)
        head.append(f'<figure class="illus wide">{_picture(found, alt, eager=True)}</figure>')

    gallery = ""
    shots = [(s, _meta_asset(meta, s.get("src"), out_dir)) for s in meta.get("shots", [])]
    shots = [(s, f) for s, f in shots if f]
    if shots:
        items = "".join(
            f'<figure><a href="{html.escape(f[0], quote=True)}">'
            f'{_picture(f, _loc(s.get("caption"), code))}</a>'
            f'<figcaption>{html.escape(_loc(s.get("caption"), code))}</figcaption></figure>'
            for s, f in shots
        )
        shots_slug = "screenshots" if code == "en" else "capturas"
        gallery = (f'<h2 id="{shots_slug}">{text["shots"]}'
                   f'<a class="anchor" href="#{shots_slug}" aria-label="Link to this section">#</a></h2>'
                   f'<div class="gallery">{items}</div>')
        toc.append((2, shots_slug, text["shots"]))

    body = "\n".join(head) + "\n" + "\n".join(bodies) + "\n" + gallery
    toc = [entry for entry in toc if entry[0] == 2]
    alternates = [(hl, f"{SITE_URL}/{_page_out(slug, c)}") for c, hl, _ in LANGS]
    return page_html(_loc(meta["title"], code), body, toc, out, src_key,
                     lang=dict((c, hl) for c, hl, _ in LANGS)[code],
                     alternates=alternates, description=summary or None)


def render_community_index(projects, code: str, out_dir: Path) -> str:
    text = COMMUNITY_TEXT[code]
    tiles = []
    for meta in projects:
        href = f'{meta["slug"]}.html' if code == "en" else f'{meta["slug"]}.pt.html'
        title = html.escape(_loc(meta["title"], code))
        summary = _loc(meta.get("summary"), code)
        thumb = ""
        found = _meta_asset(meta, meta.get("thumb"), out_dir)
        if found:
            thumb = (f'<a class="tile-thumb" href="{href}" tabindex="-1" aria-hidden="true">'
                     f'{_picture(found, "")}</a>')
        tiles.append(
            f'<li class="tile"><div class="tile-text">'
            f'<h2 class="tile-title"><a href="{href}">{title}</a></h2>'
            f'<p class="byline">{_byline(meta, code)}</p>'
            + (f'<p class="tile-summary">{html.escape(summary)}</p>' if summary else "")
            + f"</div>{thumb}</li>"
        )
    people = _avatars("../")
    listing = (f'<ul class="tiles">{"".join(tiles)}</ul>' if tiles
               else f'<p>{text["empty"]}</p>')
    body = (_lang_switch(code, lambda c: "index.html" if c == "en" else "index.pt.html")
            + f'<p class="lede">{text["lede"]}</p>'
            # The right rail (with the avatars) is hidden on narrow screens;
            # this copy is shown only there.
            + (f'<section class="people-inline"><h2>{text["people"]}</h2>{people}</section>'
               if people else "")
            + listing
            + f'<p class="community-cta">{text["write"].format(repo=MIRROR_REPO)}</p>')
    out = "community/index.html" if code == "en" else "community/index.pt.html"
    alternates = [("en", f"{SITE_URL}/community/index.html"),
                  ("pt-BR", f"{SITE_URL}/community/index.pt.html")]
    return page_html(text["title"], body, [], out, "community/index",
                     lang="en" if code == "en" else "pt-BR", alternates=alternates)


def build_community(out_dir: Path, projects) -> int:
    count = 0
    for code, _hl, _name in LANGS:
        target = out_dir / ("community/index.html" if code == "en" else "community/index.pt.html")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_community_index(projects, code, out_dir), encoding="utf-8")
        count += 1
        for meta in projects:
            page = render_community_page(meta, code, out_dir, projects)
            (out_dir / _page_out(meta["slug"], code)).write_text(page, encoding="utf-8")
            count += 1
    return count


def build(out_dir: Path) -> int:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    missing = [src for _, src, _, _ in PAGES if not (DOCS_DIR / src).is_file()]
    if missing:
        raise BuildError(
            "PAGES names files that do not exist:\n        "
            + "\n        ".join(missing)
        )

    projects = community_projects(COMMUNITY_DIR)
    COMMUNITY_ROWS[:] = [("Community", "", "community/index.html", "All community tutorials")] + [
        ("Community", "", _page_out(m["slug"], "en"), _loc(m["title"], "en")) for m in projects
    ]
    OUTPUTS.update(row[2] for row in COMMUNITY_ROWS)
    global COMMUNITY_COUNT
    COMMUNITY_COUNT = len(projects)
    seen: set[str] = set()
    COMMUNITY_PEOPLE[:] = []
    for meta in projects:
        for login in meta["authors"]:
            if login.lower() not in seen:
                seen.add(login.lower())
                COMMUNITY_PEOPLE.append(login)

    for _section, src, out, _label in PAGES:
        source = DOCS_DIR / src
        blocks = scan_blocks(source.read_text(encoding="utf-8"))
        body, toc = render_blocks(blocks, src)
        title = document_title(source)
        target = out_dir / out
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            page_html(title, body, toc, out, src), encoding="utf-8"
        )

    assets_src = SITE_DIR / "assets"
    shutil.copytree(assets_src, out_dir / "assets")

    # Token colours are GENERATED from CODE_COLORS rather than hand-copied
    # into site.css: the highlighter's palette lives in maned_md.py, shared
    # with the PDF, and a second copy in a stylesheet is exactly the kind of
    # drift this build is organised to avoid.
    write_tokens_css(out_dir / "assets")

    # After the assets copy: a community page writes its own images into
    # community/<slug>/, which the copytree above would not touch anyway.
    count = build_community(out_dir, projects)

    (out_dir / ".nojekyll").write_text("")
    return len(PAGES) + count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="_site", help="output directory")
    parser.add_argument(
        "--single",
        metavar="FILE",
        help="render ONE markdown file as a standalone page (no sidebar) with "
             "the site's stylesheet and icons. Used for the dist repo's "
             "landing page - see tools/fix_dist_landing.sh",
    )
    parser.add_argument(
        "--docs-url",
        default=SITE_URL,
        help="where --single should send readers for the full documentation",
    )
    parser.add_argument(
        "--list-sources",
        action="store_true",
        help="print the published source paths (one per line) and exit; this "
             "is the allowlist tools/sync_docs.sh copies, so the two cannot "
             "disagree about what is public",
    )
    parser.add_argument(
        "--community",
        metavar="DIR",
        help="the tutorials/community folder to render the Community section "
             "from (default: tutorials/community next to docs/, which exists "
             "in the public mirror)",
    )
    args = parser.parse_args()
    if args.community:
        global COMMUNITY_DIR
        COMMUNITY_DIR = Path(args.community).resolve()

    if args.list_sources:
        for _section, src, _out, _label in PAGES:
            print(src)
        return

    out_dir = Path(args.out).resolve()

    if args.single:
        source = Path(args.single).resolve()
        if not source.is_file():
            print(f"render_html: {source} is not a file", file=sys.stderr)
            raise SystemExit(1)
        try:
            build_single(source, out_dir, args.docs_url)
        except BuildError as error:
            print(f"render_html: {error}", file=sys.stderr)
            raise SystemExit(1)
        print(f"Rendered {source.name} -> {out_dir}/index.html")
        return

    try:
        count = build(out_dir)
    except BuildError as error:
        print(f"render_html: {error}", file=sys.stderr)
        raise SystemExit(1)

    sections = []
    seen = set()
    for section, _s, _o, _l in PAGES:
        if section and section not in seen:
            seen.add(section)
            sections.append(section)
    print(f"Built {count} pages into {out_dir}")
    print(f"Sections: {', '.join(sections)}")
    if not any(s == "Examples" for s, _, _, _ in PAGES):
        print("Examples section: empty (reserved slot, see PAGES)")


if __name__ == "__main__":
    main()
