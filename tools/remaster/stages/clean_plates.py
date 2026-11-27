"""`clean-plates`: paint story-flag-gated objects out of the room backgrounds (LMY-94).

The redraws come from 1996 plates with every story flag off, so objects that vanish with story state
are painted into them. Per room with such objects, work/clean-plates/scene_NNN/:
  clean.png    the room without them: for a redrawn room the geometry stage's picture (picture space),
               for a baseline room the 2x ESRGAN plate (original layout)
  mask.png     what was repainted (same size)
  kept.png     with extra_boxes only: the redraw with just those repainted, for the gated sprites
  record.json  the source pick, the gated objects, settings
A redrawn room gets the 1996 background (plus the non-gated objects) warped into the footprint, which an
edit pass on the image server then repaints as photographic detail; only the footprint is taken back. A
baseline room gets the ESRGAN upscale of the same clean 1996 plate in the footprint. `assemble` takes
clean.png as the room's background and still cuts the gated objects' sprites from the uncleaned picture,
so the engine draws them only while the story shows them. `[clean_plates] extra_boxes` repaints further
logic-space boxes the same way (redraw inventions: LMY-95). work/clean-plates/gated_objects.json lists
every flag-gated object of every room (`painted` = baked into the 1996 plate,
`cleaned` = removing it changes the picture, so this stage paints it out).
`[clean_plates] state_objects` names objects that are not story-flag-gated but change with story
state (a door that opens): they are cleaned out like gated ones. `[clean_plates] not_gated` names flag-gated
objects that are in the room in every state, so they stay (room 4's wagon). `cleaned()` refuses a clean.png
whose inputs changed: a re-drawn source, a record.json that no longer matches room_layers/extra_boxes,
or a stamp from before this check.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .. import dedither, gated, imagegen, plates
from ..config import Config
from ..jobs import JobSpec
from ..warp import GridWarp
from . import assemble, baseline, common, extract, geometry, prepare

NAME = "clean-plates"
SUMMARY = "Paint story-flag-gated objects out of room backgrounds (their sprites keep them)"
CODE = [Path(__file__), Path(gated.__file__)]
SCALE = 2
PROMPT = ("Part of this photograph is a blurry, low-resolution computer-rendered patch. Repaint only that patch "
          "as sharp photographic detail matching the rest of the picture. Keep everything the patch shows at "
          "exactly the same place, shape and size, including pieces of timber and other things lying about, and keep "
          "the same lighting and darkness. Speckles and dither noise are rendering artefacts, not objects: render "
          "those surfaces smooth. Change nothing else. Add nothing: no people, no animals, no new objects, no "
          "new light.")


def settings(cfg: Config) -> dict:
    return cfg.section("clean_plates")


def out_root(cfg: Config) -> Path:
    return cfg.work / "clean-plates"


def _metadata(cfg: Config, scene: int) -> dict:
    path = extract.scene_dir(cfg, "rooms", scene) / "metadata.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def room_layers(cfg: Config, scene: int) -> tuple[list, list]:
    """(gated, rest) static plate layers of the room. `gated` holds only the flag-gated layers whose removal
    changes the 1996 picture: many have a never-gated twin (same image, same place) or are already part of
    background.png, and then the engine shows them whatever the flags say."""
    metadata = _metadata(cfg, scene)
    layers, _ = plates.plan_layers(metadata, extract.scene_dir(cfg, "room-sprites", scene), static_only=True)
    flagged, _ = gated.split_layers(layers, metadata)
    names = set(state_objects(cfg, scene))
    always = set((settings(cfg).get("not_gated") or {}).get(str(scene), []))
    candidates = [layer for layer in layers
                  if (layer in flagged or layer.name in names) and layer.name not in always]
    rest = [layer for layer in layers if layer not in candidates]
    if not candidates:
        return [], rest
    bg = Image.open(extract.scene_dir(cfg, "rooms", scene) / "background.png").convert("RGB")
    full, without = (np.asarray(plates.build_plate(bg, group)[0], dtype=np.int16) for group in (layers, rest))
    changed = np.abs(full - without).max(axis=-1) > 16
    keep = []
    for layer in candidates:
        own = gated.footprint([layer], bg.size, scale=1)
        if own.any() and changed[own].mean() >= float(settings(cfg).get("min_visible", 0.15)):
            keep.append(layer)
    return keep, [layer for layer in layers if layer not in keep]


def extra_boxes(cfg: Config, scene: int) -> list:
    return (settings(cfg).get("extra_boxes") or {}).get(str(scene), [])


def state_objects(cfg: Config, scene: int) -> list:
    return (settings(cfg).get("state_objects") or {}).get(str(scene), [])


def source_path(cfg: Config, scene: int, pick: dict) -> Path:
    """The picture clean-plates reads for this room's pick (redraw final.png, else the ESRGAN plate)."""
    return (geometry.job_dir(cfg, scene, pick["backend"], pick["level"]) / "final.png"
            if pick["source"] == "redraw"
            else baseline.out_root(cfg) / f"scene_{scene:03d}" / "plate_esrgan.png")


