"""Per-room colour grades for redrawn walk sprites (Phase 3, LMY-62).

A redrawn walk sprite is one neutral-lit master, but the 1996 game recoloured
each walk sprite per room through the room's palette: the same palette indices,
a different RGB per room (a "palette projection"). The grade for a room is the
colour transform that takes the reference projection (the one the master was
drawn from) to that room's projection, fitted as a 3x4 affine matrix on sRGB
0..1 from the pairs (reference RGB of index i, room RGB of index i), weighted
by how many sprite pixels use index i.

Inputs: the palette extraction (<source>/<res>/variants/*/palettes/<md5>/ with
metadata.json, palette.bin (RT-PAL1) and frame_NNN.png), the reference frames
(<reference>/<res>/frame_NNN.png), and the override pack (where
<pack>/scene_NNN/grade.json is written).

Outputs: per scene, <pack>/scene_NNN/grade.json updated with
grades[res] = {"matrix": [[r,g,b,off] x 3], "strength": 1.0}, and a JSON
report of the fitted matrices and RMS errors.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

MAGIC = b"RT-PAL1\0"
_IDENTITY = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]])


def read_palette_bin(path) -> dict[int, tuple[int, int, int]]:
    """Decode an RT-PAL1 palette file: 8-byte magic, a 32-bit used-index set,
    then one RGB triple per used index in ascending index order."""
    data = Path(path).read_bytes()
    if not data.startswith(MAGIC):
        raise ValueError(f"not an RT-PAL1 file: {path}")
    if (len(data) - len(MAGIC) - 32) % 3 != 0:
        raise ValueError(f"invalid RT-PAL1 length: {len(data)} bytes")
    bits = data[len(MAGIC):len(MAGIC) + 32]
    body = data[len(MAGIC) + 32:]
    used = len(body) // 3
    colours: dict[int, tuple[int, int, int]] = {}
    offset = 0
    for index in range(256):
        if not (bits[index // 8] >> (index % 8)) & 1:
            continue
        colours[index] = tuple(body[offset:offset + 3])
        offset += 3
    return colours


def _frame_numbers(paths: list[Path]) -> dict[int, Path]:
    out: dict[int, Path] = {}
    for p in paths:
        m = re.fullmatch(r"frame_(\d{3})\.png", p.name)
        if m:
            out[int(m.group(1))] = p
    return out


def palette_groups(source, res) -> list[dict]:
    """One dict per palette directory under source/res/variants/*/palettes/*/
    that has both metadata.json and palette.bin, sorted by directory path."""
    groups: list[dict] = []
    base = Path(source) / res
    if not base.is_dir():
        return groups
    for d in sorted(base.glob("variants/*/palettes/*")):
        if not (d.is_dir() and (d / "metadata.json").is_file() and (d / "palette.bin").is_file()):
            continue
        with (d / "metadata.json").open(encoding="utf-8") as f:
            meta = json.load(f)
        groups.append({
            "md5": d.name,
            "scenes": sorted(meta.get("source_scenes", [])),
            "colours": read_palette_bin(d / "palette.bin"),
            "dir": str(d),
        })
    return groups


def _mean_abs_diff(a: np.ndarray, b: np.ndarray) -> float:
    """Mean absolute RGB difference over pixels opaque in both RGBA frames."""
    if a.shape[0:2] != b.shape[0:2]:
        raise ValueError("frame dimensions differ")
    mask = (a[..., 3] > 0) & (b[..., 3] > 0)
    if not mask.any():
        raise ValueError("no pixels opaque in both frames")
    diff = np.abs(a[..., 0:3].astype(np.int32) - b[..., 0:3].astype(np.int32))
    return float(diff[mask].mean())


def reference_group(groups: list[dict], ref_dir) -> dict:
    """The group whose frames are closest to the reference frames: for each
    group, the mean absolute RGB difference over the shared frame numbers
    (pixels opaque in both); the lowest mean wins."""
    ref = Path(ref_dir)
    ref_frames = _frame_numbers(list(ref.glob("frame_*.png")))
    if not ref_frames:
        raise ValueError(f"no reference frames in {ref}")
    best, best_mean = None, None
    for g in groups:
        g_frames = _frame_numbers(list(Path(g["dir"]).glob("frame_*.png")))
        shared = sorted(set(ref_frames) & set(g_frames))
        if not shared:
            continue
        means = [
            _mean_abs_diff(np.array(Image.open(ref_frames[n]).convert("RGBA")),
                           np.array(Image.open(g_frames[n]).convert("RGBA")))
            for n in shared
        ]
        mean = sum(means) / len(means)
        if best_mean is None or mean < best_mean:
            best, best_mean = g, mean
    if best is None:
        raise ValueError("no group shares a frame with the reference")
    return best


def index_weights(group: dict) -> dict[int, int]:
    """For every used index, how many opaque pixels of all frame_*.png in the
    group's directory have exactly that index's colour. When several indices
    share one colour, the count goes to the lowest such index. Indices never
    seen get 0."""
    colours = group["colours"]
    counts = {i: 0 for i in colours}
    by_colour: dict[tuple[int, int, int], int] = {}
    for i in sorted(colours):
        by_colour.setdefault(colours[i], i)
    for path in sorted(Path(group["dir"]).glob("frame_*.png")):
        img = np.array(Image.open(path).convert("RGBA"))
        if img.size == 0:
            continue
        mask = img[..., 3] > 0
        rgb = img[..., 0:3][mask]
        if rgb.size == 0:
            continue
        for colour, count in zip(*np.unique(rgb, axis=0, return_counts=True)):
            owner = by_colour.get(tuple(int(c) for c in colour))
            if owner is not None:
                counts[owner] += int(count)
    return counts


def fit_grade(src: list[tuple[int, int, int]], dst: list[tuple[int, int, int]],
              weights: list[float], ridge: float = 1e-5) -> tuple[list[list[float]], float]:
    """Weighted least-squares affine map dst ~ M x on sRGB 0..1 values (weights
    normalised to sum 1), with a ridge penalty pulling M towards the identity, so
    few or degenerate colour pairs cannot produce a wild matrix. Returns the
    3x4 matrix (rounded to 5 places) and the weighted RMS error in 0..255
    units (mapped values clamped to 0..1 first, rounded to 3 places)."""
    if not src or len(src) != len(dst) or len(src) != len(weights):
        raise ValueError("src, dst and weights must be non-empty and equal length")
    w = np.asarray(weights, dtype=np.float64)
    w = w / w.sum()
    X = np.array([[c / 255 for c in rgb] + [1.0] for rgb in src], dtype=np.float64)
    Y = np.array([[c / 255 for c in rgb] for rgb in dst], dtype=np.float64)
    A = X.T @ (w[:, None] * X) + ridge * np.eye(4)
    matrix = []
    for row in range(3):
        rhs = X.T @ (w * Y[:, row]) + ridge * _IDENTITY[row]
        matrix.append(np.linalg.solve(A, rhs))
    M = np.array(matrix, dtype=np.float64)
    predicted = np.clip(X @ M.T, 0.0, 1.0)
    wsum = float(w.sum())
    err = np.sum(w[:, None] * (predicted - Y) ** 2) / wsum
    return (np.round(M, 5).tolist(), round(float(255 * np.sqrt(err)), 3))


def _scene_dir_number(path: Path) -> int | None:
    m = re.fullmatch(r"scene_(\d{3})", path.name)
    return int(m.group(1)) if m else None


def write_grades(pack, source, reference, resources: list[str], *, max_rms: float = 10.0,
                 min_diag: float = 0.3) -> dict:
    """Fit a grade for every resource and write it into the pack's
    scene_NNN/grade.json files (existing entries are kept). Returns the
    per-resource report: reference md5, and per group its scenes, rms,
    matrix, whether it is the reference, and the scene numbers written."""
    pack, source, reference = Path(pack), Path(source), Path(reference)
    report: dict[str, dict] = {}
    for res in resources:
        groups = palette_groups(source, res)
        if not groups:
            continue
        ref = reference_group(groups, reference / res)
        w = index_weights(ref)
        ref_colours = ref["colours"]
        group_report = {"reference": ref["md5"], "groups": {}}
        for g in groups:
            is_ref = g["md5"] == ref["md5"]
            pairs = [i for i in sorted(g["colours"]) if i in ref_colours]
            src = [ref_colours[i] for i in pairs]
            dst = [g["colours"][i] for i in pairs]
            weights = [w.get(i, 0) if w.get(i, 0) > 0 else 1.0 for i in pairs]
            m, rms = fit_grade(src, dst, weights)
            written: list[int] = []
            # A projection that is not a colour shift of the reference (a fit that misses by more than
            # max_rms, or flips a channel) would wreck the master; leave those rooms ungraded.
            skipped = None
            if rms > max_rms or min(m[k][k] for k in range(3)) < min_diag:
                skipped = f"fit rejected: rms {rms} > {max_rms} or a diagonal < {min_diag}"
            if not is_ref and skipped is None:
                for scene in g["scenes"]:
                    d = pack / f"scene_{scene:03d}"
                    if not d.is_dir():
                        continue
                    doc_path = d / "grade.json"
                    doc = json.loads(doc_path.read_text(encoding="utf-8")) if doc_path.is_file() else {}
                    doc["version"] = 1
                    doc["scene"] = scene
                    grades = doc.get("grades")
                    if not isinstance(grades, dict):
                        grades = {}
                    grades[res] = {"matrix": m, "strength": 1.0}
                    doc["grades"] = grades
                    doc_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
                    written.append(scene)
            group_report["groups"][g["md5"]] = {
                "scenes": g["scenes"], "rms": rms, "matrix": m,
                "reference": is_ref, "written": written,
                **({"skipped": skipped} if skipped and not is_ref else {}),
            }
        report[res] = group_report
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="remaster.grades",
        description="Fit per-room colour grades for redrawn walk sprites and "
                    "write them into the pack's scene_NNN/grade.json files.")
    parser.add_argument("--pack", type=Path, required=True, help="the override pack directory")
    parser.add_argument("--source", type=Path, required=True, help="the palette extraction directory")
    parser.add_argument("--reference", type=Path, required=True, help="reference frames directory")
    parser.add_argument("--resources", nargs="+", required=True, help="resource names, e.g. hero_vgs")
    parser.add_argument("--report", type=Path, default=None, help="write the JSON report here")
    args = parser.parse_args(argv)

    report = write_grades(args.pack, args.source, args.reference, args.resources)
    if args.report is not None:
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for res, info in report.items():
        for md5, g in info["groups"].items():
            scenes = ",".join(str(s) for s in g["scenes"])
            note = f" SKIPPED ({g['skipped']})" if g.get("skipped") else ""
            print(f"{res} {md5} scenes={scenes or '-'} rms={g['rms']:.3f}{note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
