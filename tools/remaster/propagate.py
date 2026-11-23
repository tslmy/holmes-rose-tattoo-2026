"""Keyframe + optical-flow propagation of sprite redraws.

Walk frames redrawn independently by an image model get their own cloth folds
and patterns, so texture "crawls" between frames. This keeps the redraws of a
few key frames and builds every other frame by warping a nearby key's redraw
along optical flow computed on the ORIGINAL frames (which move correctly);
where the flow cannot explain the original frame, the frame keeps its own
redraw.

Command line (run from tools/):
    python -m remaster.propagate --frames-dir DIR --out OUT \
        --indices 024 025 ... --keys 024 028 ... [--loop] \
        [--residual-tol 20.0] [--fb-px 3.0] [--feather-px 1.0] [--lowfreq-sigma 8.0]
Writes NNN.png (RGB result), NNN_rgba.png (result + the input cut-out alpha)
and record.json (TWE ratios, sharpness, coverage) into OUT.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def hf_energy(img: np.ndarray, alpha: np.ndarray, sigma: float = 2.5) -> float:
    """Mean |img - GaussianBlur(img, sigma)| over pixels with alpha > 0.5."""
    f = img.astype(np.float32)
    m = alpha > 0.5
    if not m.any():
        return 0.0
    return float(np.abs(f - cv2.GaussianBlur(f, (0, 0), sigma))[m].mean())


def _flow(dis: "cv2.DISOpticalFlow", gray_t: np.ndarray, gray_k: np.ndarray) -> np.ndarray:
    """Flow b on frame t's grid: x + b(x) is where pixel x of t is in frame k."""
    return dis.calc(gray_t, gray_k, None)


def _dist(t: int, k: int, n: int, loop: bool) -> int:
    d = abs(t - k)
    return d if not loop else min(d, n - d)


def _nearest_keys(t: int, keys: list[int], n: int, loop: bool) -> list[int]:
    """[prev, next]: the nearest key in the 'before' direction and the nearest
    key in the 'after' direction (cyclic when loop). Missing sides omitted."""
    # "before" direction: keys with index < t (non-loop), or all keys (loop, since we wrap)
    # "after" direction: keys with index > t (non-loop), or all keys (loop)
    # For each direction, pick the key minimizing the directed cyclic distance.
    before = [k for k in keys if k < t] if not loop else [k for k in keys if k != t]
    after = [k for k in keys if k > t] if not loop else [k for k in keys if k != t]

    def dir_dist_prev(k: int) -> int:
        # distance going backwards from t to k
        d = (t - k) % n
        return d if loop else (d if d <= n else n)

    def dir_dist_next(k: int) -> int:
        # distance going forwards from t to k
        d = (k - t) % n
        return d if loop else (d if d <= n else n)

    prev = min(before, key=dir_dist_prev) if before else None
    nxt = min(after, key=dir_dist_next) if after else None
    return [k for k in (prev, nxt) if k is not None]


