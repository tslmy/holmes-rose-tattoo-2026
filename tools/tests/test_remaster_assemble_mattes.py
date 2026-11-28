"""Acceptance test for the matte path in remaster.stages.assemble (work/mattes/README.md, "What assemble would need").

The segmentation batch (SAM 2.1 + ViTMatte on the gaming PC) wrote soft mattes:
- cAnims: work/mattes/scene_NNN/canim_NNN/frame_iii@2x.png, mode "L", the pack frame's 2x size and orientation
  (unmirrored, like assemble's own output). 255 = figure, 0 = room.
- room objects: work/mattes/scene_NNN/room_NNN/frame_000@2x.png (RGBA; only its alpha is the matte) plus a
  frames.json whose frames["0"]["origin"] (logic px, relative to the native frame's top-left) places it.
[assemble] mattes = "work/mattes" turns the path on; without it (or without a matte file) assemble is unchanged.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster.stages import assemble  # noqa: E402


def cfg_with(root: Path, assemble_section: dict):
    return SimpleNamespace(root=root, section=lambda name: assemble_section if name == "assemble" else {})


class MatteCompose(unittest.TestCase):
    def test_full_and_empty_matte(self):
        old = np.full((2, 2, 3), 200, np.uint8)
        plate = np.full((2, 2, 3), 50, np.uint8)
        R = np.full((2, 2, 3), 10, np.uint8)
        np.testing.assert_array_equal(assemble.matte_compose(old, plate, R, np.ones((2, 2))), old)
        np.testing.assert_array_equal(assemble.matte_compose(old, plate, R, np.zeros((2, 2))), R)

    def test_soft_edge_takes_the_1996_room_out(self):
        # an edge pixel that is 50% figure (colour 200) over the 1996 room (colour 50): old = 125
        old = np.full((1, 1, 3), 125, np.uint8)
        plate = np.full((1, 1, 3), 50, np.uint8)
        R = np.full((1, 1, 3), 0, np.uint8)
        a = np.full((1, 1), 0.5)
        out = assemble.matte_compose(old, plate, R, a)
        # k = clip(a, 0.35, 1) = 0.5; fg = (125 - 0.5 * 50) / 0.5 = 200; out = 200 * 0.5 + 0 * 0.5 = 100
        np.testing.assert_allclose(out, 100, atol=1)
        self.assertEqual(out.dtype, np.uint8)

    def test_k_is_clipped_low(self):
        old = np.full((1, 1, 3), 60, np.uint8)
        plate = np.full((1, 1, 3), 50, np.uint8)
        R = np.full((1, 1, 3), 0, np.uint8)
        out = assemble.matte_compose(old, plate, R, np.full((1, 1), 0.1))
        # k = 0.35: fg = clip((60 - 0.65 * 50) / 0.35) = 78.57; out = 78.57 * 0.1 = 7.86
        np.testing.assert_allclose(out, 8, atol=1)


class MattesRoot(unittest.TestCase):
    def test_off_without_key(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(assemble.mattes_root(cfg_with(Path(d), {})))

    def test_relative_to_project_root(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(assemble.mattes_root(cfg_with(Path(d), {"mattes": "work/mattes"})),
                             Path(d) / "work/mattes")

    def test_stamp_changes_with_the_scene_mattes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            cfg = cfg_with(root, {"mattes": "m"})
            empty = assemble.matte_stamp(cfg, 3)
            p = root / "m" / "scene_003" / "canim_000"
            p.mkdir(parents=True)
            Image.fromarray(np.zeros((4, 4), np.uint8), "L").save(p / "frame_000@2x.png")
            one = assemble.matte_stamp(cfg, 3)
            self.assertNotEqual(empty, one)
            self.assertEqual(one, assemble.matte_stamp(cfg, 3))
            self.assertEqual(assemble.matte_stamp(cfg_with(root, {}), 3), "")


class CanimMatteFrame(unittest.TestCase):
    def test_uses_the_matte_and_the_source_alpha(self):
        sh, sw = 2, 3
        fr = np.full((sh, sw, 3), 200, np.int32)
        ref = np.full((sh, sw, 3), 50, np.int32)
        alpha = np.full((sh, sw), 255, np.uint8)
        alpha[0, 0] = 0
        R = np.full((2 * sh, 2 * sw, 3), 10, np.uint8)
        matte = np.zeros((2 * sh, 2 * sw), np.uint8)
        matte[:, 3:] = 255  # right half figure
        out = assemble.matte_frame(fr, alpha, ref, R, None, matte)
        self.assertEqual(out.shape, (2 * sh, 2 * sw, 4))
        np.testing.assert_array_equal(out[1, 0, :3], [10, 10, 10])      # room: the redraw
        np.testing.assert_array_equal(out[1, 5, :3], [200, 200, 200])   # figure: the old art
        self.assertEqual(out[0, 0, 3], 0)                               # source alpha, upscaled NEAREST
        self.assertEqual(out[3, 5, 3], 255)

    def test_prefers_old2x_when_given(self):
        sh, sw = 1, 1
        fr = np.full((sh, sw, 3), 200, np.int32)
        ref = np.zeros((sh, sw, 3), np.int32)
        alpha = np.full((sh, sw), 255, np.uint8)
        R = np.zeros((2, 2, 3), np.uint8)
        old2x = np.full((2, 2, 3), 77, np.uint8)
        out = assemble.matte_frame(fr, alpha, ref, R, old2x, np.full((2, 2), 255, np.uint8))
        np.testing.assert_array_equal(out[..., :3], 77)


class RecutFromMatte(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        m = self.root / "m" / "scene_001" / "room_005"
        m.mkdir(parents=True)
        rgba = np.zeros((6, 4, 4), np.uint8)
        rgba[1:5, 1:3, 3] = 200
        Image.fromarray(rgba, "RGBA").save(m / "frame_000@2x.png")
        (m / "frames.json").write_text(json.dumps({"version": 1, "resource": "scene_001/room_005",
                                                   "defaults": {"origin": [0, 0], "alpha": "own", "graded": False},
                                                   "frames": {"0": {"origin": [1, -1], "alpha": "own"}}}))
        bg = np.zeros((40, 40, 3), np.uint8)
        bg[:, :, 0] = np.arange(40)[None, :]   # red = x
        bg[:, :, 1] = np.arange(40)[:, None]   # green = y
        self.bg = Image.fromarray(bg, "RGB")
        self.alpha = Image.fromarray(np.full((8, 4), 255, np.uint8), "L")  # the native frame at 2x

    def tearDown(self):
        self.tmp.cleanup()

    def test_matte_replaces_the_recut(self):
        cfg = cfg_with(self.root, {"mattes": "m", "recut": True})
        out = assemble.recut_frame(cfg, self.bg, self.alpha, 5, 6, flipped=False, resource="scene_001/room_005")
        frame = out["frame"]
        self.assertEqual(frame.shape, (6, 4, 4))
        # colour from the current background at 2 * (x + ox), 2 * (y + oy) = (12, 10)
        np.testing.assert_array_equal(frame[0, 0, :2], [12, 10])
        np.testing.assert_array_equal(frame[2, 3, :2], [15, 12])
        np.testing.assert_array_equal(frame[..., 3], np.asarray(Image.open(
            self.root / "m/scene_001/room_005/frame_000@2x.png"))[..., 3])
        self.assertEqual(out["frames_json"]["frames"]["0"]["origin"], [1, -1])
        self.assertEqual(out["frames_json"]["defaults"]["alpha"], "own")
        self.assertEqual(out["record"]["source"], "matte")
        self.assertTrue(out["record"]["applied"])

    def test_no_matte_or_flipped_or_not_redrawn_falls_back(self):
        cfg = cfg_with(self.root, {"mattes": "m", "recut": False})
        # recut off and no matte for this resource: today's behaviour (no frame)
        out = assemble.recut_frame(cfg, self.bg, self.alpha, 5, 6, flipped=False, resource="scene_001/room_009")
        self.assertIsNone(out["frame"])
        out = assemble.recut_frame(cfg, self.bg, self.alpha, 5, 6, flipped=True, resource="scene_001/room_005")
        self.assertIsNone(out["frame"])
        out = assemble.recut_frame(cfg, self.bg, self.alpha, 5, 6, flipped=False, redrawn=False,
                                   resource="scene_001/room_005")
        self.assertIsNone(out["frame"])


if __name__ == "__main__":
    unittest.main()
