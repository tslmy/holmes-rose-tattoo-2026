"""`assemble`: one 2x room background per room for the playable pack.

Per scene, work/assemble/backgrounds/scene_NNN/:
  background@2x.png  the room's background at 2x. Either a redraw (the most ambitious QA-passed
                     backend x level, best QA score among equals, warped back to
                     the original layout with cv2.remap and filled from the ESRGAN
                     baseline where the picture does not reach) or the ESRGAN
                     baseline copied through unchanged (no candidate remaster).
  pick.json          the per-room choice (source, backend, level, score, why) plus
                     the job fingerprint and, for a redraw, the valid fraction
  room_NNN/          static room objects (single-frame room images), NNN = the
                    layer's image_index: frame_000@2x.png cut out of the room's own
                    2x background at the place the object is drawn, so a redrawn
                    room does not show 1996 object art under a 1996 object
  room_NNN/          animated room objects (multi-frame room images) whose art mostly
                    copies the background: each frame re-based on the 2x redraw, so a
                    redrawn room does not show 1996 object art; objects that are not
                    mostly background (a walker, a person) are left to the engine
  canim_NNN/         cutscene animations (cAnim NNN, zero-based): every frame re-based on the
                    2x background, the figure from the upscaled cAnim frames ([assemble]
                    canim_upscaled) or LANCZOS; stored unmirrored. The pack serves them as
                    sprites/scene_NNN/canim_NNN/frame_iii@2x.png

`[assemble] restore_source_objects` ("scene/name"): static objects a restore edit painted out of the plate;
their sprite is the pixels the edit removed from its source redraw (LMY-134).
`[assemble] redraw_overlays` ("scene/name"): animated overlays whose every frame is the redraw itself.

A room keeps the baseline unless some backend x level passes every QA gate AND
actually changes the picture (bakeoff_min_change): a redraw that barely moves the
picture is not a remaster. The choice follows the QA results, so a failed redraw
never blocks a room (this job depends only on the baseline).
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from .. import bakeoff, gated, plates, recut, roomgeom, sidecars
from ..config import Config
from ..jobs import JobSpec
from ..warp import GridWarp
from . import baseline, common, extract, geometry, prepare, qa, redraw_bg

NAME = "assemble"
SUMMARY = "One 2x background per room for the playable pack (the best redraw, else the ESRGAN baseline)"
CODE = [Path(__file__), Path(roomgeom.__file__), Path(recut.__file__)]
SCALE = 2


def out_root(cfg: Config) -> Path:
    return cfg.work / "assemble"


# Rooms the engine draws with palette haze (fog, smoke): the hires compositor cannot
# reproduce the original lookup table, so wherever the haze mask applies it shows the
# native 1996 pixels (scummvm-src engines/sherlock/README-haze-reference.md). Over a
# redraw those show as old-art streaks; over the ESRGAN baseline they blend in.
# The Phase 4 engine (fork branch claude/sherlock-engine-phase4) draws the haze in true colour, so
# with that engine these rooms can take a redraw: set [assemble] haze_baseline = [] in remaster.toml.
HAZE_ROOMS = frozenset({7, 8, 18, 53, 68})


def haze_baseline_rooms(cfg: Config) -> frozenset:
    """Haze rooms kept on the baseline: [assemble] haze_baseline, default all of HAZE_ROOMS."""
    value = cfg.section("assemble").get("haze_baseline")
    return HAZE_ROOMS if value is None else frozenset(int(v) for v in value)


def picture_space(cfg: Config, scene: int) -> bool:
    """Ship this room's redraw in picture space with geometry.json (LMY-72) instead of warping it back.

    [assemble] picture_space = true turns it on (needs the Phase 4 engine, which reads the warp); rooms in
    [assemble] warp_back_rooms and tinted rooms ([assemble] tint_rooms: the tint is matched in the original
    layout) keep the warped-back background.
    """
    section = cfg.section("assemble")
    if not section.get("picture_space"):
        return False
    keep = {int(s) for s in section.get("warp_back_rooms") or []} | {int(s) for s in section.get("tint_rooms") or []}
    return scene not in keep


def ship_background(scene: int, picture: Image.Image, warp: GridWarp,
                    warped_back: Image.Image) -> tuple[Image.Image, dict | None, str | None]:
    """The background for the pack and its geometry.json, or the warped-back image when the warp is unusable.

    Returns (background, geometry document or None, reason for falling back or None). Room sprites are cut
    from `warped_back` either way: the engine draws world layers in the original layout through the warp.
    """
    doc = roomgeom.geometry_sidecar(warp, scene)
    errors = sidecars.validate_geometry(doc)
    if errors:
        return warped_back, None, f"geometry.json invalid, warped back instead: {errors[0]}"
    return roomgeom.picture_for_pack(picture, warp), doc, None


def pick_room(cfg: Config, scene: int) -> dict:
    """Choose the room's source: the most ambitious QA-passing redraw that changes the
    picture, or the ESRGAN baseline when none qualifies or the room is a haze room kept on it."""
    if scene in haze_baseline_rooms(cfg):
        return {"scene": scene, "source": "baseline", "backend": None, "level": None, "score": None,
                "why": "haze room: the engine shows native 1996 pixels under the haze; keep the ESRGAN baseline"}
    min_change = cfg.threshold("bakeoff_min_change", 20.0)
    # redraws a human rejected by eye after QA passed them: "scene/backend/level"
    rejected = set(cfg.section("assemble").get("rejected") or [])
    # redraws a human accepted by eye although a QA gate failed them (the user's call): "scene/backend/level"
    accepted = set(cfg.section("assemble").get("accepted") or [])
    candidates = []
    for backend in redraw_bg.backends(cfg):
        for level in redraw_bg.levels(cfg):
            if f"{scene}/{backend}/{level}" in rejected:
                continue
            summary = _read(qa.job_dir(cfg, scene, backend, level) / "qa.json").get("summary", {})
            by_eye = f"{scene}/{backend}/{level}" in accepted
            if not (summary.get("status") == "ok" and (summary.get("pass") or by_eye)):
                continue
            final = geometry.job_dir(cfg, scene, backend, level) / "final.png"
            if not final.is_file():
                continue
            change = bakeoff.change_from_original(cfg, scene, final)
            # a by-eye pick may sit close to the original: a room that is dim in 1996 stays dim (LMY-47)
            if change is None or (change < min_change and not by_eye):
                continue
            candidates.append({"backend": backend, "level": level, "score": summary.get("score") or 0.0,
                               "change": change, "accepted": by_eye and not summary.get("pass")})
    if not candidates:
        return {"scene": scene, "source": "baseline", "backend": None, "level": None, "score": None,
                "why": "no QA-passing redraw changes the picture enough; keep the ESRGAN baseline"}
    best = max(candidates,
               key=lambda c: (bakeoff.LEVEL_RANK[redraw_bg.base_level(cfg, c["level"])], c["score"]))
    pick = {"scene": scene, "source": "redraw", "backend": best["backend"], "level": best["level"],
            "score": best["score"],
            "why": f"most ambitious level that passed (change {best['change']}, score {best['score']})"}
    if best["accepted"]:
        pick.update(accepted_by_eye=True, why=f"accepted by eye over a failed QA gate (change {best['change']})")
    return pick


def room_sprites(cfg: Config, scene: int, background: Image.Image, out_dir: Path, *,
                 redrawn: bool = False, source: Image.Image | None = None) -> list[dict]:
    """Cut each static room object out of the room's own 2x background.

    The engine draws every room object over the background; for a static object
    (its room image has one frame) the engine loads a replacement frame from
    <pack>/scene_NNN/room_NNN/frame_000@2x.png, NNN the layer's image_index.
    Cutting that frame out of the 2x background at the place the object is drawn
    makes it pixel-identical to what is under it. Written into
    out_dir/room_NNN/frame_000@2x.png; returns one record per file written.
    """
    plate = _read(prepare.out_root(cfg) / f"scene_{scene:03d}" / "plate.json")
    layers = plate.get("layers") or []
    boxes: dict[int, set] = {}
    for layer in layers:
        try:
            key = int(layer["image_index"])
        except (TypeError, ValueError):
            continue
        box = tuple(layer.get(k) for k in ("x", "y", "width", "height")) + (bool(layer.get("flipped")),)
        boxes.setdefault(key, set()).add(box)
    seen: set[int] = set()
    written: list[dict] = []
    for layer in layers:
        try:
            index = int(layer["image_index"])
        except (TypeError, ValueError):
            continue
        if len(boxes[index]) > 1:
            continue  # layers share this image_index at different places: one frame cannot fit both
        if index in seen:
            continue  # the same image at the same place (e.g. a sound trigger twice): cut once
        seen.add(index)
        frame = Path(layer["source"]) if Path(layer["source"]).is_absolute() else cfg.root / layer["source"]
        metadata = _read(frame.parent / "metadata.json")
        frame_count = metadata.get("frame_count")
        if frame_count is None:
            frame_count = len(metadata.get("frames") or [])
        if frame_count != 1 or not frame.is_file():
            continue  # animated, or the frame file is gone: never cut
        frame_img = Image.open(frame)
        size = (2 * frame_img.width, 2 * frame_img.height)
        x, y, w, h = (int(layer[k]) for k in ("x", "y", "width", "height"))
        cut = background.crop((2 * x, 2 * y, 2 * (x + w), 2 * (y + h)))
        if cut.size != size:
            cut = cut.resize(size, Image.LANCZOS)
        if layer.get("flipped"):
            cut = cut.transpose(Image.FLIP_LEFT_RIGHT)  # store it un-flipped; the engine flips on draw
        alpha = frame_img.getchannel("A").resize(size, Image.NEAREST)
        out_path = out_dir / f"room_{index:03d}" / "frame_000@2x.png"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        record = {"name": layer["name"], "image_index": index, "path": str(out_path)}
        lost = redrawn and f"{scene}/{layer['name']}" in (cfg.section("assemble").get("baseline_objects") or [])
        if source is not None and f"{scene}/{layer['name']}" in (
                cfg.section("assemble").get("restore_source_objects") or []):
            own = source_cut(source, background, alpha, x, y, resource=f"scene_{scene:03d}/room_{index:03d}")
        elif lost:
            above = layers[layers.index(layer) + 1:]
            cut = baseline_object(cfg, scene, background, alpha, x, y, flipped=bool(layer.get("flipped")),
                                  frame=frame_img, covered=covered_by(cfg, layer, above))
            own = {"frame": None, "record": {"applied": False, "reason": "baseline_objects: 1996 object"}}
        else:
            own = recut_frame(cfg, background, alpha, x, y, flipped=bool(layer.get("flipped")), redrawn=redrawn,
                              resource=f"scene_{scene:03d}/room_{index:03d}")
        if own["frame"] is not None:
            Image.fromarray(own["frame"], "RGBA").save(out_path)
            common.write_json(out_path.parent / "frames.json", own["frames_json"])
        else:
            Image.merge("RGBA", (*cut.convert("RGBA").split()[:3], alpha)).save(out_path)
        record["recut"] = own["record"]
        written.append(record)
    return written


def covered_by(cfg: Config, layer: dict, above: list[dict]) -> np.ndarray:
    """2x mask, over this layer's drawn box, of the pixels the later plate layers paint over."""
    out = Image.new("L", (2 * int(layer["width"]), 2 * int(layer["height"])))
    for other in above:
        src = Path(other["source"])
        src = src if src.is_absolute() else cfg.root / src
        if not src.is_file():
            continue
        a = Image.open(src).convert("RGBA").getchannel("A").resize(
            (2 * int(other["width"]), 2 * int(other["height"])), Image.NEAREST)
        if other.get("flipped"):
            a = a.transpose(Image.FLIP_LEFT_RIGHT)
        out.paste(255, (2 * (int(other["x"]) - int(layer["x"])), 2 * (int(other["y"]) - int(layer["y"]))), a)
    return np.asarray(out) > 127


