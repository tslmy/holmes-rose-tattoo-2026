"""`sprite-test`: a small identity-conditioned redraw test on Holmes and Watson.

One job per (character, backend, mode) -> work/sprite-test/<character>/<backend>/ for the
independent mode, work/sprite-test/<character>/<backend>-<mode>/ for the others:
  cast.png           photoreal cast sheet made from the character's front frame
  frames/NNN.png     the walk frames redrawn, each an edit conditioned on the original
                     frame (pose, silhouette) and the cast sheet (identity), fixed seed
  frames/NNN_rgba.png  the redraw cut out with re-segmented alpha (GrabCut seeded by the
                     original silhouette)
  frames/NNN_seed_alpha.png  the original silhouette on the canvas (mode L)
  frames/NNN_prior.png  chained modes: the previous frame's redraw warped onto this frame by optical
                     flow on the originals (remaster.propagate); untrusted areas show this original frame
  record.json        time and peak memory per image, and the scores below

Modes ([bakeoff.sprite_test] modes, default ["independent"]):
  independent        every frame: images = [frame on grey, cast sheet]
  chained            later frames: images = [frame, prior, cast sheet] (keep the prior's fabric)
  chained-anchor     later frames: images = [frame, anchor, cast sheet]; the anchor is the first frame's
                     redraw warped onto this frame, with the prior where that warp is untrusted, so
                     colours and patterns cannot drift along the chain and the last frame matches the
                     first (loop). Four images made the model draw a second figure; three do not.

Extra-figure check: share of canvas pixels outside the original silhouette (dilated 15 px) that differ
from the grey background by more than 40; a second person drawn beside the figure fails it.
  chained-strength   later frames: img2img on the prior alone at chain_strength (default 0.45);
                     the server refuses `strength` with extra reference images
The chained modes reuse the independent job's cast sheet when it exists. With `first_frame_seeds = N` in the
character spec, the chained modes pick each sequence's first frame from N seeds by colour agreement with
the cast sheet (remaster.colormatch) and retry later frames that drift below 85% of it.

Scores, each also computed for the de-dithered ESRGAN baseline of the same frames:
  flicker            mean absolute change between consecutive frames inside the figure,
                     divided by the baseline's (the baseline changes only with the motion)
  temporal warp      high-frequency residual after warping each frame onto the next along the
                     original's optical flow, divided by the baseline's (catches texture crawl,
                     e.g. coat folds and scarf stripes changing between walk frames)
  identity drift     DINOv2 cosine distance of each frame to the first frame and to the cast
                     sheet; spread across the sequence
  pose agreement     IoU of the redraw's silhouette with the original's

This is the Phase 1 probe only; the LoRA and pose-model research is Phase 3.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from .. import colormatch, imagegen, propagate
from ..config import Config
from ..jobs import JobSpec
from . import baseline, common, geometry, prepare

NAME = "sprite-test"
SUMMARY = "Identity-conditioned cast sheet + walk redraw on Holmes and Watson, flicker and drift scores"
CODE = [Path(__file__), Path(imagegen.__file__), Path(propagate.__file__), Path(colormatch.__file__)]
MODES = ("independent", "chained", "chained-strength", "chained-anchor")
GREY = (128, 128, 128)

CAST_PROMPT = ("A photoreal casting reference sheet for a period drama: the same actor shown three times side "
               "by side, full body, front view, three-quarter view and side view, standing on a plain mid-grey "
               "studio background, even soft light. {description} Same costume, colours and build as the "
               "character in the image; a real person, real fabric.")
FRAME_PROMPT = ("Photograph of the actor from the second image, in exactly the pose, size, position and outline "
                "of the figure in the first image, on the same plain mid-grey background. {description} Keep "
                "the face, costume and colours from the second image. A real person, real fabric, soft light.")
CHAIN_PROMPT = ("Photograph of the actor from the third image, in exactly the pose, size, position and "
                "outline of the figure in the first image, on the same plain mid-grey background. The second "
                "image shows the same actor a moment earlier in the same walk: keep exactly the same coat, "
                "fabric texture, folds, buttons, scarf stripes and lighting as in the second image, moved "
                "with the body. {description} A real person, real fabric, soft light.")
STRENGTH_PROMPT = ("Photograph of this actor walking, on a plain mid-grey background. "
                   "Repair any smeared, torn or doubled areas so the body, coat and limbs are whole, and keep "
                   "everything else exactly as it is. {description} A real person, real fabric, soft light.")

def settings(cfg: Config) -> dict:
    return cfg.section("bakeoff").get("sprite_test", {})


def job_dir(cfg: Config, character: str, backend: str, mode: str = "independent") -> Path:
    name = backend if mode == "independent" else f"{backend}-{mode}"
    return cfg.work / "sprite-test" / character / name


def strength_settings(cfg: Config) -> dict:
    test = settings(cfg)
    return {"strength": float(test.get("chain_strength", 0.45)), "steps": int(test.get("chain_steps", 8))}


def plan(cfg: Config, args: argparse.Namespace) -> list[JobSpec]:
    test = settings(cfg)
    specs = []
    seed = int(cfg.section("bakeoff").get("seed", 7))
    modes = [m for m in test.get("modes", ["independent"]) if m in MODES]
    for character, spec in test.get("characters", {}).items():
        res = spec["resource"].lower()
        base = baseline.out_root(cfg) / "sprites" / res.replace(".", "_")
        for backend in test.get("backends", []):
            reason = imagegen.availability(cfg, backend)
            for mode in modes:
                extra = [mode, CHAIN_PROMPT, STRENGTH_PROMPT] if mode != "independent" else []
                if mode == "chained-anchor":
                    extra.append("anchor-3")
                if mode == "chained-strength":
                    extra.append(strength_settings(cfg))
                fp = common.fingerprint(spec, common.read_stamp(base).get("fingerprint"),
                                        imagegen.backend(cfg, backend), seed, CAST_PROMPT, FRAME_PROMPT,
                                        f"unavailable:{reason}" if reason else "available", *extra, *CODE)
                after = [f"baseline:sprites/{res}"]
                key = f"{character}/{backend}"
                if mode != "independent":
                    if "independent" in modes:
                        after.append(f"{NAME}:{key}")
                    key = f"{key}/{mode}"
                specs.append(JobSpec(NAME, key, {"character": character, "backend": backend, "seed": seed,
                                                 "mode": mode}, fp,
                                     after=after, tags=["image-backend-provisional"]))
    return specs


def fit_canvas(frame: Image.Image, size: tuple[int, int]) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Centre an RGBA frame on a grey canvas, scaled to fill 85% of the height; returns placement."""
    w, h = size
    scale = min(0.85 * h / frame.height, 0.9 * w / frame.width)
    fw, fh = round(frame.width * scale), round(frame.height * scale)
    fr = frame.resize((fw, fh), Image.LANCZOS)
    canvas = Image.new("RGBA", size, GREY + (255,))
    x, y = (w - fw) // 2, h - fh - int(0.05 * h)
    canvas.alpha_composite(fr, (x, y))
    return canvas.convert("RGB"), (x, y, fw, fh)


