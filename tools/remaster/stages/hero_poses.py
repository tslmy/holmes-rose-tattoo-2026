"""`hero-poses`: redraw the heroes' talk/turn resources (Phase 3, F3 / LMY-83).

Besides the 95-frame walk resources (stage `hero-walks`), each hero has three 20-frame pose resources the
engine draws whenever he stands and talks (Holmes TRIGHT, TDOWNRG, TUPRIGHT; Watson TWRIGHT, TWDOWNRG,
TWUPRIGH). Until these are redrawn the hero is photoreal while walking and a 1996 cut-out when idle.

Each resource is one chained-anchor run of sprite_test with the character's walk cast sheet (so the look
matches the walk redraws), re-matted with remaster.rematte's seeded GrabCut, mapped back onto the 2x
sprite canvas, and installed only if it passes the gates:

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
import shutil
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
CODE = [Path(__file__), Path(sprite_test.__file__), Path(rematte.__file__)]


def settings(cfg: Config) -> dict:
    s = dict(cfg.section("sprites").get("hero_poses", {}))
    s.setdefault("backend", hero_walks.settings(cfg).get("backend", "remote-flux2-klein-4b"))
    s.setdefault("resources", {})
    s.setdefault("canims", {})
    s.setdefault("colour_pick", [])
    s.setdefault("descriptions", {})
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
                                s["backend"], backend_spec, seed, s["max_twe_ratio"], s["max_colour_shift"],
                                s["max_halo"], s["pose_note"], job["dest"], s["legs_from_input"], s["leg_cut"],
                                s["leg_cut_default"], s["leg_feather"], *sources, *CODE)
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
    use_input_legs = bool(s["legs_from_input"]) and not res.startswith("canim_")
    cut = s["leg_cut"].get(character, s["leg_cut_default"])
    tmp = common.scratch_dir(cfg, f"hero-pose-{character}-{res}")
    try:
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
        if leg_fail:
            reasons.append(f"legs {leg_fail}")
        status = "rejected" if reasons else "ok"
        if status == "ok":
            dest = Path(params["dest"])
            shutil.rmtree(dest, ignore_errors=True)
            dest.mkdir(parents=True)
            for name, im in written.items():
                im.save(dest / name)
        summary = {"status": status, "reasons": reasons, "frames": n if status == "ok" else 0,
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
