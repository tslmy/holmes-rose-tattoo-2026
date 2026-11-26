"""`hero-poses`: redraw the heroes' talk/turn resources (Phase 3, F3 / LMY-83).

Besides the 95-frame walk resources (stage `hero-walks`), each hero has three 20-frame pose resources the
engine draws whenever he stands and talks (Holmes TRIGHT, TDOWNRG, TUPRIGHT; Watson TWRIGHT, TWDOWNRG,
TWUPRIGH). Until these are redrawn the hero is photoreal while walking and a 1996 cut-out when idle.

Two routes, selected by `route` (default "controlnet-klein"):

  controlnet-klein  two independent stages per frame. Stage 1 renders the pose with a local
                    Z-Image ControlNet (zimage_stage1.py, run under the mflux tool's Python; the
                    control image is the figure's canny edges on the canvas). Stage 2 is the
                    existing image backend's reference edit: costume and face come from the
                    character's walk cast sheet, pose from the stage-1 render.
  chained-anchor    the old route: one chained-anchor run of sprite_test with the character's
                    walk cast sheet (so the look matches the walk redraws).

Both re-matte with remaster.rematte's seeded GrabCut, map back onto the 2x sprite canvas, and
install only if the gates pass:

  twe_ratio     texture crawl vs the SR floor   <= max_twe_ratio (default 3.0)
  colour shift  mean RGB shift vs the input      <= max_colour_shift (default 40: the scarf is meant to change)
  halo          rematte.halo_share per frame     <= 0.04 (the pack gate)

Hero cAnims (scripted animations such as 08WMATC2, Watson striking a match) are listed by name in
`canims = { "08WMATC2" = "watson" }` and go the same way; their 1996 frames carry room pixels inside the
figure's outline, which the re-matte drops. Output: work/hero-walks/canims/scene_NNN/canim_NNN/.

Input frames are the 2x frames the pack carries today (enhanced/sprites-temporal for shared resources,
work/assemble/backgrounds/scene_NNN/canim_NNN for cAnims), with binary alpha, copied to
work/baseline/sprites/<res>/ as sprite_test expects.

Outputs:
  work/hero-walks/<res>/frame_NNN@2x.png                 (same place as the walks: sprite_pack copies them)
  work/hero-walks/jobs/<character>/<res>/record.json     per-resource record + stamp
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .. import imagegen, rematte
from ..config import Config
from ..jobs import JobSpec
from . import baseline, common, hero_walks, npcs, sprite_test

NAME = "hero-poses"
SUMMARY = "Redraw the heroes' talk/turn pose resources with their walk cast sheets"
# sprite_test's chain prompt says "a moment earlier in the same walk" and the cast sheet comes from the walk, so
# without this the model turns a standing, gesturing pose into a stride (seen on TRIGHT, 2026-11-24).
POSE_NOTE = ("He is not walking: keep his legs and feet exactly as they are in the first image, whether standing "
             "still or kneeling; only his head, arms and hands move. Copy the exact arm and hand position of the "
             "figure in the first image, including anything he holds.")
CODE = [Path(__file__), Path(sprite_test.__file__), Path(rematte.__file__),
        Path(__file__).resolve().parents[1] / "zimage_stage1.py"]

DEFAULT_POSTURE = "He is standing still, feet together."


def settings(cfg: Config) -> dict:
    s = dict(cfg.section("sprites").get("hero_poses", {}))
    s.setdefault("route", "controlnet-klein")
    s.setdefault("backend", hero_walks.settings(cfg).get("backend", "remote-flux2-klein-4b"))
    s.setdefault("resources", {})
    s.setdefault("canims", {})
    s.setdefault("colour_pick", [])
    s.setdefault("descriptions", {})
    s.setdefault("poses", {})
    s.setdefault("frame_seeds", {})   # name -> {"frame": seed}, stage 2 only (single bad frames)
    s.setdefault("controlnet_python", "~/.local/share/uv/tools/mflux/bin/python")
    s.setdefault("controlnet_model", "mflux-community/z-image-turbo-controlnet-union-2-1-mflux-q8")
    s.setdefault("controlnet_steps", 8)
    s.setdefault("controlnet_strength", 0.9)
    s.setdefault("canny_strength", 1.0)
    s.setdefault("control_blur", 2.5)
    s.setdefault("canny_low", 60)
    s.setdefault("canny_high", 160)
    s.setdefault("max_twe_ratio", 3.0)
    s.setdefault("max_colour_shift", 40.0)
    s.setdefault("max_halo", 0.04)
    s.setdefault("max_leg_spread_delta", 0.06)
    s.setdefault("max_leg_gap", 0.03)
    s.setdefault("legs_from_input", True)
    s.setdefault("leg_cut", {"holmes": 0.78, "watson": 0.55})
    s.setdefault("leg_cut_default", 0.55)
    s.setdefault("leg_feather", 0.06)
    s.setdefault("pose_note", POSE_NOTE)
    return s


def source_dir(cfg: Config, res: str) -> Path:
    return cfg.root / "enhanced" / "sprites-temporal" / res


def res_name(resource: str) -> str:
    return resource.lower().replace(".", "_")


def job_dir(cfg: Config, character: str, res: str) -> Path:
    return hero_walks.out_root(cfg) / "jobs" / character / res


def canim_index(cfg: Config) -> dict[str, tuple[int, int]]:
    """cAnim name (upper) -> (scene, canim index), from the extracted cAnim metadata."""
    out = {}
    for f in sorted((cfg.work / "extract" / "canimations").glob("scene_*/canim_*/metadata.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        out.setdefault(str(m.get("animation", {}).get("name", "")).upper(),
                       (int(m["scene_id"]), int(m["canim_index"])))
    return out


def canim_dirs(cfg: Config, scene: int, canim: int) -> tuple[Path, Path, str]:
    """(2x source frames the pack carries, output folder, baseline name) for one cAnim."""
    rel = Path(f"scene_{scene:03d}") / f"canim_{canim:03d}"
    return (cfg.work / "assemble" / "backgrounds" / rel, canim_out_root(cfg) / rel,
            f"canim_s{scene:03d}_c{canim:03d}")


def canim_out_root(cfg: Config) -> Path:
    return hero_walks.out_root(cfg) / "canims"


def jobs(cfg: Config) -> list[dict]:
    """Every configured run: shared pose resources and named cAnims."""
    s = settings(cfg)
    out = []
    for character, resources in s["resources"].items():
        for resource in resources:
            res = res_name(resource)
            out.append({"character": character, "name": resource.upper(), "res": res,
                        "src": str(source_dir(cfg, res)), "dest": str(hero_walks.out_root(cfg) / res)})
    index = canim_index(cfg) if s["canims"] else {}
    for name, character in s["canims"].items():
        if name.upper() not in index:
            raise KeyError(f"cAnim {name} not found under work/extract/canimations")
        src, dest, res = canim_dirs(cfg, *index[name.upper()])
        out.append({"character": character, "name": name.upper(), "res": res, "src": str(src), "dest": str(dest)})
    return out


def plan(cfg: Config, args: argparse.Namespace) -> list[JobSpec]:
    s = settings(cfg)
    chars = sprite_test.settings(cfg)["characters"]
    seed = int(cfg.section("bakeoff").get("seed", 7))
    try:
        backend_spec = imagegen.backend(cfg, s["backend"])
    except Exception:
        backend_spec = None
    specs = []
    for job in jobs(cfg):
        sources = sorted(Path(job["src"]).glob("frame_*@2x.png"))
        picked = job["name"] in [r.upper() for r in s["colour_pick"]]
        fp = common.fingerprint(chars[job["character"]], s["descriptions"].get(job["name"]), picked,
                                s["route"], s["backend"], backend_spec, seed, s["max_twe_ratio"], s["max_colour_shift"],
                                s["max_halo"], s["pose_note"], job["dest"], s["legs_from_input"], s["leg_cut"],
                                s["leg_cut_default"], s["leg_feather"], s["poses"].get(job["name"]),
                                s["controlnet_python"], s["controlnet_model"], s["controlnet_steps"],
                                s["controlnet_strength"], s["canny_strength"], s["control_blur"],
                                s["canny_low"], s["canny_high"], s["frame_seeds"].get(job["name"]), *sources, *CODE)
        specs.append(JobSpec(NAME, f"{job['character']}/{job['res']}", job, fp,
                             after=[f"sprite-test:{job['character']}/{s['backend']}"],
                             tags=["image-backend-provisional"]))
    return specs


def write_baseline(cfg: Config, res: str, src: Path | None = None) -> int:
    """2x frames -> work/baseline/sprites/<res>/frame_NNN.png with binary alpha; returns the count."""
    src = src or source_dir(cfg, res)
    dest = baseline.out_root(cfg) / "sprites" / res
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    n = 0
    for f in sorted(src.glob("frame_*@2x.png")):
        im = Image.open(f).convert("RGBA")
        a = (np.asarray(im.getchannel("A")) > 127).astype(np.uint8) * 255
        im.putalpha(Image.fromarray(a, "L"))
        im.save(dest / f.name.replace("@2x", ""))
        n += 1
    if not n:
        raise FileNotFoundError(f"no frames in {src}")
    return n


def leg_stance(alpha: np.ndarray) -> tuple[float, float, int]:
    '''alpha: 2D uint8 array. Returns (spread, gap, H) in pixels.'''
    mask = alpha > 127
    if not mask.any():
        return (0.0, 0.0, 0)
    rows = np.flatnonzero(mask.any(axis=1))
    cols = np.flatnonzero(mask.any(axis=0))
    top, bottom = int(rows.min()), int(rows.max())
    H = bottom - top + 1
    r0 = bottom - max(1, round(0.08 * H)) + 1
    band = mask[r0:bottom + 1]
    if band.any():
        c = np.flatnonzero(band.any(axis=0))
        spread = int(c.max() - c.min() + 1)
    else:
        spread = 0
    lo = bottom - round(0.25 * H)
    hi = bottom - round(0.10 * H)
    gap = 0
    for r in range(max(top, lo), hi + 1):
        row = mask[r]
        if not row.any():
            continue
        c = np.flatnonzero(row)
        left, right = int(c.min()), int(c.max())
        between = ~row[left + 1:right]
        run = 0
        for v in between.tolist():
            if v:
                run += 1
                gap = max(gap, run)
            else:
                run = 0
    return (float(spread), float(gap), H)


def leg_check(alpha_in, alpha_out, max_spread: float, max_gap: float) -> tuple[bool, float]:
    '''Returns (fails, spread_delta_px / H).'''
    spread_in, gap_in, H = leg_stance(alpha_in)
    if H == 0:
        return (False, 0.0)
    spread_out, gap_out, _ = leg_stance(alpha_out)
    delta = abs(spread_out - spread_in) / H
    fails = delta > max_spread
    fails = fails or (gap_in <= max_gap * H and gap_out > max_gap * H)
    fails = fails or (gap_out <= max_gap * H and gap_in > max_gap * H)
    return (bool(fails), round(delta, 4))


def composite_legs(red: np.ndarray, src: np.ndarray, alpha_in: np.ndarray, cut: float, feather: float,
                   band: float = 0.15) -> np.ndarray:
    '''red: HxWx4 float32 redraw (RGBA, 0..255) at base size. src: HxWx4 float32 SR input at base size.
    alpha_in: HxW uint8 binary input alpha (0/255). Returns HxWx4 float32 composite.'''
    m = alpha_in > 127
    if not m.any():
        return red
    rows = np.flatnonzero(m.any(axis=1))
    top, bottom = int(rows.min()), int(rows.max())
    H = bottom - top + 1
    yc = top + cut * H
    half = feather * H / 2
    y = np.arange(red.shape[0], dtype=np.float32)
    w2 = np.clip((y[:, None] - (yc - half)) / (2 * half), 0.0, 1.0)      # (H, 1), per-row weight
    w3 = w2[:, :, None]                                                  # (H, 1, 1), broadcastable onto the RGB channels
    b0 = int(round(yc))
    b1 = b0 + int(round(band * H))
    red_a = red[..., 3]
    row_band = (y[:, None] >= b0) & (y[:, None] < b1)
    legs = np.empty_like(src[..., :3])
    for c in range(3):
        S = src[..., c][m & row_band]
        R = red[..., c][(red_a > 127) & row_band]
        if len(S) >= 20 and len(R) >= 20:
            legs[..., c] = (src[..., c] - S.mean()) / (S.std() + 1e-3) * R.std() + R.mean()
        else:
            legs[..., c] = src[..., c]
    leg_alpha = alpha_in.astype(np.float32)
    out = np.empty(red.shape, np.float32)
    out[..., :3] = red[..., :3] * (1 - w3) + legs * w3
    out[..., 3] = red_a * (1 - w2) + leg_alpha * w2
    hole = (red_a < 128) & (leg_alpha > 127)
    out[..., :3] = np.where(hole[..., None], legs, out[..., :3])
    return out


def control_image(sr: Image.Image, base_alpha: Image.Image, size, blur, low, high
                  ) -> tuple[Image.Image, np.ndarray, tuple[int, int, int, int]]:
    """Canny control image for stage 1: the 2x figure's edges on the canvas, plus its silhouette.

    sr = the 2x input frame (RGBA); base_alpha = the "A" channel of the baseline frame (same size,
    binary). Returns (control RGB, silhouette mask on the canvas (0/255 uint8), (x, y, fw, fh)).
    """
    sr = sr.copy()
    sr.putalpha(base_alpha)
    inp, (x, y, fw, fh) = sprite_test.fit_canvas(sr, size)
    a = np.zeros((size[1], size[0]), np.uint8)
    a[y:y + fh, x:x + fw] = np.asarray(base_alpha.resize((fw, fh), Image.NEAREST))
    g = cv2.GaussianBlur(cv2.cvtColor(np.asarray(inp), cv2.COLOR_RGB2GRAY), (0, 0), blur)
    e = cv2.Canny(g, low, high) | cv2.Canny((a > 127).astype(np.uint8) * 255, 50, 150)
    return Image.fromarray(e).convert("RGB"), a, (x, y, fw, fh)


def run_controlnet(cfg: Config, s: dict, manifest_path: Path) -> None:
    """Run the stage-1 ControlNet render under the mflux tool's Python (zimage_stage1.py)."""
    subprocess.run([os.path.expanduser(s["controlnet_python"]), "-I",
                    str(Path(__file__).resolve().parents[1] / "zimage_stage1.py"), str(manifest_path)],
                   check=True, env={**os.environ, "HF_HUB_OFFLINE": "1"})


