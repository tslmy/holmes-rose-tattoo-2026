"""npcs stage: longer room animations via sprite_test chained-anchor, original alpha, drift and colour gates."""

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster.config import load_config  # noqa: E402
from remaster.stages import extract, npcs, props, sprite_test  # noqa: E402
from tests.test_remaster_props import CONFIG, PropsTest  # noqa: E402


class Echo:
    """Fake image server: returns its first input unchanged (a faithful 'redraw')."""
    def __init__(self, tint=0):
        self.calls, self.tint = [], tint

    def __call__(self, cfg, name, *, prompt, images, size, seed, out, level=None, settings=None, log_dir=None):
        self.calls.append([Path(p).name for p in images])
        im = np.asarray(Image.open(images[0]).convert("RGB").resize(tuple(size))).astype(int)
        im[..., 2] = np.clip(im[..., 2] + self.tint, 0, 255)
        Image.fromarray(im.astype(np.uint8)).save(out)
        return {"backend": name, "seconds": 0.1, "references_sent": len(images)}


def fake_identity(images, cast):
    return {"cos_to_first_min": 0.99, "cos_to_first_mean": 0.99, "drift": 0.01,
            **({"cos_to_cast_mean": 0.9, "cos_to_cast_spread": 0.0} if cast is not None else {})}


class NpcsTest(PropsTest):
    def run_npc(self, server, extra=""):
        path = self.root / "remaster.toml"
        path.write_text(CONFIG + '[sprites.npcs]\nonly = ["scene_005/room_003"]\n' + extra)
        cfg = load_config(path)
        with mock.patch.object(sprite_test.imagegen, "generate", server), \
                mock.patch.object(sprite_test.imagegen, "availability", lambda *a, **k: None), \
                mock.patch.object(props.imagegen, "availability", lambda *a, **k: None), \
                mock.patch.object(sprite_test, "identity_scores", fake_identity):
            specs = npcs.plan(cfg, None)
            self.assertEqual([(s.stage, s.key) for s in specs], [("npcs", "scene_005/room_003")])
            summary = npcs.run_job(cfg, specs[0].params, specs[0].fingerprint)
        return cfg, summary

    def test_npc_chained_anchor_and_original_alpha(self):
        server = Echo()
        cfg, summary = self.run_npc(server)
        self.assertEqual(summary["status"], "ok")
        # a cast sheet, the first frame, then [input, anchor, cast] for the other 8 frames
        # one-off: no cast sheet is generated; the original middle frame is the reference
        self.assertEqual(server.calls[0], ["000_input.png", "cast.png"])
        self.assertEqual(server.calls[1], ["001_input.png", "001_anchor.png", "cast.png"])
        self.assertEqual(len(server.calls), 9)
        out = props.out_root(cfg) / "scene_005" / "room_003"
        self.assertEqual(len(list(out.glob("frame_*@2x.png"))), 9)
        im = np.asarray(Image.open(out / "frame_004@2x.png"))
        orig = np.asarray(Image.open(extract.scene_dir(cfg, "room-sprites", 5) / "room_003" / "frame_004.png"))[..., 3]
        np.testing.assert_array_equal(im[..., 3], np.kron((orig > 0).astype(np.uint8) * 255, np.ones((2, 2), np.uint8)))

    def test_colour_gate_rejects(self):
        cfg, summary = self.run_npc(Echo(tint=60))
        self.assertEqual(summary["status"], "rejected")
        self.assertGreater(max(summary["colour_shift"]), 25)
        self.assertFalse((props.out_root(cfg) / "scene_005" / "room_003").exists())

    def test_recurring_character_reuses_cast(self):
        extra = 'characters = { "05WALKER" = "watson" }\n'
        cast = sprite_test.job_dir(load_config(self.root / "remaster.toml"), "watson", "x") / "cast.png"
        cast.parent.mkdir(parents=True)
        Image.new("RGB", (64, 48), (128, 128, 128)).save(cast)
        server = Echo()
        _, summary = self.run_npc(server, extra)
        self.assertEqual(summary["character"], "watson")
        self.assertNotIn(["cast_input.png"], server.calls)        # no new cast sheet drawn


class NpcsPropsRouteTest(NpcsTest):
    def test_props_route_note_and_colour_gate(self):
        prompts = []

        class Spy(Echo):
            def __call__(self, cfg, name, *, prompt, images, size, seed, out, level=None, settings=None,
                         log_dir=None):
                prompts.append(prompt)
                return super().__call__(cfg, name, prompt=prompt, images=images, size=size, seed=seed, out=out)

        extra = 'routes = { "05WALKER" = "props" }\ndescriptions = { "05WALKER" = "Dressed entirely in white." }\n'
        path = self.root / "remaster.toml"
        path.write_text(CONFIG + '[sprites.npcs]\nonly = ["scene_005/room_003"]\n' + extra)
        cfg = load_config(path)
        with mock.patch.object(props.imagegen, "generate", Spy()), \
                mock.patch.object(props.imagegen, "availability", lambda *a, **k: None):
            spec = npcs.plan(cfg, None)[0]
            summary = npcs.run_job(cfg, spec.params, spec.fingerprint)
        self.assertEqual(summary["route"], "props")
        self.assertEqual(summary["status"], "ok")
        self.assertTrue(all(p.endswith("Dressed entirely in white.") for p in prompts))
        self.assertTrue(props.PROP_PROMPT.endswith("soft light."))          # restored afterwards
        self.assertEqual(len(summary["colour_shift"]), 9)


if __name__ == "__main__":
    unittest.main()
