"""Deterministic post-locks that pull remastered frames back towards the 1996 art and steady them in time.

- ``palette_lock``: per 1996 part (colour cluster: coat, scarf, skin, hat...), move the remaster's Lab mean in
  each frame to the 1996 part's mean in that frame, keeping the remaster's texture (its deviations from its own
  mean, with a clipped lightness gain). Weights are soft (blurred part masks), so there are no seams. Because
  every asset of one character is pulled to the same 1996 costume colours, this also aligns colours across
  assets, and because the target follows the 1996 frame, part colours cannot flash between frames.
- ``detail_pin``: replace each frame's high-pass detail by a flow-aligned, confidence-weighted average of the
  detail of its neighbours (loop-aware), rescaled to the frame's own detail energy. Low frequencies (shape,
  shading) stay the frame's own; fine texture (weave, stripes, folds) stops crawling.

Both work on an ``Asset`` and return new RGB frames (alpha unchanged).
"""
from __future__ import annotations

import numpy as np

from .assets import Asset, to_lab


def _lab2rgb(lab: np.ndarray) -> np.ndarray:
    import cv2
    return (cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2RGB) * 255).clip(0, 255).round().astype(np.uint8)


def _filled_labels(lab_i: np.ndarray) -> np.ndarray:
    """Give pixels outside the 1996 silhouette the label of the nearest labelled pixel."""
    import cv2
    inside = lab_i >= 0
    if inside.all() or not inside.any():
        return np.where(inside, lab_i, 0)
    _, idx = cv2.distanceTransformWithLabels((~inside).astype(np.uint8), cv2.DIST_L2, 5,
                                             labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(inside)
    lut = np.zeros(idx.max() + 1, np.int32)
    lut[idx[ys, xs]] = lab_i[ys, xs]
    return lut[idx]


def palette_lock(asset: Asset, strength: float = 1.0, soft_px: float = 4.0, min_px: int = 150,
                 l_gain: tuple[float, float] = (0.8, 1.25)) -> list[np.ndarray]:
    import cv2
    K = len(asset.parts)
    # asset-level transform per part (fallback when a part is small in one frame)
    pool_n = {k: [] for k in range(K)}
    pool_o = {k: [] for k in range(K)}
    for f, lab_i in zip(asset.frames, asset.labels):
        ln, lo = to_lab(f.new), to_lab(f.old_raw)
        for k in range(K):
            m = (lab_i == k) & (f.new_a > 0.5)
            if m.any():
                pool_n[k].append(ln[m])
                pool_o[k].append(lo[m])
    stats = {}
    for k in range(K):
        if pool_n[k]:
            pn, po = np.concatenate(pool_n[k]), np.concatenate(pool_o[k])
            g = float(np.clip(po[:, 0].std() / max(pn[:, 0].std(), 1e-3), *l_gain)) if len(pn) > 50 else 1.0
            stats[k] = (pn.mean(0), po.mean(0), g)
    out = []
    for f, lab_i in zip(asset.frames, asset.labels):
        ln, lo = to_lab(f.new), to_lab(f.old_raw)
        full = _filled_labels(lab_i)
        res = np.zeros_like(ln)
        wsum = np.zeros(ln.shape[:2], np.float32)
        for k, (mu_n_a, mu_o_a, g) in stats.items():
            m = (lab_i == k) & (f.new_a > 0.5)
            n = int(m.sum())
            t = min(1.0, n / min_px)  # trust the per-frame means when the part is big enough
            mu_n = t * (ln[m].mean(0) if n else mu_n_a) + (1 - t) * mu_n_a
            mu_o = t * (lo[m].mean(0) if n else mu_o_a) + (1 - t) * mu_o_a
            w = cv2.GaussianBlur((full == k).astype(np.float32), (0, 0), soft_px)
            mapped = ln.copy()
            mapped[..., 0] = (ln[..., 0] - mu_n[0]) * g + mu_o[0]
            mapped[..., 1:] = ln[..., 1:] - mu_n[1:] + mu_o[1:]
            res += w[..., None] * mapped
            wsum += w
        locked = np.where(wsum[..., None] > 1e-3, res / np.maximum(wsum, 1e-3)[..., None], ln)
        locked[..., 0] = locked[..., 0].clip(0, 100)
        lab = strength * locked + (1 - strength) * ln
        out.append(_lab2rgb(lab))
    return out


def detail_pin(frames: list[np.ndarray], alphas: list[np.ndarray], loop: bool, radius: int = 2,
               sigma: float = 2.0, fb_px: float = 1.5, tau: float = 1.2) -> list[np.ndarray]:
    import cv2
    n = len(frames)
    if n < 3:
        return [f.copy() for f in frames]
    f32 = [f.astype(np.float32) for f in frames]
    low = [cv2.GaussianBlur(f, (0, 0), sigma) for f in f32]
    hf = [f - lo for f, lo in zip(f32, low)]
    grey = [cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (0, 0), 1.0) for f in frames]
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    h, w = grey[0].shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    out = []
    for t in range(n):
        acc = hf[t].copy()
        wacc = np.ones((h, w), np.float32)
        for d in range(1, radius + 1):
            for s in (t - d, t + d):
                if not loop and (s < 0 or s >= n):
                    continue
                s %= n
                b = dis.calc(grey[t], grey[s], None)      # t -> s: where pixel of t is in s
                fwd = dis.calc(grey[s], grey[t], None)
                mx, my = gx + b[..., 0], gy + b[..., 1]
                fx = cv2.remap(fwd[..., 0], mx, my, cv2.INTER_LINEAR)
                fy = cv2.remap(fwd[..., 1], mx, my, cv2.INTER_LINEAR)
                fb = np.abs(b[..., 0] + fx) + np.abs(b[..., 1] + fy)
                warped_low = cv2.remap(low[s], mx, my, cv2.INTER_LINEAR)
                photo = np.abs(warped_low - low[t]).mean(-1)
                a_s = cv2.remap(alphas[s].astype(np.float32), mx, my, cv2.INTER_LINEAR)
                wt = np.exp(-0.5 * (d / tau) ** 2) * (fb < fb_px) * np.exp(-photo / 8.0) * (a_s > 0.5)
                acc += wt[..., None] * cv2.remap(hf[s], mx, my, cv2.INTER_LINEAR)
                wacc += wt
        avg = acc / wacc[..., None]
        m = alphas[t] > 0.5
        e_own = float(np.abs(hf[t][m]).mean()) if m.any() else 1.0
        e_avg = float(np.abs(avg[m]).mean()) if m.any() else 1.0
        gain = float(np.clip(e_own / max(e_avg, 1e-3), 1.0, 1.6))
        out.append((low[t] + gain * avg).clip(0, 255).round().astype(np.uint8))
    return out