def gated_images(cfg: Config, scene: int) -> list[int]:
    """image_index of every object whose sprite must keep coming from the uncleaned picture."""
    return sorted({layer.image_index for layer in room_layers(cfg, scene)[0]})


def cleaned(cfg: Config, scene: int, pick: dict) -> Path | None:
    """clean.png for this room when [clean_plates] applies to it; None when the room needs none."""
    if not settings(cfg).get("enabled") or not (room_layers(cfg, scene)[0] or extra_boxes(cfg, scene)):
        return None
    target = out_root(cfg) / f"scene_{scene:03d}"
    stamp = common.read_stamp(target)
    path = target / "clean.png"
    if not path.is_file() or any(stamp.get(k) != pick.get(k) for k in ("source", "backend", "level")):
        raise RuntimeError(f"room {scene} needs `remaster clean-plates` for its current pick")
    source = source_path(cfg, scene, pick)
    source_sha = common.sha256_file(source)
    if stamp.get("source_sha") and stamp["source_sha"] != source_sha:
        raise RuntimeError(f"room {scene} needs `remaster clean-plates` for its current pick")
    if "source_sha" not in stamp and source.stat().st_mtime > path.stat().st_mtime:
        raise RuntimeError(f"room {scene} needs `remaster clean-plates` for its current pick")
    try:
        record = json.loads((target / "record.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise RuntimeError(f"room {scene} needs `remaster clean-plates` for its current pick")
    if (record.get("objects") != [layer.name for layer in room_layers(cfg, scene)[0]]
            or record.get("extra_boxes") != extra_boxes(cfg, scene)):
        raise RuntimeError(f"room {scene} needs `remaster clean-plates` for its current pick")
    return path


def write_object_list(cfg: Config) -> None:
    rooms = {}
    for scene in common.resolve_scenes(cfg, None, True):
        objects = gated.gated_objects(_metadata(cfg, scene))
        if not objects:
            continue
        metadata = _metadata(cfg, scene)
        static, _ = plates.plan_layers(metadata, extract.scene_dir(cfg, "room-sprites", scene), static_only=True)
        painted = {layer.object_index for layer in static}
        visible = {layer.object_index for layer in room_layers(cfg, scene)[0]}
        rooms[scene] = [{**o, "painted": o["index"] in painted, "cleaned": o["index"] in visible} for o in objects]
    out_root(cfg).mkdir(parents=True, exist_ok=True)
    common.write_json(out_root(cfg) / "gated_objects.json", rooms)


def plan(cfg: Config, args: argparse.Namespace) -> list[JobSpec]:
    write_object_list(cfg)
    specs = []
    for scene in common.resolve_scenes(cfg, args.scenes, args.all):
        if not (room_layers(cfg, scene)[0] or extra_boxes(cfg, scene)):
            continue
        pick = assemble.pick_room(cfg, scene)
        source = source_path(cfg, scene, pick)
        fp = common.fingerprint(pick["source"], pick["backend"], pick["level"], source,
                                {k: v for k, v in settings(cfg).items()
                                 if k not in ("extra_boxes", "seeds", "state_objects", "not_gated")},
                                [layer.name for layer in room_layers(cfg, scene)[0]],
                                extra_boxes(cfg, scene), (settings(cfg).get("seeds") or {}).get(str(scene)), *CODE)
        specs.append(JobSpec(NAME, f"room/{scene:03d}", {"scene": scene}, fp,
                             after=[f"baseline:scene/{scene:03d}"]))
    return specs


def _clean_1996(cfg: Config, scene: int, rest: list) -> Image.Image:
    """The 1996 room without the gated objects, de-dithered like the redraw input."""
    prep = prepare.settings(cfg)
    bg = Image.open(extract.scene_dir(cfg, "rooms", scene) / "background.png").convert("RGB")
    plate, _ = plates.build_plate(bg, rest)
    return dedither.dedither_image(plate, **{k: prep[k] for k in ("radius", "threshold", "iterations")})


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    scene = int(params["scene"])
    target = out_root(cfg) / f"scene_{scene:03d}"
    if common.up_to_date(target, fingerprint):
        return {"skipped": True}
    section = settings(cfg)
    pick = assemble.pick_room(cfg, scene)
    layers, rest = room_layers(cfg, scene)
    clean96 = _clean_1996(cfg, scene, rest)
    size = clean96.size
    base_img = Image.open(baseline.out_root(cfg) / f"scene_{scene:03d}" / "plate_esrgan.png").convert("RGB")
    record = {**{k: pick.get(k) for k in ("source", "backend", "level")},
              "objects": [layer.name for layer in layers], "extra_boxes": extra_boxes(cfg, scene)}
    tmp = common.scratch_dir(cfg, f"clean-{scene}")
    redrawn = pick["source"] == "redraw"
    if redrawn:
        job = geometry.job_dir(cfg, scene, pick["backend"], pick["level"])
        sidecar = json.loads((job / "geometry.json").read_text(encoding="utf-8"))
        warp = GridWarp.from_json(sidecar["warp"])
        picture = Image.open(job / "final.png").convert("RGB")
        back, _ = assemble.warp_back(picture, warp, (size[0] * SCALE, size[1] * SCALE), base_img)
        # the redraw's own silhouettes of the gated objects, as the re-cut finds them
        recuts = []
        for layer in layers:
            alpha = Image.open(layer.source).convert("RGBA").getchannel("A")
            alpha = alpha.resize((layer.width * SCALE, layer.height * SCALE), Image.NEAREST)
            own = assemble.recut_frame(cfg, back, alpha, layer.x, layer.y, flipped=layer.flipped, redrawn=True,
                                       resource=f"scene_{scene:03d}/room_{layer.image_index:03d}")
            if own["frame"] is None:
                continue
            ox, oy = own["frames_json"]["frames"]["0"]["origin"]
            full = Image.new("L", (size[0] * SCALE, size[1] * SCALE))
            full.paste(Image.fromarray((own["frame"][..., 3] > 32).astype(np.uint8) * 255),
                       ((layer.x + ox) * SCALE, (layer.y + oy) * SCALE))
            recuts.append(np.asarray(full) > 0)
    mask = gated.footprint(layers, size, extra_boxes=extra_boxes(cfg, scene),
                           extra_masks=recuts if redrawn else (), scale=SCALE)
    if redrawn:
        mask = gated.to_picture(mask, warp, picture.size, int(section.get("dilate", 7)), scale=SCALE)
        mx, my = warp.inverse_maps(picture.size)
        patch = cv2.remap(np.asarray(clean96), mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        pasted = gated.composite(np.asarray(picture), patch, mask)
        ys, xs = np.nonzero(mask)
        pad = int(section.get("pad", 96))
        box = (max(0, xs.min() - pad), max(0, ys.min() - pad),
               min(picture.width, xs.max() + 1 + pad), min(picture.height, ys.max() + 1 + pad))
        crop = Image.fromarray(pasted).crop(box)
        gen = imagegen.gen_size(*crop.size)
        crop.resize(gen, Image.LANCZOS).save(tmp / "edit_input.png")
        seed = int((section.get("seeds") or {}).get(str(scene), section.get("seed", 1)))
        record["edit"] = imagegen.generate(cfg, section["backend"], prompt=PROMPT, images=[tmp / "edit_input.png"],
                                           size=gen, seed=seed, out=tmp / "edit.png",
                                           settings={"steps": int(section.get("steps", 8))})
        painted = np.asarray(picture).copy()
        painted[box[1]:box[3], box[0]:box[2]] = np.asarray(
            Image.open(tmp / "edit.png").convert("RGB").resize(crop.size, Image.LANCZOS))
        result = gated.composite(np.asarray(picture), painted, mask)
        before = picture
        if extra_boxes(cfg, scene):
            # extra_boxes repaint redraw inventions, which must not come back with a gated sprite either:
            # kept.png is the picture the gated sprites are cut from.
            boxes = gated.footprint([], size, extra_boxes=extra_boxes(cfg, scene), scale=SCALE)
            boxes = gated.to_picture(boxes, warp, picture.size, int(section.get("dilate", 7)), scale=SCALE)
            Image.fromarray(gated.composite(np.asarray(picture), painted, boxes)).save(tmp / "kept.png")
    else:
        k = int(section.get("baseline_dilate", 5))
        mask = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
        up, model, device = baseline._esrgan(cfg)
        upscaled = up.run_esrgan(model, device, clean96, tile_size=256 if clean96.width > 640 else 0)
        upscaled = upscaled.resize(base_img.size, Image.LANCZOS)
        result = gated.composite(np.asarray(base_img), np.asarray(upscaled), mask, feather=1.5)
        before = base_img
    Image.fromarray(result).save(tmp / "clean.png")
    Image.fromarray(mask.astype(np.uint8) * 255).save(tmp / "mask.png")
    sheet = Image.new("RGB", (before.width * 2, before.height))
    sheet.paste(before, (0, 0))
    sheet.paste(Image.fromarray(result), (before.width, 0))
    sheet.resize((1600, round(1600 * sheet.height / sheet.width)), Image.LANCZOS).save(tmp / "before_after.jpg")
    common.write_json(tmp / "record.json", record)
    common.write_stamp(tmp, fingerprint, source_sha=common.sha256_file(source_path(cfg, scene, pick)),
                       **{k: record[k] for k in ("source", "backend", "level")})
    common.install_dir(tmp, target)
    return {"objects": record["objects"], "source": record["source"]}