def propagate_cycle(inputs: list[np.ndarray], redraws: list[np.ndarray], alphas: list[np.ndarray],
                    keys: list[int], *, loop: bool = False, residual_tol: float = 20.0,
                    fb_px: float = 3.0, feather_px: float = 1.0,
                    lowfreq_sigma: float = 8.0) -> tuple[list[np.ndarray], dict]:
    n = len(inputs)
    if n != len(redraws) or n != len(alphas):
        raise ValueError("inputs, redraws and alphas must have the same length")
    if not keys or any(k < 0 or k > n - 1 for k in keys):
        raise ValueError("keys must be non-empty and inside 0..n-1")
    keys = sorted(set(keys))
    h, ww = inputs[0].shape[:2]
    xs = np.tile(np.arange(ww, dtype=np.float32)[None, :], (h, 1))
    ys = np.tile(np.arange(h, dtype=np.float32)[:, None], (1, ww))
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    grays = [cv2.cvtColor(i, cv2.COLOR_RGB2GRAY) for i in inputs]

    def sample(img: np.ndarray, bx: np.ndarray, by: np.ndarray) -> np.ndarray:
        return cv2.remap(img.astype(np.float32), (xs + bx).astype(np.float32), (ys + by).astype(np.float32),
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def confidence(t: int, w_in: np.ndarray, bx: np.ndarray, by: np.ndarray,
                   f: np.ndarray, w_a: np.ndarray) -> np.ndarray:
        """Boolean mask of pixels where source k explains original frame t."""
        fb = (np.abs(bx + cv2.remap(f[:, :, 0], (xs + bx).astype(np.float32), (ys + by).astype(np.float32),
                                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
              + np.abs(by + cv2.remap(f[:, :, 1], (xs + bx).astype(np.float32), (ys + by).astype(np.float32),
                                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)))
        return ((np.abs(w_in - inputs[t].astype(np.float32)).mean(axis=2) < residual_tol)
                & (fb < fb_px) & (w_a > 0.5) & (alphas[t] > 0.5))

    def build(t: int, srcs: list[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Warped image, confident mask and source list for frame t from `srcs` (primary first)."""
        conf = np.zeros((h, ww), bool)
        warped = None
        for i, k in enumerate(srcs):
            b = _flow(dis, grays[t], grays[k])
            f = _flow(dis, grays[k], grays[t])
            w_r = sample(redraws[k], b[:, :, 0], b[:, :, 1])
            w_i = sample(inputs[k], b[:, :, 0], b[:, :, 1])
            w_a = sample(alphas[k].astype(np.float32), b[:, :, 0], b[:, :, 1])
            c = confidence(t, w_i, b[:, :, 0], b[:, :, 1], f, w_a)
            if i == 0:
                conf = c
                warped = w_r
            else:
                warped = np.where(c[..., None] & ~conf[..., None], w_r, warped)
                conf = conf | c
        if warped is None:
            conf = np.zeros((h, ww), bool)
            warped = redraws[t].astype(np.float32)
        return conf, warped, srcs

    frames: list[np.ndarray] = []
    info_frames = []
    for t in range(n):
        if t in keys:
            frames.append(redraws[t].copy())
            info_frames.append({"index": t, "key": True, "sources": [], "coverage": 1.0
                                if (alphas[t] > 0.5).any() else 0.0})
            continue
        srcs = _nearest_keys(t, keys, n, loop)
        if len(srcs) == 2 and _dist(t, srcs[0], n, loop) > _dist(t, srcs[1], n, loop):
            srcs = [srcs[1], srcs[0]]
        conf, warped, srcs = build(t, srcs)
        m = (conf | (alphas[t] <= 0.5)).astype(np.uint8)
        if feather_px > 0:
            ksize = 2 * int(math.ceil(2 * feather_px)) + 1
            m = cv2.erode(m, np.ones((ksize, ksize), np.uint8))
            m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather_px)
        m = (m * (alphas[t] > 0.5).astype(np.float32))[..., None]
        base = redraws[t].astype(np.float32)
        if lowfreq_sigma > 0:
            warped = warped + cv2.GaussianBlur(base, (0, 0), lowfreq_sigma) - cv2.GaussianBlur(warped, (0, 0), lowfreq_sigma)
        out = m * warped + (1 - m) * base
        frames.append(np.clip(np.rint(out), 0, 255).astype(np.uint8))
        fig = alphas[t] > 0.5
        cov = float((m[..., 0] > 0.5)[fig].mean()) if fig.any() else 0.0
        info_frames.append({"index": t, "key": False, "sources": srcs, "coverage": round(cov, 3)})
    return frames, {"frames": info_frames}


def _run(frames_dir: str, out_dir: str, indices: list[int], keys: list[int], loop: bool,
         residual_tol: float, fb_px: float, feather_px: float, lowfreq_sigma: float) -> dict:
    from .stages.sprite_test import temporal_warp_error  # here: sprite_test imports this module

    t0 = time.time()
    inputs, redraws, alphas = [], [], []
    for i in indices:
        inputs.append(np.asarray(Image.open(Path(frames_dir) / f"{i:03d}_input.png").convert("RGB")))
        redraws.append(np.asarray(Image.open(Path(frames_dir) / f"{i:03d}.png").convert("RGB")))
        a = np.asarray(Image.open(Path(frames_dir) / f"{i:03d}_rgba.png").convert("RGBA"))[..., 3]
        alphas.append(a.astype(np.float32) / 255.0)
    key_pos = sorted({indices.index(k) for k in keys})
    frames, info = propagate_cycle(inputs, redraws, alphas, key_pos, loop=loop,
                                   residual_tol=residual_tol, fb_px=fb_px,
                                   feather_px=feather_px, lowfreq_sigma=lowfreq_sigma)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    non_key = [t for t in range(len(indices)) if not info["frames"][t]["key"]]
    for t, i in enumerate(indices):
        rgb = frames[t]
        Image.fromarray(rgb).save(out / f"{i:03d}.png")
        a = np.asarray(Image.open(Path(frames_dir) / f"{i:03d}_rgba.png").convert("RGBA"))[..., 3]
        Image.fromarray(np.dstack([rgb, a]), "RGBA").save(out / f"{i:03d}_rgba.png")
    twe_floor = temporal_warp_error(inputs, alphas, flow_frames=inputs, loop=loop)["e_hf"]
    twe_ind = temporal_warp_error(redraws, alphas, flow_frames=inputs, loop=loop)["e_hf"]
    twe_prop = temporal_warp_error(frames, alphas, flow_frames=inputs, loop=loop)["e_hf"]
    sharp = ([hf_energy(frames[t], alphas[t]) / max(hf_energy(redraws[t], alphas[t]), 1e-9)
              for t in non_key] if non_key else [1.0])
    record = {
        "indices": indices,
        "keys": keys,
        "loop": loop,
        "settings": {"residual_tol": residual_tol, "fb_px": fb_px,
                     "feather_px": feather_px, "lowfreq_sigma": lowfreq_sigma},
        "twe_floor": twe_floor,
        "twe_independent": twe_ind,
        "twe_propagated": twe_prop,
        "twe_ratio_independent": round(twe_ind / twe_floor, 3) if twe_floor else None,
        "twe_ratio_propagated": round(twe_prop / twe_floor, 3) if twe_floor else None,
        "sharpness_ratio": round(float(np.mean(sharp)), 3),
        "coverage_mean": round(float(np.mean([info["frames"][t]["coverage"] for t in non_key])), 3) if non_key else None,
        "seconds": round(time.time() - t0, 2),
        "frames": info["frames"],
    }
    (out / "record.json").write_text(json.dumps(record, indent=2))
    return record


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frames-dir", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--indices", type=int, nargs="+", required=True)
    p.add_argument("--keys", type=int, nargs="+", required=True)
    p.add_argument("--loop", action="store_true")
    p.add_argument("--residual-tol", type=float, default=20.0)
    p.add_argument("--fb-px", type=float, default=3.0)
    p.add_argument("--feather-px", type=float, default=1.0)
    p.add_argument("--lowfreq-sigma", type=float, default=8.0)
    a = p.parse_args()
    rec = _run(a.frames_dir, a.out, a.indices, a.keys, a.loop, a.residual_tol,
               a.fb_px, a.feather_px, a.lowfreq_sigma)
    print(f"propagated {len(a.indices)} frames (keys {a.keys}, loop={a.loop}): "
          f"twe {rec['twe_independent']} -> {rec['twe_propagated']} "
          f"(floor {rec['twe_floor']}, ratios {rec['twe_ratio_independent']} -> {rec['twe_ratio_propagated']}) "
          f"in {rec['seconds']}s")


if __name__ == "__main__":
    main()
