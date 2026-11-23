#!/usr/bin/env python3
"""Measure how far each room's 1996 occluders, hotspots and tiles sit from the redraw.

The engine draws room objects with their 1996 silhouettes in logic space (640x480 or the room's
size) and maps logic space to the picture with scene_NNN/geometry.json. An occluder is right only if
the redrawn object lies where the warp puts the 1996 one. This script resamples the redraw back into
logic space (the engine's own inverse lookup) and registers it against the original background:

* per room object layer (plate.json layers, with their 1996 alpha as the silhouette)
* per hotspot / object rectangle (extract metadata.json objects, zones, exits)
* per 32 px tile (warp fit residual: bounds hotspot and walk-zone error everywhere)

For each rectangle: best shift (dx, dy) in native px of the redraw's edge map against the original's
inside the padded rectangle, plus the normalised correlation at zero shift and at the best shift.
Shift 0 means the redraw's object edges sit where the 1996 ones did (after the warp).

Usage: occlusion_audit.py PACK OUTDIR [--scenes 15,22] [--overlay]
Writes OUTDIR/audit.json, OUTDIR/summary.md and, with --overlay, OUTDIR/overlay_NN.png (1996
silhouette outlines, warped into picture space, drawn over the redraw: red = in front of people).
Needs numpy, cv2, PIL (run through `uv run`). Reads only local files; writes only OUTDIR.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SEARCH = 14  # native px each way
MIN_BOX = 28
STEP = 16


def load_geometry(path: Path):
    doc = json.loads(path.read_text())
    w = doc["warp"]
    pts = np.array(w["points"], dtype=np.float32).reshape(w["rows"], w["cols"], 2)
    return doc, pts, w["grid_step"]


def forward_grid(pts: np.ndarray, step: int, width: int, height: int) -> np.ndarray:
    """(height, width, 2) picture native-px coordinates of every logic pixel centre."""
    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    gx = np.clip((xs + 0.5) / step, 0, pts.shape[1] - 1.001)
    gy = np.clip((ys + 0.5) / step, 0, pts.shape[0] - 1.001)
    x0, y0 = gx.astype(int), gy.astype(int)
    fx, fy = gx - x0, gy - y0
    p00, p10 = pts[y0, x0], pts[y0, x0 + 1]
    p01, p11 = pts[y0 + 1, x0], pts[y0 + 1, x0 + 1]
    return (p00 * ((1 - fx) * (1 - fy))[..., None] + p10 * (fx * (1 - fy))[..., None]
            + p01 * ((1 - fx) * fy)[..., None] + p11 * (fx * fy)[..., None])


def redraw_in_logic(pic: np.ndarray, grid: np.ndarray, scale: float) -> np.ndarray:
    mx = (grid[..., 0] * scale).astype(np.float32)
    my = (grid[..., 1] * scale).astype(np.float32)
    return cv2.remap(pic, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def edge_map(rgb: np.ndarray) -> np.ndarray:
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 1.6)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    return cv2.magnitude(gx, gy)


def register(e0: np.ndarray, e1: np.ndarray, box: tuple[int, int, int, int]) -> dict | None:
    """Best shift of e1's content against e0 inside box (x, y, w, h)."""
    h_img, w_img = e0.shape
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    w, h = max(w, MIN_BOX), max(h, MIN_BOX)
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    x1, y1 = x0 + w, y0 + h
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w_img, x1), min(h_img, y1)
    if x1 - x0 < 12 or y1 - y0 < 12:
        return None
    tmpl = e0[y0:y1, x0:x1]
    if float(tmpl.std()) < 1.0:
        return {"shift": None, "ncc0": None, "ncc": None, "note": "flat"}
    sx0, sy0 = max(0, x0 - SEARCH), max(0, y0 - SEARCH)
    sx1, sy1 = min(w_img, x1 + SEARCH), min(h_img, y1 + SEARCH)
    area = e1[sy0:sy1, sx0:sx1]
    if area.shape[0] < tmpl.shape[0] or area.shape[1] < tmpl.shape[1]:
        return None
    res = cv2.matchTemplate(area, tmpl, cv2.TM_CCOEFF_NORMED)
    _, best, _, loc = cv2.minMaxLoc(res)
    dx, dy = sx0 + loc[0] - x0, sy0 + loc[1] - y0
    zx, zy = x0 - sx0, y0 - sy0
    ncc0 = float(res[zy, zx]) if 0 <= zy < res.shape[0] and 0 <= zx < res.shape[1] else None
    return {"shift": [int(dx), int(dy)], "ncc0": None if ncc0 is None else round(ncc0, 3), "ncc": round(float(best), 3)}



