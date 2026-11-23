"""npcs stage: longer room animations through the props route, filtered by frame count and `only`."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster.config import load_config  # noqa: E402
from remaster.stages import npcs, props  # noqa: E402
from tests.test_remaster_props import CONFIG, FakeServer, PropsTest  # noqa: E402


class NpcsTest(PropsTest):
    def test_npc_plan_and_run(self):
        path = self.root / "remaster.toml"
        path.write_text(CONFIG + '[sprites.npcs]\nonly = ["scene_005/room_003"]\n')
        cfg = load_config(path)
        server = FakeServer()
        with mock.patch.object(props.imagegen, "generate", server), \
                mock.patch.object(props.imagegen, "availability", lambda *a, **k: None):
            specs = npcs.plan(cfg, None)
            self.assertEqual([(s.stage, s.key) for s in specs], [("npcs", "scene_005/room_003")])
            npcs.run_job(cfg, specs[0].params, specs[0].fingerprint)
        self.assertEqual(len(server.calls), 9)                     # the 9-frame walker
        out = props.out_root(cfg) / "scene_005" / "room_003"
        self.assertEqual(len(list(out.glob("frame_*@2x.png"))), 9)


if __name__ == "__main__":
    unittest.main()
