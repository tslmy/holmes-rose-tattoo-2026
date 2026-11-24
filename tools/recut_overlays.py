#!/usr/bin/env python3
"""Overlay sheets for reviewing re-cut room objects (LMY-89): 1996 outline red, re-cut outline cyan.

For every redrawn room whose pick.json has re-cut records, the room's redraw is resampled into logic space at 2x
(through its geometry.json warp, as the engine does) and each static room object's outlines are drawn on it:
the 1996 frame's alpha at the layer's position (red) and the shipped own-alpha frame at its origin (cyan; only
for applied re-cuts). Objects left native are outlined in yellow. Writes OUT/overlay_NNN.png per room and
OUT/sheet-NN.jpg pages (4 rooms each). Game-derived: keep the output out of git.

  uv run --inexact python tools/recut_overlays.py --pack generated/playable-overrides-2x-remaster-it13 \\
      --out work/assemble/recut-overlays
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]

S = 2


def logic_view(pack: Path, scene: int, size: tuple[int, int]) -> np.ndarray:
    """The room's background in logic space at 2x: the picture pulled through its warp, else as shipped."""
    pic = np.asarray(Image.open(pack / f"scene_{scene:03d}" / "background@2x.png").convert("RGB"))
    geo = pack / f"scene_{scene:03d}" / "geometry.json"
    w, h = size
    if not geo.is_file():
        return cv2.resize(pic, (w * S, h * S), interpolation=cv2.INTER_AREA)
    doc = json.loads(geo.read_text())
    warp = doc["warp"]
    step, cols, rows = warp["grid_step"], warp["cols"], warp["rows"]
    pts = np.asarray(warp["points"], np.float32).reshape(rows, cols, 2)
    ys, xs = np.mgrid[0:h * S, 0:w * S].astype(np.float32)
    gx = np.clip((xs + 0.5) / S / step, 0, cols - 1.001)
    gy = np.clip((ys + 0.5) / S / step, 0, rows - 1.001)
    x0, y0 = gx.astype(int), gy.astype(int)
    fx, fy = (gx - x0)[..., None], (gy - y0)[..., None]
    p = (pts[y0, x0] * (1 - fx) * (1 - fy) + pts[y0, x0 + 1] * fx * (1 - fy)
         + pts[y0 + 1, x0] * (1 - fx) * fy + pts[y0 + 1, x0 + 1] * fx * fy)
    px = (p[..., 0] * pic.shape[1] / w - 0.5).astype(np.float32)
    py = (p[..., 1] * pic.shape[0] / h - 0.5).astype(np.float32)
    return cv2.remap(pic, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def outline(img: np.ndarray, mask: np.ndarray, colour) -> None:
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.polylines(img, cs, True, colour, 2, cv2.LINE_AA)


def place(canvas_shape, alpha: np.ndarray, x0: int, y0: int) -> np.ndarray:
    m = np.zeros(canvas_shape, bool)
    h, w = canvas_shape
    ys, xs = max(0, y0), max(0, x0)
    sy, sx = ys - y0, xs - x0
    ch, cw = min(alpha.shape[0] - sy, h - ys), min(alpha.shape[1] - sx, w - xs)
    if ch > 0 and cw > 0:
        m[ys:ys + ch, xs:xs + cw] = alpha[sy:sy + ch, sx:sx + cw]
    return m


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pack", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scenes", type=int, nargs="*")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    done = []
    for pick_path in sorted((ROOT / "work/assemble/backgrounds").glob("scene_*/pick.json")):
        pick = json.loads(pick_path.read_text())
        scene = int(pick["scene"])
        if args.scenes and scene not in args.scenes or not pick.get("recut"):
            continue
        plate = json.loads((ROOT / f"work/prepare/scene_{scene:03d}/plate.json").read_text())
        size = tuple(plate.get("size", [640, 480]))
        view = cv2.cvtColor(logic_view(args.pack, scene, size), cv2.COLOR_RGB2BGR)
        layers = {int(l["image_index"]): l for l in plate.get("layers", [])}
        counts = {"applied": 0, "native": 0}
        for key, rec in pick["recut"].items():
            index = int(key.split()[0])
            layer = layers.get(index)
            if layer is None:
                continue
            x, y = int(layer["x"]), int(layer["y"])
            src = ROOT / layer["source"]
            old = np.asarray(Image.open(src).convert("RGBA"))[..., 3] > 0
            old = np.kron(old, np.ones((S, S), bool))
            old_m = place(view.shape[:2], old, S * x, S * y)
            if rec.get("applied"):
                counts["applied"] += 1
                rdir = args.pack / "sprites" / f"scene_{scene:03d}" / f"room_{index:03d}"
                frame = np.asarray(Image.open(rdir / "frame_000@2x.png").convert("RGBA"))[..., 3] > 127
                ox, oy = json.loads((rdir / "frames.json").read_text())["frames"]["0"]["origin"]
                outline(view, old_m, (60, 60, 255))
                outline(view, place(view.shape[:2], frame, S * (x + ox), S * (y + oy)), (255, 220, 0))
            else:
                counts["native"] += 1
                outline(view, old_m, (0, 220, 255))
        path = args.out / f"overlay_{scene:03d}.png"
        cv2.imwrite(str(path), view)
        done.append((scene, path, counts))
        print(scene, counts, flush=True)
    tw, th = 960, 720
    for page in range(0, len(done), 4):
        chunk = done[page:page + 4]
        sheet = Image.new("RGB", (2 * tw + 16, 2 * (th + 40)), (24, 24, 24))
        d = ImageDraw.Draw(sheet)
        for i, (scene, path, counts) in enumerate(chunk):
            x, y = (i % 2) * (tw + 16), (i // 2) * (th + 40)
            sheet.paste(Image.open(path).convert("RGB").resize((tw, th)), (x, y + 40))
            d.text((x + 6, y + 6), f"room {scene}: {counts['applied']} re-cut, {counts['native']} native",
                   fill=(230, 230, 230), font=font)
        sheet.save(args.out / f"sheet-{page // 4 + 1:02d}.jpg", quality=88)


if __name__ == "__main__":
    main()
