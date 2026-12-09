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

## Round 2 and 2b

Same canonical-sheet setup, three changes tested (log: `regen/LOG.md`, rounds 2 and 2b):

- **Luminance control instead of depth (VACE).** The control video is the de-dithered lightness of the 1996
  frames on grey, on the same canvas as the depth drive. Lightness carries what depth lacks: which side is the
  face, where garments change, front versus back. In 01HTOSS Holmes now turns his back from frame 6 as in 1996.
  Variant `lum` / `lum_locked`, all 7 assets.
- **Watson's scarf.** Without "tweed" in the prompt the checks and fringe go, but the scarf stays cream and too
  long. Adding a de-dithered crop of the 1996 scarf as a third Qwen-edit picture gets the colour and the length
  right; in some views it still comes out two-tone.
- **Wan-Animate-2** (Apache-2.0, distilled Q3_K_M GGUF, 9.85 GB downloaded, 12 GB card, 143-174 s per asset): the
  walks move well and the coat and cap look good, but the figure does not follow the 1996 silhouette (IoU 0.73
  and 0.83 against 0.94-0.96 for VACE), and 01HTOSS breaks (horn-like hat flaps, collapsed crouch frames, blur).
  It is built to retarget motion onto a new body, which is the wrong goal when the 1996 silhouette has to hold.

Luminance control, after the locks (`lum_locked`), all 7 assets:

| Measure | lum_locked | depth + locks (best of rounds 1-2) |
| --- | --- | --- |
| structure | 0.96-0.99 on every asset | 0.51-0.96 |
| lowpass dE | 1.45-3.73 | 2.94-12.3 |
| crawl | 0.43-0.74 (all under the 1.5 gate, most under the 1996 floor) | 1.11-2.28 |
| Holmes identity (head / body) | **0.400 / 0.198** | 0.383 / 0.238 |
| Watson identity (head / body) | 0.383 / 0.383 | 0.357 / 0.337 |

By eye: all four Holmes assets look right (01HTOSS turns away, 01HSHOW keeps the paper; raw coats read olive and
the lock makes them grey). Watson's walk scarves are short, brown and speckled, close to 1996. Two faults: in
Watson walk 48 a pale bag-like shape appears at his left hand from frame 3, and **01WLOOK fails** (no bowler, a
blurred face, an orange scarf in the raw frames, and a chair-like object read out of 1996 shading). Luminance
control makes the model take the 1996 shading literally, so a dark or pale patch of the old art can turn into an
object. That needs a per-asset check, which `structure` alone does not give (it scored 01WLOOK high).

Crawl under 1.0 means the new frames move more smoothly than the 1996 frames. Part of that is real (the 1996
dither crawls). Part of it may be lost fine detail, so judge sharpness on the sheets as well.

## Round 3: an identity LoRA for Holmes

A Wan 2.1 T2V 14B LoRA (musubi-tuner, rank 32, fp8 base, 20 blocks swapped, 2000 steps, 4 h on the 12 GB card,
peak 11.9 GB). It was trained on the five canonical views plus 21 hand-checked `regen2_locked` frames and tested
inside the VACE graph with luminance control (strength 0.8 on four assets, 1.0 on one).

| Holmes, after locks | structure | lowpass dE (walk 24 / walk 48 / 01HTOSS / 01HSHOW) | crawl | identity head / body |
| --- | --- | --- | --- | --- |
| lum_locked | 0.964-0.992 | 1.45 / 1.72 / 2.05 / 2.11 | 0.52-0.72 | 0.400 / 0.198 |
| lora_lum_locked | 0.966-0.993 | 1.39 / 1.67 / 2.07 / 2.17 | 0.55-0.71 | 0.389 / 0.198 |

By eye the LoRA frames are near copies of the luminance-only frames, and the raw cutscene coat still reads
olive. With luminance control and one canonical reference set, the look is already pinned. The LoRA was also
trained on the plain T2V model and applied to the Q4 VACE model under a 6-step distillation, which probably
dilutes it. **Not worth adding now.** Revisit it only if a base model without strong structural control is used
(for example free-form NPC cutscenes), and then train it on that model itself.

## Round 4: Watson's invented objects

The pale shape at Watson's hand (walk 48, and walk 24 too) and the chair beside him in 01WLOOK did not come from
the 1996 frames. They came from his reference picture, whose scarf hangs to mid-thigh. Luminance control leaves
that scarf end no room inside the 1996 outline, so the model draws it beside his leg or hand.

The fix has two parts:

