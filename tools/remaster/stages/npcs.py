"""`npcs`: redraw longer room animations (people, animals, vehicles) (Phase 3, LMY-60).

Room images of more than 8 frames placed by an active or hidden object without an assemble override, in
redrawn rooms. Pilot 1 used the props route (per-frame edit with a chained prior) and drifted in colour along
long chains; so each animation now runs through the hero method, sprite_test.run_test in "chained-anchor"
mode: its frames are copied to a baseline folder of their own (work/baseline/sprites/npc_sNNN_rNNN), a
recurring character named in [sprites.npcs] characters reuses that character's cast sheet, a one-off figure
gets a cast sheet made from its middle frame. Frames are mapped back onto the 2x canvas with the ORIGINAL
alpha (outline and occlusion unchanged). Gates: the props drift gate (blurred difference) and a colour gate
(mean colour inside the figure may not shift by more than max_colour_shift per channel from the original);
a failing frame leaves the whole animation on old art. Outputs go to work/props/scene_NNN/room_NNN like props.

Settings: [sprites.npcs] min_frames (default 9), max_frames (default 200), only = ["scene_NNN/room_NNN", ...]
(pilot subsets; empty = all), types (default ["active_bg_shape", "hidden"]), characters = {name = "watson"}
(recurring characters by object name), max_colour_shift (default 25), description (one-off prompt text).
Backend, canvas and the drift threshold come from [sprites.props].
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from .. import imagegen  # noqa: F401  (patched in tests through props)
from ..config import Config
from ..jobs import JobSpec
from . import assemble, baseline, common, extract, props, sprite_test

NAME = "npcs"
SUMMARY = "Longer room animations (people, animals) redrawn frame by frame with the props route"
CODE = [Path(__file__), *props.CODE]
ONE_OFF = ("A person from a Victorian London scene, period clothing as in the image, same colours as the "
           "image.")


def settings(cfg: Config) -> dict:
    ns = cfg.section("sprites").get("npcs", {})
    return {"min_frames": int(ns.get("min_frames", 9)), "max_frames": int(ns.get("max_frames", 200)),
            "only": [str(k) for k in ns.get("only", [])],
            "types": tuple(ns.get("types", ["active_bg_shape", "hidden"])),
            "characters": {str(k).upper(): str(v) for k, v in dict(ns.get("characters", {})).items()},
            "max_colour_shift": float(ns.get("max_colour_shift", 25.0)),
            # pilot 3: the cab passed drift and colour but its driver changed every frame (crawl 11x)
            "max_twe_ratio": float(ns.get("max_twe_ratio", 3.0)),
            "description": str(ns.get("description", ONE_OFF)),
            "descriptions": {str(k).upper(): str(v) for k, v in dict(ns.get("descriptions", {})).items()},
            # "props" = the scene prompt of the props stage (no "actor"), for figures that are part of a
            # scene (a patient in traction): the person prompt turned him into a walking man
            "routes": {str(k).upper(): str(v) for k, v in dict(ns.get("routes", {})).items()},
            # per-animation colour-gate limit, for scene-sized objects whose box carries furniture that the
            # redraw legitimately recolours to match the room (record the reason in the config)
            "colour_shift_by_name": {str(k).upper(): float(v)
                                     for k, v in dict(ns.get("colour_shift_by_name", {})).items()}}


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
            fp = common.fingerprint(obj, entry, ps["backend"], ps["canvas"], ps["seed"], ps["max_lf_diff"],
                                    ns["max_colour_shift"], ns["max_twe_ratio"], ns["description"],
                                    ns["characters"].get(str(obj.get("name", "")).upper()),
                                    ns["descriptions"].get(str(obj.get("name", "")).upper()),
                                    ns["routes"].get(str(obj.get("name", "")).upper(), "hero"),
                                    ns["colour_shift_by_name"].get(str(obj.get("name", "")).upper()),
                                    "ref-original", *CODE)
            specs.append(JobSpec(NAME, key, {"scene": scene, "room": room, "name": obj.get("name", "")}, fp,
                                 tags=["image-backend-provisional"]))
    return specs


def colour_shift(redraw: np.ndarray, inp: np.ndarray, alpha: np.ndarray) -> float:
    """Largest per-channel difference of mean colour inside the figure, redraw vs original (0-255)."""
    m = alpha > 0.5
    if not m.any():
        return 0.0
    return round(float(np.abs(redraw[m].astype(np.float64).mean(0) - inp[m].astype(np.float64).mean(0)).max()), 2)


def _run_props_route(cfg: Config, params: dict, fingerprint: str, note: str | None, max_shift: float) -> dict:
    """The props stage's per-frame scene edit, with an optional note appended to its prompts, then the colour
    gate (props has only the drift gate)."""
    saved = props.PROP_PROMPT, props.PROP_CHAIN_PROMPT
    if note:
        props.PROP_PROMPT, props.PROP_CHAIN_PROMPT = saved[0] + " " + note, saved[1] + " " + note
    try:
        summary = props.run_job(cfg, params, fingerprint)
    finally:
        props.PROP_PROMPT, props.PROP_CHAIN_PROMPT = saved
    scene, room = params["scene"], params["room"]
    dest = props.out_root(cfg) / f"scene_{scene:03d}" / f"room_{room:03d}"
    src = extract.scene_dir(cfg, "room-sprites", scene) / f"room_{room:03d}"
    shifts = []
    for f in sorted(dest.glob("frame_*@2x.png")) if dest.is_dir() else []:
        new = np.asarray(Image.open(f).convert("RGBA")).astype(np.float64)
        old = np.asarray(Image.open(src / f.name.replace("@2x", "")).convert("RGBA").resize(
            (new.shape[1], new.shape[0]), Image.NEAREST)).astype(np.float64)
        m = new[..., 3] > 0
        if m.any():
            shifts.append(round(float(np.abs(new[m][:, :3].mean(0) - old[m][:, :3].mean(0)).max()), 2))
    summary = dict(summary, colour_shift=shifts, route="props")
    if shifts and max(shifts) > max_shift:
        summary["status"] = "rejected"
        shutil.rmtree(dest, ignore_errors=True)
        summary["frames"] = 0
    rec_path = props.job_dir(cfg, scene, room) / "record.json"
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    rec["summary"] = summary
    rec_path.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    return summary


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    ps, ns = props.settings(cfg), settings(cfg)
    scene, room, name = params["scene"], params["room"], params.get("name", "")
    if ns["routes"].get(str(name).upper()) == "props":
        return _run_props_route(cfg, params, fingerprint, ns["descriptions"].get(str(name).upper()),
                                ns["colour_shift_by_name"].get(str(name).upper(), ns["max_colour_shift"]))
    target = props.job_dir(cfg, scene, room)
    if common.up_to_date(target, fingerprint):
        return json.loads((target / "record.json").read_text(encoding="utf-8"))["summary"]
    entry = props._room_entries(cfg, scene)[room]
    src = extract.scene_dir(cfg, "room-sprites", scene) / entry.get("directory", f"room_{room:03d}")
    frames = entry["frames"]
    res = f"npc_s{scene:03d}_r{room:03d}"
    base = baseline.out_root(cfg) / "sprites" / res
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    for i, f in enumerate(frames):
        shutil.copyfile(src / (f.get("file") or f"frame_{i:03d}.png"), base / f"frame_{i:03d}.png")
    character = ns["characters"].get(str(name).upper())
    description = ns["description"]
    if character:
        description = sprite_test.settings(cfg).get("characters", {}).get(character, {}).get("description",
                                                                                               description)
    else:
        # One-off figure: a cast sheet generated from one frame strayed from the original (pilot 2), so the
        # original middle frame itself, on the studio grey, is the reference run_test reuses as "cast".
        character = res
        cast = sprite_test.job_dir(cfg, character, ps["backend"]) / "cast.png"
        cast.parent.mkdir(parents=True, exist_ok=True)
        mid = Image.open(base / f"frame_{len(frames) // 2:03d}.png").convert("RGBA")
        sprite_test.fit_canvas(mid, (1536, 1024))[0].save(cast)
    description = ns["descriptions"].get(str(name).upper(), description)  # per-animation costume note
    spec = {"resource": res.upper(), "cast_frame": len(frames) // 2, "walk": list(range(len(frames))),
            "loop": False, "frame_size": list(ps["canvas"]), "description": description}
    tmp = common.scratch_dir(cfg, f"npc-{scene:03d}-{room:03d}")
    dest = props.out_root(cfg) / f"scene_{scene:03d}" / f"room_{room:03d}"
    try:
        record = sprite_test.run_test(cfg, spec, ps["backend"], ps["seed"], tmp, mode="chained-anchor",
                                      character=character)
        shutil.rmtree(dest, ignore_errors=True)
        names, drifts, shifts = [], [], []
        canvas = tuple(ps["canvas"])
        written = {}
        for i, f in enumerate(frames):
            frame = Image.open(base / f"frame_{i:03d}.png").convert("RGBA")
            inp, (x, y, fw, fh) = sprite_test.fit_canvas(frame, canvas)
            redraw = Image.open(tmp / "frames" / f"{i:03d}.png").convert("RGB")
            if redraw.size != canvas:
                redraw = redraw.resize(canvas, Image.LANCZOS)
            a = props._alpha_on_canvas(np.asarray(frame.getchannel("A")), (x, y, fw, fh), canvas)
            drifts.append(props.lf_diff(np.asarray(redraw), np.asarray(inp), a))
            shifts.append(colour_shift(np.asarray(redraw), np.asarray(inp), a))
            w, h = frame.size
            rgb2x = redraw.crop((x, y, x + fw, y + fh)).resize((w * 2, h * 2), Image.LANCZOS)
            alpha2x = Image.fromarray((np.asarray(frame.getchannel("A")) > 0).astype(np.uint8) * 255, "L").resize(
                (w * 2, h * 2), Image.NEAREST)
            out = rgb2x.convert("RGBA")
            out.putalpha(alpha2x)
            written[f"frame_{i:03d}@2x.png"] = out
        status = "ok"
        twe = record["summary"].get("twe_ratio")
        if (max(drifts) > ps["max_lf_diff"] or max(shifts) > ns["max_colour_shift"]
                or (twe is not None and twe > ns["max_twe_ratio"])):
            status = "rejected"
        else:
            dest.mkdir(parents=True, exist_ok=True)
            for fname, im in written.items():
                im.save(dest / fname)
                names.append(fname)
        summary = {"status": status, "frames": len(names), "lf_diff": drifts, "colour_shift": shifts,
                   "character": None if character == res else character, "twe_ratio": record["summary"].get("twe_ratio"),
                   "extra_figure_max": record["summary"].get("extra_figure_max")}
        common.write_json(tmp / "record.json", {"scene": scene, "room": room, "name": name, "frames": names,
                                                 "summary": summary})
        common.write_stamp(tmp, fingerprint, scene=scene, room=room)
        common.install_dir(tmp, target)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return summary
