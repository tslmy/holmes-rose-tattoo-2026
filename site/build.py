# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py>=3", "mdit-py-plugins>=0.4", "pillow>=10"]
# ///
"""Build the site: the article "The Rose Tattoo, redrawn", the how-to guide and every docs/*.md.

    uv run --script site/build.py              # images + pages into site/_build/
    uv run --script site/build.py --no-images  # pages only, keep site/_build/img/

Then serve it (the sprite players' Difference view needs http, not file://):

    python3 -m http.server -d site/_build 8000

The article body is site/article.html: hand-written HTML with <hero>...</hero> for
the banner, <sn>...</sn> for side notes and {{P}} for a GitHub permalink base pinned
to a commit, so code links survive files being deleted from the branch.

Images are game-derived, so they are never committed: site/make_assets.py cuts them
from the local, git-ignored work tree into site/_build/img/ (also ignored).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DOCS = ROOT / "docs"
OUT = SITE / "_build"
REPO = "https://github.com/tslmy/holmes-rose-tattoo-2026"
# Pinned snapshots. PIN is the last commit before the December clean-up; PIN_AUG is the
# parent of the commit that removed the August scripts. Both need claude/integration
# pushed to GitHub to resolve.
PIN = "585d1239c034a7a4ac6b7881900e193058090a77"
PIN_AUG = "f5b97f7d58b52bf3a08437d2bcb50ea693d51f4a"
BLOB = f"{REPO}/blob/{PIN}/"
# docs/architecture.md landed on main (PR 9) and is not on claude/integration yet.
ARCH = f"{REPO}/blob/5457c4f865ee70b58113fc1c096ca4f12fecefc3/docs/architecture.md"
GUIDE_TITLE = "How to Remaster a Point-and-Click"
GUIDE_DESCRIPTION = (
    "A how-to guide, organised by task, for remastering the art of a 1990s point-and-click adventure with "
    "image models: extraction, backgrounds, sprites, character identity, matting and occlusion, QA gates, "
    "engine integration and packaging, with each step's alternatives compared on the same game art."
)

TITLE = "The Case of the Rose Tattoo, Redrawn"
DESCRIPTION = (
    "A post-mortem of a four-month AI remaster of a 1996 Sherlock Holmes adventure: diffusion redraws, "
    "super-resolution, a gated redraw pipeline, per-frame image edits, video generation and 3D, and why "
    "consistency is the problem left standing."
)
DATE = "2026-12-08"

LAN_IP = re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")
LINEAR_LINK = re.compile(r'<a href="https://linear\.app/[^"]*">([^<]*)</a>')
LINEAR_BARE = re.compile(r"\(?https://linear\.app/\S+?\)?(?=[\s<:,.]|$)")
SCAN = [
    (re.compile(r"/Users/|/home/\w+"), "home path"),
    (re.compile(r"[\w.+-]+@(?:gmail|outlook|icloud|hotmail)\.com"), "email"),
    (re.compile(r"linear\.app/"), "Linear URL"),
    (re.compile(r"\b(?:sk|hf|ghp|gho|xox[bp])[-_][A-Za-z0-9]{16,}"), "key-like token"),
    (LAN_IP, "LAN address"),
]


# ---------------------------------------------------------------- docs pages

def doc_pages() -> list[tuple[str, str, Path]]:
    pages = []
    for p in sorted(DOCS.glob("*.md")):
        first = next((l for l in p.read_text().splitlines() if l.startswith("# ")), p.stem)
        pages.append((p.stem, first.lstrip("# ").strip(), p))
    return pages


def rewrite_links(body: str) -> str:
    def href(m: re.Match) -> str:
        attr, url = m.group(1), m.group(2)
        if re.match(r"^[a-z]+:|^#|^//", url):
            return m.group(0)
        path, _, frag = url.partition("#")
        frag = f"#{frag}" if frag else ""
        if "/" not in path and path.endswith(".md"):
            return f'{attr}="{path[:-3]}.html{frag}"'
        if path.startswith("figures/"):
            return m.group(0)
        target = (DOCS / path).resolve()
        try:
            rel = target.relative_to(ROOT)
        except ValueError:
            return m.group(0)
        return f'{attr}="{BLOB}{rel.as_posix()}{frag}"'

    body = re.sub(r'(href)="([^"]+)"', href, body)
    # Images outside docs/figures are game-derived local files: not published.
    body = re.sub(
        r'<img src="(?!figures/)[^"]*" alt="([^"]*)"[^>]*>',
        lambda m: f'<span class="img-missing">[image not published: {m.group(1)}]</span>',
        body,
    )
    body = LINEAR_LINK.sub(r"\1 (Linear, private)", body)
    body = LINEAR_BARE.sub("(Linear, private)", body)
    return LAN_IP.sub("&lt;LAN host&gt;", body)


def render_md(md, path: Path) -> str:
    text = re.sub(r"\A# .*\n", "", path.read_text())
    return rewrite_links(md.render(text))


# ---------------------------------------------------------------- article

def render_article(name: str = "article.html") -> tuple[str, str, int]:
    body = (SITE / name).read_text()
    body = re.sub(r"^\s*<!--[\s\S]*?-->\s*", "", body)
    hero = ""
    m = re.search(r"<hero>([\s\S]*?)</hero>", body)
    if m:
        hero = f'<section class="hero">{m.group(1)}</section>'
        body = body.replace(m.group(0), "")
    n = 0

    def sn(m: re.Match) -> str:
        nonlocal n
        n += 1
        return (
            f'<span class="sidenote-wrap"><label for="sn-{n}" class="sidenote-number"></label>'
            f'<input type="checkbox" id="sn-{n}" class="sidenote-toggle">'
            f'<span class="sidenote">{m.group(1).strip()}</span></span>'
        )

    body = re.sub(r"<sn>([\s\S]*?)</sn>", sn, body)
    subs = {"{{P}}": BLOB, "{{PA}}": f"{REPO}/blob/{PIN_AUG}/", "{{C}}": f"{REPO}/commit/{PIN}", "{{A}}": ARCH}
    for k, v in subs.items():
        body = body.replace(k, v)
        hero = hero.replace(k, v)
    return hero, body, n


def page(template: str, *, title: str, description: str, body: str, nav: str, kind: str,
         hero: str = "", extra: str = "") -> str:
    return (
        template.replace("{{TITLE}}", html.escape(title))
        .replace("{{DESCRIPTION}}", html.escape(description))
        .replace("{{KIND}}", kind)
        .replace("{{NAV}}", nav)
        .replace("{{HERO}}", hero)
        .replace("{{EXTRA}}", extra)
        .replace("{{BODY}}", body)
    )


def nav_html(pages: list[tuple[str, str, Path]], current: str) -> str:
    cur = ' aria-current="page"'
    items = [f'<li><a href="index.html"{cur if current == "index" else ""}>The article</a></li>',
             f'<li><a href="guide.html"{cur if current == "guide" else ""}>The how-to guide</a></li>']
    for stem, title, _ in pages:
        items.append(f'<li><a href="{stem}.html"{cur if stem == current else ""}>{html.escape(title)}</a></li>')
    return "\n".join(items)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-images", action="store_true")
    args = ap.parse_args()

    from markdown_it import MarkdownIt
    from mdit_py_plugins.anchors import anchors_plugin

    # Overwrite in place (pages of deleted docs may linger; delete site/_build/ for a clean build).
    OUT.mkdir(exist_ok=True)
    if not args.no_images:
        subprocess.run([sys.executable, str(SITE / "make_assets.py")], check=True)
    shutil.copytree(SITE / "assets", OUT / "assets", dirs_exist_ok=True)
    if (DOCS / "figures").is_dir():
        shutil.copytree(DOCS / "figures", OUT / "figures", dirs_exist_ok=True)
    (OUT / ".nojekyll").write_text("")

    strips_p = OUT / "img" / "strips.json"
    strips = strips_p.read_text() if strips_p.exists() else "{}"
    template = (SITE / "template.html").read_text()
    pages = doc_pages()
    md = MarkdownIt("commonmark", {"html": True, "linkify": False}).enable("table").use(
        anchors_plugin, min_level=2, max_level=3, permalinkSymbol="§"
    )

    hero, body, notes = render_article()
    body += f'\n<script type="application/json" id="strips">{json.dumps(json.loads(strips))}</script>'
    (OUT / "index.html").write_text(
        page(template, title=TITLE, description=DESCRIPTION, body=body, hero=hero,
             nav=nav_html(pages, "index"), kind="article")
    )
    ghero, gbody, gnotes = render_article("guide.html")
    gbody += f'\n<script type="application/json" id="strips">{json.dumps(json.loads(strips))}</script>'
    (OUT / "guide.html").write_text(
        page(template, title=GUIDE_TITLE, description=GUIDE_DESCRIPTION, body=gbody, hero=ghero,
             nav=nav_html(pages, "guide"), kind="article guide")
    )
    for stem, title, path in pages:
        src = (f'<h1>{html.escape(title)}</h1><p class="doc-source">A working record of the project, rendered from '
               f'<a href="{BLOB}docs/{path.name}"><code>docs/{path.name}</code></a> at commit '
               f'<code>{PIN[:7]}</code>.</p>')
        (OUT / f"{stem}.html").write_text(
            page(template, title=title, description=f"{title}: a working document of the Rose Tattoo remaster.",
                 body=src + render_md(md, path), nav=nav_html(pages, stem), kind="doc")
        )

    problems = []
    for f in OUT.rglob("*.html"):
        text = f.read_text()
        for rx, what in SCAN:
            for m in rx.finditer(text):
                problems.append(f"{f.relative_to(OUT)}: {what}: {m.group(0)}")
    have = {p.name for p in (OUT / "img").glob("*.webp")} if (OUT / "img").exists() else set()
    for top in ("index.html", "guide.html"):
        used = set(re.findall(r'img/([\w.-]+\.webp)', (OUT / top).read_text()))
        for name in sorted(used - have):
            problems.append(f"{top} uses a missing image: {name}")
    print(f"wrote {OUT.relative_to(ROOT)}/: index.html ({notes} side notes), guide.html ({gnotes}) "
          f"+ {len(pages)} doc pages")
    for p in problems:
        print("CHECK:", p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