def baseline_object(cfg: Config, scene: int, background: Image.Image, alpha: Image.Image, x: int, y: int, *,
                    flipped: bool, frame: Image.Image | None = None,
                    covered: np.ndarray | None = None) -> Image.Image:
    """The 1996 object (from the ESRGAN plate) for a layer whose object the redraw lost (LMY-124), brought to the
    redraw's local brightness around it. Returns the crop at the frame's 2x size, un-flipped."""
    base = Image.open(baseline.out_root(cfg) / f"scene_{scene:03d}" / "plate_esrgan.png").convert("RGB")
    sigma = float(cfg.section("assemble").get("baseline_object_sigma", 12))
    pad = int(3 * sigma)
    box = (2 * x - pad, 2 * y - pad, 2 * x + alpha.width + pad, 2 * y + alpha.height + pad)
    old = np.array(base.crop(box), np.float32)
    if frame is not None and covered is not None and covered.any():
        # where a later layer covers this one the plate shows that layer: take the object's own frame there
        # (the room 12 foolscap under the candlestick, LMY-127)
        own_art = frame.convert("RGB").resize(alpha.size, Image.LANCZOS)
        if flipped:
            own_art = own_art.transpose(Image.FLIP_LEFT_RIGHT)
        inner = old[pad:pad + alpha.height, pad:pad + alpha.width]
        inner[covered] = np.asarray(own_art, np.float32)[covered]
    new = np.asarray(background.convert("RGB").resize(base.size, Image.LANCZOS).crop(box), np.float32)
    mask = np.zeros(old.shape[:2], np.float32)
    own = np.asarray(alpha.transpose(Image.FLIP_LEFT_RIGHT) if flipped else alpha) > 0
    mask[pad:pad + alpha.height, pad:pad + alpha.width] = own
    # at most 1.3x: pale paper glared at 1.6x
    # brightness only: a per-channel match would shift the colours of 1996 art that is much redder than the redraw
    weights = np.array([0.299, 0.587, 0.114], np.float32)
    was, now = (np.repeat((v @ weights)[..., None], 3, axis=2) for v in (old, new))
    gain = (redraw_bg.match_to_surround(was, now, mask, sigma) + 1) / (was + 1)
    result = (old * np.clip(gain, 0.7, 1.3)).clip(0, 255)
    cut = Image.fromarray(result.round().astype(np.uint8)).crop((pad, pad, pad + alpha.width, pad + alpha.height))
    return cut.transpose(Image.FLIP_LEFT_RIGHT) if flipped else cut


