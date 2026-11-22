"""Acceptance test for tools/remaster/sidecars.py (override-pack sidecar format v1, docs/sidecar-format.md).

Written by Opus (Phase 4) as the spec for a delegated implementation. Do not edit.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from remaster import sidecars as sc


def frames_doc(**frames):
    return {"version": 1, "resource": "htright_vgs", "defaults": {"origin": [0, 0], "alpha": "native"},
            "frames": frames}


class FramesTest(unittest.TestCase):
    def test_valid(self):
        doc = frames_doc(**{"0": {"origin": [-3.5, -6], "alpha": "own"}, "12": {"graded": True, "pivot": [10, 40]}})
        self.assertEqual(sc.validate_frames(doc), [])

    def test_unknown_keys_are_ignored(self):
        doc = frames_doc(**{"0": {"origin": [1, 2], "_note": "x"}})
        doc["provenance"] = {"tool": "y"}
        self.assertEqual(sc.validate_frames(doc), [])

    def test_errors(self):
        bad = [
            {"resource": "a", "frames": {}},                                  # no version
            {"version": 2, "resource": "a", "frames": {}},                    # newer version
            {"version": 1, "resource": "a", "frames": {"x": {}}},             # key not an integer
            {"version": 1, "resource": "a", "frames": {"-1": {}}},            # negative index
            {"version": 1, "resource": "a", "frames": {"0": {"origin": [1]}}},
            {"version": 1, "resource": "a", "frames": {"0": {"origin": [65, 0]}}},   # engine cap 64
            {"version": 1, "resource": "a", "frames": {"0": {"alpha": "soft"}}},
            {"version": 1, "resource": "a", "frames": {"0": {"graded": 1}}},  # must be a bool
            {"version": 1, "resource": "a", "defaults": {"alpha": "x"}, "frames": {}},
            {"version": 1, "resource": "a", "frames": {"0": {"origin": [float("nan"), 0]}}},
        ]
        for doc in bad:
            with self.subTest(doc=doc):
                self.assertTrue(sc.validate_frames(doc), doc)

    def test_resolve_frame_merges_defaults(self):
        doc = {"version": 1, "resource": "a", "defaults": {"alpha": "own", "graded": True},
               "frames": {"3": {"origin": [-2, 1]}}}
        self.assertEqual(sc.resolve_frame(doc, 3), {"origin": (-2.0, 1.0), "alpha": "own", "graded": True,
                                                    "pivot": None})
        self.assertEqual(sc.resolve_frame(doc, 4), {"origin": (0.0, 0.0), "alpha": "own", "graded": True,
                                                    "pivot": None})
        self.assertIsNone(sc.resolve_frame({"version": 1, "resource": "a", "frames": {}}, 0, require_entry=True))

    def test_extent_cap(self):
        # native frame 20x40; asset at 2x of 340x120 -> 170x60 native px: width exceeds 20 + 128
        self.assertTrue(sc.check_extent((340, 120), 2, (20, 40)))
        self.assertEqual(sc.check_extent((296, 336), 2, (20, 40)), [])   # 148x168 = exactly native + 128
        self.assertTrue(sc.check_extent((298, 100), 2, (20, 40)))


class GradeTest(unittest.TestCase):
    IDENT = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]

    def test_valid_and_errors(self):
        good = {"version": 1, "scene": 7, "grades": {"*": {"matrix": self.IDENT},
                                                     "htright_vgs": {"matrix": self.IDENT, "strength": 0.5,
                                                                     "lut": "grade_ht.png"}}}
        self.assertEqual(sc.validate_grade(good), [])
        for grades in ({"*": {"matrix": [[1, 0, 0], [0, 1, 0], [0, 0, 1]]}},
                       {"*": {"matrix": self.IDENT, "strength": 1.5}},
                       {"*": {"lut": "../escape.png"}},
                       {"*": {}}):
            with self.subTest(grades=grades):
                self.assertTrue(sc.validate_grade({"version": 1, "scene": 7, "grades": grades}))

    def test_apply_matrix_and_strength(self):
        rgb = np.array([[[0.2, 0.4, 0.6], [1.0, 1.0, 1.0]]], dtype=np.float32)
        m = [[0.5, 0, 0, 0.1], [0, 1, 0, 0], [0, 0, 2, 0]]
        out = sc.apply_grade(rgb, {"matrix": m})
        np.testing.assert_allclose(out[0, 0], [0.2, 0.4, 1.0], atol=1e-6)   # 0.1+0.1, 0.4, clamp(1.2)
        np.testing.assert_allclose(out[0, 1], [0.6, 1.0, 1.0], atol=1e-6)
        half = sc.apply_grade(rgb, {"matrix": m, "strength": 0.5})
        np.testing.assert_allclose(half, (rgb + out) / 2, atol=1e-6)

    def test_identity_lut_is_identity(self):
        lut = sc.identity_lut()
        self.assertEqual(lut.size, (256, 16))
        self.assertEqual(lut.mode, "RGB")
        # spec layout: blue picks the 16-px tile (x // 16), red = x % 16, green = y
        self.assertEqual(lut.getpixel((16 * 3 + 5, 9)), (5 * 17, 9 * 17, 3 * 17))
        rng = np.random.default_rng(1)
        rgb = rng.random((5, 7, 3)).astype(np.float32)
        out = sc.apply_grade(rgb, {"lut": "x.png"}, lut_image=lut)
        np.testing.assert_allclose(out, rgb, atol=1e-5)

    def test_lut_after_matrix(self):
        # A LUT that inverts colours, applied after a matrix that halves red.
        lut = np.array(sc.identity_lut(), dtype=np.uint8)
        inv = Image.fromarray(255 - lut)
        rgb = np.array([[[0.8, 0.5, 0.25]]], dtype=np.float32)
        out = sc.apply_grade(rgb, {"matrix": [[0.5, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]], "lut": "i.png"},
                             lut_image=inv)
        np.testing.assert_allclose(out[0, 0], [0.6, 0.5, 0.75], atol=1e-5)


class GeometryTest(unittest.TestCase):
    def grid(self, w=64, h=48, step=16, f=lambda x, y: (x, y)):
        cols, rows = -(-w // step) + 1, -(-h // step) + 1
        pts = [list(f(c * step, r * step)) for r in range(rows) for c in range(cols)]
        return {"version": 1, "scene": 7, "room_size": [w, h],
                "warp": {"grid_step": step, "cols": cols, "rows": rows, "points": pts}}

    def test_identity_and_affine_are_valid(self):
        self.assertEqual(sc.validate_geometry(self.grid()), [])
        self.assertEqual(sc.validate_geometry(self.grid(f=lambda x, y: (1.2 * x + 3, 0.9 * y - 2))), [])

    def test_wrong_counts(self):
        doc = self.grid()
        doc["warp"]["cols"] += 1
        self.assertTrue(sc.validate_geometry(doc))
        doc = self.grid()
        doc["warp"]["points"].pop()
        self.assertTrue(sc.validate_geometry(doc))

    def test_fold_is_rejected(self):
        doc = self.grid()
        cols = doc["warp"]["cols"]
        doc["warp"]["points"][1 * cols + 1] = [40.0, 40.0]   # node (16,16) pushed past its neighbours
        errors = sc.validate_geometry(doc)
        self.assertTrue(any("fold" in e for e in errors), errors)

    def test_forward_and_inverse(self):
        doc = self.grid(f=lambda x, y: (1.25 * x + 4, 0.75 * y + 1))
        p = sc.warp_forward(doc, 10.0, 20.0)
        self.assertAlmostEqual(p[0], 16.5, places=5)
        self.assertAlmostEqual(p[1], 16.0, places=5)
        q = sc.warp_inverse(doc, *p)
        self.assertAlmostEqual(q[0], 10.0, places=3)
        self.assertAlmostEqual(q[1], 20.0, places=3)


class PackTest(unittest.TestCase):
    def test_validate_pack(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "sprites" / "a_vgs").mkdir(parents=True)
            (root / "sprites" / "b_vgs").mkdir(parents=True)
            (root / "scene_007").mkdir()
            (root / "sprites" / "a_vgs" / "frames.json").write_text(json.dumps(frames_doc()))
            (root / "sprites" / "b_vgs" / "frames.json").write_text("{not json")
            (root / "scene_007" / "grade.json").write_text(json.dumps(
                {"version": 1, "scene": 7, "grades": {"*": {"lut": "missing.png"}}}))
            report = sc.validate_pack(root)
            self.assertEqual(report["sprites/a_vgs/frames.json"], [])
            self.assertTrue(report["sprites/b_vgs/frames.json"])
            # a lut that does not exist next to grade.json is an error at pack level
            self.assertTrue(report["scene_007/grade.json"])
            self.assertEqual(sorted(report), ["scene_007/grade.json", "sprites/a_vgs/frames.json",
                                              "sprites/b_vgs/frames.json"])


if __name__ == "__main__":
    unittest.main()
