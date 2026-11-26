"""`props`: redraw the story-state props of redrawn rooms.

Rooms whose background was redrawn still draw 1996 art for the story-state props: room
images (1-8 frames) placed by an `active_bg_shape` or `hidden` object for which assemble
wrote no override (hidden objects appear in later story states, so they are never cut from
the plate). Each frame is redrawn as an edit on a grey canvas, conditioned on a crop of the
redrawn room around the object (light and material); frames after the first also get the
previous frame's redraw warped onto them (remaster.propagate) so a 2-8 frame prop stays one
object. The result is mapped back onto the 2x frame canvas with the ORIGINAL alpha, so
outlines and occlusion do not change.

Outputs:
  work/props/scene_NNN/room_NNN/frame_iii@2x.png   every prop frame, RGBA, 2x the frame size
  work/props/jobs/scene_NNN/room_NNN/record.json   per-prop record + stamp
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from .. import imagegen, propagate
from ..config import Config
from ..jobs import JobSpec
from . import assemble, common, extract, sprite_test

NAME = "props"
SUMMARY = "Redraw the story-state props (1-8 frame room images) of redrawn rooms, mapped back on the 2x canvas"
CODE = [Path(__file__), Path(sprite_test.__file__), Path(propagate.__file__)]
GREY = (128, 128, 128)
SCALE = 256

PROP_PROMPT = ("Photograph of the same object as in the image, in exactly its shape, size, position, outline "
               "and colours, on the same plain mid-grey background. Real materials, soft light.")
PROP_CHAIN_PROMPT = ("Photograph of the same object as in the first image, in exactly its shape, size, position "
                     "and outline, on the same plain mid-grey background. The second image shows the same object a "
                     "moment earlier: keep exactly its materials, colours and details. Real materials, soft light.")
# Pilot (2026-11-23): with a crop of the redrawn room as a second reference the model often drew the room
# instead of the object, and props carrying writing lost it. So no room reference (light comes from the
# grades), props named like writing are skipped, and a redraw whose coarse look strays from the original
# (shape_gate) leaves the prop on old art.
SKIP_NAMES = ("BAN", "SIGN", "NEWS", "PAPER", "PAPR", "NOTE", "LETTER", "BOOK", "FORMULA", "CLOSED", "RECEIPT",
              "RECPT", "DOC", "PLAN", "MAP", "LABEL", "CARD", "TICKET", "PEBBLE")


def settings(cfg: Config) -> dict:
    ps = cfg.section("sprites").get("props", {})
    return {
        "backend": ps.get("backend", "remote-flux2-klein-4b"),
        "canvas": tuple(ps.get("canvas", [512, 512])),
        "seed": int(cfg.section("bakeoff").get("seed", 7)),
        "skip_names": tuple(n.upper() for n in ps.get("skip_names", SKIP_NAMES)),
        "max_lf_diff": float(ps.get("max_lf_diff", 45.0)),
        "descriptions": dict(ps.get("descriptions", {})),
    }


def prop_prompts(ps: dict, name: str) -> tuple[str, str]:
    """(PROP_PROMPT, PROP_CHAIN_PROMPT), each with the per-object note for `name` appended when set."""
    note = (ps.get("descriptions") or {}).get(name, "")
    if not note:
        return PROP_PROMPT, PROP_CHAIN_PROMPT
    return PROP_PROMPT + " " + note, PROP_CHAIN_PROMPT + " " + note


def lf_diff(redraw: np.ndarray, inp: np.ndarray, alpha: np.ndarray, sigma: float = 6.0) -> float:
    """Mean abs difference of heavily blurred redraw vs input inside the figure: coarse shape/colour drift."""
    import cv2

    m = alpha > 0.5
    if not m.any():
        return 0.0
    a = cv2.GaussianBlur(redraw.astype(np.float32), (0, 0), sigma)
    b = cv2.GaussianBlur(inp.astype(np.float32), (0, 0), sigma)
    return round(float(np.abs(a - b)[m].mean()), 2)


def out_root(cfg: Config) -> Path:
    return cfg.work / "props"


def job_dir(cfg: Config, scene: int, room: int) -> Path:
    return out_root(cfg) / "jobs" / f"scene_{scene:03d}" / f"room_{room:03d}"


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _room_entries(cfg: Config, scene: int) -> dict[int, dict]:
    """room_index -> the scene's room-sprites entry (directory, frame_count, its metadata)."""
    entries: dict[int, dict] = {}
    for entry in _read(extract.scene_dir(cfg, "room-sprites", scene) / "metadata.json").get("rooms") or []:
        try:
            index = int(entry["room_index"])
        except (KeyError, TypeError, ValueError):
            continue
        room_dir = extract.scene_dir(cfg, "room-sprites", scene) / entry.get("directory", f"room_{index:03d}")
        entries[index] = {**entry, "frames": (_read(room_dir / "metadata.json").get("frames") or [])}
    return entries