def _two_stage_scores(size, loop, red_cut, red_alpha, base_cut, base_alpha, ious, extras) -> dict:
    """twe_ratio, extra_figure_max and pose_iou_min, computed the way sprite_test.run_test does it."""
    red_twe = sprite_test.temporal_warp_error(red_cut, base_alpha, flow_frames=base_cut, loop=loop)
    base_twe = sprite_test.temporal_warp_error(base_cut, base_alpha, loop=loop)
    twe_ratio = (red_twe["e_hf"] / base_twe["e_hf"]
                 if red_twe["e_hf"] and base_twe["e_hf"] else None)
    return {"twe_ratio": round(twe_ratio, 3) if twe_ratio else None,
            "extra_figure_max": max(extras), "extra_figure": extras,
            "pose_iou_min": min(ious) if ious else None}


def run_two_stage(cfg: Config, s: dict, spec: dict, character: str, name: str, res: str,
                  src: Path, n: int, seed: int, tmp: Path) -> dict:
    """Route "controlnet-klein": two independent stages per frame, filling tmp/frames like
    sprite_test.run_test (NNN.png + NNN_seed_alpha.png) so the per-frame loop in run_job
    (re-matte, crop back, gates) works unchanged.

    Stage 1: local Z-Image ControlNet render of the pose from the 2x frame's canny control image,
    cached under work/hero-walks/stage1 so a failed job (server down) does not redo it.
    Stage 2: the existing image backend's reference edit (costume, face from the walk cast sheet),
    conditioned on the stage-1 pose render.
    """
    (tmp / "frames").mkdir(parents=True, exist_ok=True)
    cast = sprite_test.job_dir(cfg, character, s["backend"]) / "cast.png"
    if not cast.exists():
        raise FileNotFoundError(cast)
    shutil.copyfile(cast, tmp / "cast.png")
    description = s["descriptions"].get(name, spec.get("description", ""))
    if description.endswith(s["pose_note"]):
        description = description[:-len(s["pose_note"])].rstrip()
    posture = s["poses"].get(name, DEFAULT_POSTURE)
    size = tuple(spec.get("frame_size", [384, 768]))
    loop = bool(spec.get("loop", False))
    sources = sorted(src.glob("frame_*@2x.png"))
    key = common.fingerprint(description, posture, s["controlnet_model"], s["controlnet_steps"],
                             s["controlnet_strength"], s["canny_strength"], s["control_blur"],
                             s["canny_low"], s["canny_high"], seed, list(size), *sources)[:16]
    cache = hero_walks.out_root(cfg) / "stage1" / res / key
    cache.mkdir(parents=True, exist_ok=True)
    prompt1 = (f"{description.rstrip('. ')}. {posture} Full-length photograph of a Victorian actor on a "
               "plain flat grey studio backdrop, soft even light, sharp focus, photoreal.")
    base_dir = baseline.out_root(cfg) / "sprites" / res
    manifest = []
    for i in range(n):
        base = Image.open(base_dir / f"frame_{i:03d}.png").convert("RGBA")
        sr = Image.open(src / f"frame_{i:03d}@2x.png").convert("RGBA")
        control, seed_alpha, _box = control_image(sr, base.getchannel("A"), size,
                                                  float(s["control_blur"]),
                                                  int(s["canny_low"]), int(s["canny_high"]))
        control_path = cache / f"{i:03d}_control.png"
        control.save(control_path)
        Image.fromarray(seed_alpha, "L").save(tmp / "frames" / f"{i:03d}_seed_alpha.png")
        manifest.append({"control": str(control_path), "prompt": prompt1,
                         "out": str(cache / f"{i:03d}_pose.png")})
    if any(not Path(f["out"]).exists() for f in manifest):
        common.write_json(cache / "manifest.json", {
            "model": s["controlnet_model"], "steps": int(s["controlnet_steps"]), "seed": seed,
            "controlnet_strength": float(s["controlnet_strength"]),
            "canny_strength": float(s["canny_strength"]), "width": size[0], "height": size[1],
            "frames": manifest})
        run_controlnet(cfg, s, cache / "manifest.json")
    red_cut, red_alpha, base_cut, base_alpha, ious, extras = [], [], [], [], [], []
    prompt2 = sprite_test.FRAME_PROMPT.format(description=description) + " " + s["pose_note"]
    for i in range(n):
        base = Image.open(base_dir / f"frame_{i:03d}.png").convert("RGBA")
        seed_alpha = np.asarray(Image.open(tmp / "frames" / f"{i:03d}_seed_alpha.png"))
        imagegen.generate(cfg, s["backend"], prompt=prompt2,
                          images=[cache / f"{i:03d}_pose.png", tmp / "cast.png"],
                          size=size, seed=int(s["frame_seeds"].get(name, {}).get(str(i), seed)),
                          out=tmp / "frames" / f"{i:03d}.png",
                          log_dir=tmp / "logs")
        redraw = Image.open(tmp / "frames" / f"{i:03d}.png").convert("RGB")
        if redraw.size != size:
            redraw = redraw.resize(size, Image.LANCZOS)
        rgba, alpha = sprite_test.cutout(redraw, seed_alpha)
        canvas, (x, y, fw, fh) = sprite_test.fit_canvas(base, size)
        red_cut.append(np.asarray(redraw))
        red_alpha.append(alpha)
        base_cut.append(np.asarray(canvas))
        base_alpha.append(seed_alpha.astype(np.float32) / 255)
        seed_b = seed_alpha > 127
        inter = np.logical_and(alpha > 0.5, seed_b).sum()
        union = np.logical_or(alpha > 0.5, seed_b).sum()
        ious.append(round(float(inter / max(union, 1)), 3))
        extras.append(sprite_test.extra_figure(np.asarray(redraw), seed_alpha))
    # contact strip for the by-eye check: 1996 input, stage-1 pose, final redraw
    cell = (size[0] // 2, size[1] // 2)
    strip = Image.new("RGB", (cell[0] * n, cell[1] * 3), sprite_test.GREY)
    for i in range(n):
        for row, im in enumerate((Image.fromarray(base_cut[i]), Image.open(cache / f"{i:03d}_pose.png").convert("RGB"),
                                  Image.fromarray(red_cut[i]))):
            strip.paste(im.resize(cell, Image.LANCZOS), (i * cell[0], row * cell[1]))
    strip.save(tmp / "strip.jpg", quality=88)
    return {"summary": _two_stage_scores(size, loop, red_cut, red_alpha, base_cut, base_alpha,
                                         ious, extras)}


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    s = settings(cfg)
    seed = int(cfg.section("bakeoff").get("seed", 7))
    character, name, res = params["character"], params["name"], params["res"]
    target = job_dir(cfg, character, res)
    if common.up_to_date(target, fingerprint):
        return json.loads((target / "record.json").read_text(encoding="utf-8"))["summary"]
    n = write_baseline(cfg, res, Path(params["src"]))
    spec = dict(sprite_test.settings(cfg)["characters"][character])
    spec.update({"resource": res.upper(), "walk": list(range(n)), "loop": False})
    spec["description"] = " ".join(x for x in (s["descriptions"].get(name, spec.get("description", "")),
                                               s["pose_note"]) if x)
    if name not in [r.upper() for r in s["colour_pick"]]:
        spec.pop("first_frame_seeds", None)
    size = tuple(spec.get("frame_size", [384, 768]))
    # cAnim frames (canim_*) carry room pixels in their 1996 outlines; only the pose resources get the
    # input-legs composite.
    is_cnet = s["route"] == "controlnet-klein"
    # the two-stage route keeps the pose from stage 1, so the input-legs composite never applies;
    # for it, leg failures are recorded only (summary["leg_fail"]), never a rejection reason
    use_input_legs = bool(s["legs_from_input"]) and not res.startswith("canim_") and not is_cnet
    cut = s["leg_cut"].get(character, s["leg_cut_default"])
    tmp = common.scratch_dir(cfg, f"hero-pose-{character}-{res}")
    try:
        if s["route"] == "controlnet-klein":
            record = run_two_stage(cfg, s, spec, character, name, res, Path(params["src"]), n, seed, tmp)
        else:
            record = sprite_test.run_test(cfg, spec, s["backend"], seed, tmp, mode="chained-anchor",
                                          character=character)
        written, shifts, halos, leg_fail, leg_deltas = {}, [], [], [], []
        for i in range(n):
            base = Image.open(baseline.out_root(cfg) / "sprites" / res / f"frame_{i:03d}.png").convert("RGBA")
            inp, (x, y, fw, fh) = sprite_test.fit_canvas(base, size)
            rgb = np.asarray(Image.open(tmp / "frames" / f"{i:03d}.png").convert("RGB").resize(size, Image.LANCZOS))
            seed_a = np.asarray(Image.open(tmp / "frames" / f"{i:03d}_seed_alpha.png")) > 127
            fg = rematte.regrabcut(rgb, seed_a)
            alpha = cv2.GaussianBlur(fg.astype(np.float32) * 255, (0, 0), 0.7).clip(0, 255).astype(np.uint8)
            canvas = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
            out = canvas.crop((x, y, x + fw, y + fh)).resize(base.size, Image.LANCZOS)
            if use_input_legs:
                src = Image.open(Path(params["src"]) / f"frame_{i:03d}@2x.png").convert("RGBA").resize(base.size, Image.LANCZOS)
                comp = composite_legs(np.asarray(out).astype(np.float32), np.asarray(src).astype(np.float32),
                                      np.asarray(base)[..., 3], cut, s["leg_feather"])
                out = Image.fromarray(comp.clip(0, 255).astype(np.uint8), "RGBA")
            fails, delta = leg_check(np.asarray(base)[..., 3], np.asarray(out)[..., 3],
                                     s["max_leg_spread_delta"], s["max_leg_gap"])
            if fails:
                leg_fail.append(i)
            leg_deltas.append(delta)
            shifts.append(round(npcs.colour_shift(rgb, np.asarray(inp.convert("RGB")), seed_a.astype(np.float32)), 2))
            halos.append(round(rematte.halo_share(np.asarray(out)), 4))
            written[f"frame_{i:03d}@2x.png"] = out
        twe = record["summary"].get("twe_ratio")
        reasons = []
        if twe is not None and twe > s["max_twe_ratio"]:
            reasons.append(f"twe_ratio {twe} > {s['max_twe_ratio']}")
        if max(shifts) > s["max_colour_shift"]:
            reasons.append(f"colour shift {max(shifts)} > {s['max_colour_shift']}")
        if max(halos) > s["max_halo"]:
            reasons.append(f"halo {max(halos)} > {s['max_halo']}")
        if leg_fail and not is_cnet:
            reasons.append(f"legs {leg_fail}")
        status = "rejected" if reasons else "ok"
        if status == "ok":
            dest = Path(params["dest"])
            shutil.rmtree(dest, ignore_errors=True)
            dest.mkdir(parents=True)
            for name, im in written.items():
                im.save(dest / name)
        summary = {"status": status, "reasons": reasons, "frames": n if status == "ok" else 0,
                   "route": s["route"],
                   "twe_ratio": twe, "colour_shift": shifts, "halo": halos,
                   "extra_figure_max": record["summary"].get("extra_figure_max"),
                   "pose_iou_min": record["summary"].get("pose_iou_min"),
                   "leg_fail": leg_fail, "leg_spread_delta": max(leg_deltas) if leg_deltas else 0.0,
                    "legs_from_input": use_input_legs}
        common.write_json(tmp / "record.json", {"character": character, "name": name, "dest": params["dest"],
                                                 "frames": list(written), "summary": summary})
        common.write_stamp(tmp, fingerprint, character=character, name=name)
        common.install_dir(tmp, target)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return summary
