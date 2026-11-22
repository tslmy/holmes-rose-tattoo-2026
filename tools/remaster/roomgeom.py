"""Engine geometry sidecar for a room warp (delegate task `p2-roomgeom`).

The geometry stage fits a GridWarp (tools/remaster/warp.py): forward(p) =
(p + d(p)) * scale, with d a displacement in original px on a coarse control
grid. The redraw now ships in picture space at exactly 2x the room, so the
engine maps logic to picture through scene_NNN/geometry.json. In the picture's
native px (the 2x background divided by 2), logic point p lands at p + d(p),
whatever the warp's nominal scale was: this module emits that grid, per
docs/sidecar-format.md section 4, and resizes the redraw for the pack.

Pure Python 3.11+ with numpy and Pillow.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

from .warp import GridWarp


def geometry_sidecar(warp: GridWarp, scene: int, grid_step: int = 16) -> dict:
    """The scene_NNN/geometry.json document for `warp`, validated by sidecars.validate_geometry.

    {"version": 1, "scene": scene, "room_size": [w, h],
     "warp": {"grid_step": grid_step, "cols": cols, "rows": rows, "points": [[x, y], ...]},
     "max_stretch": ...}
    where cols = ceil(w / grid_step) + 1, rows = ceil(h / grid_step) + 1 and
    points[r * cols + c] is warp.to_original_units at native point (c * grid_step,
    r * grid_step), each coordinate rounded to 3 decimals.
    """
    cols = -(-warp.width // grid_step) + 1
    rows = -(-warp.height // grid_step) + 1
    c = np.arange(cols, dtype=float) * grid_step
    r = np.arange(rows, dtype=float) * grid_step
    gx, gy = np.meshgrid(c, r)
    pts = np.stack([gx.ravel(), gy.ravel()], axis=1)
    out = warp.to_original_units(pts).reshape(rows, cols, 2)
    points = [[round(float(out[r_][c_, 0]), 3), round(float(out[r_][c_, 1]), 3)]
              for r_ in range(rows) for c_ in range(cols)]
    return {
        "version": 1,
        "scene": int(scene),
        "room_size": [int(warp.width), int(warp.height)],
        "warp": {"grid_step": int(grid_step), "cols": int(cols), "rows": int(rows), "points": points},
        "max_stretch": round(float(warp.jacobian_stats()["max_stretch"]), 3),
    }


def picture_for_pack(picture: Image.Image, warp: GridWarp) -> Image.Image:
    """The redraw (any size) resized with LANCZOS to (2 * warp.width, 2 * warp.height), RGB."""
    return picture.convert("RGB").resize((2 * warp.width, 2 * warp.height), Image.LANCZOS)
