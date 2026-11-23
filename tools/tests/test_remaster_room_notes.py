"""Per-room prompt notes ([bakeoff.room_notes]): room 8 is a bombed-out ruin whose lamps must stay dark.

The brief's style line asks for "practical lighting from the lamps and windows that are in the scene", which
lights the dead chandelier and lamp in room 8. A room note is appended to that room's prompt and replaces that
clause; other rooms' prompts do not change, and the note is part of the room's redraw fingerprint.
"""

import argparse
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from remaster import imagegen  # noqa: E402
from remaster.config import load_config  # noqa: E402
from remaster.stages import brief, redraw_bg  # noqa: E402

CONFIG = """
[bakeoff]
seed = 7
backends = ["web"]
levels = ["L2"]
{notes}
[image.backends.web]
tool = "http"
url = "http://x/v1/images/generations"
model = "m"
api_key_file = "{tmp}/key"
"""
NOTE = "The lamps are dark."


def make_cfg(tmp: str, notes: str):
    path = Path(tmp) / "remaster.toml"
    path.write_text(CONFIG.replace("{tmp}", tmp).replace("{notes}", notes))
    (Path(tmp) / "key").write_text("k")
    cfg = load_config(path)
    for scene in (8, 9):
        out = brief.out_dir(cfg, scene)
        out.mkdir(parents=True, exist_ok=True)
        (out / "visual_brief.txt").write_text(f"{brief.STYLE}\n\nRoom {scene}.")
    return cfg


class RoomNoteTest(unittest.TestCase):
    def test_note_is_appended_and_replaces_lamp_lighting(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = make_cfg(tmp, f'room_notes = {{ "8" = "{NOTE}" }}')
            self.assertIn(redraw_bg.LAMP_LIGHTING, brief.STYLE)  # the clause the note replaces exists
            text = redraw_bg.prompt_for(cfg, 8, "L2")
            self.assertTrue(text.endswith(" " + NOTE))
            self.assertNotIn(redraw_bg.LAMP_LIGHTING, text)
            self.assertIn(redraw_bg.NOTE_LIGHTING, text)
            self.assertIn(imagegen.level_prompt("L2"), text)
            other = redraw_bg.prompt_for(cfg, 9, "L2")  # rooms without a note are untouched
            self.assertIn(redraw_bg.LAMP_LIGHTING, other)
            self.assertNotIn(NOTE, other)

    def test_note_changes_only_that_rooms_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:  # one directory: the backend's key path is fingerprinted
            args = argparse.Namespace(scenes=[8, 9], all=False)
            plain = {s.key: s.fingerprint for s in redraw_bg.plan(make_cfg(tmp, ""), args)}
            noted = {s.key: s.fingerprint
                     for s in redraw_bg.plan(make_cfg(tmp, f'room_notes = {{ "8" = "{NOTE}" }}'), args)}
            k8 = next(k for k in plain if "/008/" in k)
            k9 = next(k for k in plain if "/009/" in k)
            self.assertNotEqual(plain[k8], noted[k8])
            self.assertEqual(plain[k9], noted[k9])


if __name__ == "__main__":
    unittest.main()
