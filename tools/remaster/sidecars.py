"""Reader and validator for the override-pack sidecar format (v1).

Reference implementation of docs/sidecar-format.md: `sprites/<resource>/frames.json`,
`scene_NNN/grade.json` and `scene_NNN/geometry.json`. Every validator returns a
list of human-readable error strings; an empty list means the document is valid.
The engine treats any error as "ignore this one sidecar", so messages should be
useful enough to fix the file, but the checks themselves must be strict.

Pure Python 3.11+ with numpy and Pillow; no other dependencies.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

# Engine-enforced caps (native pixels), see docs/sidecar-format.md section 1.
FORMAT_VERSION = 1
ORIGIN_CAP = 64
EXTENT_PAD = 128


# ---------------------------------------------------------------- helpers

def _is_number(v: Any) -> bool:
    """A finite real number: int or float, but never bool (bool is an int)."""
    return (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v))


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_pair(v: Any) -> bool:
    return isinstance(v, (list, tuple)) and len(v) == 2


def _check_origin(value: Any, where: str) -> list[str]:
    errors: list[str] = []
    if not _is_pair(value) or not all(_is_number(c) for c in value):
        errors.append(f"{where}: 'origin' must be a list of exactly 2 finite numbers")
    else:
        for i, c in enumerate(value):
            if not -ORIGIN_CAP <= c <= ORIGIN_CAP:
                errors.append(f"{where}: origin[{i}]={c!r} is outside the [-{ORIGIN_CAP}, {ORIGIN_CAP}] native px cap")
    return errors


def _check_entry(entry: Any, where: str) -> list[str]:
    """Validate one frame entry or the defaults object."""
    if not isinstance(entry, dict):
        return [f"{where}: entry must be a dict"]
    errors: list[str] = []
    if "origin" in entry:
        errors += _check_origin(entry["origin"], where)
    if "alpha" in entry and entry["alpha"] not in ("native", "own"):
        errors.append(f"{where}: 'alpha' must be \"native\" or \"own\" (got {entry['alpha']!r})")
    if "graded" in entry and not isinstance(entry["graded"], bool):
        errors.append(f"{where}: 'graded' must be a bool (got {entry['graded']!r})")
    if "pivot" in entry and (not _is_pair(entry["pivot"]) or not all(_is_number(c) for c in entry["pivot"])):
        errors.append(f"{where}: 'pivot' must be a list of exactly 2 finite numbers")
    return errors


def _check_version(doc: Any) -> list[str]:
    if not isinstance(doc, dict):
        return ["document must be a JSON object"]
    version = doc.get("version")
    if not _is_int(version) or not 1 <= version <= FORMAT_VERSION:
        return [f"'version' must be an int between 1 and {FORMAT_VERSION} (got {version!r})"]
    return []


# ---------------------------------------------------------------- frames.json

def validate_frames(doc: Any) -> list[str]:
    """Validate a `sprites/<resource>/frames.json` document."""
    if not isinstance(doc, dict):
        return ["document must be a JSON object"]
    errors = _check_version(doc)
    resource = doc.get("resource")
    if not isinstance(resource, str) or not resource:
        errors.append("'resource' must be a non-empty string")
    frames = doc.get("frames")
    if not isinstance(frames, dict):
        errors.append("'frames' must be a dict of frame index -> entry")
    else:
        for key, entry in frames.items():
            where = f"frames[{key!r}]"
            if not isinstance(key, str) or not key.isdigit() or int(key) < 0:
                errors.append(f"'frames' keys must be decimal strings of integers >= 0 (got {key!r})")
            if not isinstance(entry, dict):
                errors.append(f"{where}: entry must be a dict")
                continue
            errors += _check_entry(entry, where)
    if "defaults" in doc:
        if not isinstance(doc["defaults"], dict):
            errors.append("'defaults' must be a dict")
        else:
            errors += _check_entry(doc["defaults"], "defaults")
    return errors


_BUILTIN_DEFAULTS = {"origin": (0.0, 0.0), "alpha": "native", "graded": False, "pivot": None}


def resolve_frame(doc: dict, index: int, require_entry: bool = False) -> dict | None:
    """Merge built-in defaults <- doc["defaults"] <- doc["frames"][str(index)].

    Returns {"origin": (float, float), "alpha": str, "graded": bool,
    "pivot": (float, float) or None}; None when require_entry and no entry exists.
    """
    if not isinstance(doc, dict):
        return None
    frames = doc.get("frames")
    entry = frames.get(str(index)) if isinstance(frames, dict) else None
    if require_entry and entry is None:
        return None
    merged = dict(_BUILTIN_DEFAULTS)
    defaults = doc.get("defaults")
    if isinstance(defaults, dict):
        merged.update(defaults)
    if entry is not None and isinstance(entry, dict):
        merged.update(entry)

    origin = merged.get("origin", (0.0, 0.0))
    if _is_pair(origin) and all(_is_number(c) for c in origin):
        origin = (float(origin[0]), float(origin[1]))
    else:
        origin = (0.0, 0.0)
    pivot = merged.get("pivot")
    if _is_pair(pivot) and all(_is_number(c) for c in pivot):
        pivot = (float(pivot[0]), float(pivot[1]))
    else:
        pivot = None
    return {
        "origin": origin,
        "alpha": merged.get("alpha", "native"),
        "graded": bool(merged.get("graded", False)),
        "pivot": pivot,
    }


def check_extent(asset_size: Sequence[int], scale: int, native_size: Sequence[int]) -> list[str]:
    """Error when the override's extent (asset px / scale) exceeds native + EXTENT_PAD."""
    errors: list[str] = []
    if scale <= 0:
        return ["scale must be a positive integer"]
    asset_w, asset_h = asset_size
    native_w, native_h = native_size
    if asset_w / scale > native_w + EXTENT_PAD:
        errors.append(f"extent {asset_w / scale:g}px exceeds native width {native_w}px + {EXTENT_PAD}px pad")
    if asset_h / scale > native_h + EXTENT_PAD:
        errors.append(f"extent {asset_h / scale:g}px exceeds native height {native_h}px + {EXTENT_PAD}px pad")
    return errors