def cutout(redraw: Image.Image, seed_alpha: np.ndarray) -> tuple[Image.Image, np.ndarray]:
    alpha = geometry.resegment(np.asarray(redraw.convert("RGB")), seed_alpha, 2.0)
    rgba = np.dstack([np.asarray(redraw.convert("RGB")), (alpha * 255 + 0.5).astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA"), alpha


def sequence_scores(frames: list[np.ndarray], alphas: list[np.ndarray]) -> dict:
    """Mean |frame t+1 - frame t| inside the union of both silhouettes (RGB, 0-255)."""
    deltas = []
    for (a, ma), (b, mb) in zip(zip(frames, alphas), zip(frames[1:], alphas[1:])):
        m = np.maximum(ma, mb) > 0.5
        if m.any():
            deltas.append(float(np.abs(a.astype(np.float32) - b.astype(np.float32))[m].mean()))
    return {"mean_delta": round(float(np.mean(deltas)), 2) if deltas else None,
            "deltas": [round(d, 2) for d in deltas]}


def _bilinear_sample(img: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """Bilinear-sample a 2D/3D image at (xs, ys); out-of-bounds samples contribute zero."""
    h, w = img.shape[:2]
    x0 = np.floor(xs).astype(np.intp)
    y0 = np.floor(ys).astype(np.intp)
    fx = (xs - x0).astype(np.float64)
    fy = (ys - y0).astype(np.float64)
    out = np.zeros((len(xs),) + img.shape[2:], dtype=np.float64) if img.ndim == 3 else np.zeros(len(xs), dtype=np.float64)
    for dx, cx in ((0, 1 - fx), (1, fx)):
        for dy, cy in ((0, 1 - fy), (1, fy)):
            xa, ya = x0 + dx, y0 + dy
            inb = (xa >= 0) & (xa < w) & (ya >= 0) & (ya < h)
            if not np.any(inb):
                continue
            wgt = (cx * cy)[inb]
            if img.ndim == 3:
                out[inb] += wgt[:, None] * img[ya[inb], xa[inb]].astype(np.float64)
            else:
                out[inb] += wgt * img[ya[inb], xa[inb]].astype(np.float64)
    return out


def _flow_sample(f: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sample a 2-channel flow field at (xs, ys) bilinearly; returns (fx, fy)."""
    s = _bilinear_sample(f, xs, ys)
    return s[..., 0], s[..., 1]


def temporal_warp_error(frames: list[np.ndarray], alphas: list[np.ndarray],
                        flow_frames: list[np.ndarray] | None = None, loop: bool = True,
                        fb_px: float = 2.0, sigma: float = 2.5) -> dict:
    """High-frequency residual after warping frame t onto frame t+1 along the flow of `flow_frames`."""
    import cv2

    if flow_frames is None:
        flow_frames = frames
    n = len(frames)
    pairs = [(t, (t + 1) % n) for t in range(n if loop else n - 1)]
    kernel = np.ones((7, 7), np.uint8)
    errors, hf_errors, coverages = [], [], []
    for i, j in pairs:
        gray_i = cv2.cvtColor(flow_frames[i], cv2.COLOR_RGB2GRAY)
        gray_j = cv2.cvtColor(flow_frames[j], cv2.COLOR_RGB2GRAY)
        flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        b = flow.calc(gray_j, gray_i, None)   # backward flow, t+1 -> t
        f = flow.calc(gray_i, gray_j, None)   # forward flow, t -> t+1
        valid = (cv2.erode((alphas[j] > 0.5).astype(np.uint8), kernel) > 0)
        h, w = alphas[j].shape
        ys, xs = np.nonzero(valid)
        if ys.size == 0:
            continue
        px, py = xs.astype(np.float64) + b[ys, xs, 0], ys.astype(np.float64) + b[ys, xs, 1]
        fx, fy = _flow_sample(f, px, py)
        fb_ok = np.abs(b[ys, xs, 0] + fx) + np.abs(b[ys, xs, 1] + fy) < fb_px
        if not fb_ok.any():
            continue
        vx, vy = xs[fb_ok], ys[fb_ok]
        # Build a full warped image so the high-pass (Gaussian blur) is spatially correct
        x_map = np.tile(np.arange(w, dtype=np.float64)[None, :], (h, 1)) + b[:, :, 0].astype(np.float64)
        y_map = np.tile(np.arange(h, dtype=np.float64)[:, None], (1, w)) + b[:, :, 1].astype(np.float64)
        warped = _bilinear_sample(frames[i].astype(np.float64),
                                  x_map.ravel(), y_map.ravel()).reshape(h, w, 3)
        a = frames[j].astype(np.float32)
        errors.append(float(np.abs(a[vy, vx].astype(np.float64) - warped[vy, vx]).mean()))
        hp_a = a.astype(np.float64) - cv2.GaussianBlur(a, (0, 0), sigma).astype(np.float64)
        hp_w = warped - cv2.GaussianBlur(warped.astype(np.float32), (0, 0), sigma).astype(np.float64)
        hf_errors.append(float(np.abs(hp_a - hp_w)[vy, vx].mean()))
        coverages.append(float(valid.sum() / np.count_nonzero(alphas[j] > 0.5)))
    if not errors:
        return {"e": None, "e_hf": None, "e_hf_max": None, "coverage": 0, "pairs": len(pairs)}
    return {"e": round(float(np.mean(errors)), 3), "e_hf": round(float(np.mean(hf_errors)), 3),
            "e_hf_max": round(float(np.max(hf_errors)), 3),
            "coverage": round(float(np.mean(coverages)), 3), "pairs": len(pairs)}


def identity_scores(images: list[Image.Image], cast: Image.Image | None) -> dict:
    from .. import detect

    emb = detect.embed(images + ([cast] if cast is not None else []))
    frames = emb[:len(images)]
    to_first = frames @ frames[0]
    out = {"cos_to_first_min": round(float(to_first.min()), 4),
           "cos_to_first_mean": round(float(to_first[1:].mean()), 4) if len(frames) > 1 else 1.0,
           "drift": round(float(1 - to_first.min()), 4)}
    if cast is not None:
        to_cast = frames @ emb[-1]
        out.update({"cos_to_cast_mean": round(float(to_cast.mean()), 4),
                    "cos_to_cast_spread": round(float(to_cast.max() - to_cast.min()), 4)})
    return out


def extra_figure(redraw: np.ndarray, seed_alpha: np.ndarray, margin: int = 15, tol: int = 40) -> float:
    """Share of canvas pixels away from the original silhouette that are not background grey."""
    import cv2

    near = cv2.dilate((seed_alpha > 127).astype(np.uint8), np.ones((2 * margin + 1, 2 * margin + 1), np.uint8))
    diff = np.abs(redraw.astype(np.int16) - np.array(GREY, np.int16)).max(axis=2) > tol
    return round(float((diff & (near == 0)).sum() / diff.size), 4)


def on_grey(rgba: Image.Image) -> Image.Image:
    canvas = Image.new("RGBA", rgba.size, GREY + (255,))
    canvas.alpha_composite(rgba.convert("RGBA"))
    return canvas.convert("RGB")


def run_job(cfg: Config, params: dict, fingerprint: str) -> dict:
    character, backend = params["character"], params["backend"]
    mode = params.get("mode", "independent")
    target = job_dir(cfg, character, backend, mode)
    if common.up_to_date(target, fingerprint):
        return json.loads((target / "record.json").read_text(encoding="utf-8"))["summary"]
    spec = settings(cfg)["characters"][character]
    reason = imagegen.availability(cfg, backend)
    tmp = common.scratch_dir(cfg, f"sprite-{character}-{backend}-{mode}")
    try:
        if reason:
            summary = {"status": "unavailable", "reason": reason}
            record = {"summary": summary}
        else:
            record = run_test(cfg, spec, backend, int(params.get("seed", 7)), tmp, mode=mode,
                              character=character)
            summary = record["summary"]
        common.write_json(tmp / "record.json", record)
        common.write_stamp(tmp, fingerprint, character=character, backend=backend)
        common.install_dir(tmp, target)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return summary


def run_test(cfg: Config, spec: dict, backend: str, seed: int, out: Path, mode: str = "independent",
             character: str | None = None) -> dict:
    res = spec["resource"].lower().replace(".", "_")
    base_dir = baseline.out_root(cfg) / "sprites" / res
    description = spec.get("description", "")
    frame_size = tuple(spec.get("frame_size", [384, 768]))
    images: list[dict] = []
    loop = bool(spec.get("loop", False))
    strength = strength_settings(cfg)

    # 1. cast sheet from the front-facing frame (baseline 2x, on grey); chained modes reuse the
    #    independent job's sheet so the modes differ only in how frames are drawn
    reuse = job_dir(cfg, character, backend) / "cast.png" if character else None
    if mode != "independent" and reuse is not None and reuse.exists():
        shutil.copyfile(reuse, out / "cast.png")
        images.append({"what": "cast", "reused": str(reuse)})
    else:
        cast_in, _ = fit_canvas(Image.open(base_dir / f"frame_{spec['cast_frame']:03d}.png").convert("RGBA"),
                                (1536, 1024))
        cast_in.save(out / "cast_input.png")
        rec = imagegen.generate(cfg, backend, prompt=CAST_PROMPT.format(description=description),
                                images=[out / "cast_input.png"], size=(1536, 1024), seed=seed,
                                out=out / "cast.png", log_dir=out / "logs")
        images.append({"what": "cast", **rec})
    cast = Image.open(out / "cast.png").convert("RGB")

    # 2. walk frames: edit conditioned on the frame and the cast sheet
    (out / "frames").mkdir()
    red_cut, red_alpha, base_cut, base_alpha, ious, extras = [], [], [], [], [], []
    picks: list[dict] = []
    first_agreement: float | None = None
    for k, index in enumerate(spec["walk"]):
        base_frame = Image.open(base_dir / f"frame_{index:03d}.png").convert("RGBA")
        canvas, (x, y, fw, fh) = fit_canvas(base_frame, frame_size)
        inp = out / "frames" / f"{index:03d}_input.png"
        canvas.save(inp)
        seed_alpha = np.zeros(frame_size[::-1], np.uint8)
        seed_alpha[y:y + fh, x:x + fw] = np.asarray(base_frame.getchannel("A").resize((fw, fh), Image.NEAREST))
        Image.fromarray(seed_alpha, "L").save(out / "frames" / f"{index:03d}_seed_alpha.png")
        request = {"prompt": FRAME_PROMPT.format(description=description), "images": [inp, out / "cast.png"]}
        if mode != "independent" and k > 0:
            prior = out / "frames" / f"{index:03d}_prior.png"
            cur = np.asarray(canvas)
            warped, _ = propagate.propagate_cycle([base_cut[-1], cur], [red_cut[-1], cur],
                                                  [base_alpha[-1], seed_alpha.astype(np.float32) / 255], [0],
                                                  lowfreq_sigma=0.0)
            Image.fromarray(warped[1]).save(prior)
            if mode == "chained-anchor":
                anchor = out / "frames" / f"{index:03d}_anchor.png"
                anch, _ = propagate.propagate_cycle([base_cut[0], cur], [red_cut[0], warped[1]],
                                                    [base_alpha[0], seed_alpha.astype(np.float32) / 255], [0],
                                                    lowfreq_sigma=0.0)
                Image.fromarray(anch[1]).save(anchor)
                request = {"prompt": CHAIN_PROMPT.format(description=description),
                           "images": [inp, anchor, out / "cast.png"]}
            elif mode == "chained":
                request = {"prompt": CHAIN_PROMPT.format(description=description),
                           "images": [inp, prior, out / "cast.png"]}
            else:
                request = {"prompt": STRENGTH_PROMPT.format(description=description),
                           "images": [prior], "settings": dict(strength)}   # the server takes no
                # references with `strength`: img2img on the prior alone
        final = out / "frames" / f"{index:03d}.png"
        tries = int(spec.get("first_frame_seeds", 1)) if mode != "independent" else 1
        if tries <= 1:
            rec = imagegen.generate(cfg, backend, **request, size=frame_size, seed=seed, out=final,
                                    log_dir=out / "logs")
            images.append({"what": f"frame {index}", **rec})
            redraw = Image.open(final).convert("RGB")
            if redraw.size != frame_size:
                redraw = redraw.resize(frame_size, Image.LANCZOS)
            rgba, alpha = cutout(redraw, seed_alpha)
        else:
            # Colour pick: the first frame is the best of `tries` seeds by agreement with the cast sheet's
            # saturated colours (it sets the colours the whole chain keeps); a later frame is retried with
            # other seeds only when it falls below 85% of the first frame's agreement.
            best = None
            for n in range(tries):
                path = out / "frames" / f"{index:03d}_s{seed + n}.png"
                rec = imagegen.generate(cfg, backend, **request, size=frame_size, seed=seed + n, out=path,
                                        log_dir=out / "logs")
                cand = Image.open(path).convert("RGB")
                if cand.size != frame_size:
                    cand = cand.resize(frame_size, Image.LANCZOS)
                c_rgba, c_alpha = cutout(cand, seed_alpha)
                score = colormatch.cast_agreement(np.asarray(cand), c_alpha, np.asarray(cast))
                images.append({"what": f"frame {index}", **rec, "cast_agreement": score})
                if best is None or score > best[0]:
                    best = (score, seed + n, cand, c_rgba, c_alpha, path)
                if k > 0 and first_agreement is not None and score >= 0.85 * first_agreement:
                    break
            score, used, redraw, rgba, alpha, path = best
            shutil.copyfile(path, final)
            if k == 0:
                first_agreement = score
            picks.append({"frame": index, "seed": used, "cast_agreement": score})
        rgba.save(out / "frames" / f"{index:03d}_rgba.png")
        red_cut.append(np.asarray(redraw))
        red_alpha.append(alpha)
        base_cut.append(np.asarray(canvas))
        base_alpha.append(seed_alpha.astype(np.float32) / 255)
        seed_b = seed_alpha > 127
        inter = np.logical_and(alpha > 0.5, seed_b).sum()
        union = np.logical_or(alpha > 0.5, seed_b).sum()
        ious.append(round(float(inter / max(union, 1)), 3))
        extras.append(extra_figure(np.asarray(redraw), seed_alpha))

    # 3. scores against the baseline
    red_seq, base_seq = sequence_scores(red_cut, red_alpha), sequence_scores(base_cut, base_alpha)
    crops = lambda arrs: [Image.fromarray(a) for a in arrs]  # noqa: E731
    red_id = identity_scores(crops(red_cut), cast)
    base_id = identity_scores(crops(base_cut), None)
    flicker = (red_seq["mean_delta"] / base_seq["mean_delta"]
               if red_seq["mean_delta"] and base_seq["mean_delta"] else None)
    base_twe = temporal_warp_error(base_cut, base_alpha, loop=loop)
    red_twe = temporal_warp_error(red_cut, base_alpha, flow_frames=base_cut, loop=loop)
    twe_ratio = (red_twe["e_hf"] / base_twe["e_hf"]
                 if red_twe["e_hf"] and base_twe["e_hf"] else None)
    seconds = [i["seconds"] for i in images if "seconds" in i]
    peaks = [i.get("peak_memory_gb") for i in images if i.get("peak_memory_gb")]
    dropped = sum(i.get("references_dropped", 0) for i in images)
    summary = {"status": "ok", "mode": mode, "loop": loop, "frames": len(spec["walk"]),
               "identity_conditioned": dropped == 0,
               "flicker_ratio": round(flicker, 3) if flicker else None,
               "twe_ratio": round(twe_ratio, 3) if twe_ratio else None,
               "twe_coverage": red_twe["coverage"],
               "drift": red_id["drift"], "baseline_drift": base_id["drift"],
               "drift_excess": round(red_id["drift"] - base_id["drift"], 4),
               "cos_to_cast_mean": red_id.get("cos_to_cast_mean"),
               "pose_iou_mean": round(float(np.mean(ious)), 3), "pose_iou_min": min(ious),
               "extra_figure_max": max(extras), "extra_figure": extras,
               **({"colour_picks": picks} if picks else {}),
               "seconds_per_image": round(float(np.mean(seconds)), 1),
               "peak_memory_gb": max(peaks) if peaks else None}
    if mode == "chained-strength":
        summary["strength"] = strength["strength"]
    limits = cfg.section("thresholds")
    if dropped:
        summary["note"] = (f"the backend dropped the cast sheet on {dropped} frame(s) (one input image only): "
                           "these are single-image edits, not identity-conditioned")
    summary["pass"] = bool(summary["identity_conditioned"] and summary["flicker_ratio"] is not None
                           and summary["flicker_ratio"] <= float(limits.get("sprite_max_flicker_ratio", 1.5))
                           and summary["twe_ratio"] is not None
                           and summary["twe_ratio"] <= float(limits.get("sprite_max_twe_ratio", 1.5))
                           and summary["drift_excess"] <= float(limits.get("sprite_max_drift_excess", 0.1))
                           and summary["pose_iou_min"] >= float(limits.get("sprite_min_pose_iou", 0.7))
                           and summary["extra_figure_max"] <= float(limits.get("sprite_max_extra_figure", 0.05)))
    # contact strip: baseline row over redraw row
    strip_w = frame_size[0] // 2
    strip = Image.new("RGB", (strip_w * len(red_cut), frame_size[1]), GREY)
    for k, (b, r) in enumerate(zip(base_cut, red_cut)):
        strip.paste(Image.fromarray(b).resize((strip_w, frame_size[1] // 2)), (k * strip_w, 0))
        strip.paste(Image.fromarray(r).resize((strip_w, frame_size[1] // 2)), (k * strip_w, frame_size[1] // 2))
    strip.save(out / "strip.jpg", quality=88)
    return {"summary": summary, "images": images,
            "redraw": {"sequence": red_seq, "identity": red_id, "twe": red_twe},
            "baseline": {"sequence": base_seq, "identity": base_id, "twe": base_twe},
            "pose_iou": ious, "walk": spec["walk"], "cast_frame": spec["cast_frame"]}
