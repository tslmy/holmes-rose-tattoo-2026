"""Objective checks for the three kinds of drift (see docs/consistency-pilot.md).

1. Fidelity to the 1996 frame (per asset): silhouette IoU, low-pass colour difference, per-part colour
   difference (the 1996 colour clusters: coat, scarf, skin, hat...), low-pass structure agreement.
2. Identity across assets (per character): colour signatures of the head (top fifth of the figure) and of the
   body, compared between every pair of assets of one character, against the same spread in the 1996 art;
   optionally an image embedding (DINOv2) of the head when torch and transformers are installed.
3. Temporal consistency (per asset): texture crawl (high-pass warp error along the 1996 motion) and flicker,
   both as ratios to the 1996 frames, plus per-part colour flicker (a scarf that changes colour between frames).

numpy and OpenCV only (DINOv2 optional). All colour differences are CIE76 Delta E in Lab.
"""
from __future__ import annotations

import itertools

import numpy as np

from .assets import Asset, Frame, to_lab


# ---------- helpers ----------

def _blur_masked(rgb: np.ndarray, a: np.ndarray, sigma: float) -> np.ndarray:
    import cv2
    w = cv2.GaussianBlur(a.astype(np.float32), (0, 0), sigma)[..., None]
    c = cv2.GaussianBlur(rgb.astype(np.float32) * a[..., None], (0, 0), sigma)
    return np.where(w > 1e-3, c / np.maximum(w, 1e-3), 0).clip(0, 255).astype(np.uint8)


def _erode(m: np.ndarray, px: int) -> np.ndarray:
    import cv2
    if px <= 0:
        return m
    return cv2.erode(m.astype(np.uint8), np.ones((2 * px + 1, 2 * px + 1), np.uint8)) > 0


def _r(x, n=3):
    return None if x is None else round(float(x), n)


# ---------- 1. fidelity ----------

def fidelity(asset: Asset, sigma: float = 3.0) -> dict:
    ious, des, structs = [], [], []
    part_new = {k: [] for k in range(len(asset.parts))}
    part_old = {k: [] for k in range(len(asset.parts))}
    for f, lab_i in zip(asset.frames, asset.labels):
        mn, mo = f.new_a > 0.5, f.old_a > 0.5
        union = (mn | mo).sum()
        ious.append((mn & mo).sum() / union if union else 0)
        both = _erode(mn & mo, 3)
        if both.sum() < 20:
            continue
        ln = to_lab(_blur_masked(f.new, f.new_a, sigma))
        lo = to_lab(_blur_masked(f.old, f.old_a, sigma))
        des.append(float(np.linalg.norm(ln - lo, axis=-1)[both].mean()))
        gn, go = ln[..., 0], lo[..., 0]
        import cv2
        gxn, gyn = cv2.Sobel(gn, cv2.CV_32F, 1, 0), cv2.Sobel(gn, cv2.CV_32F, 0, 1)
        gxo, gyo = cv2.Sobel(go, cv2.CV_32F, 1, 0), cv2.Sobel(go, cv2.CV_32F, 0, 1)
        vn = np.stack([gxn[both], gyn[both]], 1).ravel()
        vo = np.stack([gxo[both], gyo[both]], 1).ravel()
        den = np.linalg.norm(vn) * np.linalg.norm(vo)
        structs.append(float(vn @ vo / den) if den else 0)
        labn = to_lab(f.new)
        labo = to_lab(f.old_raw)
        for k in part_new:
            m = _erode(lab_i == k, 2) & mn
            if m.sum() >= 8:
                part_new[k].append(labn[m])
                part_old[k].append(labo[m])
    parts = []
    for k in part_new:
        if not part_new[k]:
            continue
        pn, po = np.concatenate(part_new[k]), np.concatenate(part_old[k])
        parts.append(dict(part=k, pixels=int(len(pn)), dE=_r(np.linalg.norm(pn.mean(0) - po.mean(0)), 2),
                          old_lab=[_r(v, 1) for v in po.mean(0)], new_lab=[_r(v, 1) for v in pn.mean(0)]))
    tot = sum(p["pixels"] for p in parts) or 1
    return dict(sil_iou_mean=_r(np.mean(ious)), sil_iou_min=_r(np.min(ious)),
                lowpass_dE=_r(np.mean(des), 2) if des else None,
                part_dE_mean=_r(sum(p["dE"] * p["pixels"] for p in parts) / tot, 2),
                part_dE_max=_r(max((p["dE"] for p in parts), default=None), 2),
                structure=_r(np.mean(structs)) if structs else None, parts=parts)


# ---------- 3. temporal ----------