def _prop_object(objects: list[dict], room_index: int) -> dict | None:
    """The first object placed at room_index that is an active_bg_shape or hidden and draws unscaled."""
    for obj in objects:
        try:
            if int(obj.get("image_index", -1)) != room_index:
                continue
        except (TypeError, ValueError):
            continue
        if obj.get("sprite_type") not in ("active_bg_shape", "hidden"):
            continue
        scale = int(obj.get("scale_val", SCALE) or SCALE)
        if scale != SCALE:
            continue
        return obj
    return None


def plan(cfg: Config, args: argparse.Namespace) -> list[JobSpec]:
    ps = settings(cfg)
    backend, canvas, seed = ps["backend"], ps["canvas"], ps["seed"]
    specs = []
    for scene_dir in sorted((assemble.out_root(cfg) / "backgrounds").glob("scene_*")):
        if not scene_dir.is_dir():
            continue
        try:
            scene = int(scene_dir.name.split("_")[1])
        except (IndexError, ValueError):
            continue
        pick = _read(scene_dir / "pick.json")
        if pick.get("source") != "redraw":
            continue
        objects = _read(extract.scene_dir(cfg, "rooms", scene) / "metadata.json").get("objects") or []
        entries = _room_entries(cfg, scene)
        for room in sorted(entries):
            entry = entries[room]
            frame_count = entry.get("frame_count")
            if not (1 <= frame_count <= 8):
                continue
            if (scene_dir / entry.get("directory", f"room_{room:03d}")).is_dir():
                continue  # assemble already wrote this prop (static or animated room object)
            obj = _prop_object(objects, room)
            if obj is None:
                continue
            if any(k in str(obj.get("name", "")).upper() for k in ps["skip_names"]):
                continue  # carries writing: never redrawn
            name = str(obj.get("name", ""))
            prompt, chain = prop_prompts(ps, name)
            fp = common.fingerprint(obj, entry, backend, canvas, seed, prompt, chain,
                                    ps["max_lf_diff"], *CODE)
            specs.append(JobSpec(NAME, f"scene_{scene:03d}/room_{room:03d}",
                                 {"scene": scene, "room": room, "name": obj.get("name", "")}, fp,
                                 tags=["image-backend-provisional"]))
    return specs


