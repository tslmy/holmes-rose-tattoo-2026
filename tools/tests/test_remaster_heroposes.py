"""hero-poses stage: talk/turn resources via sprite_test chained-anchor, re-matted, gated, mapped back to 2x.

sprite_test.run_test is replaced by a fake that draws a dark figure on studio grey inside the seed silhouette.
"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster.config import load_config  # noqa: E402
from remaster.stages import hero_poses, hero_walks, sprite_test  # noqa: E402
from tests.test_remaster_herowalks import CONFIG  # noqa: E402

POSES = """
[sprites.hero_poses]
backend = "x"
resources = { watson = ["TWR.VGS"] }
colour_pick = []
"""

SIZES = {i: (40 + i, 110 + 2 * i) for i in range(4)}


def fake_run_test(twe=1.2, colour=(60, 40, 30), stride=False):
    calls = []

    def run(cfg, spec, backend, seed, out, mode="independent", character=None):
        calls.append({"spec": spec, "mode": mode, "character": character})
        (out / "frames").mkdir(parents=True, exist_ok=True)
        size = tuple(spec["frame_size"])
        for i in spec["walk"]:
            base = Image.open(cfg.work / "baseline" / "sprites" / spec["resource"].lower() / f"frame_{i:03d}.png").convert("RGBA")
            _, (x, y, fw, fh) = sprite_test.fit_canvas(base, size)
            seed = np.zeros(size[::-1], np.uint8)
            a = np.asarray(base.getchannel("A").resize((fw, fh), Image.NEAREST))
            seed[y:y + fh, x:x + fw] = a
            rgb = np.full(size[::-1] + (3,), 128, np.uint8)
            rgb[seed > 127] = colour
            if stride:
                # walk: erase the middle third of the seed's width in the bottom 25% of its height,
                # so the output has two legs where the input rectangle has none
                rows = np.flatnonzero(seed.any(axis=1))
                cols = np.flatnonzero(seed.any(axis=0))
                top, bot = int(rows.min()), int(rows.max())
                c0, c1 = int(cols.min()), int(cols.max())
                lo = bot - int(round(0.25 * (bot - top + 1)))
                left = c0 + (c1 - c0 + 1) // 3
                right = c1 - (c1 - c0 + 1) // 3 + 1
                rgb[lo:bot + 1, left:right] = 128
            Image.fromarray(rgb).save(out / "frames" / f"{i:03d}.png")
            Image.fromarray(seed, "L").save(out / "frames" / f"{i:03d}_seed_alpha.png")
        return {"summary": {"twe_ratio": twe, "extra_figure_max": 0, "pose_iou_min": 0.9}}
    return run, calls


class HeroPosesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "remaster.toml").write_text(CONFIG + POSES)
        self.cfg = load_config(self.root / "remaster.toml")
        src = hero_poses.source_dir(self.cfg, "twr_vgs")
        src.mkdir(parents=True)
        for i, (w, h) in SIZES.items():
            a = np.zeros((h, w, 4), np.uint8)
            a[..., :3] = (70, 50, 40)
            a[6:h - 6, 8:w - 8, 3] = 255
            a[4:6, 8:w - 8, 3] = 90          # soft edge in the SR frame: baseline alpha must be binary
            Image.fromarray(a, "RGBA").save(src / f"frame_{i:03d}@2x.png")

    def tearDown(self):
        self.tmp.cleanup()

    def run_stage(self, key="watson/twr_vgs", **kw):
        run, calls = fake_run_test(**kw)
        with mock.patch.object(sprite_test, "run_test", run):
            specs = {s.key: s for s in hero_poses.plan(self.cfg, None)}
            spec = specs[key]
            summary = hero_poses.run_job(self.cfg, spec.params, spec.fingerprint)
        return summary, calls

    def test_canim_by_name(self):
        meta = self.cfg.work / "extract" / "canimations" / "scene_008" / "canim_023" / "metadata.json"
        meta.parent.mkdir(parents=True)
        meta.write_text('{"scene_id": 8, "canim_index": 23, "animation": {"name": "08WMATC2"}}')
        src = self.cfg.work / "assemble" / "backgrounds" / "scene_008" / "canim_023"
        src.mkdir(parents=True)
        for f in hero_poses.source_dir(self.cfg, "twr_vgs").glob("*.png"):
            (src / f.name).write_bytes(f.read_bytes())
        (self.root / "remaster.toml").write_text(CONFIG + POSES + 'canims = { "08wmatc2" = "watson" }\n')
        self.cfg = load_config(self.root / "remaster.toml")
        self.assertEqual(sorted(s.key for s in hero_poses.plan(self.cfg, None)),
                         ["watson/canim_s008_c023", "watson/twr_vgs"])
        summary, calls = self.run_stage("watson/canim_s008_c023")
        self.assertEqual(summary["status"], "ok", summary)
        out = hero_poses.canim_out_root(self.cfg) / "scene_008" / "canim_023"
        self.assertEqual(len(list(out.glob("frame_*@2x.png"))), 4)
        self.assertFalse((hero_walks.out_root(self.cfg) / "twr_vgs").exists())

    def test_ok_installs_frames_at_original_size(self):
        summary, calls = self.run_stage()
        self.assertEqual(summary["status"], "ok", summary)
        self.assertEqual(calls[0]["mode"], "chained-anchor")
        self.assertEqual(calls[0]["character"], "watson")         # walk cast sheet reused
        self.assertEqual(calls[0]["spec"]["walk"], [0, 1, 2, 3])
        self.assertNotIn("first_frame_seeds", calls[0]["spec"])
        base = self.cfg.work / "baseline" / "sprites" / "twr_vgs" / "frame_000.png"
        self.assertEqual(set(np.unique(np.asarray(Image.open(base))[..., 3])), {0, 255})
        out = hero_walks.out_root(self.cfg) / "twr_vgs"
        for i, size in SIZES.items():
            im = Image.open(out / f"frame_{i:03d}@2x.png")
            self.assertEqual(im.size, size)
            a = np.asarray(im)[..., 3]
            self.assertGreater((a > 127).mean(), 0.5)            # figure kept by the re-matte
        self.assertLessEqual(max(summary["halo"]), 0.04)
        self.assertEqual(summary["leg_fail"], [])
        # second run: up to date, no redraw
        summary2, calls2 = self.run_stage()
        self.assertEqual(calls2, [])

    def test_composite_legs_unit(self):
        red = np.zeros((100, 50, 4), np.float32)
        red[10:90, 10:40] = (200, 0, 0, 255)
        src = np.zeros((100, 50, 4), np.float32)
        src[10:90, 15:35] = (0, 0, 200, 255)
        alpha_in = src[..., 3].astype(np.uint8)
        comp = hero_poses.composite_legs(red, src, alpha_in, 0.5, 0.06)
        self.assertEqual(comp.dtype, np.float32)
        self.assertEqual(comp.shape, (100, 50, 4))
        self.assertEqual(comp[20, 12, 3], 255)
        self.assertAlmostEqual(float(comp[20, 12, 0]), 200.0, delta=2.0)
        self.assertEqual(comp[85, 12, 3], 0)
        self.assertEqual(comp[85, 20, 3], 255)
        self.assertGreater(float(comp[85, 20, 0]), 150)
        self.assertTrue(np.array_equal(hero_poses.composite_legs(red, src, np.zeros((100, 50), np.uint8), 0.5, 0.06),
                                      red))

    def test_stride_redraw_rescued_by_legs(self):
        summary, _ = self.run_stage(stride=True)
        self.assertEqual(summary["status"], "ok", summary)
        self.assertEqual(summary["leg_fail"], [])
        self.assertTrue(summary["legs_from_input"])

    def test_leg_stance_unit(self):
        a = np.zeros((200, 100), np.uint8)
        standing = a.copy()
        standing[:, 40:60] = 255
        striding = a.copy()
        striding[:120, 40:60] = 255
        striding[120:, 10:30] = 255
        striding[120:, 70:90] = 255
        self.assertEqual(hero_poses.leg_stance(standing), (20.0, 0.0, 200))
        self.assertEqual(hero_poses.leg_stance(striding), (80.0, 40.0, 200))
        offset = np.zeros((260, 100), np.uint8)               # figure not at row 0: band is relative to it
        offset[60:] = striding
        self.assertEqual(hero_poses.leg_stance(offset), (80.0, 40.0, 200))
        fails, delta = hero_poses.leg_check(standing, striding, 0.06, 0.03)
        self.assertTrue(fails)
        fails, delta = hero_poses.leg_check(standing, standing, 0.06, 0.03)
        self.assertFalse(fails)
        self.assertEqual(delta, 0.0)

    def test_leg_gate_rejects_stride(self):
        # the input-legs composite is off for this test, so the stride is still caught by the leg gate
        (self.root / "remaster.toml").write_text(CONFIG + POSES + "legs_from_input = false\n")
        self.cfg = load_config(self.root / "remaster.toml")
        summary, _ = self.run_stage(stride=True)
        self.assertEqual(summary["status"], "rejected")
        self.assertTrue(any(r.startswith("legs") for r in summary["reasons"]), summary["reasons"])
        self.assertTrue(summary["leg_fail"])
        self.assertFalse((hero_walks.out_root(self.cfg) / "twr_vgs").exists())

    def test_crawl_gate_rejects(self):
        summary, _ = self.run_stage(twe=5.0)
        self.assertEqual(summary["status"], "rejected")
        self.assertTrue(any("twe_ratio" in r for r in summary["reasons"]))
        self.assertFalse((hero_walks.out_root(self.cfg) / "twr_vgs").exists())

    def test_colour_gate_rejects(self):
        summary, _ = self.run_stage(colour=(200, 40, 30))
        self.assertEqual(summary["status"], "rejected")
        self.assertTrue(any("colour" in r for r in summary["reasons"]))


if __name__ == "__main__":
    unittest.main()
