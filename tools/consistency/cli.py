"""Consistency pilot CLI.

    python -m consistency score  SPEC [--variants current,locked] [--out report.json]
    python -m consistency lock   SPEC --source current --dest locked [--no-palette] [--no-pin]
    python -m consistency sheet  SPEC --variants current,locked --out DIR

Run from the repo root with PYTHONPATH=tools. SPEC is a JSON file (see tools/consistency/pilot.json):

    {"assets": [{"name": "holmes_walk_24", "character": "holmes_cape", "resource": "svgawalk_vgs",
                 "old_dir": "extracted/sprites/svgawalk_vgs", "indices": [24, 35], "loop": true}],
     "variants": {"current": "generated/playable-overrides-2x-sprites-r2c7/sprites/{resource}",
                  "locked": "work/consistency-pilot/variants/locked/{name}"}}

``indices`` is [first, last] inclusive. Variant paths may use {resource} and {name}. Outputs are game-derived:
keep them under work/ (git-ignored); only the numbers (report.json) are safe to commit or quote.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from . import locks, metrics
from .assets import load_asset


def load_spec(path: Path) -> dict:
    return json.loads(path.read_text())


def asset_for(spec: dict, a: dict, variant: str, root: Path):
    new_dir = root / spec["variants"][variant].format(**a)
    lo, hi = a["indices"]
    return load_asset(a["name"], a["character"], a["resource"], root / a["old_dir"], new_dir,
                      list(range(lo, hi + 1)), loop=a.get("loop", False), k_parts=a.get("k_parts", 6))


def cmd_score(args, spec, root):
    variants = args.variants.split(",")
    report = {"variants": {}}
    for v in variants:
        assets, rows = [], []
        for a in spec["assets"]:
            try:
                asset = asset_for(spec, a, v, root)
            except FileNotFoundError as e:
                print(f"skip {v}/{a['name']}: {e}", file=sys.stderr)
                continue
            assets.append(asset)
            row = metrics.score_asset(asset)
            rows.append(row)
            f, t, i = row["fidelity"], row["temporal"], row["identity"]
            print(f"{v:>10} {a['name']:<22} iou {f['sil_iou_mean']} lowpass dE {f['lowpass_dE']} part dE "
                  f"{f['part_dE_mean']}/{f['part_dE_max']} struct {f['structure']} | crawl {t.get('crawl')} "
                  f"flicker {t.get('flicker')} part-flicker {t.get('part_flicker_excess')} | frame-sig "
                  f"{i['frame_sig_excess']} | detail {row['detail']['detail']} (1996 {row['detail']['detail_1996']})")
        cross = metrics.cross_identity(assets)
        for c, r in cross.items():
            print(f"{v:>10} identity {c}: head {r['head_new']} (1996 {r['head_old']}), body {r['body_new']} "
                  f"(1996 {r['body_old']})" + (f", dino {r['head_dino_dist']}" if "head_dino_dist" in r else ""))
        report["variants"][v] = {"assets": rows, "cross_identity": cross}
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, indent=1))


def cmd_lock(args, spec, root):
    for a in spec["assets"]:
        asset = asset_for(spec, a, args.source, root)
        rgb = [f.new for f in asset.frames]
        if not args.no_palette:
            rgb = locks.palette_lock(asset, strength=args.strength)
        if not args.no_pin:
            rgb = locks.detail_pin(rgb, [f.new_a for f in asset.frames], asset.loop, radius=args.radius)
        dest = root / spec["variants"][args.dest].format(**a)
        dest.mkdir(parents=True, exist_ok=True)
        src = root / spec["variants"][args.source].format(**a)
        if (src / "frames.json").is_file():
            shutil.copy(src / "frames.json", dest / "frames.json")
        for f, c in zip(asset.frames, rgb):
            al = (f.new_a * 255).round().astype(np.uint8)
            if f.crop:
                y, x, h, w = f.crop
                c, al = c[y:y + h, x:x + w], al[y:y + h, x:x + w]
            Image.fromarray(np.dstack([c, al]), "RGBA").save(dest / f"frame_{f.i:03d}@2x.png")
        print(f"{a['name']}: {len(rgb)} frames -> {dest}")


def cmd_sheet(args, spec, root):
    """One PNG (frames across, 1996 + variants down) and one GIF (side by side) per asset."""
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    variants = args.variants.split(",")
    for a in spec["assets"]:
        rows, ok = {}, []
        for v in variants:
            try:
                asset = asset_for(spec, a, v, root)
            except FileNotFoundError:
                continue
            ok.append(v)
            rows[v] = [metrics.on_grey(f.new, f.new_a) for f in asset.frames]
            rows.setdefault("1996", [metrics.on_grey(f.old, f.old_a) for f in asset.frames])
        if not ok:
            continue
        order = ["1996"] + ok
        n = min(len(rows[k]) for k in order)
        step = max(1, n // 12)
        h, w = rows["1996"][0].shape[:2]
        sheet = Image.new("RGB", (w * len(range(0, n, step)), h * len(order)), (128, 128, 128))
        for r, k in enumerate(order):
            for c, i in enumerate(range(0, n, step)):
                sheet.paste(Image.fromarray(rows[k][i]), (c * w, r * h))
        sheet.save(out / f"{a['name']}.png")
        gif = [Image.fromarray(np.concatenate([rows[k][i] for k in order], 1)) for i in range(n)]
        gif[0].save(out / f"{a['name']}.gif", save_all=True, append_images=gif[1:], duration=100, loop=0)
        print(f"{a['name']}: rows {order} -> {out}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="consistency")
    p.add_argument("cmd", choices=["score", "lock", "sheet"])
    p.add_argument("spec")
    p.add_argument("--root", default=".")
    p.add_argument("--variants", default="current")
    p.add_argument("--out")
    p.add_argument("--source", default="current")
    p.add_argument("--dest", default="locked")
    p.add_argument("--strength", type=float, default=1.0)
    p.add_argument("--radius", type=int, default=2)
    p.add_argument("--no-palette", action="store_true")
    p.add_argument("--no-pin", action="store_true")
    args = p.parse_args(argv)
    root = Path(args.root).resolve()
    spec = load_spec(Path(args.spec))
    {"score": cmd_score, "lock": cmd_lock, "sheet": cmd_sheet}[args.cmd](args, spec, root)


if __name__ == "__main__":
    main()