1. **Blended control** for these assets: each control frame is half luminance and half depth. This also brings
   back the bowler and sharpens the face in 01WLOOK.
2. **Outline clip** after matting: keep only what lies inside the 1996 outline widened by 3 px, plus everything
   below the feet so the shadow survives.

Picks, after the locks (structure / part dE max / crawl):

| Asset | Pick | Result |
| --- | --- | --- |
| 01WLOOK | blend, seed 11, clip | .923 / 11.7 / .80 |
| Watson walk 48 | blend, seed 23, clip | .975 / 12.7 / .50 |
| Watson walk 24 | luminance at strength 0.7, clip | .978 / 2.3 / .68 |

Pure luminance at 0.5 strength loses structure (.67). Watson walk 48 misses the colour gate by 0.7, but no object
appears, so it was preferred by eye.

Watson's identity across assets is now head .374 / body .286, the best of the pilot. The 1996 art scores .286 /
.194. What is left:

- The scarf is two-tone in the reference picture.
- 01WLOOK's face is a little soft.
- A faint sliver shows by his hand in 2-3 frames of walk 48.

All tries are in `regen/LOG.md` (round 4). The picture boards for review (`work/consistency-pilot/illustrations/`,
regenerated by `make.py`) are:

- one strip and one GIF per asset (1996 / current / recommended);
- identity boards for Holmes and Watson;
- the scarf options;
- the effect of the locks alone;
- the rejected routes.

## Round 5: softness

Seen by eye, the round 4 picks are faithful but soft: faces blur and cloth folds flatten. A new check,
`detail` (mean |LoG| of lightness inside the eroded figure), puts them at about 0.5x the sharpness of today's
pack. Today's pack is crisp because each frame was redrawn freely, which is also why it drifts.

- **5: sharp control.** The control video is the lightness of ESRGAN-upscaled 1996 frames rather than the
  plain de-dithered ones. Cloth, buttons and shoes come out crisp (detail about 0.79x), but the model copies
  the upscaler's face faults: mismatched eyes, smeared features. Rejected.
- **5b: sharp body, soft head.** Sharp control on the body; the round 4 control inside a head mask (top 18% of
  the figure, feathered 6 px). Faces are natural again but still soft. Detail 0.72 / 0.72 / 0.69x today's pack
  for Holmes walk 48 / 01HTOSS / Watson walk 48; structure .991 / .963 / .987; crawl .78 / 1.01 / .73.

Watson's scarf is still two-tone, with pale slivers by his hand and leg in frames 2, 4 and 9 of walk 48. The
boards are in `work/consistency-pilot/illustrations/round5/` (strip, faces close-up and GIF per asset).

Open: a face-only detail pass, so that faces reach today's crispness without per-frame drift.

## Round 6: a face-only pass (not adopted)

Each head was cut out in a tracked window, upscaled to 480 px tall and run through VACE again. The control was
the plain 1996 lightness and the reference was the canonical head. The new heads were then pasted back into
the 5b frames. At strength 1.0 the model copies the blurred control: head detail 0.51 / 0.43 / 0.55x, no better
than 5b. At 0.8 it drops the pose: 01HTOSS turns his face to the camera where 1996 shows the back of his head.
Making the head window bigger does not help while the head's control is blurred lightness.

Next to try: a head control without the blur (edges or pose), or a still-image face model run frame by frame
with a check that frames stay consistent.

## Round 7: a head pass guided by pose

The face pass from round 6 again, but the head's control is now a face-landmark map, not blurred lightness.
DWPose finds all 68 face points even on the tiny 1996 faces (score 0.93-0.98 on the walks). The map is drawn on
black, over a dim silhouette of the head's outline and large shapes.

- A pose map mixed into a lightness picture gets painted onto the face (white dot rings, coloured brows).
  Pose and lightness must stay apart.
- Jaw points drawn as dots leave a dotted jaw, and without the jaw the mouth points read as a grin. What works
  is a jaw drawn as one thin dim line, no inner-mouth points (DWPose face 60-67) and "neutral expression, mouth
  closed" in the prompt.
- Back views: the model draws a face even when the map has no face points. A low DWPose face score (0.52-0.66)
  marks back-of-head frames. Those frames keep the round 5b head, with a crossfade over 2 frames. A separate back
  pass (canonical back view, "seen from behind" prompt) shows more hair detail but fits the outline loosely
  (structure .87).