def _warp_error_hf(frames: list[np.ndarray], alphas: list[np.ndarray], flow_frames: list[np.ndarray],
                   loop: bool, sigma: float = 2.5, fb_px: float = 2.0) -> float | None:
    """Mean |high-pass(frame t+1) - high-pass(frame t warped onto t+1)| along the flow of flow_frames,
    inside the eroded silhouette, where the flow is forward-backward consistent (as sprite_test's gate)."""
    import cv2
    n = len(frames)
    pairs = [(t, (t + 1) % n) for t in range(n if loop else n - 1)]
    errs = []
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    for i, j in pairs:
        gi = cv2.cvtColor(flow_frames[i], cv2.COLOR_RGB2GRAY)
        gj = cv2.cvtColor(flow_frames[j], cv2.COLOR_RGB2GRAY)
        b = dis.calc(gj, gi, None)
        f = dis.calc(gi, gj, None)
        h, w = gi.shape
        gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        mx, my = gx + b[..., 0], gy + b[..., 1]
        fx = cv2.remap(f[..., 0], mx, my, cv2.INTER_LINEAR)
        fy = cv2.remap(f[..., 1], mx, my, cv2.INTER_LINEAR)
        ok = (np.abs(b[..., 0] + fx) + np.abs(b[..., 1] + fy)) < fb_px
        valid = _erode(alphas[j] > 0.5, 3) & ok
        if valid.sum() < 20:
            continue
        warped = cv2.remap(frames[i].astype(np.float32), mx, my, cv2.INTER_LINEAR)
        a = frames[j].astype(np.float32)
        hp_a = a - cv2.GaussianBlur(a, (0, 0), sigma)
        hp_w = warped - cv2.GaussianBlur(warped, (0, 0), sigma)
        errs.append(float(np.abs(hp_a - hp_w)[valid].mean()))
    return float(np.mean(errs)) if errs else None


def _mean_delta(frames, alphas):
    d = []
    for (a, ma), (b, mb) in zip(zip(frames, alphas), zip(frames[1:], alphas[1:])):
        m = np.maximum(ma, mb) > 0.5
        if m.any():
            d.append(float(np.abs(a.astype(np.float32) - b.astype(np.float32))[m].mean()))
    return float(np.mean(d)) if d else None


def on_grey(rgb: np.ndarray, a: np.ndarray) -> np.ndarray:
    k = a[..., None].astype(np.float32)
    return (rgb * k + 128 * (1 - k)).round().astype(np.uint8)


def temporal(asset: Asset) -> dict:
    if len(asset.frames) < 2:
        return {}
    new = [on_grey(f.new, f.new_a) for f in asset.frames]
    old = [on_grey(f.old, f.old_a) for f in asset.frames]
    na = [f.new_a for f in asset.frames]
    oa = [f.old_a for f in asset.frames]
    e_new = _warp_error_hf(new, na, old, asset.loop)
    e_old = _warp_error_hf(old, oa, old, asset.loop)
    d_new, d_old = _mean_delta(new, na), _mean_delta(old, oa)
    # per-part colour flicker: frame-to-frame change of each part's mean colour, new minus 1996
    flick = []
    for k in range(len(asset.parts)):
        mn_new, mn_old = [], []
        for f, lab_i in zip(asset.frames, asset.labels):
            m = _erode(lab_i == k, 2) & (f.new_a > 0.5)
            if m.sum() < 8:
                mn_new.append(None)
                mn_old.append(None)
                continue
            mn_new.append(to_lab(f.new)[m].mean(0))
            mn_old.append(to_lab(f.old_raw)[m].mean(0))
        steps_n = [np.linalg.norm(a - b) for a, b in zip(mn_new, mn_new[1:]) if a is not None and b is not None]
        steps_o = [np.linalg.norm(a - b) for a, b in zip(mn_old, mn_old[1:]) if a is not None and b is not None]
        if steps_n:
            flick.append((float(np.mean(steps_n)) - float(np.mean(steps_o)), float(np.max(steps_n))))
    return dict(crawl=_r(e_new / e_old, 2) if e_new and e_old else None, e_hf_new=_r(e_new), e_hf_1996=_r(e_old),
                flicker=_r(d_new / d_old, 2) if d_new and d_old else None,
                part_flicker_excess=_r(max((x[0] for x in flick), default=None), 2),
                part_flicker_step_max=_r(max((x[1] for x in flick), default=None), 2))


# ---------- 2. identity ----------

HEAD_SHARE = 0.2
BINS = (6, 8, 8)
RANGES = ((0, 100), (-40, 60), (-40, 70))


def _hist(lab_pix: np.ndarray) -> np.ndarray:
    h, _ = np.histogramdd(lab_pix, bins=BINS, range=RANGES)
    h = h.ravel()
    return h / max(h.sum(), 1)


