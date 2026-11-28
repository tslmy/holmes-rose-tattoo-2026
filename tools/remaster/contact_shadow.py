"""Bake a soft contact shadow under hero frames (delegate task `contact-shadow`).

Why: the video-generated heroes stand on the redrawn floors with no shadow and look
pasted on (docs/r2c-review.md). The engine draws each sidecar sprite
(`sprites/<resource>/frames.json`, format v1, docs/sidecar-format.md) at its own size
from `origin`, so the shadow can live in the frames themselves: pad the canvas left,
right and below, shift every `origin`'s x by the left padding (in native px), and draw
a blurred dark ellipse under the feet, behind the figure. See the docstring of
`tools/tests/test_remaster_contact_shadow.py` for the full spec.

Pure Python 3.11+ with numpy and Pillow. scipy is not available, so the Gaussian blur
is a separable 1-D convolution written with numpy.

Arrays are indexed [y, x, c]; the RGBA channel order is (R, G, B, A).
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image


def _gaussian_blur(image: np.ndarray, sigma: float) -> np.ndarray:
    """Separable 1-D Gaussian blur of a 2-D array with standard deviation `sigma` (numpy only)."""
    if sigma <= 0:
        return image

    # Kernel radius covers 4 sigma of the distribution; the tail beyond that is negligible.
    radius = max(1, int(np.ceil(4.0 * sigma)))
    x = np.arange(-radius, radius + 1, dtype=np.float64)
    kernel = np.exp(-(x * x) / (2.0 * sigma * sigma))
    kernel /= kernel.sum()

    def conv_axis(arr: np.ndarray, axis: int) -> np.ndarray:
        # Zero padding, not np.roll: a wrap-around would carry the shadow from the bottom rows to the top.
        n = arr.shape[axis]
        widths = [(0, 0)] * arr.ndim
        widths[axis] = (radius, radius)
        padded = np.pad(arr, widths)
        out = np.zeros_like(arr, dtype=np.float64)
        for i, w in enumerate(kernel):
            out += w * np.take(padded, np.arange(i, i + n), axis=axis)
        return out

    return conv_axis(conv_axis(image, axis=0), axis=1)


def feet(rgba: np.ndarray) -> tuple[int, int, int] | None:
    """Locate the feet of a figure in an RGBA array.

    Returns (y, x0, x1) where y is the lowest row with an opaque pixel (alpha > 128) and
    x0, x1 are the first and last column with an opaque pixel over the bottom band of rows
    (k = max(2, round(0.08 * figure height)) above the feet row, inclusive). Returns None
    when no pixel is opaque.
    """
    alpha = np.asarray(rgba)[..., 3]
    opaque = alpha > 128
    if not opaque.any():
        return None

    rows = np.flatnonzero(opaque.any(axis=1))
    y = int(rows[-1])
    top = int(rows[0])

    k = max(2, round(0.08 * (y - top + 1)))
    band = opaque[max(0, y - k):y + 1]
    cols = np.flatnonzero(band.any(axis=0))
    return y, int(cols[0]), int(cols[-1])


def add_shadow(rgba: np.ndarray,
               pad: int = 16,
               bottom: int = 12,
               opacity: float = 0.45,
               width: float = 1.15,
               height: float = 0.22) -> np.ndarray:
    """Return a new uint8 RGBA array of shape (h + bottom, w + 2 * pad, 4).

    The source is placed at (row 0, column pad). Under the figure's feet a black,
    Gaussian-blurred elliptical shadow is composited behind it with standard straight
    alpha "over"; frames without opaque pixels are only padded.
    """
    rgba = np.asarray(rgba)
    h, w = rgba.shape[:2]

    canvas = np.zeros((h + bottom, w + 2 * pad, 4), dtype=np.uint8)
    canvas[0:h, pad:pad + w] = rgba

    found = feet(rgba)
    if found is None:
        return canvas

    y, x0, x1 = found

    cx = pad + (x0 + x1) / 2
    cy = y + 1
    rx = max(3, width * (x1 - x0 + 1) / 2)
    ry = max(2, height * rx)
    sigma = max(1, 0.5 * ry)

    ys = (np.arange(h + bottom, dtype=np.float64) - cy) / ry
    xs = (np.arange(w + 2 * pad, dtype=np.float64) - cx) / rx
    ellipse = np.clip(1.0 - (xs * xs)[None, :] - (ys * ys)[:, None], 0.0, 1.0)
    mask = _gaussian_blur(ellipse, sigma)
    mask = mask / np.max(mask) * opacity

    # Composite figure OVER shadow (shadow is black): where the figure is opaque the
    # figure wins untouched; where it is transparent the shadow shows through.
    out = canvas.astype(np.float64)
    fa = out[..., 3] / 255.0
    sa = mask
    out_a = fa + sa * (1.0 - fa)
    out[..., 3] = out_a * 255.0
    ratio = np.divide(fa, out_a, out=np.zeros_like(fa), where=out_a > 0)
    out[..., :3] = out[..., :3] * ratio[..., None]
    return np.clip(out, 0.0, 255.0).astype(np.uint8)


def apply_to_pack(pack: Path,
                  resources: Sequence[str],
                  pad: int = 16,
                  bottom: int = 12,
                  opacity: float = 0.45,
                  scale: int = 2) -> dict[str, int]:
    """Bake the contact shadow into every `frame_*@2x.png` of each resource.

    Replaces each frame with the padded, shadowed RGBA PNG and subtracts pad / scale
    (an int) from the x of every existing `origin` in frames.json. Records the change in
    manifest.json["contact_shadow"] and returns {resource: frames changed}.

    Raises ValueError when pad is not a multiple of scale, or when the pack was already
    shadowed (manifest.json has a "contact_shadow" key).
    """
    pack = Path(pack)
    if pad % scale != 0:
        raise ValueError(f"pad {pad} must be a multiple of scale {scale}")

    manifest_path = pack / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    if "contact_shadow" in manifest:
        raise ValueError("pack already has a contact_shadow entry")

    shift = pad // scale
    report: dict[str, int] = {}
    for resource in resources:
        res_dir = pack / "sprites" / resource

        frames = sorted(res_dir.glob("frame_*@2x.png"))
        for frame in frames:
            rgba = np.array(Image.open(frame).convert("RGBA"))
            Image.fromarray(add_shadow(rgba, pad=pad, bottom=bottom, opacity=opacity), "RGBA").save(frame)
        report[resource] = len(frames)

        frames_json = res_dir / "frames.json"
        sidecar = json.loads(frames_json.read_text(encoding="utf-8"))
        defaults = sidecar.get("defaults")
        if isinstance(defaults, dict) and "origin" in defaults:
            defaults["origin"] = [defaults["origin"][0] - shift, defaults["origin"][1]]
        entries = sidecar.setdefault("frames", {})
        for entry in entries.values():
            if isinstance(entry, dict) and "origin" in entry:
                entry["origin"] = [entry["origin"][0] - shift, entry["origin"][1]]
        # The engine accepts a frame of another size only when frames.json has an entry for it (defaults alone
        # are not enough; docs/sidecar-format.md), so every padded frame gets one.
        base_origin = (defaults or {}).get("origin", [-shift, 0])
        for frame in frames:
            key = str(int(frame.name[len("frame_"):].split("@")[0]))
            entry = entries.setdefault(key, {})
            if "origin" not in entry:
                entry["origin"] = list(base_origin)
        frames_json.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")

    manifest["contact_shadow"] = {
        "resources": list(resources),
        "pad": pad,
        "bottom": bottom,
        "opacity": opacity,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bake a soft contact shadow under hero frames.")
    parser.add_argument("pack", help="pack directory (containing manifest.json and sprites/)")
    parser.add_argument("--resources", nargs="+", required=True, help="sprite resources to shadow")
    parser.add_argument("--pad", type=int, default=16, help="left/right padding in asset px (default 16)")
    parser.add_argument("--bottom", type=int, default=12, help="bottom padding in asset px (default 12)")
    parser.add_argument("--opacity", type=float, default=0.45, help="peak shadow opacity (default 0.45)")
    parser.add_argument("--scale", type=int, default=2, help="asset scale (default 2)")
    args = parser.parse_args(argv)

    report = apply_to_pack(Path(args.pack), args.resources,
                           pad=args.pad, bottom=args.bottom,
                           opacity=args.opacity, scale=args.scale)
    for resource in args.resources:
        print(f"{resource}: {report[resource]} frame(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
