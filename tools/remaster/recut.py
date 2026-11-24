"""Re-cut a room object's alpha against the redraw (delegate task p2-recut, LMY-89).

Room objects (tables, sheets, furniture fronts) cover actors in the engine with their
frame's alpha. After a redraw the object has a new shape, but the frame kept the 1996
silhouette, so actors are cut where the redraw shows floor. `refine` refines the 1996
silhouette against the redraw (GrabCut, seeded so the result is reproducible); `guard`
rejects a re-cut that looks implausible; `own_frame` builds the own-alpha frame
(docs/sidecar-format.md: `alpha: own` + `origin`). All images are at 2x logic
resolution (scale 2), indexed [y, x].
"""
from __future__ import annotations

import cv2
import numpy as np


def refine(img: np.ndarray, prior: np.ndarray, pad: int, core: int = 16, seed: int = 0) -> np.ndarray:
    """GrabCut the redraw around the 1996 silhouette `prior` (bool, 2x, full room).

    `img` is HxWx3 uint8 RGB, `prior` HxW bool; returns the object's mask in the redraw
    as a bool array of `prior`'s shape. The search is limited to the prior's bounding box
    grown by `pad` px (2x) on every side (clamped). GrabCut init (cv2.GC_INIT_WITH_MASK):
    GC_BGD outside the prior dilated by `pad` (elliptical kernel), GC_PR_BGD in that
    dilated ring, GC_PR_FGD on the prior, GC_FGD on the prior eroded by `core` (elliptical
    kernel, border value 0). 4 iterations, seeded with cv2.setRNGSeed(seed). If the
    eroded core has fewer than 50 pixels the prior is returned unchanged (too thin to
    trust). The result is cleaned (open radius 2, close radius 3, both elliptical) and
    kept to the connected components that overlap the core. An empty prior returns a
    copy of itself.
    """
    if not prior.any():
        return prior.copy()
    h, w = prior.shape
    ys, xs = np.nonzero(prior)
    x0, x1 = max(0, xs.min() - pad), min(w, xs.max() + 1 + pad)
    y0, y1 = max(0, ys.min() - pad), min(h, ys.max() + 1 + pad)
    sub = prior[y0:y1, x0:x1].astype(np.uint8)
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    sure_fg = cv2.erode(sub, k(core), borderValue=0) > 0  # the core of the 1996 shape
    if sure_fg.sum() < 50:  # too thin for a core: keep the prior
        return prior.copy()
    near = cv2.dilate(sub, k(pad)) > 0
    mask = np.full(sub.shape, cv2.GC_BGD, np.uint8)
    mask[near] = cv2.GC_PR_BGD
    mask[sub > 0] = cv2.GC_PR_FGD
    mask[sure_fg] = cv2.GC_FGD
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    crop = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_RGB2BGR)
    cv2.setRNGSeed(seed)
    cv2.grabCut(crop, mask, None, bgd, fgd, 4, cv2.GC_INIT_WITH_MASK)
    fg = (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, k(2)) > 0
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_CLOSE, k(3)) > 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8))
    if n > 1:  # keep only components that overlap the core
        keep = {int(l) for l in np.unique(lab[sure_fg]) if l}
        fg = np.isin(lab, list(keep)) if keep else fg
    out = np.zeros_like(prior)
    out[y0:y1, x0:x1] = fg
    return out


def guard(prior: np.ndarray, new: np.ndarray, min_ratio: float = 0.6, max_ratio: float = 1.6,
          min_iou: float = 0.5) -> str | None:
    """Check a re-cut is plausible against the 1996 silhouette; None when it is.

    Reasons in order: "empty" (new has no pixel), "area x.xx" (new.sum() / prior.sum()
    outside [min_ratio, max_ratio]), "iou x.xx" (intersection over union below min_iou).
    """
    if not new.any():
        return "empty"
    ratio = new.sum() / prior.sum()
    if not min_ratio <= ratio <= max_ratio:
        return f"area {ratio:.2f}"
    iou = (new & prior).sum() / (new | prior).sum()
    if iou < min_iou:
        return f"iou {iou:.2f}"
    return None


def own_frame(img: np.ndarray, new: np.ndarray, x: int, y: int, scale: int = 2) -> tuple[np.ndarray, list[int]]:
    """The own-alpha frame for a refined mask: the crop, its RGBA, and the origin.

    `new` is the refined mask (bool, 2x, full room); x, y are the native frame's
    top-left in logic px. The crop is the mask's bounding box widened outwards to whole
    logic pixels (multiples of `scale`); the alpha is new as 0/255 Gaussian-blurred with
    sigma 0.8 px (cv2.GaussianBlur, kernel (0, 0)). Returns (rgba uint8, [ox, oy]) where
    the origin is the crop's top-left in logic px minus (x, y), as ints.
    """
    ys, xs = np.nonzero(new)
    x0 = (xs.min() // scale) * scale
    y0 = (ys.min() // scale) * scale
    x1 = -(-(xs.max() + 1) // scale) * scale
    y1 = -(-(ys.max() + 1) // scale) * scale
    alpha = cv2.GaussianBlur(new[y0:y1, x0:x1].astype(np.uint8) * 255, (0, 0), 0.8)
    rgba = np.dstack([img[y0:y1, x0:x1], alpha])
    origin = [int(x0 // scale - x), int(y0 // scale - y)]
    return rgba, origin