def mattes_root(cfg: Config) -> Path | None:
    """[assemble] mattes: the soft-matte tree from the segmentation batch (work/mattes/README.md), or None."""
    value = cfg.section("assemble").get("mattes")
    if not value:
        return None
    path = Path(value)
    return path if path.is_absolute() else Path(cfg.root) / path


def matte_stamp(cfg: Config, scene: int) -> str:
    """Fingerprint input: every matte file of the scene (path, size, mtime), "" when mattes are off or absent."""
    root = mattes_root(cfg)
    if root is None or not (root / f"scene_{scene:03d}").is_dir():
        return ""
    base = root / f"scene_{scene:03d}"
    lines = []
    for p in sorted(base.rglob("*")):
        if p.is_file():
            st = p.stat()
            lines.append(f"{p.relative_to(base).as_posix()} {st.st_size} {int(st.st_mtime_ns)}")
    return "\n".join(lines)


def matte_compose(old: np.ndarray, plate: np.ndarray, R: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Composite the 1996 figure over the redraw with a soft matte; edge pixels lose the 1996 room's colour."""
    old = old.astype(float)
    plate = plate.astype(float)
    R = R.astype(float)
    a = np.asarray(a, dtype=float)[..., None]
    k = np.clip(a, 0.35, 1.0)
    edge = (a > 0.02) & (a < 0.98)
    fg = np.where(edge, np.clip((old - (1 - k) * plate) / k, 0, 255), old)
    out = fg * a + R * (1 - a)
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def held_objects(fr: np.ndarray, alpha: np.ndarray, ref: np.ndarray, matte: np.ndarray) -> np.ndarray:
    """The matte plus small bright things held next to the figure (notes, cards: LMY-140). The segmentation matte
    leaves them out, so the redraw behind would show through. Kept: 1996 pixels inside the sprite that are light
    (luma > 170), differ clearly from the 1996 room, and lie within 6 native px of the matte."""
    import cv2
    sh, sw = alpha.shape
    blur = lambda x: cv2.GaussianBlur(np.asarray(x, np.float32), (0, 0), 0.8)
    luma = fr[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    changed = (np.abs(blur(fr[..., :3]) - blur(ref[..., :3])).max(2) > 40) & (alpha > 0) & (luma > 170)
    near = cv2.resize(matte, (sw, sh), interpolation=cv2.INTER_AREA) > 128
    near = cv2.dilate(near.astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
    keep = (changed & near).astype(np.uint8)
    keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    if not keep.any():
        return matte
    up = cv2.resize(keep * 255, (2 * sw, 2 * sh), interpolation=cv2.INTER_NEAREST)
    up = cv2.GaussianBlur(up.astype(np.float32), (0, 0), 0.7)
    return np.maximum(matte.astype(np.float32), up).round().astype(np.uint8)


def matte_frame(fr: np.ndarray, alpha: np.ndarray, ref: np.ndarray, R: np.ndarray, old2x: np.ndarray | None,
                matte: np.ndarray) -> np.ndarray:
    """A cAnim frame rebuilt from its soft matte instead of _rebuild_frame's pixel masks."""
    sh, sw = alpha.shape
    size = (2 * sw, 2 * sh)
    if old2x is None:
        old2x = np.asarray(Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8), "RGB").resize(size, Image.LANCZOS))
    plate2x = np.asarray(Image.fromarray(np.clip(ref, 0, 255).astype(np.uint8), "RGB").resize(size, Image.LANCZOS))
    rgb = matte_compose(old2x, plate2x, R, held_objects(fr, alpha, ref, matte).astype(float) / 255.0)
    alpha2 = np.asarray(Image.fromarray(alpha.astype(np.uint8), "L").resize(size, Image.NEAREST))
    return np.dstack([rgb, alpha2]).astype(np.uint8)


def room_matte(cfg: Config, background: Image.Image, x: int, y: int, resource: str) -> dict | None:
    """A static room object cut by its soft matte, coloured from the current background; None without one."""
    root = mattes_root(cfg)
    if root is None:
        return None
    folder = root / resource
    if not (folder / "frame_000@2x.png").is_file() or not (folder / "frames.json").is_file():
        return None
    side = _read(folder / "frames.json")
    origin = ((side.get("frames") or {}).get("0") or {}).get("origin") or \
        (side.get("defaults") or {}).get("origin") or [0, 0]
    ox, oy = int(origin[0]), int(origin[1])
    matte = np.asarray(Image.open(folder / "frame_000@2x.png").convert("RGBA"))
    mh, mw = matte.shape[:2]
    bg = np.asarray(background.convert("RGB"))
    crop = np.zeros((mh, mw, 3), np.uint8)
    left, top = 2 * (x + ox), 2 * (y + oy)
    y0, x0 = max(top, 0), max(left, 0)
    y1, x1 = min(top + mh, bg.shape[0]), min(left + mw, bg.shape[1])
    if y1 > y0 and x1 > x0:
        crop[y0 - top:y1 - top, x0 - left:x1 - left] = bg[y0:y1, x0:x1]
    frames_json = {"version": 1, "resource": resource,
                   "defaults": {"origin": [0, 0], "alpha": "own", "graded": False},
                   "frames": {"0": {"origin": [ox, oy], "alpha": "own"}}}
    return {"frame": np.dstack([crop, matte[..., 3]]).astype(np.uint8), "frames_json": frames_json,
            "record": {"applied": True, "source": "matte", "origin": [ox, oy]}}


def recut_frame(cfg: Config, background: Image.Image, alpha: Image.Image, x: int, y: int, *,
                flipped: bool, redrawn: bool = True, resource: str = "room") -> dict:
    """Re-cut a static room object's alpha against the redraw (LMY-89, [assemble] recut = true).

    The object covers actors with its frame's alpha; the 1996 silhouette no longer matches the redraw's object,
    so the frame ships with the refined shape as an own-alpha frame (docs/sidecar-format.md: `alpha: own` and
    `origin`). Falls back to the native frame (returns frame None) when re-cutting is off, the layer is drawn
    flipped, the guard rejects the cut, or the frames.json would not validate.
    """
    off = {"frame": None, "frames_json": None}
    section = cfg.section("assemble")
    matted = room_matte(cfg, background, x, y, resource) if redrawn and not flipped else None
    if matted is not None:
        return matted
    if not section.get("recut") or not redrawn:
        return {**off, "record": None}  # off, or the 1996 picture: its objects already match their frames
    if flipped:
        return {**off, "record": {"applied": False, "reason": "flipped layer"}}
    img = np.asarray(background.convert("RGB"))
    H, W = img.shape[:2]
    prior = np.zeros((H, W), bool)
    a = np.asarray(alpha) > 0
    y0, x0 = 2 * y, 2 * x
    sy, sx = max(0, -y0), max(0, -x0)
    ch, cw = min(a.shape[0] - sy, H - max(0, y0)), min(a.shape[1] - sx, W - max(0, x0))
    if ch <= 0 or cw <= 0:
        return {**off, "record": {"applied": False, "reason": "off the room"}}
    prior[max(0, y0):max(0, y0) + ch, max(0, x0):max(0, x0) + cw] = a[sy:sy + ch, sx:sx + cw]
    pad = int(section.get("recut_pad", 20))
    new = recut.refine(img, prior, pad=pad)
    reason = recut.guard(prior, new)
    stats = {"old_px": int(prior.sum()) // 4, "removed_px": int((prior & ~new).sum()) // 4,
             "added_px": int((new & ~prior).sum()) // 4}
    if reason:
        return {**off, "record": {"applied": False, "reason": reason, **stats}}
    rgba, origin = recut.own_frame(img, new, x, y)
    doc = {"version": 1, "resource": resource, "defaults": {"origin": [0, 0], "alpha": "own", "graded": False},
           "frames": {"0": {"origin": origin, "alpha": "own"}}}
    errors = sidecars.validate_frames(doc)
    native = (alpha.width // 2, alpha.height // 2)
    errors += sidecars.check_extent((rgba.shape[1], rgba.shape[0]), 2, native)
    if not -64 <= origin[0] <= 64 or not -64 <= origin[1] <= 64:
        errors.append(f"origin {origin} outside +-64")
    if errors:
        return {**off, "record": {"applied": False, "reason": f"frames.json: {errors[0]}", **stats}}
    return {"frame": rgba, "frames_json": doc, "record": {"applied": True, "origin": origin, **stats}}


def source_cut(source: Image.Image, edited: Image.Image, alpha: Image.Image, x: int, y: int, *,
               resource: str) -> dict:
    """The own-alpha frame of an object a restore edit removed (LMY-134): the `source` pixels that differ from
    the `edited` room (both 2x, same layout) near the object's 2x frame `alpha` at logic (x, y), plus that frame's
    own silhouette: where the override leaves it open, the engine shows the 1996 object."""
    before = np.asarray(source.convert("RGB"))
    diff = np.abs(before.astype(np.int16) - np.asarray(edited.convert("RGB"), np.int16)).max(axis=-1) > 10
    H, W = diff.shape
    a = np.asarray(alpha) > 0
    near = np.zeros((H, W), np.uint8)
    y0, x0 = 2 * y, 2 * x
    sy, sx = max(0, -y0), max(0, -x0)
    ch, cw = min(a.shape[0] - sy, H - max(0, y0)), min(a.shape[1] - sx, W - max(0, x0))
    if ch > 0 and cw > 0:
        near[max(0, y0):max(0, y0) + ch, max(0, x0):max(0, x0) + cw] = a[sy:sy + ch, sx:sx + cw]
    mask = diff & (cv2.dilate(near, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))) > 0)
    if not mask.any():
        return {"frame": None, "frames_json": None,
                "record": {"applied": False, "reason": "source_cut: nothing removed"}}
    rgba, origin = recut.own_frame(before, mask | (near > 0), x, y)
    doc = {"version": 1, "resource": resource, "defaults": {"origin": [0, 0], "alpha": "own", "graded": False},
           "frames": {"0": {"origin": origin, "alpha": "own"}}}
    return {"frame": rgba, "frames_json": doc,
            "record": {"applied": True, "origin": origin, "reason": "source_cut"}}


def scaled_offset(offset: int, scale: int) -> int:
    """The engine's ImageFrame::sDrawXOffset for a frame offset at a given scale (256 = unscaled).

    scale 0 counts as 1; at 256 the offset passes through unchanged.
    """
    if scale == 256:
        return offset
    scale = scale or 1
    value = offset - 1 if scale >= 256 else offset
    result = value * 256 // scale
    return result + 1 if scale > 256 else result


def _cosine(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Cosine similarity of the per-pixel RGB vectors a and b (both (h, w, 3) int/float).

    +1 is added to both to avoid zero vectors; the result is (h, w).
    """
    a = a.astype(np.float64) + 1.0
    b = b.astype(np.float64) + 1.0
    dot = np.sum(a * b, axis=-1)
    return dot / (np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1) + 1e-12)


def _frame_masks(fr: np.ndarray, ref: np.ndarray, alpha: np.ndarray, tolerance: int,
                 shift_tolerance: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Classify a 1x frame's pixels as background-copy (`same`), a brightness-only
    change (`tint`) or a small-delta change (`shift`) relative to the plate under it;
    everything else keeps old art. `shift` pixels differ by at most `shift_tolerance`
    per channel but are neither a copy nor a brightness change; they do not count
    towards the background fraction."""
    a = alpha > 0
    fr = fr.astype(int)
    ref = ref.astype(int)
    maxdiff = np.max(np.abs(fr - ref), axis=-1)
    same = a & (maxdiff <= tolerance)
    lum = (fr.sum(axis=-1) + 3) / (ref.sum(axis=-1) + 3)
    tint = a & ~same & (_cosine(fr, ref) >= 0.98) & (lum >= 0.2) & (lum <= 5.0)
    shift = a & ~same & ~tint & (maxdiff <= shift_tolerance)
    return same, tint, shift


def _rebuild_frame(fr: np.ndarray, alpha: np.ndarray, ref: np.ndarray, same: np.ndarray, tint: np.ndarray,
                   shift: np.ndarray, R: np.ndarray, old2x: np.ndarray | None = None) -> np.ndarray:
    """One frame at 2x (RGBA uint8, 2*sh x 2*sw) rebuilt on the redraw region R (2*sh x 2*sw x 3).

    Old art (pixels in no class) is old2x when given, else the 1x frame upscaled LANCZOS; `same` pixels take
    R, `tint` pixels take R times the frame/plate ratio, `shift` pixels take R plus the frame-plate delta.
    Masks, the delta and alpha are upscaled NEAREST."""
    sh, sw = fr.shape[:2]
    size = (2 * sw, 2 * sh)
    R = R.astype(float)

    def up_mask(m: np.ndarray) -> np.ndarray:
        return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize(size, Image.NEAREST), dtype=bool)

    if old2x is not None:
        rgb = old2x[..., :3].astype(float)
    else:
        rgb = np.asarray(Image.fromarray(fr.astype(np.uint8)).resize(size, Image.LANCZOS)).astype(float)
    if same.any():
        rgb = np.where(up_mask(same)[..., None], R, rgb)
    if tint.any():
        ratio = (fr.astype(np.float64) + 1.0) / (ref.astype(np.float64) + 1.0)
        ratio2 = ratio.repeat(2, axis=0).repeat(2, axis=1)
        rgb = np.where(up_mask(tint)[..., None], np.clip(R * ratio2, 0, 255), rgb)
    if shift.any():
        # the frame's delta as an int, upscaled NEAREST per channel (offset to stay unsigned)
        delta2 = np.asarray(Image.fromarray(np.clip(128 + (fr - ref).astype(np.int32), 0, 255).astype(np.uint8))
                            .resize(size, Image.NEAREST)).astype(np.int32) - 128
        rgb = np.where(up_mask(shift)[..., None], np.clip(R + delta2, 0, 255), rgb)
    alpha2 = np.asarray(Image.fromarray(alpha).resize(size, Image.NEAREST))
    return np.dstack([rgb.clip(0, 255).astype(np.uint8), alpha2])


def smooth_overlay(fr: np.ndarray, alpha: np.ndarray, ref: np.ndarray, R: np.ndarray) -> np.ndarray:
    """A light or shadow overlay as the redraw times the frame's smoothed, bounded brightness change (LMY-125):
    no 1996 pixel survives, so dithered glow edges cannot show as black or coloured junk. RGBA at 2x."""
    size = (2 * fr.shape[1], 2 * fr.shape[0])
    weights = np.array([0.299, 0.587, 0.114])
    was, now = (cv2.GaussianBlur((v @ weights).astype(np.float32), (0, 0), 2.0) for v in (ref, fr))
    gain = np.clip((now + 8) / (was + 8), 0.8, 1.25)
    gain = np.asarray(Image.fromarray(gain.astype(np.float32)).resize(size, Image.BILINEAR))
    alpha2 = np.asarray(Image.fromarray(alpha).resize(size, Image.NEAREST))
    return np.dstack([(R * gain[..., None]).clip(0, 255).round().astype(np.uint8), alpha2])


def ambience_sprites(cfg: Config, scene: int, background: Image.Image, out_dir: Path, *,
                     tolerance: int = 8, min_bg_fraction: float = 0.2,
                     shift_tolerance: int = 24) -> list[dict]:
    """Re-base each animated room object's frames on the room's own 2x background.

    The engine draws animated room objects (lights, steam, dials, shadows, fans)
    from 1996 frames that mostly copy the background under them; on a redrawn room
    they show as old-art rectangles. For each frame the pixels that match the
    original plate take the redraw, the pixels that only change brightness (a
    glow, a shadow) take the redraw scaled by the same per-channel ratio, the
    pixels that differ only a little (a water shimmer, a hue nudge within
    `shift_tolerance`) take the redraw plus their per-channel delta, and the rest
    keep the old art, upscaled. Objects drawn scaled (scale_val != 256, e.g. a
    doorman) are handled too: the engine draws a frame of size (sw, sh) at
    position + (scaled_offset, scaled_offset) with size (sw * 256 // s,
    sh * 256 // s), so the redraw region is cut out of that box and resampled to
    the frame's 2x size. Objects that are not mostly background (a walker, a
    person; small-delta pixels do not count as background) are left to the
    engine. Written into out_dir/room_NNN/frame_iii@2x.png; returns one record
    per object written, including its scale. Objects named in `[assemble] despeckle`
    ("scene/object name") take the redraw even on opaque pixels that keep the old art,
    so the 1996 dither flecks of a shadow do not show as specks on the redraw.
    """
    plate_path = prepare.out_root(cfg) / f"scene_{scene:03d}" / "plate.png"
    meta_path = extract.scene_dir(cfg, "rooms", scene) / "metadata.json"
    if not meta_path.is_file():
        return []
    metadata = _read(meta_path)
    objects = metadata.get("objects") or []
    sprite_root = extract.scene_dir(cfg, "room-sprites", scene)
    plate = np.asarray(Image.open(plate_path).convert("RGB"), dtype=np.int32)
    plate_h, plate_w = plate.shape[:2]

    def object_scale(obj: dict) -> int:
        """The object's draw scale (256 = unscaled); missing or 0 means 256."""
        return int(obj.get("scale_val", plates.SCALE_THRESHOLD) or plates.SCALE_THRESHOLD)

    def frame_boxes(obj: dict, frames: list[dict]) -> list[tuple[int, int, int, int] | None] | None:
        """(x0, y0, w, h) per frame at the frame's own resolution, aligned with `frames`
        (None for an invalid placeholder); None overall if a valid frame's drawn box
        leaves the plate or no frame is valid. For a scaled object (s != 256) the box
        is the drawn size (sw * 256 // s, sh * 256 // s) at position + scaled_offset,
        as the engine draws it."""
        pos = obj.get("position") or {}
        scale = object_scale(obj)
        boxes = []
        for f in frames:
            if f.get("invalid_placeholder"):
                boxes.append(None)
                continue
            sw, sh = int(f.get("width", 0)), int(f.get("height", 0))
            if sw <= 0 or sh <= 0:
                return None
            w, h = sw * 256 // scale, sh * 256 // scale
            x0 = int(pos.get("x", 0)) + scaled_offset(int(f.get("offset_x", 0)), scale)
            y0 = int(pos.get("y", 0)) + scaled_offset(int(f.get("offset_y", 0)), scale)
            if x0 < 0 or y0 < 0 or x0 + w > plate_w or y0 + h > plate_h:
                return None
            boxes.append((x0, y0, w, h))
        return boxes if any(b is not None for b in boxes) else None

    def eligible(obj: dict) -> int | None:
        """The object's image_index if it is a candidate room object (any story state), else None."""
        if obj.get("sprite_type") != "active_bg_shape":
            return None
        if object_scale(obj) <= 0:
            return None
        try:
            return int(obj.get("image_index", 0))
        except (TypeError, ValueError):
            return None

    written: list[dict] = []
    used: dict[int, int] = {}
    for obj in objects:
        index = eligible(obj)
        if index is not None:
            used[index] = used.get(index, 0) + 1
    for obj in objects:
        index = eligible(obj)
        if index is None:
            continue
        if used.get(index, 0) > 1:
            continue  # two objects share this image_index: ambiguous which one is which
        # Objects of other story states (a cover that appears later, a door shut in another chapter)
        # are not in the plate, so room_sprites cannot cut them; re-base them like animated ones.
        other_state = not plates.flags_pass(obj)
        room_dir = sprite_root / f"room_{index:03d}"
        frames = _read(room_dir / "metadata.json").get("frames") or []
        if not frames or (len(frames) == 1 and not other_state):
            continue  # static in this state (room_sprites' job) or missing
        if (out_dir / f"room_{index:03d}").exists():
            continue  # already written (room_sprites)
        boxes = frame_boxes(obj, frames)
        if not boxes:
            continue
        scale = object_scale(obj)

        # Pass 1, at the frame's own resolution: classify each valid frame against the
        # plate under its drawn box (plate sampled nearest at the frame's resolution)
        # and count the background fraction (copies plus brightness-only changes).
        analysis = []
        total_same = total_opaque = 0
        for i, (f, box) in enumerate(zip(frames, boxes)):
            if box is None:
                analysis.append(None)
                continue
            x0, y0, w, h = box
            sw, sh = int(f.get("width", 0)), int(f.get("height", 0))
            frame_path = room_dir / (f.get("file") or f"frame_{i:03d}.png")
            if not frame_path.is_file():
                analysis.append(None)
                continue
            img = Image.open(frame_path).convert("RGBA")
            arr = np.asarray(img)
            fr = arr[..., :3].astype(np.int32)
            alpha = arr[..., 3]
            ref = plate[np.ix_(y0 + np.arange(sh) * h // sh, x0 + np.arange(sw) * w // sw)]
            same, tint, shift = _frame_masks(fr, ref, alpha, tolerance, shift_tolerance)
            if f"{scene}/{obj.get('name', '')}" in (cfg.section("assemble").get("despeckle") or []):
                same = same | (alpha > 0) & ~tint & ~shift
            total_same += int(same.sum())
            total_opaque += int((alpha > 0).sum())
            analysis.append((fr, alpha, ref, same, tint, shift))
        if total_opaque == 0 or total_same / total_opaque < min_bg_fraction:
            continue  # mostly its own art (a walker or person): leave it to the engine

        # Pass 2, at 2x: rebuild each frame on the redraw and save it.
        out_dir_room = out_dir / f"room_{index:03d}"
        out_dir_room.mkdir(parents=True, exist_ok=True)
        count = 0
        for i, (f, item) in enumerate(zip(frames, analysis)):
            if item is None:
                continue
            fr, alpha, ref, same, tint, shift = item
            x0, y0, w, h = boxes[i]
            sw, sh = int(f.get("width", 0)), int(f.get("height", 0))
            R = np.asarray(background.convert("RGB").crop((2 * x0, 2 * y0, 2 * x0 + 2 * w, 2 * y0 + 2 * h)))
            if (w, h) != (sw, sh):  # scaled: resample the drawn box to the frame's 2x size
                R = np.asarray(Image.fromarray(R).resize((2 * sw, 2 * sh), Image.LANCZOS))
            if f"{scene}/{obj.get('name', '')}" in (cfg.section("assemble").get("redraw_overlays") or []):
                out = smooth_overlay(fr, alpha, fr, R)  # no brightness change: the redraw as it is
            elif f"{scene}/{obj.get('name', '')}" in (cfg.section("assemble").get("smooth_overlays") or []):
                out = smooth_overlay(fr, alpha, ref, R)
            else:
                out = _rebuild_frame(fr, alpha, ref, same, tint, shift, R)
            Image.fromarray(out, "RGBA").save(out_dir_room / f"frame_{i:03d}@2x.png")
            count += 1
        if count:
            written.append({"name": obj.get("name", ""), "image_index": index, "scale": scale, "frames": count,
                            "bg_fraction": round(total_same / total_opaque, 3), "dir": str(out_dir_room),
                            "other_state": other_state})
    return written


def _open3(mask: np.ndarray) -> np.ndarray:
    """Morphological opening of a boolean mask with a 3x3 square (outside the frame counts as set, so
    regions touching the frame edge are not eroded from that side)."""
    m = Image.fromarray(np.pad(mask, 1, constant_values=True).astype(np.uint8) * 255)
    m = m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    return (np.asarray(m) > 0)[1:-1, 1:-1] & mask


def canim_sprites(cfg: Config, scene: int, background: Image.Image, out_dir: Path, *,
                  tolerance: int = 8, shift_tolerance: int = 24) -> list[dict]:
    """Re-base each cutscene animation (cAnim) frame on the room's own 2x background.

    cAnims (Holmes picking something up, a door opening) are drawn at the cAnim's position + each frame's
    offset (scaled like room objects) and copy much of the 1996 room behind the figure; without an
    override they show old-art rectangles on a redrawn room. Each valid frame is rebuilt like an animated
    room object (see _rebuild_frame), with two differences: brightness-only (tint)
    matches are old art, and background pixels must form regions at least 3 px wide (_open3). Background
    pixels take the redraw, the figure keeps old art, taken
    from the upscaled cAnim frames under [assemble] canim_upscaled when one exists at the frame's 2x size.
    Pixels drawn outside the plate are old art. The engine mirrors a cAnim whose flags & 4 on draw, so its
    reference and redraw region are mirrored and the output is stored unmirrored. Every valid frame is
    written (no background-fraction gate: the engine has no other override for cAnims), to
    out_dir/canim_NNN/frame_iii@2x.png; returns one record per cAnim written.
    """
    canim_root = extract.scene_dir(cfg, "canimations", scene)
    if not canim_root.is_dir():
        return []
    plate = np.asarray(Image.open(prepare.out_root(cfg) / f"scene_{scene:03d}" / "plate.png").convert("RGB"),
                       dtype=np.int32)
    plate_h, plate_w = plate.shape[:2]
    bg = background.convert("RGB")
    upscaled = cfg.raw.get("assemble", {}).get("canim_upscaled")
    up_root = None
    if upscaled:
        up_root = Path(upscaled) if Path(upscaled).is_absolute() else cfg.root / upscaled
        up_root = up_root / f"scene_{scene:03d}"
    m_root = mattes_root(cfg)
    written: list[dict] = []
    for cdir in sorted(canim_root.glob("canim_*")):
        try:
            number = int(cdir.name.split("_")[1])
        except (IndexError, ValueError):
            continue
        meta = _read(cdir / "metadata.json")
        anim = meta.get("animation") or {}
        pos = anim.get("position") or {}
        scale = int(anim.get("scale_val", plates.SCALE_THRESHOLD) or plates.SCALE_THRESHOLD)
        flipped = bool(int(anim.get("flags", 0) or 0) & 4)
        out_sub = out_dir / f"canim_{number:03d}"
        count = total_bg = total_opaque = matted = 0
        for i, f in enumerate(meta.get("frames") or []):
            if f.get("invalid_placeholder"):
                continue
            sw, sh = int(f.get("width", 0)), int(f.get("height", 0))
            frame_path = cdir / (f.get("file") or f"frame_{i:03d}.png")
            if sw <= 0 or sh <= 0 or not frame_path.is_file():
                continue
            arr = np.asarray(Image.open(frame_path).convert("RGBA"))
            fr = arr[..., :3].astype(np.int32)
            alpha = arr[..., 3]
            w, h = sw * 256 // scale, sh * 256 // scale
            x0 = int(pos.get("x", 0)) + scaled_offset(int(f.get("offset_x", 0)), scale)
            y0 = int(pos.get("y", 0)) + scaled_offset(int(f.get("offset_y", 0)), scale)
            ys = y0 + np.arange(sh) * h // sh
            xs = x0 + np.arange(sw) * w // sw
            if flipped:
                xs = xs[::-1]
            inside = ((ys >= 0) & (ys < plate_h))[:, None] & ((xs >= 0) & (xs < plate_w))[None, :]
            ref = plate[np.ix_(np.clip(ys, 0, plate_h - 1), np.clip(xs, 0, plate_w - 1))]
            same, tint, shift = _frame_masks(fr, ref, alpha, tolerance, shift_tolerance)
            # A cAnim figure moves over the room (a coat, a swinging door): a brightness-only match is more
            # often a changed object than a glow, and single figure pixels can match the plate by chance.
            # Keep only exact/small-delta background in regions at least 3 px wide; the rest is old art.
            keep = _open3((same | shift) & inside)
            same, shift = same & keep, shift & keep
            tint = np.zeros_like(same)
            R = np.asarray(bg.crop((2 * x0, 2 * y0, 2 * (x0 + w), 2 * (y0 + h))))
            if (w, h) != (sw, sh):
                R = np.asarray(Image.fromarray(R).resize((2 * sw, 2 * sh), Image.LANCZOS))
            if flipped:
                R = R[:, ::-1]
            old2x = None
            if up_root is not None:
                up_path = up_root / cdir.name / f"frame_{i:03d}@2x.png"
                if up_path.is_file():
                    up = Image.open(up_path)
                    if up.size == (2 * sw, 2 * sh):
                        old2x = np.asarray(up.convert("RGB"))
            matte_path = (m_root / f"scene_{scene:03d}" / cdir.name / f"frame_{i:03d}@2x.png"
                          if m_root is not None else None)
            matte_img = Image.open(matte_path) if matte_path is not None and matte_path.is_file() else None
            if matte_img is not None and matte_img.size == (2 * sw, 2 * sh):
                out = matte_frame(fr, alpha, ref, R, old2x, np.asarray(matte_img.convert("L")))
                matted += 1
            else:
                out = _rebuild_frame(fr, alpha, ref, same, tint, shift, R, old2x)
            out_sub.mkdir(parents=True, exist_ok=True)
            Image.fromarray(out, "RGBA").save(out_sub / f"frame_{i:03d}@2x.png")
            count += 1
            total_bg += int((same | tint).sum())
            total_opaque += int((alpha > 0).sum())
        if count:
            written.append({"name": anim.get("name", ""), "canim": number, "frames": count, "flipped": flipped,
                            "scale": scale, "matted": matted,
                            "bg_fraction": round(total_bg / total_opaque, 3) if total_opaque else 0.0})
    return written


def warp_back(picture: Image, warp: GridWarp, out_size: tuple[int, int], fill: Image) -> tuple[Image, np.ndarray]:
    """Pull the redraw back to the original layout at `out_size`.

    For each output pixel, the original point (x, y) is warped forward to its
    position in the redraw's picture and the picture is sampled there; pixels
    whose position falls outside the picture are invalid and take the fill image.
    Returns (image, valid), valid a bool array of shape (height, width).
    """
    import cv2

    out_w, out_h = out_size
    pw, ph = picture.size
    ys, xs = np.mgrid[0:out_h, 0:out_w].astype(float)
    x = (xs + 0.5) * warp.width / out_w
    y = (ys + 0.5) * warp.height / out_h
    pts = np.stack([x.ravel(), y.ravel()], axis=1)
    picture_pos = warp.forward(pts)  # (out_h * out_w, 2), picture px
    map_x = (picture_pos[:, 0] - 0.5).reshape(out_h, out_w).astype(np.float32)
    map_y = (picture_pos[:, 1] - 0.5).reshape(out_h, out_w).astype(np.float32)
    valid = (picture_pos[:, 0] >= 0) & (picture_pos[:, 0] <= pw) \
        & (picture_pos[:, 1] >= 0) & (picture_pos[:, 1] <= ph)
    valid = valid.reshape(out_h, out_w)
    arr = np.asarray(picture.convert("RGB"))
    result = cv2.remap(arr, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if not valid.all():
        fill_arr = np.asarray(fill.convert("RGB").resize((out_w, out_h)))
        result[~valid] = fill_arr[~valid]
    return Image.fromarray(result), valid


def _qa_texts(cfg: Config, scene: int) -> list[str]:
    """The text of every existing qa.json for the scene, all backends x levels."""
    texts = []
    for backend in redraw_bg.backends(cfg):
        for level in redraw_bg.levels(cfg):
            path = qa.job_dir(cfg, scene, backend, level) / "qa.json"
            if path.is_file():
                texts.append(path.read_text(encoding="utf-8"))
    return texts


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def plan(cfg: Config, args: argparse.Namespace) -> list[JobSpec]:
    specs = []
    for scene in common.resolve_scenes(cfg, args.scenes, args.all):
        base = baseline.out_root(cfg) / f"scene_{scene:03d}"
        fp = common.fingerprint(*_qa_texts(cfg, scene), cfg.section("assemble"), cfg.section("clean_plates"),
                                cfg.work / "clean-plates" / f"scene_{scene:03d}" / "clean.png",
                                common.read_stamp(base).get("fingerprint"), matte_stamp(cfg, scene), *CODE)
        specs.append(JobSpec(NAME, f"room/{scene:03d}", {"scene": scene}, fp,
                             after=[f"baseline:scene/{scene:03d}"]))
    return specs


def tint_to_original(result: Image.Image, original: Image.Image, radius: float = 14.0) -> Image.Image:
    """Give a redraw the original's colour cast where the original carries it.

    For rooms whose 1996 art is deliberately tinted (room 81, the red twin of card room 71), which the
    redraw model paints in natural colour. The tint is the median Lab a/b of the original; wherever the
    original's (smoothed) a/b lies within `radius` of it, the redraw takes the original's a/b and keeps its
    own lightness. Parts of the original in other colours (room 81's natural-colour card inset) keep the
    redraw's colour; the mask is feathered. `result` is in the original's layout (assemble warps back)."""
    import cv2

    def lab(img: Image.Image) -> np.ndarray:
        return cv2.cvtColor(np.asarray(img.convert("RGB"), np.float32) / 255.0, cv2.COLOR_RGB2LAB)

    r = lab(result)
    o = lab(original.resize(result.size, Image.LANCZOS))
    sigma = max(1.0, result.width / 320)
    o_ab = cv2.GaussianBlur(o[..., 1:], (0, 0), sigma)
    tint = np.median(o_ab.reshape(-1, 2), axis=0)
    dist = np.linalg.norm(o_ab - tint, axis=-1)
    mask = np.clip((radius * 1.5 - dist) / (radius * 0.5), 0.0, 1.0)  # 1 within radius, 0 beyond 1.5x
    mask = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigma * 2)[..., None]
    r[..., 1:] = mask * o_ab + (1 - mask) * r[..., 1:]
    rgb = cv2.cvtColor(r, cv2.COLOR_LAB2RGB)
    return Image.fromarray(np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8))


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    scene = int(params["scene"])
    pick = pick_room(cfg, scene)
    base_img = Image.open(baseline.out_root(cfg) / f"scene_{scene:03d}" / "plate_esrgan.png").convert("RGB")
    target = out_root(cfg) / "backgrounds" / f"scene_{scene:03d}"
    if common.up_to_date(target, fingerprint):
        return {**(json.loads((target / "pick.json").read_text(encoding="utf-8"))) | {"skipped": True}}
    valid_fraction = None
    shipped, geometry_doc = None, None
    from . import clean_plates  # imports this module

    # LMY-94: the room without its story-flag-gated objects; `original` keeps them for their sprites.
    clean = clean_plates.cleaned(cfg, scene, pick)
    original = None
    source_back = None
    if pick["source"] == "redraw":
        out_size = (base_img.width, base_img.height)
        sidecar = _read(geometry.job_dir(cfg, scene, pick["backend"], pick["level"]) / "geometry.json")
        if sidecar.get("original_size"):
            out_size = (int(sidecar["original_size"][0]) * SCALE, int(sidecar["original_size"][1]) * SCALE)
        warp = GridWarp.from_json(sidecar["warp"])
        picture = Image.open(geometry.job_dir(cfg, scene, pick["backend"], pick["level"]) / "final.png").convert("RGB")
        spec = redraw_bg.restore_spec(cfg, scene)
        if (spec and redraw_bg.variant(cfg, pick["level"])["restore"]
                and any(str(n).startswith(f"{scene}/")
                        for n in cfg.section("assemble").get("restore_source_objects") or [])):
            before = redraw_bg.job_dir(cfg, scene, pick["backend"], str(spec["source"])) / "redraw.png"
            before = Image.open(before).convert("RGB")
            if before.size != picture.size:
                before = before.resize(picture.size, Image.LANCZOS)
            source_back, _ = warp_back(before, warp, out_size, base_img)
        if clean:
            kept = clean.with_name("kept.png")
            original, _ = warp_back(Image.open(kept).convert("RGB") if kept.is_file() else picture, warp,
                                    out_size, base_img)
            picture = Image.open(clean).convert("RGB")
        result, valid = warp_back(picture, warp, out_size, base_img)
        valid_fraction = round(float(valid.mean()), 4)
        if scene in {int(s) for s in cfg.section("assemble").get("tint_rooms") or []}:
            result = tint_to_original(result, base_img)
            original = tint_to_original(original, base_img) if original else None
            source_back = tint_to_original(source_back, base_img) if source_back else None
            pick = {**pick, "tinted": True}
        if picture_space(cfg, scene):
            shipped, geometry_doc, fallback = ship_background(scene, picture, warp, result)
            pick = {**pick, "picture_space": geometry_doc is not None,
                    **({"max_stretch": geometry_doc["max_stretch"]} if geometry_doc else {}),
                    **({"picture_space_fallback": fallback} if fallback else {})}
    else:
        result = base_img
        if clean:
            original, result = base_img, Image.open(clean).convert("RGB")
    tmp = common.scratch_dir(cfg, f"assemble-{scene}")
    (shipped or result).save(tmp / "background@2x.png")
    if geometry_doc is not None:
        common.write_json(tmp / "geometry.json", geometry_doc)
    sprites = room_sprites(cfg, scene, result, tmp, redrawn=pick["source"] == "redraw", source=source_back)
    # Animated and cutscene frames take the redraw where they match the 1996 plate, which has the gated
    # objects: those pixels depict them, so they come from the uncleaned picture (LMY-94).
    ambience = ambience_sprites(cfg, scene, original or result, tmp)
    canims = canim_sprites(cfg, scene, original or result, tmp)
    if original is not None:
        kept = common.scratch_dir(cfg, f"assemble-{scene}-gated")
        room_sprites(cfg, scene, original, kept, redrawn=pick["source"] == "redraw")
        pick = {**pick, "cleaned": True,
                "gated_sprites": gated.restore_dirs(tmp, kept, clean_plates.gated_images(cfg, scene))}
        shutil.rmtree(kept)
    record = {**pick, "fingerprint": fingerprint, **({"valid_fraction": valid_fraction} if valid_fraction is not None else {})}
    if sprites:
        record["room_sprites"] = [w["name"] for w in sprites]
        recuts = {f"{w['image_index']:03d} {w['name']}": w["recut"] for w in sprites if w.get("recut")}
        if recuts:
            record["recut"] = recuts
    if ambience:
        record["ambience_sprites"] = [w["name"] for w in ambience]
    if canims:
        record["canims"] = [w["name"] for w in canims]
    common.write_json(tmp / "pick.json", record)
    common.install_dir(tmp, target)
    return record
