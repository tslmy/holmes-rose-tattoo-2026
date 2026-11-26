"""Matte for room 14's traction patient (scene 14 room 10, objects Whit14a and Whit14a2; LMY-105).

The redraw covers the whole 1996 box, with its own bed, chairs, curtain and wall; the room plate already holds
those. The redraw also moves the traction rails a few pixels, so a matte cut from the 1996 outline slices them.
This one takes the outline from the redraw: the 1996 non-plate pixels only seed and bound it.

  patient  GrabCut seeded by those pixels (his white clothes are a story clue and the sure foreground)
  rails    low-chroma, mid-to-dark pixels near the seed (grey metal; wood and linen are warmer or lighter)
  weights  pink pixels near the seed (blue not below green, unlike the chairs' wood)
  hair     neutral dark pixels beside the face

The model's flat grey backdrop and small specks are removed.
"""

from __future__ import annotations

import cv2
import numpy as np


def _disc(n: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))


def _components(mask: np.ndarray, min_area: int, must_touch: np.ndarray | None = None) -> np.ndarray:
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    ok = np.zeros(count, bool)
    ok[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    if must_touch is not None:
        touched = np.zeros(count, bool)
        touched[np.unique(labels[must_touch & mask])] = True
        ok &= touched
    return ok[labels]


def matte(frame2x: np.ndarray, native: np.ndarray, plate_under: np.ndarray) -> np.ndarray:
    """The 2x frame (RGBA) with alpha cut to the patient, rails and weights; RGB untouched."""
    from .stages import assemble

    rgb = np.ascontiguousarray(frame2x[..., :3])
    height, width = rgb.shape[:2]
    same, _, _ = assemble._frame_masks(native[..., :3], plate_under, native[..., 3], 8, 24)
    seed = assemble._open3((native[..., 3] > 0) & ~same)
    seed = cv2.resize(seed.astype(np.uint8), (width, height), interpolation=cv2.INTER_NEAREST) > 0
    near = cv2.dilate(seed.astype(np.uint8), _disc(41)) > 0

    values = rgb.astype(int)
    r, g, b = values[..., 0], values[..., 1], values[..., 2]
    chroma = values.max(-1) - values.min(-1)
    lum = values.mean(-1)
    white = (lum > 195) & (chroma < 14)

    mask = np.full((height, width), cv2.GC_BGD, np.uint8)
    mask[near] = cv2.GC_PR_BGD
    mask[seed] = cv2.GC_PR_FGD
    mask[cv2.erode((seed & white).astype(np.uint8), _disc(5)) > 0] = cv2.GC_FGD
    figure = np.zeros((height, width), bool)
    if (mask == cv2.GC_FGD).any():
        cv2.setRNGSeed(0)
        cv2.grabCut(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 8,
                    cv2.GC_INIT_WITH_MASK)
        figure = np.isin(mask, [cv2.GC_FGD, cv2.GC_PR_FGD])
    # rails are neutral or bluish grey (linen and wood are warmer); closing mends the lighter edge pixels
    metal = near & (chroma <= 22) & (r - b <= 8) & (lum > 35) & (lum < 165)
    metal = (cv2.morphologyEx(metal.astype(np.uint8), cv2.MORPH_CLOSE, _disc(3)) > 0) & (chroma <= 30) & (r - b <= 12)
    weight = near & (r - g > 30) & (r - b > 20) & (b > g - 8) & (lum > 55)
    outlines, _ = cv2.findContours(cv2.morphologyEx(weight.astype(np.uint8), cv2.MORPH_CLOSE, _disc(7)),
                                   cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    weight = cv2.drawContours(np.zeros((height, width), np.uint8), outlines, -1, 1, cv2.FILLED) > 0

    # the model's backdrop behind the bed: flat grey, sampled at the top right corner
    ref = np.median(rgb[4:60, width - 60:width - 4].reshape(-1, 3), axis=0)
    grey = lum.astype(np.float32)
    gradient = cv2.magnitude(cv2.Sobel(grey, cv2.CV_32F, 1, 0), cv2.Sobel(grey, cv2.CV_32F, 0, 1))
    flat = (np.abs(values - ref).max(-1) <= 22) & (chroma <= 14) & (gradient < 40)
    backdrop = _components(flat, 12)

    keep = (_components(figure & ~backdrop, 20, must_touch=white)   # drops the curtain edge
            | _components(metal & ~backdrop, 60)
            | _components(weight, 40))
    # his dark hair merges with the dark headboard: take neutral dark pixels beside the face, which is the
    # skin at the shoulder end (left) of his white clothes
    columns = np.flatnonzero((_components(figure & white, 200)).any(0))
    if columns.size:
        face = figure & (r - g > 15) & (lum > 90) & (lum < 215) & (chroma > 30)
        face[:, : max(columns[0] - 60, 0)] = False
        face[:, columns[0] + 20:] = False
        face = _components(face, 40)
        keep |= (cv2.dilate(face.astype(np.uint8), _disc(21)) > 0) & (lum < 75) & (chroma < 34)

    out = frame2x.copy()
    out[..., 3] = np.where(keep, frame2x[..., 3], 0).astype(np.uint8)
    return out
