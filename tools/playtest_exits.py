#!/usr/bin/env python3
"""Print the exit zones of Rose Tattoo rooms: playtest_exits.py SCENE... (data dir ./scummvm)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import playtest_ui_suite as u
for s in sys.argv[1:]:
    lay = u.room_layout(Path("scummvm") / f"RES{int(s):02d}.RRM")
    print(f"scene {s}: scroll {lay['scroll_size']}")
    for e in lay["exits"]:
        print("  exit", e["rect"], "->", e["scene"], e["new_pos"], e["dest"])