# ---------------------------------------------------------------- grade.json

def _check_lut_name(value: Any, where: str) -> list[str]:
    if not isinstance(value, str) or not value:
        return [f"{where}: 'lut' must be a non-empty string"]
    if "/" in value or "\\" in value or ".." in value or value.startswith(("/", "\\")) or value[:2] in (".\\", "./"):
        return [f"{where}: 'lut' must be a plain file name inside the scene directory (got {value!r})"]
    return []


def validate_grade(doc: Any) -> list[str]:
    """Validate a `scene_NNN/grade.json` document."""
    if not isinstance(doc, dict):
        return ["document must be a JSON object"]
    errors = _check_version(doc)
    if not _is_int(doc.get("scene")):
        errors.append("'scene' must be an int")
    grades = doc.get("grades")
    if not isinstance(grades, dict) or not grades:
        errors.append("'grades' must be a non-empty dict")
        return errors
    for key, entry in grades.items():
        where = f"grades[{key!r}]"
        if not isinstance(entry, dict):
            errors.append(f"{where}: entry must be a dict")
            continue
        if "matrix" not in entry and "lut" not in entry:
            errors.append(f"{where}: entry needs at least one of 'matrix' or 'lut'")
        if "matrix" in entry:
            matrix = entry["matrix"]
            if not (isinstance(matrix, list) and len(matrix) == 3
                    and all(isinstance(row, list) and len(row) == 4 and all(_is_number(v) for v in row)
                            for row in matrix)):
                errors.append(f"{where}: 'matrix' must be 3 lists of 4 finite numbers")
        if "strength" in entry:
            strength = entry["strength"]
            if not _is_number(strength) or not 0 <= strength <= 1:
                errors.append(f"{where}: 'strength' must be a number in [0, 1] (got {strength!r})")
        if "lut" in entry:
            errors += _check_lut_name(entry["lut"], where)
    return errors