def boundary_support(e1: np.ndarray, alpha: np.ndarray, x: int, y: int) -> dict | None:
    """Edge strength of the redraw along the 1996 silhouette outline, as the outline slides +-SEARCH px.

    Returns the best shift, the mean edge strength at shift 0 and at the best shift, both divided by
    the mean edge strength of the whole room (so 1.0 = an average pixel; a right outline scores well above)."""
    a = alpha.astype(np.uint8)
    er = cv2.erode(a, np.ones((3, 3), np.uint8))
    ys, xs = np.nonzero(a - er)
    if len(xs) < 20:
        return None
    xs, ys = xs + x, ys + y
    h, w = e1.shape
    pad = np.pad(e1, SEARCH, mode="edge")
    best, bs, s0 = -1.0, (0, 0), 0.0
    for dy in range(-SEARCH, SEARCH + 1):
        yy = np.clip(ys + dy, 0, h - 1) + SEARCH
        for dx in range(-SEARCH, SEARCH + 1):
            v = float(pad[yy, np.clip(xs + dx, 0, w - 1) + SEARCH].mean())
            if dx == 0 and dy == 0:
                s0 = v
            if v > best:
                best, bs = v, (dx, dy)
    ref = float(e1.mean()) + 1e-6
    return {"shift": [bs[0], bs[1]], "support0": round(s0 / ref, 2), "support": round(best / ref, 2),
            "outline_px": int(len(xs))}


def audit_scene(pack: Path, scene: int, overlay_dir: Path | None) -> dict | None:
    sdir = pack / f"scene_{scene:03d}"
    bg_path = sdir / "background@2x.png"
    meta_path = ROOT / f"work/extract/rooms/scene_{scene:02d}/metadata.json"
    orig_path = ROOT / f"work/extract/rooms/scene_{scene:02d}/background.png"
    if not (bg_path.is_file() and meta_path.is_file() and orig_path.is_file()):
        return None
    orig = np.array(Image.open(orig_path).convert("RGB"))
    pic = np.array(Image.open(bg_path).convert("RGB"))
    h, w = orig.shape[:2]
    geom_path = sdir / "geometry.json"
    if geom_path.is_file():
        doc, pts, step = load_geometry(geom_path)
        grid = forward_grid(pts, step, w, h)
        warped = True
    else:  # background shipped warped back (logic space): identity
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        grid = np.stack([xs + 0.5, ys + 0.5], -1)
        pts, step, warped = None, 16, False
    scale = pic.shape[1] / w if not warped else pic.shape[1] / float(doc["room_size"][0])
    logic = redraw_in_logic(pic, grid, scale)
    e0, e1 = edge_map(orig), edge_map(logic)
    out = {"scene": scene, "size": [w, h], "warped": warped, "layers": [], "objects": [], "tiles": []}

    plate_path = ROOT / f"work/prepare/scene_{scene:03d}/plate.json"
    layers = json.loads(plate_path.read_text()).get("layers", []) if plate_path.is_file() else []
    outlines = []
    for layer in layers:
        x, y, lw, lh = (int(layer[k]) for k in ("x", "y", "width", "height"))
        src = Path(layer["source"]) if Path(layer["source"]).is_absolute() else ROOT / layer["source"]
        r = None
        if src.is_file():
            a = np.array(Image.open(src).convert("RGBA"))[..., 3] > 0
            if layer.get("flipped"):
                a = a[:, ::-1]
            r = boundary_support(e1, a, x, y)
            if overlay_dir is not None:
                outlines.append((layer.get("z"), x, y, a))
        out["layers"].append({"name": layer["name"], "z": layer.get("z"), "box": [x, y, lw, lh], **(r or {"shift": None})})

    meta = json.loads(meta_path.read_text())
    for o in meta.get("objects", []):
        b = o.get("bounds") or {}
        if not b.get("w") or not b.get("h") or b["w"] < 2:
            continue
        r = register(e0, e1, (b["x"], b["y"], b["w"], b["h"]))
        out["objects"].append({"name": o["name"], "type": o.get("sprite_type"), "box": [b["x"], b["y"], b["w"], b["h"]],
                               **(r or {"shift": None})})
    for ty in range(0, h - 31, 32):
        for tx in range(0, w - 31, 32):
            r = register(e0, e1, (tx, ty, 32, 32))
            if r and r.get("shift") is not None and r["ncc"] > 0.5 and max(abs(r["shift"][0]), abs(r["shift"][1])) < SEARCH:
                out["tiles"].append({"x": tx, "y": ty, "shift": r["shift"], "ncc": r["ncc"]})

    if overlay_dir is not None:
        overlay_dir.mkdir(parents=True, exist_ok=True)
        ov = cv2.cvtColor(pic, cv2.COLOR_RGB2BGR).copy()
        for z, x, y, a in outlines:
            mask = np.zeros((h, w), np.uint8)
            hh, ww = a.shape
            ox, oy = max(0, -x), max(0, -y)
            ch, cw = min(hh - oy, h - max(0, y)), min(ww - ox, w - max(0, x))
            if ch > 0 and cw > 0:
                mask[max(0, y):max(0, y) + ch, max(0, x):max(0, x) + cw] = a[oy:oy + ch, ox:ox + cw].astype(np.uint8) * 255
            cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            colour = (40, 40, 255) if z == "forward" else (60, 220, 60)
            for c in cs:
                p = c[:, 0, :]
                q = grid[np.clip(p[:, 1], 0, h - 1), np.clip(p[:, 0], 0, w - 1)] * scale
                cv2.polylines(ov, [q.astype(np.int32).reshape(-1, 1, 2)], True, colour, 1, cv2.LINE_AA)
        cv2.imwrite(str(overlay_dir / f"overlay_{scene:02d}.png"), ov)
    return out


