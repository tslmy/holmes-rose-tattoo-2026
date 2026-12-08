"""Load one animation ("asset") as aligned pairs of 1996 frames and remastered frames.

An asset is a list of frames of one resource: a walk range of a VGS set (``svgawalk_vgs:24-35``) or a cAnim
(``scene_001/canim_002``). For each frame we keep, on the remaster's 2x canvas:

- ``new``: the remastered RGB and its alpha (0..1), as stored in the pack;
- ``old``: the 1996 frame upscaled 2x (nearest, then a light blur that removes the ordered dither), its alpha,
  and ``idx``: a per-pixel colour-cluster label of the 1996 frame (the "parts": coat, scarf, skin, hat...).

The pack's ``frames.json`` gives each frame's origin in native pixels: stored pixel (X, Y) is native pixel
(X / 2 + ox, Y / 2 + oy). Only numpy, OpenCV and Pillow are needed, so this runs anywhere.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

GREY = 128


@dataclass
class Frame:
    i: int
    new: np.ndarray        # HxWx3 uint8
    new_a: np.ndarray      # HxW float32 0..1
    old: np.ndarray        # HxWx3 uint8, 1996 frame on the same canvas (de-dithered 2x)
    old_a: np.ndarray      # HxW float32 0..1
    old_raw: np.ndarray    # HxWx3 uint8, nearest 2x, exact 1996 colours (for part labels)
    crop: tuple | None = None  # (y, x, h, w) of the stored frame inside the asset canvas, when unified


@dataclass
class Asset:
    name: str              # e.g. "holmes_walk_24"
    character: str         # identity key, e.g. "holmes_cape"
    resource: str
    frames: list[Frame]
    loop: bool = False
    parts: np.ndarray | None = None          # K x 3 Lab centres of the 1996 parts
    labels: list[np.ndarray] = field(default_factory=list)  # per frame HxW int (-1 = outside)


def _origin(frames_json: dict, i: int) -> tuple[int, int]:
    d = frames_json.get("defaults", {}).get("origin", [0, 0])
    o = frames_json.get("frames", {}).get(str(i), {}).get("origin", d)
    return int(o[0]), int(o[1])


def _rgba(path: Path) -> tuple[np.ndarray, np.ndarray]:
    im = np.asarray(Image.open(path).convert("RGBA"))
    return im[..., :3].copy(), im[..., 3].astype(np.float32) / 255


def dedither(rgb: np.ndarray, a: np.ndarray, sigma: float = 1.1) -> np.ndarray:
    """Alpha-weighted blur so the 1996 dither pattern does not count as structure."""
    import cv2
    w = cv2.GaussianBlur(a, (0, 0), sigma)[..., None]
    c = cv2.GaussianBlur(rgb.astype(np.float32) * a[..., None], (0, 0), sigma)
    return np.where(w > 1e-3, c / np.maximum(w, 1e-3), rgb).clip(0, 255).astype(np.uint8)


def load_pair(old_path: Path, new_path: Path, origin: tuple[int, int], i: int) -> Frame:
    new, new_a = _rgba(new_path)
    o_rgb, o_a = _rgba(old_path)
    H, W = new_a.shape
    o_rgb2 = np.repeat(np.repeat(o_rgb, 2, 0), 2, 1)
    o_a2 = np.repeat(np.repeat(o_a, 2, 0), 2, 1)
    old = np.full((H, W, 3), GREY, np.uint8)
    old_a = np.zeros((H, W), np.float32)
    x0, y0 = -2 * origin[0], -2 * origin[1]
    h, w = o_a2.shape
    ys, xs = slice(max(0, y0), min(H, y0 + h)), slice(max(0, x0), min(W, x0 + w))
    sy, sx = slice(ys.start - y0, ys.stop - y0), slice(xs.start - x0, xs.stop - x0)
    old[ys, xs] = o_rgb2[sy, sx]
    old_a[ys, xs] = o_a2[sy, sx]
    return Frame(i, new, new_a, dedither(old, old_a), old_a, old.copy())


def load_asset(name: str, character: str, resource: str, old_dir: Path, new_dir: Path, indices: list[int],
               loop: bool = False, old_name: str = "frame_{i:03d}.png", new_name: str = "frame_{i:03d}@2x.png",
               k_parts: int = 6) -> Asset:
    fj_path = new_dir / "frames.json"
    fj = json.loads(fj_path.read_text()) if fj_path.is_file() else {}
    meta_path = old_dir / "metadata.json"
    offsets = {}
    if meta_path.is_file():
        for k, fm in enumerate(json.loads(meta_path.read_text()).get("frames", [])):
            offsets[int(fm.get("index", k))] = (int(fm.get("offset_x", 0)), int(fm.get("offset_y", 0)))
    frames, places = [], []
    for i in indices:
        op, np_ = old_dir / old_name.format(i=i), new_dir / new_name.format(i=i)
        if op.is_file() and np_.is_file():
            o = _origin(fj, i)
            frames.append(load_pair(op, np_, o, i))
            dx, dy = offsets.get(i, (0, 0))
            places.append((2 * (dx + o[0]), 2 * (dy + o[1])))
    if not frames:
        raise FileNotFoundError(f"{name}: no frame pairs in {old_dir} / {new_dir}")
    frames = unify(frames, places)
    asset = Asset(name, character, resource, frames, loop)
    label_parts(asset, k_parts)
    return asset


def unify(frames: list[Frame], places: list[tuple[int, int]]) -> list[Frame]:
    """Put frames of different sizes on one canvas (2x px), each at its screen place."""
    x0 = min(p[0] for p in places)
    y0 = min(p[1] for p in places)
    x1 = max(p[0] + f.new_a.shape[1] for f, p in zip(frames, places))
    y1 = max(p[1] + f.new_a.shape[0] for f, p in zip(frames, places))
    if all(f.new_a.shape == (y1 - y0, x1 - x0) for f in frames):
        return frames
    out = []
    for f, (px, py) in zip(frames, places):
        h, w = f.new_a.shape
        ys, xs = slice(py - y0, py - y0 + h), slice(px - x0, px - x0 + w)

        def put(src, fill):
            c = np.full((y1 - y0, x1 - x0) + src.shape[2:], fill, src.dtype)
            c[ys, xs] = src
            return c
        out.append(Frame(f.i, put(f.new, GREY), put(f.new_a, 0), put(f.old, GREY), put(f.old_a, 0),
                         put(f.old_raw, GREY), (py - y0, px - x0, h, w)))
    return out


def to_lab(rgb: np.ndarray) -> np.ndarray:
    """sRGB uint8 -> CIE Lab (L 0..100), float32."""
    import cv2
    return cv2.cvtColor(rgb.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)


def label_parts(asset: Asset, k: int = 6) -> None:
    """Cluster the 1996 colours of the whole asset into k parts (k-means in Lab, weighted by pixel count).

    The 1996 artists used a few palette ramps per costume piece; clustering the exact colours of all frames
    together gives labels that mean the same piece in every frame of the asset."""
    import cv2
    pix = []
    for f in asset.frames:
        m = f.old_a > 0.5
        pix.append(f.old_raw[m])
    allpix = np.concatenate(pix)
    cols, counts = np.unique(allpix.reshape(-1, 3), axis=0, return_counts=True)
    lab = to_lab(cols[None].astype(np.uint8))[0]
    k = int(min(k, len(cols)))
    rep = np.repeat(lab, np.minimum(counts, 2000), axis=0).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.1)
    cv2.setRNGSeed(0)
    _, _, centres = cv2.kmeans(rep, k, None, crit, 5, cv2.KMEANS_PP_CENTERS)
    asset.parts = centres
    asset.labels = []
    for f in asset.frames:
        L = to_lab(f.old_raw).reshape(-1, 3)
        d = ((L[:, None, :] - centres[None]) ** 2).sum(-1)
        lab_i = d.argmin(1).reshape(f.old_a.shape)
        lab_i[f.old_a <= 0.5] = -1
        asset.labels.append(lab_i.astype(np.int32))