def _alpha_on_canvas(alpha: np.ndarray, placement: tuple[int, int, int, int],
                     size: tuple[int, int]) -> np.ndarray:
    """The frame's alpha channel placed on a zero canvas as fit_canvas places the frame (0..1 float)."""
    x, y, fw, fh = placement
    if (alpha.shape[1], alpha.shape[0]) != (fw, fh):
        alpha = np.asarray(Image.fromarray(alpha, "L").resize((fw, fh), Image.NEAREST))
    # fit_canvas may place the frame slightly past the right/bottom edge; paste on a full-size
    # zero canvas and let PIL clip.  Use PIL paste to avoid numpy slice-assignment issues.
    canvas = Image.new("L", size, 0)
    src = Image.fromarray(alpha, "L")
    canvas.paste(src, (x, y), Image.fromarray((alpha > 0).astype(np.uint8) * 255, "L"))
    return (np.asarray(canvas).astype(np.float32) / 255.0)


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    ps = settings(cfg)
    backend, canvas, seed = ps["backend"], ps["canvas"], ps["seed"]
    scene, room = params["scene"], params["room"]
    target = job_dir(cfg, scene, room)
    if common.up_to_date(target, fingerprint):
        return json.loads((target / "record.json").read_text(encoding="utf-8"))["summary"]
    background = Image.open(assemble.out_root(cfg) / "backgrounds" / f"scene_{scene:03d}" / "background@2x.png")
    background = background.convert("RGB")
    entries = _room_entries(cfg, scene)
    entry = entries[room]
    room_dir = extract.scene_dir(cfg, "room-sprites", scene) / entry.get("directory", f"room_{room:03d}")
    frames = entry["frames"]
    obj = _prop_object(_read(extract.scene_dir(cfg, "rooms", scene) / "metadata.json").get("objects") or [], room)
    if not frames or obj is None:
        raise RuntimeError(f"scene {scene:03d} room {room:03d}: no prop object or frames to redraw")
    pos = obj.get("position") or {}
    px, py = int(pos.get("x", 0)), int(pos.get("y", 0))
    target.mkdir(parents=True, exist_ok=True)
    try:
        seconds: list[float] = []
        drifts: list[float] = []
        dest = out_root(cfg) / f"scene_{scene:03d}" / f"room_{room:03d}"
        shutil.rmtree(dest, ignore_errors=True)
        names: list[str] = []
        prev = None  # (canvas RGB array, redraw RGB array, alpha float array) for the chain
        for i, f in enumerate(frames):
            w, h = int(f.get("width", 0)), int(f.get("height", 0))
            frame_path = room_dir / (f.get("file") or f"frame_{i:03d}.png")
            if w <= 0 or h <= 0 or not frame_path.is_file():
                raise RuntimeError(f"scene {scene:03d} room {room:03d}: missing or invalid frame {i:03d}")
            frame = Image.open(frame_path).convert("RGBA")
            canvas_img, placement = sprite_test.fit_canvas(frame, canvas)
            x, y, fw, fh = placement
            inp = target / f"{i:03d}_input.png"
            canvas_img.save(inp)
            if i == 0:
                prompt, images = prop_prompts(ps, str(obj.get("name", "")))[0], [inp]
            else:
                cur_arr = np.asarray(canvas_img)
                warped, _ = propagate.propagate_cycle(
                    [np.asarray(prev[0]), cur_arr],
                    [prev[1], cur_arr],
                    [prev[2], _alpha_on_canvas(np.asarray(frame.getchannel("A")), placement, canvas)],
                    [0], lowfreq_sigma=0.0)
                prior = target / f"{i:03d}_prior.png"
                Image.fromarray(np.clip(np.rint(warped[1]), 0, 255).astype(np.uint8)).save(prior)
                prompt, images = prop_prompts(ps, str(obj.get("name", "")))[1], [inp, prior]
            out = target / f"{i:03d}.png"
            rec = imagegen.generate(cfg, backend, prompt=prompt, images=list(images), size=canvas,
                                    seed=seed, out=out, log_dir=target / "logs")
            seconds.append(float(rec.get("seconds") or 0.0))
            redraw = Image.open(out).convert("RGB")
            if redraw.size != tuple(canvas):
                redraw = redraw.resize(tuple(canvas), Image.LANCZOS)
            rgb_arr = np.asarray(redraw)
            drift = lf_diff(rgb_arr, np.asarray(canvas_img),
                            _alpha_on_canvas(np.asarray(frame.getchannel("A")), placement, canvas))
            drifts.append(drift)
            prev = (np.asarray(canvas_img), rgb_arr,
                    _alpha_on_canvas(np.asarray(frame.getchannel("A")), placement, canvas))
            # map back onto the 2x frame canvas with the original alpha (binarised, NEAREST)
            rgb2x = redraw.crop((x, y, x + fw, y + fh)).resize((w * 2, h * 2), Image.LANCZOS)
            # the original alpha, binarised and NEAREST-2x: exactly the original silhouette at 2x
            binarised = (np.asarray(frame.getchannel("A")) > 0).astype(np.uint8) * 255
            alpha2x = np.asarray(Image.fromarray(binarised, "L").resize((w * 2, h * 2), Image.NEAREST))
            rgba = np.dstack([np.asarray(rgb2x), alpha2x]).astype(np.uint8)
            dest = out_root(cfg) / f"scene_{scene:03d}" / f"room_{room:03d}"
            dest.mkdir(parents=True, exist_ok=True)
            name = f"frame_{i:03d}@2x.png"
            Image.fromarray(rgba, "RGBA").save(dest / name)
            names.append(name)
        status = "ok"
        if drifts and max(drifts) > ps["max_lf_diff"]:
            status = "rejected"     # the model drew something else: keep the 1996 art for the whole prop
            shutil.rmtree(dest, ignore_errors=True)
            names = []
        summary = {"status": status, "frames": len(names), "lf_diff": drifts,
                   "seconds": round(sum(seconds), 2) if seconds else 0.0}
        common.write_json(target / "record.json", {
            "scene": scene, "room": room, "name": obj.get("name", ""),
            "frames": names, "summary": summary})
        common.write_stamp(target, fingerprint, scene=scene, room=room)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return summary


def copy_into_pack(cfg: Config, pack: Path) -> int:
    pack = Path(pack)
    copied = 0
    for scene_dir in sorted(out_root(cfg).glob("scene_*")) if out_root(cfg).is_dir() else []:
        if not scene_dir.is_dir():
            continue
        for room_dir in sorted(scene_dir.glob("room_*")):
            if not room_dir.is_dir():
                continue
            for f in sorted(room_dir.glob("frame_*@2x.png")):
                target = pack / "sprites" / scene_dir.name / room_dir.name / f.name
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    target.unlink()  # may be an APFS clone of a shared pack file
                shutil.copy2(f, target)
                copied += 1
    return copied