def identity_lut() -> Image.Image:
    """The 256x16 RGB identity LUT in the spec layout.

    The pixel at (x, y) holds the output for input red index x % 16, green
    index y, blue index x // 16; the value for index i is i * 17.
    """
    red = (np.tile(np.arange(16, dtype=np.int32), 16) * 17) % 256
    green = np.arange(16, dtype=np.int32) * 17
    blue = (np.arange(256, dtype=np.int32) // 16) * 17
    data = np.empty((16, 256, 3), dtype=np.uint8)
    data[:, :, 0] = red[None, :]
    data[:, :, 1] = green[:, None]
    data[:, :, 2] = blue
    return Image.fromarray(data, "RGB")


def apply_grade(rgb: np.ndarray, entry: dict, lut_image: Image.Image | None = None) -> np.ndarray:
    """Apply a grade entry: matrix, then LUT, blended with the input by `strength`.

    `rgb` is (H, W, 3) float in 0..1; returns float32 of the same shape.
    """
    rgb = np.asarray(rgb, dtype=np.float64)
    out = rgb.copy()

    if "matrix" in entry and entry["matrix"] is not None:
        m = np.array(entry["matrix"], dtype=np.float64)
        # out_c = m[c][0]*R + m[c][1]*G + m[c][2]*B + m[c][3]
        out = rgb @ m[:, :3].T + m[:, 3]
        np.clip(out, 0.0, 1.0, out=out)

    if "lut" in entry:
        if lut_image is None:
            raise ValueError("entry has a 'lut' but no lut_image was given")
        lut = np.asarray(lut_image, dtype=np.float64) / 255.0
        # spec layout: pixel (x, y) -> red index x % 16, green index y, blue index x // 16.
        # Reshape to a [16][16][16] array indexed [r][g][b].
        tiles = np.stack([lut[:, b * 16:(b + 1) * 16, :] for b in range(16)], axis=2)
        table = np.transpose(tiles, (1, 0, 2, 3)).reshape(16, 16, 16, 3)
        scaled = np.clip(out, 0.0, 1.0) * 15.0
        i0 = np.floor(scaled).astype(np.int64)
        frac = scaled - i0
        i1 = np.minimum(i0 + 1, 15)
        r0, g0, b0 = i0[..., 0], i0[..., 1], i0[..., 2]
        r1, g1, b1 = i1[..., 0], i1[..., 1], i1[..., 2]
        fr, fg, fb = frac[..., 0], frac[..., 1], frac[..., 2]
        c000 = table[r0, g0, b0]
        c001 = table[r0, g0, b1]
        c010 = table[r0, g1, b0]
        c011 = table[r0, g1, b1]
        c100 = table[r1, g0, b0]
        c101 = table[r1, g0, b1]
        c110 = table[r1, g1, b0]
        c111 = table[r1, g1, b1]
        # Interpolate in B direction (b0 -> b1) using fb
        c00 = c000 * (1 - fb)[..., None] + c001 * fb[..., None]
        c01 = c010 * (1 - fb)[..., None] + c011 * fb[..., None]
        c10 = c100 * (1 - fb)[..., None] + c101 * fb[..., None]
        c11 = c110 * (1 - fb)[..., None] + c111 * fb[..., None]
        # Interpolate in G direction (g0 -> g1) using fg
        c0 = c00 * (1 - fg)[..., None] + c01 * fg[..., None]
        c1 = c10 * (1 - fg)[..., None] + c11 * fg[..., None]
        # Interpolate in R direction (r0 -> r1) using fr
        out = c0 * (1 - fr)[..., None] + c1 * fr[..., None]

    strength = entry.get("strength", 1.0)
    if not _is_number(strength):
        strength = 1.0
    return (rgb + strength * (out - rgb)).astype(np.float32)


# ---------------------------------------------------------------- geometry.json

def validate_geometry(doc: Any) -> list[str]:
    """Validate a `scene_NNN/geometry.json` document, including the no-fold check."""
    if not isinstance(doc, dict):
        return ["document must be a JSON object"]
    errors = _check_version(doc)
    if not _is_int(doc.get("scene")):
        errors.append("'scene' must be an int")
    size = doc.get("room_size")
    if not (_is_pair(size) and all(_is_int(v) and v > 0 for v in size)):
        errors.append("'room_size' must be [w, h] of positive ints")
        return errors
    w, h = size

    warp = doc.get("warp")
    if not isinstance(warp, dict):
        errors.append("'warp' must be a dict")
        return errors
    step = warp.get("grid_step")
    if not _is_int(step) or step <= 0:
        errors.append("'warp.grid_step' must be a positive int")
        return errors
    expect_cols, expect_rows = -(-w // step) + 1, -(-h // step) + 1
    cols, rows = warp.get("cols"), warp.get("rows")
    if not (_is_int(cols) and cols == expect_cols):
        errors.append(f"'warp.cols' must be ceil({w}/{step}) + 1 = {expect_cols} (got {cols!r})")
    if not (_is_int(rows) and rows == expect_rows):
        errors.append(f"'warp.rows' must be ceil({h}/{step}) + 1 = {expect_rows} (got {rows!r})")
    points = warp.get("points")
    if not (isinstance(points, list) and len(points) == expect_cols * expect_rows):
        errors.append(f"'warp.points' must be a list of exactly {expect_cols} * {expect_rows} entries")
        return errors
    for i, p in enumerate(points):
        if not (_is_pair(p) and all(_is_number(c) for c in p)):
            errors.append(f"warp.points[{i}] must be a [x, y] pair of finite numbers")
            return errors
    pts = np.array([[p[0], p[1]] for p in points], dtype=np.float64).reshape(expect_rows, expect_cols, 2)

    # Fold check: for each cell, the 2-D cross product of consecutive edges at all
    # four corners must be > 0 (y grows downwards, so the identity grid is positive).
    for r in range(expect_rows - 1):
        for c in range(expect_cols - 1):
            tl, tr = pts[r, c], pts[r, c + 1]
            br, bl = pts[r + 1, c + 1], pts[r + 1, c]
            corners = [tl, tr, br, bl]
            for i in range(4):
                a, b, d = corners[i], corners[(i + 1) % 4], corners[(i + 3) % 4]
                cross = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])
                if cross <= 0:
                    errors.append(f"warp cell ({c}, {r}): folded or degenerate cell "
                                  f"(cross product {cross:.4f} <= 0 at corner {i})")
                    break
    return errors


