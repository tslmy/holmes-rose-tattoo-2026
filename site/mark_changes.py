#!/usr/bin/env python3
"""Mark blocks of a built page that are new or edited relative to an older source.

usage: mark_changes.py OLD_SOURCE.html BUILT.html LABEL
Writes BUILT.html in place: adds class chg-new / chg-edit to changed blocks,
plus a banner and an on/off toggle.
"""
import re, sys, difflib
from bs4 import BeautifulSoup, NavigableString, Tag

CONTAINERS = {"stack", "routes", "scroll", "prose"}

def norm(el):
    t = el.get_text(" ")
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"^Figure \d+ · ", "", t)  # renumbering alone is not a change
    imgs = " ".join(sorted(i.get("src", "").split("/")[-1] for i in el.find_all("img")))
    return (t + " | " + imgs).strip()

def blocks(root):
    out = []
    for ch in root.children:
        if not isinstance(ch, Tag):
            continue
        cls = set(ch.get("class") or [])
        if ch.name == "div" and cls & CONTAINERS:
            out += blocks(ch)
        elif ch.name in ("p", "figure", "h2", "h3", "ul", "ol", "details", "div", "table", "blockquote"):
            if ch.name == "ol" and "toc" in cls:
                continue
            out.append(ch)
    return out

def old_blocks(src):
    s = BeautifulSoup(src, "html.parser")
    return [norm(b) for b in blocks(s)] + [norm(b) for b in s.find_all(["p", "figure", "li", "h2", "h3"])]

def main(old_path, built_path, label):
    old = old_blocks(open(old_path).read())
    oldset = set(old)
    html = open(built_path).read()
    soup = BeautifulSoup(html, "html.parser")
    prose = soup.select_one("div.prose") or soup.select_one("article")
    n_new = n_edit = 0
    for b in blocks(prose):
        t = norm(b)
        if not t or t == "|" or t in oldset:
            continue
        best = max((difflib.SequenceMatcher(None, t, o, autojunk=False).quick_ratio() for o in old), default=0)
        if best >= 0.6:
            best = max(difflib.SequenceMatcher(None, t, o, autojunk=False).ratio() for o in old)
        if best >= 0.9995:
            continue
        kind = "chg-edit" if best >= 0.6 else "chg-new"
        b["class"] = (b.get("class") or []) + [kind]
        if kind == "chg-new": n_new += 1
        else: n_edit += 1
    style = soup.new_tag("style")
    style.string = """
.chg-new,.chg-edit{position:relative}
body.show-chg .chg-new{background:rgba(255,205,80,.30);box-shadow:-10px 0 0 rgba(255,205,80,.30),10px 0 0 rgba(255,205,80,.30),-14px 0 0 #c9971c}
body.show-chg .chg-edit{background:rgba(120,190,255,.20);box-shadow:-10px 0 0 rgba(120,190,255,.20),10px 0 0 rgba(120,190,255,.20),-14px 0 0 #4a86c5}
.chg-banner{position:sticky;top:0;z-index:50;display:flex;gap:.8rem;align-items:center;flex-wrap:wrap;font:.8rem/1.4 var(--sans,system-ui);background:#2b2118;color:#f3e6c8;padding:.45rem 1rem;border-bottom:1px solid #c9971c}
.chg-banner .k{display:inline-block;width:.9em;height:.9em;vertical-align:-.1em;margin-right:.3em;border-left:3px solid}
.chg-banner .k.n{background:rgba(255,205,80,.6);border-color:#c9971c}.chg-banner .k.e{background:rgba(120,190,255,.5);border-color:#4a86c5}
.chg-banner button{margin-left:auto;font:inherit;background:#f3e6c8;color:#2b2118;border:0;padding:.2rem .7rem;cursor:pointer}
"""
    soup.head.append(style)
    banner = BeautifulSoup(
        f'<div class="chg-banner" role="note"><b>{label}</b>'
        f'<span><span class="k n"></span>new ({n_new})</span>'
        f'<span><span class="k e"></span>edited ({n_edit})</span>'
        '<button type="button" aria-pressed="true" onclick="var on=document.body.classList.toggle(\'show-chg\');this.setAttribute(\'aria-pressed\',on);this.textContent=on?\'Hide highlights\':\'Show highlights\'">Hide highlights</button></div>',
        "html.parser")
    soup.body.insert(0, banner)
    soup.body["class"] = (soup.body.get("class") or []) + ["show-chg"]
    open(built_path, "w").write(str(soup))
    print(built_path, "new", n_new, "edited", n_edit)

if __name__ == "__main__":
    main(*sys.argv[1:4])