def summarise(rooms: list[dict]) -> str:
    def mag(item):
        sh = item.get("shift")
        return None if not sh else float(np.hypot(*sh))

    def bad(item):  # the outline sits on a stronger edge elsewhere: gain over shift 0 and a clear edge there
        sh = item.get("shift")
        return bool(sh) and (item.get("support", 0) > 1.3 * item.get("support0", 0)) and mag(item) > 2

    lines = ["| room | warped | occluder layers | misplaced (>2px, better edge elsewhere) | worst layer (px) | tiles | tiles >3px | tile median (px) |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rooms:
        ls = [i for i in r["layers"] if mag(i) is not None]
        tm = [float(np.hypot(*t["shift"])) for t in r["tiles"]]
        worst = max(((mag(i), i["name"]) for i in ls if bad(i)), default=(0, "-"))
        lines.append(f"| {r['scene']} | {'y' if r['warped'] else 'n'} | {len(ls)} | {sum(bad(i) for i in ls)} | "
                     f"{worst[0]:.0f} {worst[1]} | {len(tm)} | {sum(m > 3 for m in tm)} | {np.median(tm) if tm else 0:.1f} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("out")
    ap.add_argument("--scenes")
    ap.add_argument("--overlay", action="store_true")
    a = ap.parse_args()
    pack, out = Path(a.pack).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    scenes = [int(s) for s in a.scenes.split(",")] if a.scenes else sorted(
        int(p.name.split("_")[1]) for p in pack.glob("scene_*") if (p / "background@2x.png").is_file())
    rooms = []
    for s in scenes:
        r = audit_scene(pack, s, out if a.overlay else None)
        if r:
            rooms.append(r)
            print("scene", s, "layers", len(r["layers"]), "tiles", len(r["tiles"]), flush=True)
    (out / "audit.json").write_text(json.dumps(rooms))
    (out / "summary.md").write_text(summarise(rooms) + "\n")
    print((out / "summary.md").read_text())


if __name__ == "__main__":
    main()
