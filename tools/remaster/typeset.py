"""Re-typeset garbled sign lettering in an override pack (LMY-44).

Post-pass over a built pack: per configured sign it erases the old lettering
(a rim fit, an inpaint, or nothing), sets the wanted lines in perspective at
4x, multiplies the ink by the face's own light, and adds the plate's grain.
Where an overlay covers the face, the same pixels are written into it through
the room's geometry warp. See docs/typeset-signs.md.

`python -m remaster.typeset SOURCE_PACK NEW_PACK [--scenes N ...] [--config remaster.toml]`
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]


def face_mask(shape_hw, quad, clip=None) -> np.ndarray:
    """Anti-aliased 0..1 coverage of `quad` at `shape_hw` (4x supersample); zero outside `clip`."""
    h, w = int(shape_hw[0]), int(shape_hw[1])
    s = 4
    big = np.zeros((h * s, w * s), np.float32)
    pts = (np.asarray(quad, np.float32).reshape(4, 2) * s).astype(np.int32)
    cv2.fillConvexPoly(big, pts, 1.0)
    mask = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    if clip is not None:
        x0, y0, x1, y1 = (int(round(v)) for v in clip)
        keep = np.zeros((h, w), bool)
        y0, y1 = max(0, y0), min(y1, h)
        x0, x1 = max(0, x0), min(x1, w)
        if y0 < y1 and x0 < x1:
            keep[y0:y1, x0:x1] = True
        mask[~keep] = 0.0
    return mask


def _line_spec(line) -> dict:
    """Normalise a sign line to text/scale/suffix/suffix_scale."""
    if isinstance(line, str):
        return {"text": line, "scale": 1.0, "suffix": "", "suffix_scale": 0.5}
    return {"text": line.get("text", ""), "scale": float(line.get("scale", 1.0)),
            "suffix": line.get("suffix", ""), "suffix_scale": float(line.get("suffix_scale", 0.5))}


def _render_line(spec, font_path, em, tracking, weight) -> tuple[Image.Image | None, int]:
    """One line (and its suffix) as an L image cropped horizontally to its ink, and its baseline row."""
    size = max(1, int(round(em * spec["scale"])))
    parts = [(spec["text"], size)]
    if spec["suffix"]:
        parts.append((" " + spec["suffix"], max(1, int(round(size * spec["suffix_scale"])))))
    fonts = [ImageFont.truetype(str(font_path), n) for _, n in parts]
    asc, desc = fonts[0].getmetrics()
    stroke = int(round(weight * em))
    width = sum(f.getlength(t) + tracking * n * len(t) for (t, n), f in zip(parts, fonts))
    layer = Image.new("L", (int(width) + 2 * size, asc + desc + 2 * stroke), 0)
    draw = ImageDraw.Draw(layer)
    x, baseline = float(size), asc + stroke
    for (text, n), font in zip(parts, fonts):
        runs = [text] if not tracking else list(text)  # untracked runs keep the font's kerning
        for run in runs:
            draw.text((x, baseline), run, font=font, fill=255, anchor="ls",
                      stroke_width=stroke, stroke_fill=255)
            x += font.getlength(run) + (tracking * n if tracking else 0)
    box = layer.getbbox()
    if box is None:
        return None, baseline
    return layer.crop((box[0], 0, box[2], layer.height)), baseline


def text_mask(size_wh, lines, font_path, padding=(0.06, 0.08), tracking=0.0,
              line_gap=0.35, weight=0.0, align="center") -> Image.Image:
    """Lines centred (or flush left, `align="left"`) in `size_wh`, as large as fits inside `padding`; an L image.

    One common em; each line is em*scale. A line that is too wide may be condensed
    to 0.8 of its natural width before the em is reduced. Lines are spaced by the
    ink height of capitals and descenders; a suffix sits smaller on the same baseline.
    """
    W, H = int(size_wh[0]), int(size_wh[1])
    img = Image.new("L", (W, H), 0)
    if not lines:
        return img
    maxw = max(2.0, (1 - 2 * float(padding[0])) * W)
    maxh = max(2.0, (1 - 2 * float(padding[1])) * H)
    specs = [_line_spec(line) for line in lines]

    def layout(em):
        rows = []
        for spec in specs:
            size = max(1, int(round(em * spec["scale"])))
            font = ImageFont.truetype(str(font_path), size)
            stroke = int(round(weight * em))
            asc = -font.getbbox("Hl", anchor="ls")[1] + stroke
            desc = max(0, font.getbbox(spec["text"] or "H", anchor="ls")[3]) + stroke
            layer, baseline = _render_line(spec, font_path, em, tracking, weight)
            rows.append((layer, baseline, asc, desc))
        gap = line_gap * rows[0][2]
        total = sum(r[2] + r[3] for r in rows) + (len(rows) - 1) * gap
        widest = max((r[0].width for r in rows if r[0] is not None), default=0)
        return rows, gap, total, widest

    lo, hi = 1.0, 2.0 * max(W, H)
    for _ in range(14):
        em = 0.5 * (lo + hi)
        _, _, total, widest = layout(em)
        if total <= maxh and widest * 0.8 <= maxw:
            lo = em
        else:
            hi = em
    rows, gap, total, _ = layout(lo)
    y = 0.5 * (H - total)
    for layer, baseline, asc, desc in rows:
        if layer is not None:
            if layer.width > maxw:
                layer = layer.resize((int(maxw), layer.height), Image.LANCZOS)
            top = int(round(y + asc - baseline))
            left = float(padding[0]) * W if align == "left" else 0.5 * (W - layer.width)
            img.paste(255, (int(round(left)), top), layer)
        y += asc + desc + gap
    return img


def _ring(shape_hw, quad, clip=None) -> np.ndarray:
    """Boolean band (about 12% of the face height, min 2 px) just inside `quad` and `clip`."""
    q = np.asarray(quad, float)
    height = 0.5 * (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1]))
    band = max(2, int(round(0.12 * height)))
    solid = (face_mask(shape_hw, quad) > 0.99).astype(np.uint8)
    inner = cv2.erode(solid, np.ones((2 * band + 1, 2 * band + 1), np.uint8))
    ring = (solid > 0) & (inner == 0)
    return ring & (face_mask(shape_hw, quad, clip) > 0.99)


def _polyfit_fill(img, quad, clip=None) -> np.ndarray:
    """Fill the face with a 2nd-order surface fit to the rim band, per channel."""
    h, w = img.shape[:2]
    face = face_mask((h, w), quad)
    ys, xs = np.where(_ring((h, w), quad, clip))
    if len(xs) < 20:
        ys, xs = np.where(face_mask((h, w), quad, clip) > 0.5)
    if len(xs) == 0:
        return img
    fy, fx = np.where(face > 0.0)
    cx, cy = xs.mean(), ys.mean()
    span = max(1.0, float(np.ptp(xs)), float(np.ptp(ys)))

    def basis(px, py):
        u, v = (px - cx) / span, (py - cy) / span
        return np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], axis=1)

    out = img.copy()
    for c in range(3):
        A, values = basis(xs, ys), img[ys, xs, c].astype(float)
        keep = np.ones(len(values), bool)
        for pass_ in range(3):  # fit, then refit twice without residuals > 2 std
            coef, *_ = np.linalg.lstsq(A[keep], values[keep], rcond=None)
            res = A @ coef - values
            std = float(res[keep].std())
            if pass_ == 2 or std < 1e-9 or (np.abs(res) <= 2 * std).sum() < 10:
                break
            keep = np.abs(res) <= 2 * std
        out[fy, fx, c] = np.clip(np.round(basis(fx, fy) @ coef), 0, 255).astype(np.uint8)
    return out


def typeset_sign(img, sign, font_path, seed=0):
    """Apply one sign to `img` (uint8 H,W,3); return (new image, float32 mask).

    Pixels where the returned mask is 0 are byte-identical to `img`.
    """
    h, w = img.shape[:2]
    quad = [tuple(map(float, p)) for p in sign["quad"]]
    mask = face_mask((h, w), quad, sign.get("clip"))
    result = img.copy()
    mode = sign.get("erase", "fill")
    if mode == "fill":
        result = _polyfit_fill(result, quad, sign.get("clip"))
    elif mode == "inpaint":
        ink = np.asarray(sign["ink_from"], float)
        ink_tol = float(sign.get("ink_tol", 60))
        dist = np.sqrt(((result.astype(float) - ink) ** 2).sum(axis=2))
        m = ((dist < ink_tol) & (mask > 0.0)).astype(np.uint8) * 255
        m = cv2.dilate(m, np.ones((5, 5), np.uint8), iterations=1)
        inp = cv2.inpaint(result, m, 3, cv2.INPAINT_TELEA)
        result = np.where(mask[..., None] > 0.0, inp, result).astype(np.uint8)
    elif mode != "none":
        raise ValueError(f"unknown erase mode {mode!r}")

    cover = mask[..., None]
    result = np.clip(np.round(img * (1 - cover) + result * cover), 0, 255).astype(np.uint8)

    lines = sign.get("lines") or []
    if lines:
        color = np.asarray(sign["color"], float)
        if color.shape != (3,):
            raise ValueError("sign color must be [r,g,b]")
        q = np.asarray(quad, float)
        fw = 0.5 * (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[3] - q[2]))
        fh = 0.5 * (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1]))
        scale = 4.0
        tw = max(2, int(np.ceil(fw * scale)))
        th = max(2, int(np.ceil(fh * scale)))
        timg = np.asarray(text_mask((tw, th), lines, sign.get("font", font_path),
                                    sign.get("padding", (0.06, 0.08)),
                                    float(sign.get("tracking", 0.0)),
                                    float(sign.get("line_gap", 0.35)),
                                    float(sign.get("weight", 0.0)),
                                    sign.get("align", "center")), np.float32) / 255.0
        # local patch over the quad's bounding box, at picture resolution
        px0, py0 = (int(v) for v in np.clip(np.floor(q.min(axis=0)) - 4, 0, [w - 1, h - 1]))
        px1, py1 = (int(v) for v in np.clip(np.ceil(q.max(axis=0)) + 4, [px0 + 1, py0 + 1], [w, h]))
        pw, ph = px1 - px0, py1 - py0
        src = np.float32([[0, 0], [tw, 0], [tw, th], [0, th]])
        dst = np.float32(q - [px0, py0])
        M = cv2.getPerspectiveTransform(src, dst * scale)
        big = cv2.warpPerspective(timg, M, (int(round(pw * scale)), int(round(ph * scale))),
                                  flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        warped = cv2.resize(big, (pw, ph), interpolation=cv2.INTER_AREA)
        soften = float(sign.get("soften", 0.5))
        if soften > 0:
            warped = cv2.GaussianBlur(warped, (0, 0), soften)
        patch = result[py0:py1, px0:px1].astype(float)
        sface = mask[py0:py1, px0:px1]
        # the face's own light: smoothed luma, weighted to the face so the frame around it does not count
        luma = patch @ np.array([0.299, 0.587, 0.114])
        sigma = max(1.0, fh / 4.0)
        weight = (sface > 0.99).astype(float)
        L = cv2.GaussianBlur(luma * weight, (0, 0), sigma) / np.maximum(
            cv2.GaussianBlur(weight, (0, 0), sigma), 1e-6)
        med = float(np.median(L[weight > 0])) if weight.any() else 1.0
        light = np.clip(L / max(med, 1e-6), 0.6, 1.4)[..., None]
        layers = []
        shadow = sign.get("shadow")
        if shadow:
            ox, oy = (float(v) for v in shadow["offset"])
            shift = np.float32([[1, 0, ox], [0, 1, oy]])
            layers.append((cv2.warpAffine(warped, shift, (pw, ph)), np.asarray(shadow["color"], float)))
        layers.append((warped, color))
        for cover, ink_color in layers:
            alpha = np.clip(cover * sface, 0, 1)[..., None]
            patch = patch * (1 - alpha) + np.clip(ink_color * light, 0, 255) * alpha
        result[py0:py1, px0:px1] = np.clip(np.round(patch), 0, 255).astype(np.uint8)

    # grain over the face, matched to the old picture's rim
    grain = float(sign.get("grain", 1.0))
    if grain > 0 and (lines or mode != "none"):
        luma_o = img.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
        detail = luma_o - cv2.GaussianBlur(luma_o, (0, 0), 1.0)
        sel = _ring((h, w), quad, sign.get("clip"))
        # median-based, so edges of old lettering or of the frame do not count as grain
        std = min(1.4826 * float(np.median(np.abs(detail[sel]))) if sel.any() else 0.0, 3.0)
        if std > 0.01:
            ys, xs = np.where(mask > 0.0)
            noise = np.random.default_rng(seed).normal(0.0, grain * std, len(ys)) * mask[ys, xs]
            result[ys, xs] = np.clip(np.round(result[ys, xs] + noise[:, None]), 0, 255).astype(np.uint8)
    result = np.where(mask[..., None] > 0.0, result, img).astype(np.uint8)
    return result, mask


def forward(geometry, pts):
    """Map logic px through the geometry warp grid (bilinear, clamped at edges)."""
    pts = np.asarray(pts, dtype=float)
    if geometry is None:
        return pts
    warp = geometry.get("warp")
    if not warp:
        return pts
    s = float(warp["grid_step"])
    cols, rows = int(warp["cols"]), int(warp["rows"])
    P = np.asarray(warp["points"], dtype=float).reshape(rows, cols, 2)
    gx, gy = pts[:, 0] / s, pts[:, 1] / s
    c0 = np.clip(np.floor(gx).astype(int), 0, cols - 1)
    r0 = np.clip(np.floor(gy).astype(int), 0, rows - 1)
    c1 = np.clip(c0 + 1, 0, cols - 1)
    r1 = np.clip(r0 + 1, 0, rows - 1)
    fx = (np.clip(gx, 0, cols - 1) - c0)[:, None]
    fy = (np.clip(gy, 0, rows - 1) - r0)[:, None]
    return (P[r0, c0] * (1 - fx) * (1 - fy) + P[r0, c1] * fx * (1 - fy)
            + P[r1, c0] * (1 - fx) * fy + P[r1, c1] * fx * fy)


def patch_overlay(frame, topleft_xy, new_bg, mask, geometry):
    """Write the new background through `frame`'s opaque pixels under `mask`.

    The frame is 2x: pixel (i, j) sits at topleft + ((i+0.5)/2, (j+0.5)/2) in
    logic px; its background position is 2 * forward(...). Alpha never changes.
    Returns (new frame, number of rgb pixels changed).
    """
    h, w = frame.shape[:2]
    i, j = np.mgrid[0:h, 0:w]
    logic = np.stack([
        (topleft_xy[0] + (j + 0.5) / 2.0).ravel(),
        (topleft_xy[1] + (i + 0.5) / 2.0).ravel()], axis=1)
    pic = (2.0 * forward(geometry, logic)).reshape(h, w, 2)
    map_x = (pic[..., 0] - 0.5).astype(np.float32)
    map_y = (pic[..., 1] - 0.5).astype(np.float32)
    sample = cv2.remap(new_bg, map_x, map_y, interpolation=cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if sample.ndim == 2:
        sample = np.stack([sample, sample, sample], axis=2)
    m = cv2.remap(mask.astype(np.float32), map_x, map_y, interpolation=cv2.INTER_LINEAR,
                  borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    alpha = frame[..., 3] > 0
    rgb = frame[..., :3].astype(float)
    m3 = np.stack([m, m, m], axis=2)
    new_rgb = rgb * (1 - m3) + sample.astype(float) * m3
    out = frame.copy()
    out[..., :3] = np.where(alpha[..., None], np.clip(new_rgb, 0, 255).astype(np.uint8),
                            frame[..., :3])
    changed = int((alpha & (np.abs(new_rgb - rgb).max(axis=2) > 0.5)).sum())
    return out, changed


def overlay_rects(plate_json, sprite_dir):
    """Drawable overlay layers of `plate_json` present in `sprite_dir`.

    One entry per image_index: {"name", "dir", "topleft" (x+ox, y+oy from
    frames.json["frames"]["0"]["origin"] when present), "frame"}.
    """
    result = []
    seen = set()
    for layer in plate_json.get("layers", []):
        if layer.get("flipped"):
            continue
        idx = int(layer["image_index"])
        if idx in seen:
            continue
        room_dir = Path(sprite_dir) / f"room_{idx:03d}"
        frame_path = room_dir / "frame_000@2x.png"
        if not frame_path.is_file():
            continue
        seen.add(idx)
        ox, oy = 0.0, 0.0
        frames = room_dir / "frames.json"
        if frames.is_file():
            try:
                origin = json.loads(frames.read_text(encoding="utf-8"))["frames"]["0"]["origin"]
                ox, oy = float(origin[0]), float(origin[1])
            except (ValueError, KeyError, TypeError, IndexError):
                pass
        result.append({"name": layer["name"], "dir": room_dir,
                       "topleft": (float(layer["x"]) + ox, float(layer["y"]) + oy),
                       "frame": frame_path})
    return result


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _frame_origin(room_dir: Path, i: int) -> tuple[float, float]:
    doc = _read_json(room_dir / "frames.json")
    entry = doc.get("frames", {}).get(str(i), {})
    ox, oy = entry.get("origin", doc.get("defaults", {}).get("origin", (0, 0)))
    return float(ox), float(oy)


def object_frames(work: Path, scene: int, sprite_dir: Path) -> list[dict]:
    """Every pack frame of the scene's room objects (animated and story-state ones included), placed as the
    engine draws it: object position + the 1996 frame's offset + the override's frames.json origin.

    One entry per (frame file, place): {"names": set, "frame": Path, "topleft": (x, y)}. Scaled objects
    (scale_val other than 256) are not handled.
    """
    entries: dict[tuple, dict] = {}

    def add(name, frame, topleft):
        entries.setdefault((frame, topleft), {"names": set(), "frame": frame, "topleft": topleft})
        entries[frame, topleft]["names"].add(name)

    for layer in overlay_rects(_read_json(work / "prepare" / f"scene_{scene:03d}" / "plate.json"), sprite_dir):
        add(layer["name"], layer["frame"], layer["topleft"])
    rooms = work / "extract" / "rooms"
    meta = _read_json(rooms / f"scene_{scene:02d}" / "metadata.json")
    for obj in meta.get("objects", []):
        if obj.get("sprite_type") not in ("active_bg_shape", "static_bg_shape", "hidden"):
            continue
        if int(obj.get("scale_val") or 256) != 256:
            continue
        room = f"room_{int(obj['image_index']):03d}"
        frames = _read_json(work / "extract" / "room-sprites" / f"scene_{scene:03d}" / room / "metadata.json")
        for i, f in enumerate(frames.get("frames", [])):
            frame = sprite_dir / room / f"frame_{i:03d}@2x.png"
            if f.get("invalid_placeholder") or not frame.is_file():
                continue
            ox, oy = _frame_origin(frame.parent, i)
            add(obj["name"], frame, (float(obj["position"]["x"] + f["offset_x"]) + ox,
                                     float(obj["position"]["y"] + f["offset_y"]) + oy))
    return list(entries.values())


def _unlink(path):
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def apply_pack(pack, typeset, root, work, scenes=None):
    """Edit `pack` in place for every configured sign; return the report dict."""
    pack, root, work = Path(pack), Path(root), Path(work)
    report = {"signs": [], "overlays": [], "unlisted_overlaps": []}
    font_default = root / typeset.get("font", "tools/fonts/eb-garamond/EBGaramond-Regular.ttf")
    by_scene = {}
    for sign in typeset.get("signs", []):
        n = int(sign["scene"])
        if scenes is not None and n not in scenes:
            continue
        by_scene.setdefault(n, []).append(sign)
    for n in sorted(by_scene):
        scene_dir = pack / f"scene_{n:03d}"
        bg_path = scene_dir / "background@2x.png"
        if not bg_path.is_file():
            raise FileNotFoundError(bg_path)
        img = np.asarray(Image.open(bg_path).convert("RGB"), np.uint8)
        masks = []
        for sign in by_scene[n]:
            img, m = typeset_sign(img, sign, root / sign["font"] if sign.get("font") else font_default)
            masks.append(m)
            report["signs"].append({"scene": n, "id": sign.get("id", "")})
        _unlink(bg_path)
        Image.fromarray(img).save(bg_path)
        geometry_path = scene_dir / "geometry.json"
        geometry = json.loads(geometry_path.read_text(encoding="utf-8")) if geometry_path.is_file() else None
        sprite_dir = pack / "sprites" / f"scene_{n:03d}"
        frames = object_frames(work, n, sprite_dir) if sprite_dir.is_dir() else []
        found = set().union(*(f["names"] for f in frames)) if frames else set()
        listed = {name for sign in by_scene[n] for name in sign.get("overlays", [])}
        if listed - found:
            raise ValueError(f"scene {n}: listed overlays without a sprite frame: {sorted(listed - found)}")
        patched, unlisted = {}, {}
        jobs = {}
        for entry in frames:
            path, topleft = entry["frame"], entry["topleft"]
            frame = np.asarray(Image.open(path).convert("RGBA"), np.uint8)
            mine = []
            for sign, m in zip(by_scene[n], masks):
                if entry["names"] & set(sign.get("overlays", [])):
                    mine.append((sign.get("id", ""), m))
                    continue
                # opaque overlay pixels that fall on this face would paint the old lettering back
                h, w = frame.shape[:2]
                ii, jj = np.mgrid[0:h, 0:w]
                logic = np.stack([(topleft[0] + (jj + 0.5) / 2.0).ravel(),
                                  (topleft[1] + (ii + 0.5) / 2.0).ravel()], axis=1)
                pic = (2.0 * forward(geometry, logic)).reshape(h, w, 2)
                x, y = (np.floor(pic[..., k]).astype(int) for k in (0, 1))
                inside = (x >= 0) & (y >= 0) & (x < img.shape[1]) & (y < img.shape[0])
                pixels = int((frame[..., 3][inside] > 0)[m[y[inside], x[inside]] > 0.5].sum())
                if pixels:
                    key = (sign.get("id", ""), "+".join(sorted(entry["names"])))
                    unlisted[key] = max(pixels, unlisted.get(key, 0))
            if mine:
                jobs[path] = (frame, topleft, entry["names"], mine)
        for path, (frame, topleft, names, mine) in sorted(jobs.items()):
            new_frame, pixels = patch_overlay(frame, topleft, img, np.maximum.reduce([m for _, m in mine]),
                                              geometry)
            _unlink(path)
            Image.fromarray(new_frame).save(path)
            key = ("+".join(i for i, _ in mine), "+".join(sorted(names)))
            patched[key] = patched.get(key, 0) + pixels
        report["overlays"] += [{"scene": n, "id": i, "name": name, "pixels": v}
                               for (i, name), v in sorted(patched.items())]
        report["unlisted_overlaps"] += [{"scene": n, "id": i, "name": name, "pixels": v}
                                        for (i, name), v in sorted(unlisted.items())]
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m remaster.typeset",
        usage="python -m remaster.typeset SOURCE_PACK NEW_PACK [--scenes N ...] [--config remaster.toml]")
    parser.add_argument("source_pack")
    parser.add_argument("new_pack")
    parser.add_argument("--scenes", nargs="*", type=int, default=None)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(argv)
    source = Path(args.source_pack).resolve()
    target = Path(args.new_pack).resolve()
    if target.exists():
        print(f"refused: destination {target} already exists", file=sys.stderr)
        return 2
    if not source.exists():
        print(f"refused: source pack {source} does not exist", file=sys.stderr)
        return 2
    config_path = Path(args.config).resolve() if args.config else REPO_ROOT / "remaster.toml"
    if not config_path.is_file():
        print(f"refused: config {config_path} not found", file=sys.stderr)
        return 2
    with open(config_path, "rb") as handle:
        config = tomllib.load(handle)
    typeset_cfg = config.get("typeset")
    if not typeset_cfg:
        print("refused: no [typeset] table in config", file=sys.stderr)
        return 2
    root = config_path.parent
    work = root / config.get("paths", {}).get("work", "work")
    if subprocess.run(["cp", "-cR", str(source), str(target)]).returncode != 0:
        shutil.copytree(source, target)
    report = apply_pack(target, typeset_cfg, root, work, scenes=args.scenes)
    (target / "typeset.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for entry in report["signs"]:
        print(f"scene {entry['scene']:03d}: sign {entry['id']!r} typeset")
    for entry in report["unlisted_overlaps"]:
        print(f"scene {entry['scene']:03d}: overlay {entry['name']!r} overlaps sign "
              f"{entry['id']!r} ({entry['pixels']} px) but is not listed in its overlays")
    return 0


if __name__ == "__main__":
    sys.exit(main())