def _warp_points(doc: dict) -> tuple[int, int, int, np.ndarray] | None:
    warp = doc.get("warp")
    if not isinstance(warp, dict):
        return None
    step, cols, rows = warp.get("grid_step"), warp.get("cols"), warp.get("rows")
    points = warp.get("points")
    if not (_is_int(step) and step > 0 and _is_int(cols) and _is_int(rows)
            and isinstance(points, list) and len(points) == cols * rows
            and all(_is_pair(p) and all(_is_number(c) for c in p) for p in points)):
        return None
    pts = np.array([[float(p[0]), float(p[1])] for p in points], dtype=np.float64).reshape(rows, cols, 2)
    return step, cols, rows, pts


def _cell_points(pts: np.ndarray, r: int, c: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    tl = pts[r, c]
    tr = pts[r, c + 1]
    br = pts[r + 1, c + 1]
    bl = pts[r + 1, c]
    return tl, tr, br, bl


def warp_forward(doc: dict, x: float, y: float) -> tuple[float, float]:
    """Bilinear position of native point (x, y) in the redrawn picture."""
    step, cols, rows, pts = _warp_points(doc)
    if step is None:
        raise ValueError("document has no usable warp grid")
    # Clamp the cell index into the grid so points past the edge stay in range.
    cx = int(min(max(x / step, 0), cols - 2))
    cy = int(min(max(y / step, 0), rows - 2))
    u = min(max(x / step - cx, 0.0), 1.0)
    v = min(max(y / step - cy, 0.0), 1.0)
    tl, tr, br, bl = _cell_points(pts, cy, cx)
    top = tl * (1 - u) + tr * u
    bottom = bl * (1 - u) + br * u
    return (float(top[0] * (1 - v) + bottom[0] * v),
            float(top[1] * (1 - v) + bottom[1] * v))


def _cell_inverse(pts: np.ndarray, r: int, c: int, target: np.ndarray, tol: float):
    """Solve the bilinear map of cell (c, r) for `target` with Newton iterations.

    Returns (native_x, native_y, residual, in_cell) or None when it fails.
    """
    tl, tr, br, bl = _cell_points(pts, r, c)
    # Bilinear in local coordinates (u, v) in [0, 1]:
    #   p(u, v) = tl(1-u)(1-v) + tr u(1-v) + br uv + bl v(1-u)
    #   = tl + u (tr - tl) + v (bl - tl) + uv (tl - tr - bl + br)
    a = tr - tl
    b = bl - tl
    d = tl - tr - bl + br
    step = max(abs(tr[0] - tl[0]), abs(tl[0]), 1.0) * 0.1  # native-space step estimate
    step = max(step, 1.0)

    def residual(u: float, v: float) -> np.ndarray:
        return tl + u * a + v * b + u * v * d - target

    def jacobian(u: float, v: float) -> np.ndarray:
        # d/du = a + v d ; d/dv = b + u d
        return np.array([[a[0] + v * d[0], b[0] + u * d[0]],
                         [a[1] + v * d[1], b[1] + u * d[1]]])

    u, v = 0.5, 0.5
    best: tuple[float, float, float] | None = None
    for _ in range(20):
        f = residual(u, v)
        res = float(np.linalg.norm(f))
        if best is None or res < best[2]:
            best = (u, v, res)
        if res < tol:
            break
        j = jacobian(u, v)
        det = j[0, 0] * j[1, 1] - j[0, 1] * j[1, 0]
        if abs(det) < 1e-12:
            break
        du = -(f[0] * j[1, 1] - f[1] * j[0, 1]) / det
        dv = -(f[1] * j[0, 0] - f[0] * j[1, 0]) / det
        u += du
        v += dv
        if not (-1e-9 <= u <= 1 + 1e-9 and -1e-9 <= v <= 1 + 1e-9):
            u = min(max(u, -0.5), 1.5)
            v = min(max(v, -0.5), 1.5)
    if best is None:
        return None
    u, v, res = best
    if not (-1e-6 <= u <= 1 + 1e-6 and -1e-6 <= v <= 1 + 1e-6):
        return (float(u), float(v), res, False)
    return (float(u), float(v), res, True)


def warp_inverse(doc: dict, px: float, py: float, tol: float = 1e-4) -> tuple[float, float]:
    """The native point whose warp_forward is (px, py).

    Searches each cell for a bilinear inverse (Newton from the cell centre, up to
    20 steps); returns the first solution with local coordinates in [0, 1]
    (1e-6 slack), else the one with the smallest residual.
    """
    step, cols, rows, pts = _warp_points(doc)
    if step is None:
        raise ValueError("document has no usable warp grid")
    target = np.array([px, py])
    fallback: tuple[float, float, float] | None = None
    for r in range(rows - 1):
        for c in range(cols - 1):
            result = _cell_inverse(pts, r, c, target, tol)
            if result is None:
                continue
            u, v, res, in_cell = result
            if in_cell:
                return (c * step + u * step, r * step + v * step)
            if fallback is None or res < fallback[2]:
                fallback = (c * step + u * step, r * step + v * step, res)
    if fallback is not None:
        return (fallback[0], fallback[1])
    raise ValueError(f"no inverse found for ({px}, {py})")


# ---------------------------------------------------------------- pack level

def _read_json(path: Path) -> tuple[dict | None, str | None]:
    try:
        with path.open(encoding="utf-8") as fh:
            return json.load(fh), None
    except (OSError, ValueError) as exc:
        return None, f"cannot load JSON: {exc}"


def validate_pack(pack_dir: Path) -> dict[str, list[str]]:
    """Validate every sidecar in a pack directory.

    Returns {relative POSIX path: errors} for every `sprites/*/frames.json`,
    `scene_*/grade.json` and `scene_*/geometry.json` that exists.
    """
    pack_dir = Path(pack_dir)
    report: dict[str, list[str]] = {}

    def add(path: Path, errors: list[str]) -> None:
        report[path.relative_to(pack_dir).as_posix()] = errors

    for path in sorted(pack_dir.glob("sprites/*/frames.json")):
        doc, parse_error = _read_json(path)
        if parse_error is not None:
            add(path, [parse_error])
        else:
            add(path, validate_frames(doc))

    for path in sorted(pack_dir.glob("scene_*/grade.json")):
        doc, parse_error = _read_json(path)
        if parse_error is not None:
            add(path, [parse_error])
            continue
        errors = validate_grade(doc)
        if isinstance(doc, dict) and isinstance(doc.get("grades"), dict):
            for entry in doc["grades"].values():
                if isinstance(entry, dict) and isinstance(entry.get("lut"), str):
                    if not (path.parent / entry["lut"]).is_file():
                        errors.append(f"lut file {entry['lut']!r} does not exist next to grade.json")
        add(path, errors)

    for path in sorted(pack_dir.glob("scene_*/geometry.json")):
        doc, parse_error = _read_json(path)
        if parse_error is not None:
            add(path, [parse_error])
        else:
            add(path, validate_geometry(doc))

    return report


# ---------------------------------------------------------------- CLI

def main(argv: Sequence[str] | None = None) -> int:
    import sys

    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("usage: python -m remaster.sidecars <pack_dir>", file=sys.stderr)
        return 2
    report = validate_pack(Path(args[0]))
    for path, errors in sorted(report.items()):
        for error in errors:
            print(f"{path}: {error}")
    return 1 if any(report.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
