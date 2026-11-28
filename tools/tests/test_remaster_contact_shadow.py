"""Acceptance test for remaster.contact_shadow (a soft contact shadow baked under the hero frames).

Why: the video-generated heroes stand on the redrawn floors without any shadow and look pasted on
(docs/r2c-review.md). The engine draws a sidecar sprite (frames.json, format v1, docs/sidecar-format.md) at its
own size from `origin` (native px relative to the native frame's top-left; mirrored on a flipped draw) and allows
the asset to be up to 128 native px larger than the native frame on each axis. So the shadow can live in the
frames: pad the canvas left, right and below, shift the origin left by the left padding, and draw a blurred dark
ellipse under the feet, behind the figure.

Pack layout: PACK/sprites/<resource>/frame_NNN@2x.png (RGBA, asset scale 2) and PACK/sprites/<resource>/frames.json
{"version": 1, "resource": name, "defaults": {"origin": [x, y], "alpha": "own", "graded": true}, "frames": {...}}
where "frames" may hold per-frame entries {"origin": [x, y], ...} keyed by the frame number as a string.
PACK/manifest.json is a JSON object.
"""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from remaster import contact_shadow as cs


def figure(w=40, h=100, legs=((12, 18), (22, 28)), foot_y=90) -> np.ndarray:
    """RGBA: a grey body above two legs ending at foot_y (inclusive), transparent elsewhere."""
    a = np.zeros((h, w, 4), np.uint8)
    a[10:60, 8:32] = (120, 120, 120, 255)
    for x0, x1 in legs:
        a[60:foot_y + 1, x0:x1] = (40, 40, 40, 255)
    return a


class ContactShadow(unittest.TestCase):
    def test_feet_finds_lowest_row_and_span(self):
        y, x0, x1 = cs.feet(figure())
        self.assertEqual(y, 90)
        self.assertEqual((x0, x1), (12, 27))  # inclusive span of opaque pixels in the bottom rows

    def test_feet_of_empty_frame_is_none(self):
        self.assertIsNone(cs.feet(np.zeros((10, 10, 4), np.uint8)))

    def test_add_shadow_pads_and_keeps_the_figure(self):
        src = figure()
        out = cs.add_shadow(src, pad=8, bottom=6)
        self.assertEqual(out.shape, (100 + 6, 40 + 16, 4))
        # the figure is unchanged at offset (8, 0)
        np.testing.assert_array_equal(out[0:100, 8:48][src[..., 3] == 255], src[src[..., 3] == 255])

    def test_shadow_is_dark_soft_and_under_the_feet(self):
        out = cs.add_shadow(figure(), pad=8, bottom=6, opacity=0.5)
        # just below the feet, between the legs' outer edges: a dark, semi-transparent shadow
        px = out[92, 8 + 20]
        self.assertTrue(0 < px[3] <= 0.5 * 255 + 1)
        self.assertLess(int(px[:3].max()), 40)
        # far from the feet (top corner of the padding): fully transparent
        self.assertEqual(out[0, 0, 3], 0)
        # the shadow is wider than it is tall and fades out sideways
        row = out[91, :, 3].astype(int)
        self.assertGreater(row[8 + 20], row[8 + 2])

    def test_empty_frame_is_only_padded(self):
        out = cs.add_shadow(np.zeros((10, 10, 4), np.uint8), pad=4, bottom=3)
        self.assertEqual(out.shape, (13, 18, 4))
        self.assertEqual(int(out[..., 3].max()), 0)

    def _pack(self, d: Path, entries=None) -> Path:
        pack = d / "pack"
        res = pack / "sprites" / "svgawalk_vgs"
        res.mkdir(parents=True)
        for i in range(2):
            Image.fromarray(figure()).save(res / f"frame_{i:03d}@2x.png")
        (res / "frames.json").write_text(json.dumps({
            "version": 1, "resource": "svgawalk_vgs",
            "defaults": {"origin": [0, 0], "alpha": "own", "graded": True},
            "frames": entries or {}}))
        (pack / "manifest.json").write_text("{}")
        return pack

    def test_apply_to_pack_pads_frames_and_shifts_origins(self):
        with tempfile.TemporaryDirectory() as d:
            pack = self._pack(Path(d), entries={"1": {"origin": [3, 2]}})
            report = cs.apply_to_pack(pack, ["svgawalk_vgs"], pad=8, bottom=6, scale=2)
            res = pack / "sprites" / "svgawalk_vgs"
            with Image.open(res / "frame_000@2x.png") as im:
                self.assertEqual(im.size, (56, 106))
                self.assertEqual(im.mode, "RGBA")
            side = json.loads((res / "frames.json").read_text())
            # left padding of 8 asset px = 4 native px at scale 2
            self.assertEqual(side["defaults"]["origin"], [-4, 0])
            self.assertEqual(side["frames"]["1"]["origin"], [-1, 2])
            # every padded frame needs its own entry, or the engine rejects the new size
            self.assertEqual(side["frames"]["0"]["origin"], [-4, 0])
            self.assertEqual(side["defaults"]["alpha"], "own")
            self.assertEqual(report["svgawalk_vgs"], 2)
            manifest = json.loads((pack / "manifest.json").read_text())
            self.assertEqual(manifest["contact_shadow"]["resources"], ["svgawalk_vgs"])

    def test_apply_twice_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            pack = self._pack(Path(d))
            cs.apply_to_pack(pack, ["svgawalk_vgs"])
            with self.assertRaises(ValueError):
                cs.apply_to_pack(pack, ["svgawalk_vgs"])

    def test_pad_must_be_even_at_scale_2(self):
        with tempfile.TemporaryDirectory() as d:
            pack = self._pack(Path(d))
            with self.assertRaises(ValueError):
                cs.apply_to_pack(pack, ["svgawalk_vgs"], pad=7, scale=2)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            pack = self._pack(Path(d))
            self.assertEqual(cs.main([str(pack), "--resources", "svgawalk_vgs", "--opacity", "0.4"]), 0)
            self.assertIn("contact_shadow", json.loads((pack / "manifest.json").read_text()))


if __name__ == "__main__":
    unittest.main()
