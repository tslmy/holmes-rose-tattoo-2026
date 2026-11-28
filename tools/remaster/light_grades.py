"""Per-room light grades for the photoreal heroes (companion to remaster.grades).

The palette-derived grades barely move the video-generated heroes, so in a night
street they stay studio-bright and look pasted on (docs/r2c-review.md). This
module measures each redrawn room's light where the figures stand (the lower
part of the background) and turns it into a gentle per-channel colour gain,
composed with the palette grade already in the room's grade.json:
    M[:, :3] = L[:, :3] @ P[:, :3];  M[:, 3] = L[:, :3] @ P[:, 3] + L[:, 3]
with matrix rows applied to sRGB values in 0..1 (offset in the same units).
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

_LUMINANCE = (0.2126, 0.7152, 0.0722)
_EPS = 1e-9
IDENTITY = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]]


def band_stats(path, band=(0.45, 0.95)) -> np.ndarray:
    """Mean sRGB 0..1 colour of the rows from int(h * band[0]) to
    int(h * band[1]), dropping pixels whose luminance (0.2126 R + 0.7152 G +
    0.0722 B) is below the 2nd or above the 98th percentile of the band,
    unless that would drop every pixel (then use all)."""
    a = np.array(Image.open(path).convert("RGB")).astype(np.float64) / 255.0
    h, w = a.shape[0], a.shape[1]
    rows = a[int(h * band[0]):int(h * band[1])]
    lum = rows[..., 0] * _LUMINANCE[0] + rows[..., 1] * _LUMINANCE[1] + rows[..., 2] * _LUMINANCE[2]
    lo, hi = np.percentile(lum, [2, 98])
    keep = (lum >= lo) & (lum <= hi)
    if keep.any():
        rows = rows[keep]
    return rows.reshape(-1, 3).mean(axis=0)


def light_matrix(stats, reference, strength: float = 0.6, lo: float = 0.45,
                 hi: float = 1.15) -> list[list[float]]:
    """Per-channel gain = clip((stats[c] / reference[c]) ** strength, lo, hi)
    (a zero reference guarded by a tiny epsilon), as a diag(gains) 3x4 matrix
    with a zero offset column, in plain Python floats."""
    stats = np.asarray(stats, dtype=np.float64)
    reference = np.asarray(reference, dtype=np.float64)
    gains = np.clip((stats / (reference + np.where(reference > 0, 0.0, _EPS))) ** strength, lo, hi)
    m = np.zeros((3, 4), dtype=np.float64)
    m[np.arange(3), np.arange(3)] = gains
    return m.tolist()


def compose(palette, light) -> list[list[float]]:
    """The affine map that applies `palette` first, then `light` (3x4 lists,
    rows on sRGB 0..1 with a 4th offset column), rounded to 6 places."""
    P = np.asarray(palette, dtype=np.float64)
    L = np.asarray(light, dtype=np.float64)
    M = np.empty((3, 4), dtype=np.float64)
    M[:, :3] = L[:, :3] @ P[:, :3]
    M[:, 3] = L[:, :3] @ P[:, 3] + L[:, 3]
    return np.round(M, 6).tolist()


def write_light_grades(pack, resources, strength: float = 0.6, lo: float = 0.45,
                       hi: float = 1.15, skip=()) -> dict:
    """Write a light grade for every pack/scene_NNN/background@2x.png (scene
    numbers in `skip` are left alone): the per-channel reference is the median
    of the band stats over all those scenes; each named resource gets its
    existing grade (or identity) composed with the scene's light_matrix and
    stored as {"matrix": composed, "strength": 1.0}, other entries untouched.
    Returns {"reference": [...], "strength": strength,
             "scenes": {N: {"stats": [...], "gains": [...]}}} with int keys."""
    pack = Path(pack)
    skip = set(skip)
    scene_dirs = sorted(
        d for d in pack.glob("scene_*/background@2x.png")
        if re.fullmatch(r"scene_(\d{3})", d.parent.name)
        and int(d.parent.name[6:]) not in skip)
    stats = {int(d.parent.name[6:]): band_stats(d) for d in scene_dirs}
    reference = np.median(np.stack(list(stats.values())), axis=0)

    report: dict = {"reference": [float(x) for x in reference], "strength": strength, "scenes": {}}
    for n, s in sorted(stats.items()):
        matrix = light_matrix(s, reference, strength, lo, hi)
        gains = [row[c] for c, row in enumerate(matrix)]
        report["scenes"][n] = {"stats": [float(x) for x in s], "gains": [float(x) for x in gains]}
        doc_path = pack / f"scene_{n:03d}" / "grade.json"
        if doc_path.is_file():
            doc = json.loads(doc_path.read_text(encoding="utf-8"))
        else:
            doc = {"version": 1, "scene": n, "grades": {}}
        grades = doc.get("grades")
        if not isinstance(grades, dict):
            grades = {}
        for res in resources:
            palette = grades.get(res, {}).get("matrix") or [row[:] for row in IDENTITY]
            grades[res] = {"matrix": compose(palette, matrix), "strength": 1.0}
        doc["version"] = 1
        doc["scene"] = n
        doc["grades"] = grades
        doc_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="remaster.light_grades",
        description="Write per-room light grades (a gentle per-channel gain "
                    "from each background's band) composed into the pack's "
                    "scene_NNN/grade.json files.")
    parser.add_argument("pack", help="the override pack directory")
    parser.add_argument("--resources", nargs="+", required=True, help="resource names, e.g. hero_vgs")
    parser.add_argument("--strength", type=float, default=0.6, help="exponent for the light gain (default 0.6)")
    parser.add_argument("--lo", type=float, default=0.45, help="lower gain cap (default 0.45)")
    parser.add_argument("--hi", type=float, default=1.15, help="upper gain cap (default 1.15)")
    parser.add_argument("--skip", type=int, nargs="*", default=[], help="scene numbers to skip")
    parser.add_argument("--report", type=Path, default=None, help="write the JSON report here (string scene keys)")
    args = parser.parse_args(argv)

    report = write_light_grades(args.pack, args.resources, args.strength, args.lo, args.hi,
                                skip=args.skip)
    if args.report is not None:
        doc = {"reference": report["reference"], "strength": report["strength"],
               "scenes": {str(n): v for n, v in report["scenes"].items()}}
        args.report.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    for n in sorted(report["scenes"]):
        gains = report["scenes"][n]["gains"]
        print(f"scene {n:03d} gains {gains[0]:.3f} {gains[1]:.3f} {gains[2]:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
