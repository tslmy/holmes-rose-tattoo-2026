"""Story-flag-gated room objects and clean-plate helpers (LMY-94).

Room backgrounds were redrawn with every story flag off, so objects whose
required flags are non-zero are painted into them. These helpers list those
objects, split the plate layer list into gated and rest, build their pixel
footprint (the `clean-plates` paint-out mask), map that mask through the room
warp onto picture coordinates, feather a patch composite, and restore
original room directories over stale outputs.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from . import plates

_KEYS = ("index", "name", "image_index", "sprite_type", "required_flags")


def gated_objects(metadata: dict) -> list[dict]:
    """Objects (any sprite_type) with a non-zero literal in required_flags, in metadata order."""
    out = []
    for obj in metadata.get("objects", []):
        if any(int(literal) != 0 for literal in obj.get("required_flags", [])):
            out.append({key: obj[key] for key in _KEYS})
    return out


def split_layers(layers: list[plates.Layer], metadata: dict) -> tuple[list[plates.Layer], list[plates.Layer]]:
    """(gated, rest) Layer lists, order kept; gated = objects with a non-zero required flag."""
    gated_idx = {obj["index"] for obj in gated_objects(metadata)}
    gated = [layer for layer in layers if layer.object_index in gated_idx]
    rest = [layer for layer in layers if layer.object_index not in gated_idx]
    return gated, rest


def _footprint_layer(layer: plates.Layer, size: tuple[int, int], scale: int) -> np.ndarray:
    _, index = plates.build_plate(Image.new("RGB", size), [layer])
    mask = np.asarray(index) > 0
    return np.repeat(np.repeat(mask, scale, axis=0), scale, axis=1)


def footprint(layers: list[plates.Layer], size: tuple[int, int],
              extra_boxes: tuple = (), extra_masks: tuple = (), scale: int = 2) -> np.ndarray:
    """Union of layer footprints (logic px, build_plate placement), boxes and masks, as a bool array."""
    width, height = size
    out = np.zeros((height * scale, width * scale), dtype=bool)
    for layer in layers:
        out |= _footprint_layer(layer, size, scale)
    for x0, y0, x1, y1 in extra_boxes:
        out[y0 * scale:y1 * scale, x0 * scale:x1 * scale] = True
    for mask in extra_masks:
        out |= np.asarray(mask, dtype=bool)
    return out


def to_picture(mask: np.ndarray, warp, picture_size: tuple[int, int], dilate: int, scale: int = 2) -> np.ndarray:
    """Sample the (scaled) mask at the warp's inverse of every picture pixel; dilate by an elliptical kernel."""
    map_x, map_y = warp.inverse_maps(picture_size)
    source = (np.asarray(mask) * 255).astype(np.uint8)
    sampled = cv2.remap(source, (map_x * scale + 0.5).astype(np.float32), (map_y * scale + 0.5).astype(np.float32),
                        cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    out = sampled > 127
    if dilate:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * dilate + 1, 2 * dilate + 1))
        out = cv2.dilate(out.astype(np.uint8), kernel) > 0
    return out


def composite(picture: np.ndarray, patch: np.ndarray, mask: np.ndarray, feather: float = 3.0) -> np.ndarray:
    """Patch inside `mask` over `picture`, blended with the Gaussian-blurred mask (feather=0 is hard)."""
    weight = np.zeros(mask.shape, dtype=np.float32)
    weight[mask.astype(bool)] = 1.0
    if feather > 0:
        weight = cv2.GaussianBlur(weight, (0, 0), float(feather))
    blend = patch.astype(np.float32) * weight[..., None] + picture.astype(np.float32) * (1 - weight)[..., None]
    return np.clip(blend, 0, 255).astype(np.uint8)


def restore_dirs(out_dir, original_dir, image_indices) -> list[str]:
    """Replace out_dir/room_NNN by a copy of original_dir/room_NNN where that original exists."""
    replaced = []
    for index in image_indices:
        name = f"room_{index:03d}"
        source = Path(original_dir) / name
        if not source.is_dir():
            continue
        target = Path(out_dir) / name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)
        replaced.append(name)
    return sorted(replaced)