def _regions(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m = a > 0.5
    rows = np.nonzero(m.any(1))[0]
    if rows.size == 0:
        return m, m
    cut = rows[0] + HEAD_SHARE * (rows[-1] - rows[0])
    rr = np.arange(m.shape[0])[:, None]
    return m & (rr <= cut), m & (rr > cut)


def signature(asset: Asset, which: str = "new") -> dict:
    """Colour signature of the head and the body, pooled over the asset's frames."""
    head, body, per_frame = [], [], []
    for f in asset.frames:
        rgb, a = (f.new, f.new_a) if which == "new" else (f.old, f.old_a)
        h_m, b_m = _regions(a)
        lab = to_lab(rgb)
        head.append(lab[_erode(h_m, 1)])
        body.append(lab[_erode(b_m, 2)])
        per_frame.append((_hist(lab[_erode(h_m, 1)]), _hist(lab[_erode(b_m, 2)])))
    return dict(head=_hist(np.concatenate(head)), body=_hist(np.concatenate(body)), frames=per_frame)


def hellinger(p: np.ndarray, q: np.ndarray) -> float:
    return float(np.sqrt(max(0.0, 1 - np.sqrt(p * q).sum())))


def within_identity(asset: Asset) -> dict:
    """Largest distance of one frame's signature from the asset's pooled signature, new minus 1996."""
    out = {}
    for which in ("new", "old"):
        s = signature(asset, which)
        out[which] = max(max(hellinger(h, s["head"]), hellinger(b, s["body"])) for h, b in s["frames"])
    return dict(frame_sig_max=_r(out["new"]), frame_sig_max_1996=_r(out["old"]),
                frame_sig_excess=_r(out["new"] - out["old"]))


def cross_identity(assets: list[Asset]) -> dict:
    """Per character: mean pairwise distance between assets' signatures (head and body), new vs 1996."""
    by_char: dict[str, list[Asset]] = {}
    for a in assets:
        by_char.setdefault(a.character, []).append(a)
    res = {}
    for char, group in by_char.items():
        if len(group) < 2:
            continue
        sig = {w: [signature(a, w) for a in group] for w in ("new", "old")}
        row = {}
        for part in ("head", "body"):
            for w in ("new", "old"):
                d = [hellinger(x[part], y[part]) for x, y in itertools.combinations(sig[w], 2)]
                row[f"{part}_{w}"] = _r(np.mean(d))
                if w == "new":
                    row[f"{part}_pairs"] = {f"{group[i].name}~{group[j].name}": _r(v) for (i, j), v in
                                           zip(itertools.combinations(range(len(group)), 2), d)}
            row[f"{part}_excess"] = _r(row[f"{part}_new"] - row[f"{part}_old"])
        emb = dino_cross(group)
        if emb:
            row.update(emb)
        res[char] = row
    return res


def dino_cross(group: list[Asset]) -> dict | None:
    """Optional: mean pairwise cosine distance of DINOv2-small embeddings of head crops (new art only)."""
    try:
        import torch
        from transformers import AutoImageProcessor, AutoModel
    except Exception:
        return None
    from PIL import Image
    try:
        proc = AutoImageProcessor.from_pretrained("facebook/dinov2-small")
        model = AutoModel.from_pretrained("facebook/dinov2-small").eval()
    except Exception:
        return None
    embs = []
    for a in group:
        crops = []
        for f in a.frames[:: max(1, len(a.frames) // 6)]:
            h_m, _ = _regions(f.new_a)
            ys, xs = np.nonzero(h_m)
            if ys.size == 0:
                continue
            pad = 6
            c = on_grey(f.new, f.new_a)[max(0, ys.min() - pad):ys.max() + pad, max(0, xs.min() - pad):xs.max() + pad]
            crops.append(Image.fromarray(c))
        with torch.no_grad():
            out = model(**proc(images=crops, return_tensors="pt")).last_hidden_state[:, 0]
        v = torch.nn.functional.normalize(out.mean(0), dim=0).numpy()
        embs.append(v)
    d = [1 - float(x @ y) for x, y in itertools.combinations(embs, 2)]
    return dict(head_dino_dist=_r(np.mean(d)))


# ---------- all ----------

def detail(asset: Asset, sigma: float = 1.0) -> dict:
    """Fine detail inside the figure: mean |Laplacian of Gaussian| of lightness (higher = crisper).

    Fidelity and crawl reward art that is close to the blurred 1996 frame and smooth in time, so a soft result
    can score well on both. Compare `detail` between variants of one asset (e.g. against the current pack) to see
    what was given up; the 1996 value (de-dithered) is reported for scale."""
    import cv2

    def energy(rgb, a):
        L = to_lab(rgb)[..., 0]
        log = cv2.Laplacian(cv2.GaussianBlur(L, (0, 0), sigma), cv2.CV_32F)
        m = _erode(a > 0.5, 3)
        return float(np.abs(log)[m].mean()) if m.any() else None

    new = [energy(f.new, f.new_a) for f in asset.frames]
    old = [energy(f.old, f.old_a) for f in asset.frames]
    new, old = [v for v in new if v is not None], [v for v in old if v is not None]
    return dict(detail=_r(np.mean(new)) if new else None, detail_1996=_r(np.mean(old)) if old else None)


def score_asset(asset: Asset) -> dict:
    return dict(name=asset.name, character=asset.character, frames=len(asset.frames),
                fidelity=fidelity(asset), temporal=temporal(asset), identity=within_identity(asset),
                detail=detail(asset))
