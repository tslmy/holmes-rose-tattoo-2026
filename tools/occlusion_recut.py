#!/usr/bin/env python3
"""Prototype: re-cut a room's static object frames so their alpha follows the redraw.

assemble cuts each static room object (`sprites/scene_NNN/room_III/frame_000@2x.png`) out of the
warped-back redraw but keeps the 1996 object's alpha, so an occluder (table, sheet, furniture front)
still has the 1996 silhouette while the redraw's object is shaped differently. This script takes the
1996 silhouette as a prior, refines it against the redraw with GrabCut (in logic space, at 2x), and
writes the object's frame with the refined alpha plus a frames.json entry (`alpha: own`, `origin`)
so the engine uses the new shape: docs/sidecar-format.md section 1. No engine change is needed.

Usage: occlusion_recut.py PACK OUT_PACK --scenes 15,22 [--pad 10] [--only NAME,...]
OUT_PACK holds APFS clones of PACK except the patched scenes (`scene_NNN`, `sprites/scene_NNN`) and
`sprites/` itself, which are real directories. PACK is never written.
Also writes OUT_PACK/../recut_NN/*.png overlays (old outline red, new outline cyan) for checking.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import occlusion_audit as oa

ROOT = oa.ROOT
S = 2  # output scale of the frames


def clone(src: Path, dst: Path) -> None:
    """Copy-on-write clone (APFS `cp -c`: no extra disk) because the engine does not follow symlinks."""
    subprocess.run(["cp", "-cR", str(src), str(dst)], check=True)


def logic_redraw(pic: np.ndarray, pts: np.ndarray, step: int, w: int, h: int, pic_scale: float) -> np.ndarray:
    """The redraw resampled into logic space at S px per logic px (the engine's inverse lookup)."""
    ys, xs = np.mgrid[0:h * S, 0:w * S].astype(np.float32)
    lx, ly = (xs + 0.5) / S, (ys + 0.5) / S
    gx = np.clip(lx / step, 0, pts.shape[1] - 1.001)
    gy = np.clip(ly / step, 0, pts.shape[0] - 1.001)
    x0, y0 = gx.astype(int), gy.astype(int)
    fx, fy = (gx - x0)[..., None], (gy - y0)[..., None]
    p = (pts[y0, x0] * (1 - fx) * (1 - fy) + pts[y0, x0 + 1] * fx * (1 - fy)
         + pts[y0 + 1, x0] * (1 - fx) * fy + pts[y0 + 1, x0 + 1] * fx * fy)
    return cv2.remap(pic, (p[..., 0] * pic_scale).astype(np.float32), (p[..., 1] * pic_scale).astype(np.float32),
                     cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def refine(img2x: np.ndarray, prior: np.ndarray, pad: int) -> np.ndarray:
    """GrabCut the redraw around the 1996 silhouette `prior` (bool, 2x, full room). Returns bool mask."""
    h, w = prior.shape
    ys, xs = np.nonzero(prior)
    if len(xs) == 0:
        return prior
    x0, x1 = max(0, xs.min() - pad * S), min(w, xs.max() + 1 + pad * S)
    y0, y1 = max(0, ys.min() - pad * S), min(h, ys.max() + 1 + pad * S)
    sub = prior[y0:y1, x0:x1].astype(np.uint8)
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    sure_fg = cv2.erode(sub, k(8 * S), borderValue=0) > 0  # core of the 1996 shape
    near = cv2.dilate(sub, k(pad * S)) > 0
    mask = np.full(sub.shape, cv2.GC_BGD, np.uint8)
    mask[near] = cv2.GC_PR_BGD
    mask[sub > 0] = cv2.GC_PR_FGD
    mask[sure_fg] = cv2.GC_FGD
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    crop = cv2.cvtColor(img2x[y0:y1, x0:x1], cv2.COLOR_RGB2BGR)
    if sure_fg.sum() < 50:  # too thin for a core: keep the prior
        return prior
    cv2.grabCut(crop, mask, None, bgd, fgd, 4, cv2.GC_INIT_WITH_MASK)
    fg = (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, k(2)) > 0
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_CLOSE, k(3)) > 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8))
    if n > 1:  # keep components that overlap the core
        keep = {int(l) for l in np.unique(lab[sure_fg]) if l}
        fg = np.isin(lab, list(keep)) if keep else fg
    out = np.zeros_like(prior)
    out[y0:y1, x0:x1] = fg
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("out")
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--pad", type=int, default=10, help="logic px the shape may grow or shrink")
    ap.add_argument("--only", help="comma list of object names (default: all static layers)")
    a = ap.parse_args()
    pack, out = Path(a.pack).resolve(), Path(a.out).resolve()
    scenes = [int(s) for s in a.scenes.split(",")]
    only = set(a.only.split(",")) if a.only else None
    out.mkdir(parents=True, exist_ok=True)
    for entry in pack.iterdir():
        dst = out / entry.name
        if dst.exists() or dst.is_symlink():
            continue
        if entry.name in {f"scene_{s:03d}" for s in scenes}:
            shutil.copytree(entry, dst, symlinks=True)
        elif entry.name == "sprites":
            dst.mkdir()
            for res in entry.iterdir():
                if res.name in {f"scene_{s:03d}" for s in scenes}:
                    shutil.copytree(res, dst / res.name, symlinks=True)
                else:
                    clone(res, dst / res.name)
        else:
            clone(entry, dst)
    report = {}
    for scene in scenes:
        sdir = pack / f"scene_{scene:03d}"
        doc, pts, step = oa.load_geometry(sdir / "geometry.json")
        w, h = doc["room_size"]
        pic = np.array(Image.open(sdir / "background@2x.png").convert("RGB"))
        img = logic_redraw(pic, pts, step, w, h, pic.shape[1] / w)
        plate = json.loads((ROOT / f"work/prepare/scene_{scene:03d}/plate.json").read_text())
        boxes: dict[int, set] = {}
        for layer in plate["layers"]:
            boxes.setdefault(int(layer["image_index"]), set()).add(tuple(layer[k] for k in ("x", "y", "width", "height")))
        done, rows = set(), []
        ov = cv2.cvtColor(img, cv2.COLOR_RGB2BGR).copy()
        for layer in plate["layers"]:
            idx = int(layer["image_index"])
            if idx in done or len(boxes[idx]) > 1 or layer.get("flipped") or (only and layer["name"] not in only):
                continue
            done.add(idx)
            src = ROOT / layer["source"]
            if not src.is_file():
                continue
            x, y = int(layer["x"]), int(layer["y"])
            al = np.array(Image.open(src).convert("RGBA"))[..., 3] > 0
            prior = np.zeros((h * S, w * S), bool)
            big = np.kron(al, np.ones((S, S), bool))
            ys0, xs0 = max(0, y * S), max(0, x * S)
            sy, sx = ys0 - y * S, xs0 - x * S
            ch, cw = min(big.shape[0] - sy, h * S - ys0), min(big.shape[1] - sx, w * S - xs0)
            if ch <= 0 or cw <= 0:
                continue
            prior[ys0:ys0 + ch, xs0:xs0 + cw] = big[sy:sy + ch, sx:sx + cw]
            new = refine(img, prior, a.pad)
            nys, nxs = np.nonzero(new)
            if len(nxs) == 0:
                continue
            bx0, bx1, by0, by1 = nxs.min(), nxs.max() + 1, nys.min(), nys.max() + 1
            # whole logic pixels so the origin is an integer in native px
            bx0, by0 = (bx0 // S) * S, (by0 // S) * S
            bx1, by1 = -(-bx1 // S) * S, -(-by1 // S) * S
            alpha = cv2.GaussianBlur(new[by0:by1, bx0:bx1].astype(np.uint8) * 255, (0, 0), 0.8)
            rgba = np.dstack([img[by0:by1, bx0:bx1], alpha])
            rdir = out / "sprites" / f"scene_{scene:03d}" / f"room_{idx:03d}"
            if rdir.exists():
                shutil.rmtree(rdir)
            rdir.mkdir(parents=True)
            Image.fromarray(rgba, "RGBA").save(rdir / "frame_000@2x.png")
            origin = [int(bx0 // S - x), int(by0 // S - y)]
            (rdir / "frames.json").write_text(json.dumps({
                "version": 1, "resource": f"scene_{scene:03d}/room_{idx:03d}",
                "defaults": {"origin": [0, 0], "alpha": "own", "graded": False},
                "frames": {"0": {"origin": origin, "alpha": "own"}}}, indent=1))
            gone = int((prior & ~new).sum()) // (S * S)
            added = int((new & ~prior).sum()) // (S * S)
            rows.append({"name": layer["name"], "image_index": idx, "origin": origin,
                         "old_px": int(prior.sum()) // (S * S), "removed_px": gone, "added_px": added})
            for m, col in ((prior, (60, 60, 255)), (new, (255, 220, 0))):
                cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cv2.polylines(ov, cs, True, col, 1, cv2.LINE_AA)
        report[scene] = rows
        odir = out.parent / f"recut_{scene:02d}"
        odir.mkdir(exist_ok=True)
        cv2.imwrite(str(odir / "outlines_logic.png"), ov)
        print("scene", scene, [(r["name"], r["removed_px"], r["added_px"]) for r in rows])
    (out.parent / "recut_report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