Picks, after the locks (structure / part dE max / crawl / detail of the head alone vs today's pack):

| Asset | Pick | Result |
| --- | --- | --- |
| Holmes walk 48 | r7i | .950 / 4.3 / .96 / .75x (5b: .59x) |
| 01HTOSS | r7k: the 5b head on all 40 frames (= r5b) | .963 / 7.8 / 1.01 |
| Watson walk 48 | r7d | .945 / 22.3 / .95 / .78x (5b: .61x) |

By eye, faces are crisp and natural, the same in every frame, and they face the way 1996 does. Head detail is
not 1.0x because today's pack sharpens skin texture the 1996 frames never had. The cost is structure (.99 to
.95) and crawl (.78 to .96 on Holmes's walk). Code and boards: `regen/r7.py`, `regen/pose7.py`,
`illustrations/round7h/best_so_far.jpg` on the Mac.

Ming rejected the first 01HTOSS pick (r7d), because frames 0-16 drew a profile face. In 1996 those frames are
a rear three-quarter view, turning into a stoop with the head down. A back pass on all frames (canonical back34
and back views, a "face turned away" prompt, silhouette-only control) still drew eye, nose and mouth while he
stoops. So 01HTOSS keeps the face-free 5b head throughout. Rule: run the head pass only on frames where the 1996
frame shows a face.

Seen in the game (ScummVM screenshots, save holmes_street.000), the cool coat stood out more than the soft
head. In r2c7, scene_001/canim_002 is marked "graded": false and has no entry in the scene's grade.json, so it
plays without the room grade that the walk gets. Copying the walk's grade (R x1.15, G x1.11, B x0.90) fixes it.
Every regenerated cAnim needs a grade entry, and Step A should look for cAnims that are missing one.

## Sharp1: body texture

The heads stay as picked. On the body only:

- **s1:** copy the high frequencies of r2c7, flow-warped, where the structure agrees.
- **s2:** a per-frame Qwen-Image-Edit-2511 pass at 0.6 on crops with light grain added, then `detail_pin`.

s2 followed by s1 gives body detail of 1.11x / 0.91x / 0.72x the current pack for 01HTOSS / Holmes walk /
Watson walk, up from 0.81 / 0.72 / 0.58. Structure holds (.92-.95). Crawl rises to 1.3-1.6 but stays under
r2c7's 2.1-2.5. In game, Holmes's coat gets a tweed weave close to r2c7, though r2c7's fold edges are still
crisper. Watson's dark suit barely changes. Two edit settings fail: at 0.65 the edit draws radial pleats, and
with grain at 0.75 it draws a dotted check. On Watson's scarf, s1 copies r2c7's stripe edges as faint bands.

## Final1: the full recipe on all 7 pilot assets

The steps, in order:

1. Body from the luminance or blend control pick.
2. Head pass only where 1996 shows a face. On Watson, the overlay is cut at the jaw line so the scarf and collar
   stay as they were.
3. Body texture: s2+s1, plus keyframe fold propagation (f1, then f2).
4. Locks, then removal of the orange outline left by the old cut-out edges.
5. A room-grade entry for each cAnim.

All 7 assets played in ScummVM.

| Asset | Structure | Part dE max | Crawl (current) | Body detail vs r2c7 |
| --- | --- | --- | --- | --- |
| holmes_walk_24 | .939 | 14.3* | 1.41 (1.95) | 1.00x |
| holmes_walk_48 | .943 | 4.4 | 1.20 (2.11) | .92x |
| holmes_01HTOSS | .917 | 10.9 | 1.48 (2.48) | 1.14x |
| holmes_01HSHOW | .954 | 5.4 | 1.08 (1.65) | .95x |
| watson_walk_24 | .865 | 3.5 | 1.15 (1.82) | .91x |
| watson_walk_48 | .944 | 22.3* | 1.26 (2.29) | .72x |
| watson_01WLOOK | .914 | 11.9 | 1.18 (1.53) | .69x |

\* One 8-px patch each; the largest real part is 4.3 and 7.5.

watson_walk_24's structure drop comes from the new face (the body alone scores .97). The face is kept because
it matches 1996. Watson's low detail comes from the plain 1996 scarf replacing the invented striped one.

By eye, five issues remain, all being fixed in final2:

- the cap on holmes_walk_48 is reddish-brown;
- Watson's skin in 01WLOOK is too warm;
- the paper in 01HSHOW looks glassy;
- holmes_walk_48 f8 has an extra pleat;
- the cape folds in 01HTOSS change from frame to frame.

## Final2: fixes, and the recipe for the whole game

What final2 fixed, and why each went wrong:

- **Cap colour.** The orange-outline removal pulled thin parts (the cap, the bowler's rim) toward the colour
  inside them. It now only removes colour, never adds it.
- **Skin tones.** Skin is now matched to the 1996 skin at the same pixels; skin dE is 0.2-3.3 on all assets.
- **01HSHOW paper.** The sheet uses smoothed 1996 shading and the 1996 paper colour.
- **walk_48 f8 pleat.** Removed.
- **Cape folds.** The added texture layer is averaged over ±4 frames along the motion, so the folds hold steady.

The gate results are the same as in final1. Watson's two-tone scarf (01WLOOK) is still open and is better fixed
at generation time.

The ordered recipe, its settings, gates, by-eye checks, grade entries and batch plan are in
`work/consistency-pilot/RECIPE.md` on the Mac. The whole game is 669 cAnims (29,287 frames). That is about
60-80 h of PC time with keyframe texture, or about 245 h with every frame. The output is a new pack beside
r2c7, assembled scene by scene from scenes that pass.

## Recommendation

Adopt the **"locked identity" pipeline** for every animated character asset, regenerate one character at a time,
and gate every asset automatically:

1. **Costume canon from the 1996 sprite, once per character and costume.** A five-view sheet (back, back34,
   side, front34, front), made with Qwen-Image-Edit-2511 from the 1996 standing frames. One fixed costume
   sentence, plus a de-dithered 1996 crop of any garment whose colour or pattern matters (the scarf) as an extra
   input. Ming approves each sheet. It is the only identity source: no per-asset reference pictures and no
   per-asset costume wording (prop notes stay).
2. **Video: Wan 2.1 VACE (current Q4 + lightx2v setup) with luminance control** (body control from the
   upscaled 1996 frames, head from the plain ones, per round 5b) (or a half-luminance,
   half-depth blend where a garment of the reference has no room inside the 1996 outline), followed by an outline
   clip. The control video is the
   de-dithered 1996 lightness, not depth. The reference is the canonical view matching the asset's first frame,
   with one seed per costume. Loops keep the 3-cycle trick. Long cAnims keep the 81-frame windows.
3. **Head pass (adopted by Ming 2026-12-08, round 7):** the head runs through VACE again in a tracked
   window. The control is the DWPose face landmarks on black over a dim head silhouette, with the jaw drawn as
   a thin line, no inner-mouth points, and the prompt "neutral expression, mouth closed". Faces are drawn
   only where the 1996 frame shows one. Turned-away and back views (a low DWPose face score, checked by eye)
   keep the face-free head. The direction a character faces must match 1996 in every frame.
4. **Locks after matting:** `palette_lock` (per-part colour to the 1996 frame) then `detail_pin`, then the
   existing room grade and contact shadow. The locks also apply on their own to art already in the pack, so
   every r2c7 hero and NPC animation improves before any regeneration.
5. **Gates per asset** from `tools/consistency`: silhouette IoU >= 0.93, structure >= 0.9, part dE max <= 12,
   crawl <= 1.0, part flicker excess <= 2, detail >= 0.85x the current pack (none of the pilot picks pass this
   yet; see round 5). Per character, head/body spread at most 0.1 above the 1996 spread.
   A failure is retried with another seed, then queued for review. Add a by-eye check for objects invented out
   of 1996 shading (01WLOOK's chair, the pale shape at Watson's hand in walk 48), which no metric here catches.
6. **Not adopted:** a per-character LoRA (no gain, see round 3); Wan-Animate-2 (good motion, but it does not
   hold the 1996 silhouette); 3D re-projection for people (Ming judged it stiff in November; still right for
   rigid props); per-frame image edits (crawl 2-5x).

Order of work, cheapest first:

- **Step A (CPU only, about an hour for the whole pack):** run the locks over every existing character
  animation in r2c7 and gate the result. Keep the locked frames where the gates improve, and the old frames
  elsewhere.
- **Step B:** canonical sheets for Holmes (coat, gown, evening dress) and Watson (street, indoor); Ming reviews.
  Settle LMY-189 (scarf) first.
- **Step C:** regenerate Holmes's and Watson's walks, turns and cAnims with luminance control + locks. That is
  about 2 minutes per asset on the PC, so roughly 25 hours for the ~700 hero assets; run it overnight in batches.
- **Step D:** NPCs, one canonical sheet per recurring NPC (LMY-144), same route.

Before Step C: remake Watson's reference picture with a single-tone scarf that hangs only to the waist (round 4
traced his invented objects to the longer scarf), and keep the outline clip and the by-eye check for invented
objects in every batch.
