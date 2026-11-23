"""`npcs`: redraw longer room animations (people, animals, vehicles) with the props route (Phase 3, LMY-60).

Same per-frame edit as `props` (chained prior, original alpha on the 2x canvas, drift gate that leaves the
whole animation on old art), for room images of more than 8 frames placed by an active or hidden object
without an assemble override, in redrawn rooms. A separate stage so the props jobs keep their fingerprints.

Settings: [sprites.npcs] min_frames (default 9), max_frames (default 200), only = ["scene_NNN/room_NNN", ...]
(pilot subsets; empty = all), types (default ["active_bg_shape", "hidden"]). Backend, canvas and the drift
threshold come from [sprites.props].
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .. import imagegen  # noqa: F401  (patched in tests through props)
from ..config import Config
from ..jobs import JobSpec
from . import assemble, common, extract, props

NAME = "npcs"
SUMMARY = "Longer room animations (people, animals) redrawn frame by frame with the props route"
CODE = [Path(__file__), *props.CODE]


def settings(cfg: Config) -> dict:
    ns = cfg.section("sprites").get("npcs", {})
    return {"min_frames": int(ns.get("min_frames", 9)), "max_frames": int(ns.get("max_frames", 200)),
            "only": [str(k) for k in ns.get("only", [])],
            "types": tuple(ns.get("types", ["active_bg_shape", "hidden"]))}


def plan(cfg: Config, args: argparse.Namespace) -> list[JobSpec]:
    ps, ns = props.settings(cfg), settings(cfg)
    specs = []
    for scene_dir in sorted((assemble.out_root(cfg) / "backgrounds").glob("scene_*")):
        try:
            scene = int(scene_dir.name.split("_")[1])
        except (IndexError, ValueError):
            continue
        if props._read(scene_dir / "pick.json").get("source") != "redraw":
            continue
        objects = props._read(extract.scene_dir(cfg, "rooms", scene) / "metadata.json").get("objects") or []
        for room, entry in sorted(props._room_entries(cfg, scene).items()):
            key = f"scene_{scene:03d}/room_{room:03d}"
            if not (ns["min_frames"] <= int(entry.get("frame_count") or 0) <= ns["max_frames"]):
                continue
            if ns["only"] and key not in ns["only"]:
                continue
            if (scene_dir / entry.get("directory", f"room_{room:03d}")).is_dir():
                continue
            obj = props._prop_object(objects, room)
            if obj is None or obj.get("sprite_type") not in ns["types"]:
                continue
            fp = common.fingerprint(obj, entry, ps["backend"], ps["canvas"], ps["seed"], props.PROP_PROMPT,
                                    props.PROP_CHAIN_PROMPT, ps["max_lf_diff"], *CODE)
            specs.append(JobSpec(NAME, key, {"scene": scene, "room": room, "name": obj.get("name", "")}, fp,
                                 tags=["image-backend-provisional"]))
    return specs


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    return props.run_job(cfg, params, fingerprint)
