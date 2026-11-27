"""Acceptance test for delegate task `lmy44-typeset` (LMY-44): re-typeset sign lettering.

Synthetic images only, in a tempfile.TemporaryDirectory. See docs/typeset-signs.md.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster import typeset  # noqa: E402

FONT = Path(__file__).resolve().parents[2] / "tools/fonts/eb-garamond/EBGaramond-Regular.ttf"


def make_bg(w=220, h=160, face=(40, 40, 180, 120)):
    """Flat warm background with a darker sign face and some dark junk lettering on it."""
    rng = np.random.default_rng(1)
    bg = np.full((h, w, 3), (170, 150, 120), np.uint8)
    bg += rng.integers(-4, 5, (h, w, 3)).astype(np.uint8)
    x0, y0, x1, y1 = face
    bg[y0:y1, x0:x1] = (120, 110, 100)
    # junk lettering: dark strokes inside the face
    for k in range(6):
        y = y0 + 12 + k * 11
        x = x0 + 14 + (k * 7) % 20
        bg[y:y + 5, x:x + 26] = (25, 22, 20)
    return bg


class FaceMaskTest(unittest.TestCase):
    def test_inside_outside_and_clip(self):
        quad = [[40, 40], [180, 40], [180, 120], [40, 120]]
        m = typeset.face_mask((160, 220), quad)
        self.assertEqual(m.shape, (160, 220))
        self.assertTrue((m[60, 60] > 0.99))
        self.assertTrue((m[10, 10] < 0.01))
        self.assertTrue((m[140, 200] < 0.01))
        # clip: nothing outside it may change
        m2 = typeset.face_mask((160, 220), quad, clip=[0, 0, 100, 160])
        self.assertTrue((m2[:, 150] == 0).all())
        self.assertTrue((m2[60, 60] > 0.99))


class TypesetSignTest(unittest.TestCase):
    def test_outside_face_stays_identical(self):
        img = make_bg()
        sign = {"quad": [[40, 40], [180, 40], [180, 120], [40, 120]], "lines": [], "erase": "fill"}
        out, mask = typeset.typeset_sign(img, sign, FONT)
        self.assertTrue((mask[60, 60] > 0.99))
        self.assertTrue((mask[10, 10] == 0.0).all() or (mask[10, 10] < 0.01))
        unchanged = mask < 0.001
        self.assertTrue((out[unchanged] == img[unchanged]).all())

    def test_fill_removes_junk_lettering(self):
        img = make_bg()
        face = np.zeros(img.shape[:2], bool)
        face[40:120, 40:180] = True
        before = img[face].astype(float).std(axis=0).mean()
        sign = {"quad": [[40, 40], [180, 40], [180, 120], [40, 120]], "lines": [], "erase": "fill"}
        out, mask = typeset.typeset_sign(img, sign, FONT)
        after = out[face & (mask > 0.5)].astype(float).std(axis=0).mean()
        self.assertLess(after, 0.5 * before)
        self.assertLess(after, 3.0)
        # no dark lettering left on the face
        self.assertGreater(out[face & (mask > 0.5)].min(), 60)

    def test_text_inside_skewed_quad(self):
        img = make_bg()
        quad = [[50, 60], [190, 40], [180, 130], [45, 118]]
        sign = {"quad": quad, "lines": ["METROPOLITAN", "POLICE"],
                "color": [20, 18, 16], "erase": "fill"}
        out, mask = typeset.typeset_sign(img, sign, FONT)
        dark = (out.astype(float).sum(axis=2) < 120) & (mask > 0.02)
        self.assertTrue(dark.any())
        ys, xs = np.where(dark)
        # all dark pixels lie inside the (slightly enlarged) quad bounding box
        self.assertGreaterEqual(ys.min(), 35)
        self.assertLessEqual(ys.max(), 135)
        self.assertGreaterEqual(xs.min(), 40)
        self.assertLessEqual(xs.max(), 195)
        # outside the face the image is untouched
        self.assertTrue((out[mask < 0.001] == img[mask < 0.001]).all())

    def test_clip_honoured(self):
        img = make_bg()
        quad = [[40, 40], [180, 40], [180, 120], [40, 120]]
        sign = {"quad": quad, "lines": [], "erase": "fill", "clip": [0, 0, 100, 160]}
        out, mask = typeset.typeset_sign(img, sign, FONT)
        self.assertTrue((out[:, 150] == img[:, 150]).all())
        self.assertTrue((mask[:, 150] == 0).all())


class TextMaskTest(unittest.TestCase):
    def test_long_line_stays_inside_padding(self):
        img = typeset.text_mask((320, 80), ["A VERY LONG LINE THAT SHOULD NOT SPILL OUT"],
                                FONT, padding=[0.06, 0.08])
        a = np.asarray(img, float)
        ink = a > 40
        self.assertTrue(ink.any())
        x0, x1 = 0.06 * 320, (1 - 0.06) * 320
        y0, y1 = 0.08 * 80, (1 - 0.08) * 80
        self.assertGreaterEqual(np.where(ink)[1].min(), x0 - 2)
        self.assertLessEqual(np.where(ink)[1].max(), x1 + 2)
        self.assertGreaterEqual(np.where(ink)[0].min(), y0 - 2)
        self.assertLessEqual(np.where(ink)[0].max(), y1 + 2)

    def test_suffix_is_smaller_than_text(self):
        img = typeset.text_mask((360, 90),
                               [{"text": "CASTLE STATIONERY", "suffix": "Ltd", "suffix_scale": 0.5}],
                               FONT, padding=[0.06, 0.08])
        a = np.asarray(img, float)
        ink = a > 40
        self.assertTrue(ink.any())
        # the suffix occupies the right part of the line: some ink well to the right
        self.assertTrue(ink[:, int(0.8 * 360):].any())
        # and the line is a single row band (suffix shares the baseline)
        rows = np.where(ink.any(axis=1))[0]
        self.assertLess(rows.max() - rows.min(), 90 * 0.6)

    def test_empty_lines(self):
        img = typeset.text_mask((100, 50), [], FONT)
        self.assertEqual(img.size, (100, 50))
        self.assertEqual(int(np.asarray(img).sum()), 0)


class ForwardTest(unittest.TestCase):
    def test_translating_grid(self):
        s, c, r = 20, 4, 4
        # grid nodes at (col*s, row*s), all shifted by (10, 4)
        points = [[col * s + 10.0, row * s + 4.0] for row in range(r) for col in range(c)]
        geo = {"warp": {"grid_step": s, "cols": c, "rows": r, "points": points}}
        # inside a single cell the bilinear result is exactly the constant shift
        pts = np.array([[5, 7], [15, 25], [31, 5], [0, 0], [45, 45]], float)
        out = typeset.forward(geo, pts)
        self.assertTrue(np.allclose(out, pts + [10, 4]))
        # outside the grid the cell index is clamped to the last node (70, 64)
        out = typeset.forward(geo, np.array([[95, 90]], float))
        self.assertTrue(np.allclose(out, [70, 64]))

    def test_none_identity(self):
        pts = np.array([[1, 2], [3, 4]], float)
        self.assertTrue(np.array_equal(typeset.forward(None, pts), pts))


class PatchOverlayTest(unittest.TestCase):
    def _setup(self):
        h, w = 64, 96
        bg = np.tile(np.arange(w, dtype=np.uint8)[None, :], (h, 1, 1))
        bg = np.repeat(bg, 3, axis=2)
        mask = np.zeros((h, w), np.float32)
        mask[20:44, 30:66] = 1.0
        frame = np.zeros((16, 24, 4), np.uint8)
        frame[:, :, :3] = (10, 20, 30)
        frame[:, :, 3] = 0
        frame[4:12, 6:18, 3] = 255  # an opaque patch
        return bg, mask, frame

    def test_rgb_only_under_mask_alpha_never_changes(self):
        bg, mask, frame = self._setup()
        # topleft so the opaque patch (i=4..12, j=6..18) maps to logic (3..9, 2..6)
        # and picture (6..18, 4..12), which lies inside the mask box (30..66, 20..44)
        # after the 2x factor: actually pic = 2*logic, so pic=(6..18, 4..12).
        # The mask box is (30..66, 20..44); to land inside, use topleft so
        # 2*(topleft + (i+0.5)/2) falls in the mask box for the opaque patch.
        topleft = (12.0, 16.0)  # pic x = 2*(12+3..9) = 30..36, pic y = 2*(16+2..6) = 36..44
        out, changed = typeset.patch_overlay(frame, topleft, bg, mask, None)
        self.assertTrue((out[..., 3] == frame[..., 3]).all())
        self.assertGreater(changed, 0)
        # opaque pixels inside the mask region changed towards the background
        self.assertTrue((out[6:10, 8:16, :3] != frame[6:10, 8:16, :3]).any())
        # transparent pixels are untouched entirely
        transparent = frame[..., 3] == 0
        self.assertTrue((out[transparent] == frame[transparent]).all())

    def test_with_translating_geometry(self):
        bg, mask, frame = self._setup()
        s, c, r = 8, 6, 5
        # grid nodes at (col*s, row*s) shifted by (12, 16): a translating geometry
        points = [[col * s + 12.0, row * s + 16.0] for row in range(r) for col in range(c)]
        geo = {"warp": {"grid_step": s, "cols": c, "rows": r, "points": points}}
        # topleft 0: opaque patch (i=4..12, j=6..18) maps to logic (3..9, 2..6),
        # picture = 2*(logic + (12,16)) = (30..42, 36..44), inside the mask box.
        out, changed = typeset.patch_overlay(frame, (0.0, 0.0), bg, mask, geo)
        self.assertTrue((out[..., 3] == frame[..., 3]).all())
        self.assertGreater(changed, 0)
        self.assertTrue((out[6:10, 8:16, :3] != frame[6:10, 8:16, :3]).any())
        # transparent pixels are untouched
        transparent = frame[..., 3] == 0
        self.assertTrue((out[transparent] == frame[transparent]).all())


class ApplyPackTest(unittest.TestCase):
    def _pack(self, root):
        pack = root / "pack"
        scene = pack / "scene_007"
        scene.mkdir(parents=True)
        bg = make_bg(120, 90, face=(20, 20, 100, 70))
        Image.fromarray(bg).save(scene / "background@2x.png")
        # a listed overlay over the face
        sprites = pack / "sprites" / "scene_007" / "room_001"
        sprites.mkdir(parents=True)
        frame = np.zeros((32, 32, 4), np.uint8)
        frame[:, :, 0] = 90
        frame[:, :, 1] = 60
        frame[:, :, 2] = 30
        frame[4:28, 4:28, 3] = 255
        Image.fromarray(frame).save(sprites / "frame_000@2x.png")
        (sprites / "frames.json").write_text(json.dumps(
            {"version": 1, "frames": {"0": {"origin": [0, 0]}}}))
        # an unlisted overlay overlapping the face
        sprites2 = pack / "sprites" / "scene_007" / "room_002"
        sprites2.mkdir(parents=True)
        frame2 = np.zeros((24, 24, 4), np.uint8)
        frame2[:, :, 3] = 255
        Image.fromarray(frame2).save(sprites2 / "frame_000@2x.png")
        plate = {"layers": [
            {"name": "07SIGN", "image_index": 1, "x": 10, "y": 10,
             "width": 16, "height": 16, "flipped": False},
            {"name": "07DESK", "image_index": 2, "x": 8, "y": 8,
             "width": 12, "height": 12, "flipped": False},
        ]}
        prep = root / "work" / "prepare" / "scene_007"
        prep.mkdir(parents=True)
        (prep / "plate.json").write_text(json.dumps(plate))
        return pack

    def test_apply_pack_overlays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack = self._pack(root)
            typeset_cfg = {
                "font": str(FONT),
                "signs": [{
                    "scene": 7, "id": "gold-sign",
                    "quad": [[20, 20], [100, 20], [100, 70], [20, 70]],
                    "lines": ["METROPOLITAN", "POLICE"],
                    "color": [20, 18, 16], "erase": "fill",
                    "overlays": ["07SIGN"],
                }],
            }
            report = typeset.apply_pack(pack, typeset_cfg, root, root / "work")
            self.assertEqual(report["signs"], [{"scene": 7, "id": "gold-sign"}])
            self.assertEqual(len(report["overlays"]), 1)
            self.assertEqual(report["overlays"][0]["name"], "07SIGN")
            self.assertGreater(report["overlays"][0]["pixels"], 0)
            self.assertEqual(len(report["unlisted_overlaps"]), 1)
            self.assertEqual(report["unlisted_overlaps"][0]["name"], "07DESK")
            self.assertGreater(report["unlisted_overlaps"][0]["pixels"], 0)
            # the listed overlay still has an alpha channel
            im = Image.open(pack / "sprites/scene_007/room_001/frame_000@2x.png")
            self.assertEqual(im.mode, "RGBA")
            patched = np.asarray(im)
            self.assertEqual(patched.shape[-1], 4)
            self.assertTrue((patched[..., 3] > 0).any())

    def test_hard_link_source_not_modified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack = self._pack(root)
            import os
            bg_path = pack / "scene_007" / "background@2x.png"
            original = bg_path.read_bytes()
            link = root / "elsewhere"
            link.mkdir()
            target_link = link / "bg_copy.png"
            os.link(bg_path, target_link)
            typeset_cfg = {
                "font": str(FONT),
                "signs": [{
                    "scene": 7, "id": "gold-sign",
                    "quad": [[20, 20], [100, 20], [100, 70], [20, 70]],
                    "lines": [], "erase": "fill",
                }],
            }
            typeset.apply_pack(pack, typeset_cfg, root, root / "work")
            # the pack file was rewritten (new inode), the hard-linked copy is unchanged
            self.assertNotEqual(bg_path.read_bytes(), original)
            self.assertEqual(target_link.read_bytes(), original)

    def test_listed_name_without_layer_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack = self._pack(root)
            typeset_cfg = {
                "font": str(FONT),
                "signs": [{
                    "scene": 7, "id": "s",
                    "quad": [[20, 20], [100, 20], [100, 70], [20, 70]],
                    "lines": [], "erase": "fill",
                    "overlays": ["NOPE"],
                }],
            }
            with self.assertRaises(ValueError):
                typeset.apply_pack(pack, typeset_cfg, root, root / "work")

    def test_overlay_rects_origin_and_flip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sprites = root / "sprites" / "scene_010"
            room = sprites / "room_003"
            room.mkdir(parents=True)
            Image.fromarray(np.zeros((8, 8, 4), np.uint8)).save(room / "frame_000@2x.png")
            (room / "frames.json").write_text(json.dumps(
                {"version": 1, "frames": {"0": {"origin": [3, 5]}}}))
            plate = {"layers": [
                {"name": "a", "image_index": 3, "x": 10, "y": 20, "flipped": False},
                {"name": "b", "image_index": 4, "x": 0, "y": 0, "flipped": True},
            ]}
            rects = typeset.overlay_rects(plate, sprites)
            self.assertEqual(len(rects), 1)
            self.assertEqual(rects[0]["name"], "a")
            self.assertEqual(rects[0]["topleft"], (13.0, 25.0))
            self.assertTrue(rects[0]["frame"].is_file())


class MainTest(unittest.TestCase):
    def test_refuses_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "src"
            (source / "scene_001").mkdir(parents=True)
            dest = root / "dest"
            dest.mkdir()
            rc = typeset.main([str(source), str(dest)])
            self.assertEqual(rc, 2)
            self.assertFalse((source / "background@2x.png").exists())

    def test_refuses_missing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rc = typeset.main([str(root / "nope"), str(root / "dest")])
            self.assertEqual(rc, 2)

    def test_full_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack_src = ApplyPackTest()._pack(root)
            (root / "remaster.toml").write_text(
                '[paths]\nwork = "work"\n\n[typeset]\n'
                f'font = "{FONT}"\n'
                'signs = [{ scene = 7, id = "gold", '
                'quad = [[20,20],[100,20],[100,70],[20,70]], '
                'lines = ["HI"], color = [20,18,16], overlays = ["07SIGN"] }]\n')
            dest = root / "newpack"
            rc = typeset.main([str(pack_src), str(dest), "--config", str(root / "remaster.toml")])
            self.assertEqual(rc, 0)
            self.assertTrue((dest / "typeset.json").is_file())
            report = json.loads((dest / "typeset.json").read_text())
            self.assertEqual(report["signs"][0]["id"], "gold")
            self.assertEqual([o["name"] for o in report["overlays"]], ["07SIGN"])


class CompositeTests(unittest.TestCase):
    """Review fixes: ink covers the face, the whole of a wide sign is set, shadows fall the right way."""

    def sign(self, **extra):
        return {"quad": [[10, 20], [390, 20], [390, 60], [10, 60]], "lines": ["HHHHHHHHHHHHHHHH"],
                "color": [20, 40, 60], "grain": 0, "soften": 0, "padding": [0.0, 0.05], **extra}

    def test_ink_replaces_a_bright_face_across_a_wide_sign(self):
        img = np.full((80, 400, 3), 220, np.uint8)
        out, _ = typeset.typeset_sign(img, self.sign(), FONT)
        ink = np.all(np.abs(out.astype(int) - [20, 40, 60]) <= 4, axis=2)
        columns = np.where(ink.any(axis=0))[0]
        self.assertLess(columns.min(), 60)
        self.assertGreater(columns.max(), 340)

    def test_shadow_falls_down_and_right(self):
        img = np.full((80, 400, 3), 128, np.uint8)
        out, _ = typeset.typeset_sign(img, self.sign(lines=["I"], color=[255, 255, 255],
                                                     shadow={"color": [0, 0, 0], "offset": [4, 4]}), FONT)
        dark, light = np.where(out[..., 0] < 30), np.where(out[..., 0] > 225)
        self.assertGreater(dark[1].max(), light[1].max())
        self.assertGreater(dark[0].max(), light[0].max())

    def test_condensed_line_squeezes_glyphs(self):
        wide = typeset.text_mask((1000, 100), ["MMMM"], FONT, padding=(0, 0))
        box = wide.getbbox()
        narrow = typeset.text_mask((int((box[2] - box[0]) * 0.85), 100), ["MMMM"], FONT, padding=(0, 0))
        nbox = narrow.getbbox()
        self.assertAlmostEqual(nbox[3] - nbox[1], box[3] - box[1], delta=2)
        self.assertLess(nbox[2] - nbox[0], box[2] - box[0])

    def test_align_left_starts_every_line_at_the_padding(self):
        mask = np.asarray(typeset.text_mask((600, 200), ["HHHHHH", "HH"], FONT, padding=(0.1, 0.05), align="left"))
        for half in (mask[:100], mask[100:]):
            self.assertAlmostEqual(np.where(half.any(axis=0))[0].min(), 60, delta=2)


class ObjectFramesTests(unittest.TestCase):
    """Animated and story-state objects draw over signs too: all their frames are found and placed."""

    def test_all_frames_of_an_animated_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            work, sprites = Path(tmp) / "work", Path(tmp) / "sprites"
            rooms = work / "extract" / "rooms" / "scene_07"
            metadata = work / "extract" / "room-sprites" / "scene_007" / "room_002"
            for d in (rooms, metadata, sprites / "room_002"):
                d.mkdir(parents=True)
            (rooms / "metadata.json").write_text(json.dumps({"objects": [
                {"name": "sign", "sprite_type": "active_bg_shape", "image_index": 2, "scale_val": 256,
                 "position": {"x": 10, "y": 20}}]}))
            (metadata / "metadata.json").write_text(json.dumps({"frames": [
                {"offset_x": 0, "offset_y": 0}, {"offset_x": 3, "offset_y": 4}]}))
            for i in range(2):
                Image.new("RGBA", (8, 8)).save(sprites / "room_002" / f"frame_{i:03d}@2x.png")
            found = typeset.object_frames(work, 7, sprites)
            self.assertEqual([e["topleft"] for e in found], [(10.0, 20.0), (13.0, 24.0)])
            self.assertEqual(found[0]["names"], {"sign"})


if __name__ == "__main__":
    unittest.main()
