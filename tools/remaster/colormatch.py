"""Colour agreement between a redrawn figure and its cast sheet.

Used to pick a cycle's first frame among a few seeds: the frame whose saturated colours (a striped scarf,
a waistcoat) best match the cast sheet's. Unsaturated pixels (grey coat, black suit, skin in soft light)
are ignored, so the score is about the colours that drift, not the figure's size or pose.
"""

from __future__ import annotations

import numpy as np

GREY = (128, 128, 128)


def hs_hist(rgb: np.ndarray, mask: np.ndarray, *, min_sat: float = 0.3, min_val: float = 0.15,
            bins: tuple[int, int] = (18, 4)) -> np.ndarray:
    """Hue x saturation histogram of the saturated pixels inside `mask`, as a share of all mask pixels."""
    import cv2

    hsv = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s, v = hsv[..., 0] / 180.0, hsv[..., 1] / 255.0, hsv[..., 2] / 255.0
    m = mask.astype(bool)
    total = max(int(m.sum()), 1)
    sel = m & (s >= min_sat) & (v >= min_val)
    hist, _, _ = np.histogram2d(h[sel], s[sel], bins=bins, range=[[0, 1], [min_sat, 1]])
    return hist / total


def figure_mask(rgb: np.ndarray, tol: int = 40) -> np.ndarray:
    """Pixels that differ from the grey studio background (for the cast sheet, which has no alpha)."""
    return np.abs(rgb.astype(np.int16) - np.array(GREY, np.int16)).max(axis=2) > tol


def cast_agreement(redraw: np.ndarray, alpha: np.ndarray, cast: np.ndarray, *, min_share: float = 0.002) -> float:
    """How many of the cast sheet's saturated colours the redraw also has, 0..1: the mean over the cast's
    hue x saturation bins (those holding at least `min_share` of its figure) of min(redraw share / cast
    share, 1). Every colour counts the same, so thin blue scarf stripes weigh as much as a brown suit.
    A view where the colour is truly hidden (Watson from behind) scores low too, so compare seeds of the
    same frame, not frames with each other."""
    a = hs_hist(redraw, alpha > 0.5)
    b = hs_hist(cast, figure_mask(cast))
    keep = b > min_share
    if not keep.any():
        return 1.0
    return round(float(np.mean(np.minimum(a[keep] / b[keep], 1.0))), 4)
