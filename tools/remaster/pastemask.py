"""Paste masks for protected objects (delegate task `p2-pastemask`, LMY-79).

Instead of pasting a protected object's whole bounding box back from the 1996 baseline,
paste only the object's actual shape: the pixels of the matching static plate layer(s),
dilated by a margin and clamped to the grown box. See the docstring of
`tools/tests/test_remaster_pastemask.py` for the full spec.

Arrays are indexed [y, x]; boxes are [x, y, w, h] in native pixels; sizes are (width, height).
"""

from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np


def layers_for_box(box: Sequence[int], plate_layers: Iterable[dict]) -> list[int]:
    """Sorted layer numbers whose rectangle exactly equals `box` (``[]`` when none does)."""
    return sorted(int(l["layer"]) for l in plate_layers
                  if (l["x"], l["y"], l["width"], l["height"]) == tuple(box))


def _grown_box(box: Sequence[int], size: tuple[int, int], margin: int) -> tuple[int, int, int, int]:
    """The box grown by `margin` px on every side, clamped to the image, as (gx0, gy0, gx1, gy1) exclusive ends."""
    width, height = size
    x, y, w, h = (int(v) for v in box)
    return (
        max(0, x - margin),
        max(0, y - margin),
        min(width, x + w + margin),
        min(height, y + h + margin),
    )


def _box_mask(size: tuple[int, int], box: Sequence[int], margin: int) -> np.ndarray:
    """uint8 (0/255) mask of the grown box, zeros elsewhere."""
    gx0, gy0, gx1, gy1 = _grown_box(box, size, margin)
    m = np.zeros(size[::-1], dtype=np.uint8)
    m[gy0:gy1, gx0:gx1] = 255
    return m


def _dilate_square(sel: np.ndarray, radius: int) -> np.ndarray:
    """Dilate a boolean mask by `radius` px with a square (2 * radius + 1) kernel, pure numpy."""
    out = sel
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dy == 0 and dx == 0:
                continue
            out = out | np.roll(np.roll(sel, dy, axis=0), dx, axis=1)
    return out


def region_mask(box: Sequence[int],
                size: tuple[int, int],
                layer_index: np.ndarray | None = None,
                layers: Iterable[int] = (),
                margin: int = 2) -> np.ndarray:
    """uint8 (0/255) (height, width) mask of the region to paste for `box`.

    Without `layer_index` or `layers`: the box grown by `margin` px on every side, clamped
    to the image. With them: the pixels of `layer_index` whose value is in `layers` and lie
    inside the grown box, dilated by `margin` px (square kernel) and kept inside the grown
    box. If no layer pixel is in the box, falls back to the grown box.
    """
    width, height = size
    if layer_index is None or not list(layers):
        return _box_mask(size, box, margin)

    gx0, gy0, gx1, gy1 = _grown_box(box, size, margin)

    sel = np.isin(layer_index, list(layers))
    box_sel = np.zeros_like(sel)
    box_sel[gy0:gy1, gx0:gx1] = sel[gy0:gy1, gx0:gx1]

    if not bool(box_sel.any()):
        return _box_mask(size, box, margin)

    dilated = _dilate_square(box_sel, margin)

    # Re-clamp: dilation shifts pixels from outside the box back in as well.
    out = np.zeros_like(dilated)
    out[gy0:gy1, gx0:gx1] = dilated[gy0:gy1, gx0:gx1]
    return (out * 255).astype(np.uint8)
