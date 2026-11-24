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


def fake_run_test(twe=1.2, colour=(60, 40, 30)):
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
        # second run: up to date, no redraw
        summary2, calls2 = self.run_stage()
        self.assertEqual(calls2, [])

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
