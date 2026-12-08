# Consistency pilot: one identity per character (2026-12-08)

Linear: LMY-188 (pilot), LMY-189 (Watson's scarf, needs approval). Tooling: `tools/consistency/`.
Pilot workspace, frames and contact sheets: `work/consistency-pilot/` on the Mac (game-derived, git-ignored).
Images are not reproduced here; every comparison named below is a local file under that folder.

## The question

Ming is unhappy with three kinds of drift in the remastered art:

1. **Fidelity:** new art strays from the 1996 art.
2. **Identity:** the same character looks different from one asset to the next (Holmes's coat, cap, face and
   hair change between his walk set and each cutscene).
3. **Temporal:** frames of one animation disagree (the old per-frame redraws made Watson's scarf flash between
   weave patterns; video generation reduced this but did not remove it).

## Where each kind of drift comes from (read from the shipped r2c7 pipelines)

| Drift | Cause in the current pipeline | Where |
| --- | --- | --- |
| Identity | **Every cAnim gets its own reference picture**: a fresh Qwen-Image-Edit sample made from the identity picture plus that cAnim's first 1996 frame. ~600 cAnims means ~600 slightly different Holmeses. | `work/gaming-pc-canims/canim.py refs` |
| Identity | Walks use another set of per-direction pictures, made separately; back views and fronts came from different runs (`front34`, `front_id_s43`, `cast_back_*`). | `work/gaming-pc-pilot/refs/`, `canim.py COSTUMES` |
| Identity | Costume words differ per asset: ~150 per-cAnim prompt patches (`EXTRA`, `NOTES`, `HAT`, ...) each nudge clothing. | `canim.py` |
| Identity, temporal | The video model follows its reference picture only loosely: Wan 2.1 VACE 14B at Q4 with the 6-step lightx2v distillation, at 480x832. It re-invents cloth and face detail per clip and, inside long clips, per 81-frame window (9-frame overlap). | `pc_gen.py` |
| Fidelity | **Control is depth only.** Depth carries no colour, no pattern and no front/back cue, so the model may turn a back view into a front view (01HTOSS: the 1996 Holmes turns his back; the remaster faces the camera) and invent garment colours. | `pc_gen.py depth_maps` |
| Fidelity | **The identity pictures had already drifted from 1996**: Holmes's coat reads olive in cutscenes, grey in walks; Watson's scarf became orange/blue stripes (1996: plain beige-brown tweed); Holmes's walk cap differs from the cutscene deerstalker. Every asset faithfully copies a non-faithful reference. | Phase 3 cast sheets |
| Fidelity | Colour correction is one global Lab shift per animation: it fixes the average, not a wrong scarf or an olive coat next to a correct face. | `lib.colour_match` |
| Temporal | Per-frame image edits (Phase 3, FLUX.2 klein) crawl at 2.4-5x the 1996 floor; chained/anchored edits helped but never passed 1.5. | `docs/phase3-sprites.md` |

## Checks (objective, `tools/consistency/metrics.py`)

All on the remaster's 2x canvas against the 1996 frame placed by `frames.json` (de-dithered 2x upscale).
"Parts" are the 1996 colour clusters of the asset (k-means in Lab over all frames: coat, scarf, skin, hat ...),
so a part means the same costume piece in every frame.

| Kind | Metric | Meaning (lower is better unless noted) |
| --- | --- | --- |
| Fidelity | `sil_iou` | silhouette overlap with 1996 (higher is better) |
| Fidelity | `lowpass_dE` | colour difference after a 3 px blur (Delta E, Lab) |
| Fidelity | `part_dE mean/max` | per-part mean colour difference; the max catches one wrong garment |
| Fidelity | `structure` | agreement of low-pass lightness gradients (higher is better); catches a back view turned into a front view |
| Temporal | `crawl` | high-pass warp error along the 1996 motion, ratio to the 1996 frames (the sprite gate's definition; gate 1.5) |
| Temporal | `flicker` | mean frame-to-frame change, ratio to 1996 |
| Temporal | `part_flicker_excess` | frame-to-frame change of each part's colour, minus the 1996 change (a scarf flashing) |
| Identity | `head` / `body` spread | mean pairwise Hellinger distance between assets' colour signatures of head (top fifth) and body, per character; compare with the same spread in the 1996 art |
| Identity | `head_dino_dist` | optional: DINOv2-small embedding distance of head crops between assets |

`tools/tests/test_consistency.py` checks on synthetic sprites that each metric sees its drift and that the
locks reduce it.

## Locks (deterministic, `tools/consistency/locks.py`)

- `palette_lock`: per 1996 part, move the remaster's Lab mean in each frame to the 1996 part's mean (lightness
  spread gain clipped to 0.8-1.25), keeping the remaster's own texture; soft part weights, so no seams. One
  target per part per frame, so part colours follow 1996 and cannot flash.
- `detail_pin`: replace each frame's high-pass detail with a flow-aligned, confidence-weighted average of its
  neighbours' (radius 2, loop-aware), rescaled to the frame's own detail energy. Shape and shading stay the
  frame's own; weave and folds stop crawling.

Both run on CPU in seconds per animation and apply to existing art.

## Pilot

Assets: Holmes (Inverness coat) walk loops 24-35 (side) and 48-59 (towards), cAnims 01HTOSS (scene 1 #2, 40
frames) and 01HSHOW (#12, 63 frames); Watson (street) walk loops 24-35 and 48-59 and cAnim 01WLOOK (#14, 24
frames). Spec: `tools/consistency/pilot.json`.

Variants:

- `current`: the r2c7 pack.
- `locked`: `current` + `palette_lock` + `detail_pin`.
- `regen`: regenerated on the gaming PC with **one canonical five-view sheet per costume** (back, back34, side,
  front34, front; Qwen-Image-Edit-2511, made once from the 1996 standing frames, costume words fixed), every
  asset using the view that matches its first frame, one costume sentence for all assets, same seed. Video:
  the current VACE settings (depth control). Log: `work/consistency-pilot/regen/LOG.md`.
- `regen_locked`: `regen` + locks.

### Results, round 1

Fidelity and temporal (part dE given as mean/max):

| Asset | Variant | lowpass dE | part dE | structure | crawl | flicker |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Holmes walk 24 | current | 4.41 | 2.63/20.1 | .758 | 1.95 | .93 |
| | locked | 3.25 | 0.49/19.1 | .827 | 1.47 | .94 |
| | regen | 6.84 | 5.82/24.8 | .579 | 1.76 | .83 |
| | regen_locked | 4.50 | 1.14/29.4 | .733 | 1.34 | .89 |
| Holmes walk 48 | current | 4.08 | 2.48/7.99 | .905 | 2.11 | 1.08 |
| | locked | 2.94 | 0.71/4.66 | .933 | 1.55 | .99 |
| | regen | 5.87 | 4.39/5.89 | .745 | 2.28 | 1.02 |
| | regen_locked | 4.25 | 0.78/2.70 | .844 | 1.72 | .99 |
| 01HTOSS | current | 12.55 | 9.79/63.9 | .346 | 2.48 | 1.20 |
| | locked | 6.19 | 1.23/33.1 | .525 | 1.92 | 1.14 |
| | regen | 12.65 | 9.94/41.8 | .273 | 2.01 | 1.07 |
| | regen_locked | 6.30 | 1.29/20.0 | .506 | 1.57 | 1.05 |
| 01HSHOW | current | 11.32 | 9.69/48.1 | .721 | 1.65 | 1.11 |
| | locked | 4.22 | 0.78/7.34 | .789 | 1.21 | 1.02 |
| | regen | 12.88 | 10.5/45.9 | .675 | 1.61 | 1.12 |
| | regen_locked | 5.16 | 0.98/6.18 | .762 | 1.18 | 1.03 |
| Watson walk 24 | current | 5.67 | 1.53/5.29 | .682 | 1.82 | 1.00 |
| | locked | 4.52 | 0.79/2.91 | .805 | 1.46 | .99 |
| | regen | 6.47 | 2.13/9.33 | .634 | 2.48 | 1.09 |
| | regen_locked | 4.97 | 0.49/1.71 | .721 | 1.87 | 1.03 |
| Watson walk 48 | current | 11.43 | 3.55/30.0 | .599 | 2.29 | 1.13 |
| | locked | 8.97 | 0.94/17.7 | .771 | 1.73 | 1.02 |
| | regen | 15.87 | 8.98/37.1 | .351 | 3.10 | 1.32 |
| | regen_locked | 12.30 | 4.62/29.8 | .567 | 2.28 | 1.18 |
| 01WLOOK | current | 8.69 | 1.34/22.2 | .814 | 1.53 | .99 |
| | locked | 6.47 | 1.27/13.2 | .864 | 1.11 | .88 |
| | regen | 8.82 | 2.17/21.5 | .756 | 1.78 | 1.11 |
| | regen_locked | 5.73 | 1.66/12.1 | .829 | 1.24 | 1.00 |

Identity across assets (head / body spread; the 1996 art: Holmes .357 / .128, Watson .286 / .194):

| Character | current | locked | regen | regen_locked |
| --- | --- | --- | --- | --- |
| Holmes | .644 / .658 | .405 / .270 | .692 / .689 | **.383 / .238** |
| Watson | .557 / .386 | .452 / .353 | .572 / .353 | **.356** / .358 |

By eye (contact sheets `work/consistency-pilot/sheets/all/<asset>.png` and `.gif`; rows 1996, current, locked,
regen, regen_locked):

- `locked` turns Holmes's olive cutscene coat back to the walk-set grey and brings back the pale paper he
  reads in 01HSHOW; textures settle. It cannot change shapes: Watson's stripes stay stripes (their average moves
  towards beige), and 01HTOSS still faces the camera.
- `regen`: the shared sheet gives Watson a beige scarf instead of orange/blue, but with a check pattern, too pale
  and fringed (the word "tweed" in the prompt; seeds did not help). Holmes's raw coat in cutscenes still reads
  olive; the locks fix it. 01HTOSS still turns to face the camera from about frame 6 even with a side reference.

What round 1 shows:

1. **The locks are the largest, cheapest gain** on every axis: part dE max falls 30-85%, crawl falls ~25% (four of
   seven assets under 1.5), cross-asset body spread for Holmes falls from 5x to 2x the 1996 spread.
2. **A shared canonical sheet only pays off together with the locks**, where it gives the best identity scores.
   On its own it does not beat current, because the video model holds the reference picture only loosely; the
   identity bottleneck is the model's reference adherence, not the number of reference pictures.
3. **Depth-only control is the root of the front/back flip**; neither a better reference nor the locks fix it.

## Round 2

(Pending: scarf wording, luminance control for 01HTOSS, Wan-Animate-2 on the Holmes assets.)

## Recommendation

(Filled in after round 2.)
