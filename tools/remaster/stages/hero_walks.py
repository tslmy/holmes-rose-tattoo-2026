"""`hero-walks`: redraw every frame of the hero walk resources.

A hero walk resource (Holmes SVGAWALK.VGS, Watson WATSON.VGS) holds 95 frames: five 12-frame walk
loops and five 7-frame stop runs. Each run ("cycle") is redrawn as one chained sequence by
sprite_test.run_test in mode "chained-anchor"; this stage maps each redrawn frame back onto the 2x
sprite canvas the game reads, keeping the canvas size so hit boxes do not change.

Outputs:
  work/hero-walks/<resource>/frame_NNN@2x.png   every walk frame, RGBA, the 2x sprite canvas size
  work/hero-walks/jobs/<character>/<first:03d>-<last:03d>/record.json   per-cycle record + stamp

Cycles come from the walk .SEQ data (five 12-frame walk loops 0-59, five 7-frame stop runs 60-94 for
SVGAWALK and WATSON).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image

from .. import imagegen
from ..config import Config
from ..jobs import JobSpec
from . import baseline, common, sprite_test

NAME = "hero-walks"
SUMMARY = "Redraw every hero walk frame per cycle and map them back onto the 2x sprite canvas"
CODE = [Path(__file__), Path(sprite_test.__file__)]


def settings(cfg: Config) -> dict:
    return cfg.section("sprites").get("hero_walks", {})


def out_root(cfg: Config) -> Path:
    return cfg.work / "hero-walks"


def job_dir(cfg: Config, character: str, key: str) -> Path:
    return out_root(cfg) / "jobs" / character / key


def plan(cfg: Config, args: argparse.Namespace) -> list[JobSpec]:
    hw = settings(cfg)
    characters = sprite_test.settings(cfg)["characters"]
    backend = hw.get("backend", "remote-flux2-klein-4b")
    seed = int(cfg.section("bakeoff").get("seed", 7))
    specs = []
    for character in hw.get("characters", []):
        spec = dict(characters[character])
        try:
            backend_spec = imagegen.backend(cfg, backend)
        except Exception:
            backend_spec = None
        for cycle in hw.get("cycles", []):
            first, last, loop = int(cycle[0]), int(cycle[1]), bool(cycle[2])
            key = f"{first:03d}-{last:03d}"
            picked = [first, last] in [list(c) for c in hw.get("colour_pick_cycles", [])]
            cyc_spec = spec if picked else {k: v for k, v in spec.items() if k != "first_frame_seeds"}
            fp = common.fingerprint(cyc_spec, backend, backend_spec, seed, first, last, loop, *CODE)
            specs.append(JobSpec(NAME, f"{character}/{key}",
                                 {"character": character, "first": first, "last": last, "loop": loop},
                                 fp, after=[f"sprite-test:{character}/{backend}"],
                                 tags=["image-backend-provisional"]))
    return specs


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    hw = settings(cfg)
    backend = hw.get("backend", "remote-flux2-klein-4b")
    seed = int(cfg.section("bakeoff").get("seed", 7))
    character = params["character"]
    first, last, loop = params["first"], params["last"], params["loop"]
    key = f"{first:03d}-{last:03d}"
    target = job_dir(cfg, character, key)
    if common.up_to_date(target, fingerprint):
        return json.loads((target / "record.json").read_text(encoding="utf-8"))["summary"]
    spec = dict(sprite_test.settings(cfg)["characters"][character])
    spec["walk"] = list(range(first, last + 1))
    spec["loop"] = loop
    # Colour pick only where asked: on a back view it prefers a seed that shows the scarf, i.e. turns the
    # figure round (seen on Watson 12-23), so it is limited to the cycles listed in colour_pick_cycles.
    if [first, last] not in [list(c) for c in hw.get("colour_pick_cycles", [])]:
        spec.pop("first_frame_seeds", None)
    tmp = common.scratch_dir(cfg, f"hero-{character}-{key}")
    try:
        record = sprite_test.run_test(cfg, spec, backend, seed, tmp, mode="chained-anchor",
                                      character=character)
        res = spec["resource"].lower().replace(".", "_")
        size = tuple(spec.get("frame_size", [384, 768]))
        frames = []
        for i in spec["walk"]:
            base_path = baseline.out_root(cfg) / "sprites" / res / f"frame_{i:03d}.png"
            base = Image.open(base_path).convert("RGBA")
            _, (x, y, fw, fh) = sprite_test.fit_canvas(base, size)
            frame = Image.open(tmp / "frames" / f"{i:03d}_rgba.png").convert("RGBA")
            out = frame.crop((x, y, x + fw, y + fh)).resize(base.size, Image.LANCZOS)
            dest = out_root(cfg) / res
            dest.mkdir(parents=True, exist_ok=True)
            name = f"frame_{i:03d}@2x.png"
            out.convert("RGBA").save(dest / name)
            frames.append(name)
        common.write_json(tmp / "record.json", {
            "character": character, "resource": spec["resource"],
            "first": first, "last": last, "loop": loop,
            "frames": frames, "summary": record["summary"]})
        common.write_stamp(tmp, fingerprint, character=character, cycle=key)
        common.install_dir(tmp, target)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return record["summary"]


def build_candidate_pack(cfg: Config, src: Path, dst: Path, *, characters: list[str] | None = None) -> int:
    src, dst = Path(src), Path(dst)
    if dst.exists():
        raise FileExistsError(dst)
    try:
        subprocess.run(["cp", "-cR", str(src), str(dst)], check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        shutil.copytree(src, dst)
    hw = settings(cfg)
    characters = characters if characters is not None else hw.get("characters", [])
    copied = {}
    for character in characters:
        res = sprite_test.settings(cfg)["characters"][character]["resource"]
        res_dir = out_root(cfg) / res.lower().replace(".", "_")
        names = []
        for f in sorted(res_dir.glob("frame_*@2x.png")) if res_dir.exists() else []:
            target = dst / "sprites" / f.parent.name / f.name
            if target.exists():
                target.unlink()
            shutil.copy2(f, target.parent / target.name)
            names.append(f.name)
        if names:
            copied[res] = len(names)
    manifest_path = dst / "manifest.json"
    manifest = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["base_pack"] = str(src)
    manifest["hero_walks"] = copied
    common.write_json(manifest_path, manifest)
    return sum(copied.values())
