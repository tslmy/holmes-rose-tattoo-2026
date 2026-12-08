# Phase 3: Sprites

> **Note (2026-12-08):** some scripts this page runs were removed from the repository; see
> [`code-archive.md`](code-archive.md) for what each did and the commit that still has it.

Results and decisions for Phase 3 (Linear milestone "Phase 3: Sprites"). The plan is the Linear document
"Remaster plan"; this file holds the numbers. Earlier sprite work: `bakeoff-results.md` ("Sprite test",
Phase 1b item 8), `pack-archive.md` (August `sprites-lifelike*`, October SR/contour trees), and the research
notes `sprite-consistency-research.md` and `face-detail-research.md` in the coordinator's session notes.

## Starting point (2026-11-22)

- **Pack:** `generated/playable-overrides-2x-remaster-it9` (Phase 2, 65 of 80 rooms redrawn). Shared and walk
  sprites come from `enhanced/sprites-temporal` (184 resources, one palette projection each); room objects
  and cAnims from `work/assemble/backgrounds` (37,493 frames under `sprites/scene_NNN/`).
- **Characters** are the de-dithered SR sprites (LMY-42, provisional default `sr-baseline`).
- **Phase 1 sprite test** (Holmes and Watson, frames 24-31, cast sheet passed in `images`): pose IoU
  0.90-0.93, identity steady by eye, but texture crawl (temporal warp error, high-pass) is 2.8-3.2x the SR
  floor (Phase 1b measured 3.3-4.0 with the loop pair), against a gate of 1.5.

## Walk data

Each hero has a `.SEQ` file in `walk.lib` (parsed by `WalkSequence::load`: 9-byte VGS name, flip byte,
uint16 length, 4 skipped bytes, then frame bytes; 1-based frames, `196` means "range from the previous
number to the next", `0` ends a run, `129`/`130` are control codes). `SVGAWALK.SEQ` and `WATSON.SEQ` have the
same layout, 28 sequences:

| Sequences | Frames (0-based) | What |
| --- | --- | --- |
| 0-4 | 0-11, 12-23, 24-35, 36-47, 48-59 | five walk loops of 12 frames; 5-7 are 3-1 mirrored |
| 8-12 | 60-66, 67-73, 74-80, 81-87, 88-94 | five stop runs (6 frames + a held stand frame); 13-15 mirrored |
| 16-27 | other resources (`TUPRIGHT`, `TRIGHT`, `TDOWNRG`; Watson `TW*`) | turns and talk poses |

So each hero needs 95 frames redrawn in `SVGAWALK`/`WATSON` (10 cycles), plus the turn/talk resources. The
Phase 1 frames 24-31 are two-thirds of walk loop 2 (24-35), which loops 35 -> 24 in game.

## Research (LMY-21)

What exists, and whether it fits a 1996 walk cycle redrawn photoreal at ~370 px tall, frame by frame:

| Family | Examples | Runs where | Fit |
| --- | --- | --- | --- |
| Identity-conditioned edit (current) | FLUX.2 klein 4B/9B with `images` = [frame, cast] | image server (mflux) | Pose and identity hold; texture crawls 3x floor. The base route. |
| Joint/grid generation | 4x2 sheet of frames in one edit; [CharacterSheet](https://huggingface.co/smgll/CharacterSheet) (klein 9B, 3-4 views) | server | Steadier identity, worse pose; no temporal gain measured (research note). |
| Sprite-sheet LoRAs | [LPC four-direction walk, klein 9B base](https://huggingface.co/Baragi-AI/LPC-FourDirection-Walk-Flux-Klein-9B) (propagates one dressed frame to 7, rank 16, little data), [Mystic07 sprite sheet](https://huggingface.co/Mystic07/flux-lora-spritesheet), [pixel 4-walk klein 4B base](https://huggingface.co/svntax-dev/pixel_spritesheet_4walk_small_lora_v1), [2x2 object angles klein 4B](https://huggingface.co/xocialize/spritesheet-FLUX.2-klein-4B-lora) | needs a LoRA field on the server; mflux loads LoRAs | All pixel-art/LPC, trained on the base (not distilled) models, at 512-1024 sheet sizes. None is photoreal. The LPC "propagate one frame's appearance to the others" task is the right idea; it would need our own training data. |
| Pose transfer on an edit model | [Qwen-Image-Edit-2511](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) (better identity preservation) + [AnyPose](https://huggingface.co/lilylilith/AnyPose) LoRA (pose from a reference image) | mflux has Qwen edit (`mlx-community/qwen-image-edit-2511-8bit`); not on the server | Our pose already comes from the frame itself, so a pose LoRA adds little. 2511 is a candidate backend for identity; ~20 GB at 8 bit. |
| Video character animation | [Wan2.2-Animate-14B](https://huggingface.co/Wan-AI/Wan2.2-Animate-14B) (Apache-2.0): reference image + driving video -> animated character; LTX-2 IC-LoRA; Wan VACE | CUDA only; no MLX port found ([mlx-video](https://github.com/Blaizzy/mlx-video) has no V2V/pose control) | Conceptually the best fit (cast sheet as reference, the original cycle as driving video, cloth carried through time), but 10 fps big-step walk cycles are off its training distribution and no host here can run it. Deferred until a CUDA host exists. |
| Per-character LoRA | klein 4B base, `mflux-train` (Apple Silicon) | this Mac or server, hours per character | Fixes costume identity, not crawl. After a consistent pipeline exists, to train on its output. |
| Flow propagation (EbSynth-style) | keyframes + optical flow on the originals | CPU on this Mac | Tested below. |

Licences: klein 4B Apache-2.0 (preferred); klein 9B and FLUX 3 Klein non-commercial; Wan 2.2 Apache-2.0;
Qwen-Image-Edit Apache-2.0. LoRA licences vary per author (check before use).

## Bake-off pilot: keyframe + flow propagation (CPU, 0 server images)

On the existing Phase 1 redraws of frames 24-31, keys 24/26/28/30, flow (OpenCV DIS) on the de-dithered
inputs, a confidence mask from the photometric residual of the warped input and forward-backward
consistency, nearest key wins, low frequencies from the frame's own redraw. A throwaway reference
implementation written to check the acceptance test (`tools/tests/test_remaster_propagate.py`); the real
module is delegated (`p3-1-propagate`). Ratio = high-pass temporal warp error / SR floor, no loop pair:

| Character, backend | independent | propagated (tol 12, fb 1.5) | coverage | propagated (tol 40, fb 8) | coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Holmes 4B | 3.19 | 2.81 | 0.08 | 1.71 | 0.64 |
| Holmes 9B | 2.84 | 2.50 | 0.08 | | |
| Watson 4B | 3.00 | 2.43 | 0.17 | | |
| Watson 9B | 2.99 | 2.52 | 0.18 | | |

- With the strict mask only 8-20% of in-between pixels are propagated (legs and coat edges fail the flow
  check), so crawl drops only ~15%.
- With every pixel propagated, the ratio is still 1.72, and the in-betweens tear (broken coat edges where
  the flow is wrong). The floor is not reachable this way because **the keys themselves differ**: each
  in-between matches its source key but jumps to the next key.
- Sharpness is kept (0.96-0.99 of the independent redraw).

**Conclusion:** propagation is a building block, not the answer. The keys must be consistent with each
other. Next candidates (need the server, so they wait for disk):

1. **Chained edit:** redraw frame t with `images` = [original frame t, the previous redraw warped onto t,
   cast sheet], prompt to keep the fabric and folds of the second image. Walk the loop in order; close the
   loop by also checking 35 -> 24.
2. **Warped prior + low strength:** img2img (`strength` ~0.45, the server field exists) on the warped
   previous redraw, so the model only repairs disocclusions.
3. **Propagation + low-strength cleanup** of the in-betweens.
4. **Grid sheet** of a whole loop with a cast cell (research note: identity steadier, pose worse).

Each is scored on full 12-frame loops with the loop pair, pose IoU, sharpness and identity drift.

## Contour folders (LMY-56)

`mods/rosetattoo-contour-candidate-20261031` and `enhanced/*-contour-staging-20261031` are **not needed by
Phase 3**. Nothing reads them (no tool, config or engine path); Phase 3 cuts alpha from the redrawn art; the
sprite fallback is the SR baseline (`enhanced/sprites`, `enhanced/sprites-temporal`, the kept
`*-remaster-20261031` trees), and the staging trees are a deterministic alpha-only pass over those
(`refine_rosetattoo_sprite_alpha.py --method scale4-box --radius 0.35 --thin-guard --preserve-support`), so
they can be rebuilt. Keep `palette-walk-remaster-20261031` and the other `*-remaster-20261031` baselines.

## Disk

2026-11-22 16:00: 8.4 GB free; the runner's floor is 15 GB, so no runner job (delegate included) starts
until the Time Machine local snapshot is deleted (LMY-56).

## Static cut-outs audit (LMY-58)

Phase 2's assemble stage already cuts room objects out of the redrawn plate (`room_sprites`) and re-bases
background-like animated objects and every cAnim's background (`ambience_sprites`, `canim_sprites`). Room
image resources per category, from `work/extract/room-sprites/*/metadata.json` against the override
directories in `work/assemble/backgrounds/scene_NNN/` (2026-11-22):

| Rooms | Override written | 1 frame | 2-8 frames | 9+ frames | Frames |
| --- | --- | ---: | ---: | ---: | ---: |
| redrawn (65) | yes | 590 | 182 | 47 | 3,095 |
| redrawn (65) | **no (1996 art)** | **376** | **71** | **425** | **22,495** |
| baseline (15) | yes | 149 | 30 | 42 | 1,209 |
| baseline (15) | no | 109 | 19 | 135 | 5,898 |

- The 425 long resources in redrawn rooms are character animations (`01VPITCH`, `06COP`, `13NURSE`,
  `13MATRON`, ...): people, plus a few animals (`01PIGEON`, `01CAT1`). They go to the NPC task (LMY-60),
  with the same route as the heroes.
- The 447 one- to eight-frame resources are props of other story states (papers, notes, a sword, open
  doors, bodies) that are cut-out sprites rather than patches of the room, so Phase 2 kept them as old art.
  They need a prop redraw: a single edit per frame on grey, conditioned on the room's redraw for light and
  material, alpha cut from the original mask. Tracked as a follow-up of LMY-58. Bodies (`15FDEAD`,
  `15MDEAD`) are people and go with the NPCs.
- Full list (scene, resource directory, name, frame count): `work/phase3/cutout-audit.txt` (not tracked).

## Delegation

| Task | Result |
| --- | --- |
| `p3-1-propagate` (`remaster/propagate.py`) | OpenCode on qwen3.8-27b: passed on attempt 1 in 340 s. Review changed one line: the `sprite_test` import moved into the CLI function to avoid an import cycle once `sprite_test` imports `propagate`. |
| `p3-2-chained` (modes in `stages/sprite_test.py`) | **Local model failed**: three attempts each hit the 3,000 s timeout with no edit saved to the file (OpenCode logged ~500 tool processes; the LLM endpoint answered normally afterwards). Likely cause: an edit task inside a 320-line existing module with many exact-string anchors. Implemented by Opus against the same acceptance test. Next time: split such changes into smaller tasks or add new functions in a new module. |

## Bake-off round 1: chained edits (2026-11-22)

Holmes and Watson, walk loop 24-35 with the loop pair 35 -> 24, `remote-flux2-klein-4b`, seed 7, one cast
sheet per character shared by all modes. Ratio = high-pass temporal warp error / SR floor (gate 1.5).
Records: `work/sprite-test/<character>/remote-flux2-klein-4b[-chained|-chained-strength]/` (Phase 1's
8-frame records were copied to `...-phase1`).

| Character | Mode | Crawl ratio | Flicker | Pose IoU min | Drift excess | Cos to cast | s/image |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Holmes | independent | 3.30 | 1.03 | 0.90 | 0.074 | 0.70 | 7.8 |
| Holmes | **chained** | **2.41** | 0.94 | **0.93** | -0.018 | 0.71 | 8.5 |
| Holmes | chained-strength | 3.99 | 1.25 | 0.88 | 0.289 | 0.65 | 3.8 |
| Watson | independent | 4.06 | 1.00 | 0.88 | -0.060 | 0.73 | 7.7 |
| Watson | **chained** | **2.87** | 0.95 | 0.89 | -0.014 | 0.71 | 9.1 |
| Watson | chained-strength | 4.37 | 1.10 | 0.85 | 0.110 | 0.70 | 3.1 |

- **Chained is the best mode:** 27-29% less crawl than independent, with equal or better pose and identity.
  By eye, Holmes is one man in one coat across the loop. Nothing passes the 1.5 gate yet.
- **Watson's scarf drifts along the chain:** orange/blue stripes fade to the 1996 beige by frames 33-35. Each
  step copies the prior a little imperfectly, and where the warp is untrusted the prior shows the original
  frame's colours. The loop seam (35 -> 24) then jumps.
- **chained-strength is worse:** the server refuses `strength` together with reference images, so this mode
  is img2img on the prior alone, without the cast sheet; identity drifts (drift excess 0.11-0.29).
- Cost: about 100 s per 12-frame loop.

Next round: chained with an **anchor** (frame 24's redraw warped onto each frame, plus the cast sheet) to stop
the drift and close the loop; and a prior that fills untrusted areas from the previous redraw rather than the
original frame.

## Bake-off round 2: anchor and loop closure (2026-11-22)

`chained-anchor`: each later frame also sees the first frame's redraw warped onto it (where that warp is
untrusted, the chained prior), to stop colours drifting along the chain and to close the loop (35 -> 24).

| Character | Variant | Crawl ratio | Pose IoU min | Drift excess | Extra figure max |
| --- | --- | ---: | ---: | ---: | ---: |
| Holmes | 4 images: frame, prior, anchor, cast | 2.14 | 0.94 | 0.038 | **0.166** |
| Watson | 4 images | 2.56 | 0.89 | -0.013 | **0.152** |
| Holmes | **3 images: frame, anchor (prior inside), cast** | 2.48 | 0.93 | -0.024 | 0.006 |
| Watson | **3 images** | 2.90 | 0.89 | -0.020 | 0.014 |

- **Four reference images make the model draw a second, smaller copy of the character** beside the first in
  half the frames. The scores did not catch it, so there is a new gate: `extra_figure` = share of canvas
  pixels away from the original silhouette (dilated 15 px) that are not background grey. Clean frames score
  at most 0.015, doubled ones 0.10-0.17; threshold `sprite_max_extra_figure` = 0.05.
- **Three images fix the drift.** Watson keeps the orange/blue scarf through frame 35, where plain chained
  faded to beige, and the last frame matches the first. Crawl per pair is the same as plain chained
  (the metric does not see slow drift), so the gain shows by eye, not in the ratio.
- Chosen route for the hero walk sheets: **chained-anchor, three images**. The 4-image run is kept as
  `...-chained-anchor4`.

## Sprite iteration 1: candidate pack with redrawn hero walks (2026-11-22)

`hero-walks` stage (`tools/remaster/stages/hero_walks.py`, delegated): every frame of `SVGAWALK.VGS` and
`WATSON.VGS` (95 each), one chained-anchor sequence per walk loop or stop run (20 sequences, 190 server
images plus the shared cast sheets), mapped back onto the 2x sprite canvas (same size as the baseline, so hit
boxes are unchanged). Frames: `work/hero-walks/<resource>/`; per-cycle records: `work/hero-walks/jobs/`.

**Candidate pack: `generated/playable-overrides-2x-sprites-p3c1`** = it9 (APFS clone) + the 190 frames +
`sprites/{svgawalk_vgs,watson_vgs}/frames.json` (Phase 4 sidecar v1: origin [0,0], alpha "own",
graded true, so the palette-safe renderer draws them in every room; no `grade.json` yet, so they draw
ungraded). This is the LMY-71 provisional default: a pack to judge by eye; the shipped default stays it9.

| Check | Result |
| --- | --- |
| Sidecar validator (`python -m remaster.sidecars <pack>`) | clean |
| Scene-start smoke, all 80 scenes, Phase 4 frozen engine `work/engine/p4-tests/frozen/scummvm-phase4-quy` | 80/80 rendered (`work/smoke/p3c1-parent/all`) |
| Walk play-test, rooms 1 and 26 (`tools/playtest_scripts/p3_hero_walk.txt`, `--env SCUMMVM_SHERLOCK_TATTOO_POSTLOAD_SETUP=1`), candidate vs it9 | heroes walk with the new frames in both rooms; dumps in `work/playtest/p3c1/` |

Crawl per cycle (ratio to SR floor; gate 1.5, none pass):

| Cycle (frames) | Holmes | Watson |
| --- | ---: | ---: |
| walk 0-11 (front) | 5.13 | 7.97 |
| walk 12-23 | 4.26 | 3.01 |
| walk 24-35 | 2.48 | 2.90 |
| walk 36-47 | 2.30 | 2.75 |
| walk 48-59 | 2.87 | 3.10 |
| stop 60-66 | 5.31 | 10.31 |
| stop 67-73 | 3.97 | 7.72 |
| stop 74-80 | 2.09 | 5.22 |
| stop 81-87 | 2.44 | 3.52 |
| stop 88-94 | 2.40 | 3.46 |

- Stop runs move little, so their floor is small and the ratio inflates; by eye they are steady.
- **By eye:** Holmes is one actor in one coat across all 95 frames; in game both heroes now match the photoreal
  rooms (room 26: Watson's striped scarf and Holmes's cape read as cloth), where it9 shows upscaled pixel art.
- **Known defect, Watson's scarf across cycles:** orange/blue in some cycles, plain beige in others (walk
  36-47, stops 60-66 and 88-94). Inside a cycle the anchor holds it; the first frame of each cycle is a fresh
  edit that sometimes follows the 1996 beige instead of the cast sheet, so the colour changes when he turns.
  Fix next: pick each cycle's first frame from a few seeds by colour agreement with the cast sheet's scarf,
  or recolour the input's scarf before the edit.
- One extra-figure value above the gate (Watson stop 74-80, 0.073): check those frames by eye before
  shipping.

## Sprite iteration 2: Watson's scarf, candidate pack on it10 (2026-11-22)

**Correction to iteration 1:** the contact sheet alternated new and baseline rows, and I read baseline rows as
new frames. Watson's new scarf is orange/blue in most cycles, stop runs included; it went beige only in walk
36-47 and partly in 50-54.

- `remaster.colormatch.cast_agreement`: the share of the cast sheet's saturated hue x saturation bins that
  a redraw also has, each bin counting equally (so thin blue stripes weigh as much as the brown suit). A
  mass-weighted version did not separate beige from striped scarves.
- `first_frame_seeds = N` (character spec): the chained modes take the best of N seeds for a sequence's
  first frame and retry a later frame with other seeds when it falls below 85% of the first frame's
  agreement.
- **It backfires on back views:** on Watson's walk-away cycle (12-23) it chose a seed that shows him facing the
  camera, because that shows the scarf; the silhouette barely changes, so pose IoU does not catch it. So
  `hero-walks` applies it only to `colour_pick_cycles` = 36-47 and 48-59.
- Watson run with the pick on all cycles kept as `work/hero-walks/watson_vgs-iter2all`; iteration 1 as
  `watson_vgs-iter1`. The working set `watson_vgs` = iteration 1 except cycles 36-47 and 48-59 from
  iteration 2 (agreement of frame 36: 0.62 -> 0.94; scarf striped through both cycles by eye).

**Candidate pack 2: `generated/playable-overrides-2x-sprites-p3c2`** = it10 (68 redrawn rooms, 67 with
`geometry.json`) + 190 hero frames + `frames.json` (sidecar v1, alpha own, graded true). Working pack per
LMY-71's default; the accept decision stays queued.

| Check | Result |
| --- | --- |
| Sidecar validator | clean |
| Smoke, all 80 scenes, `work/engine/p4-tests/frozen/scummvm-phase4-haze2` | 80/80 (`work/smoke/p3c2-parent/all`) |
| Walk play-tests rooms 1 and 26 | heroes walk with the new frames; room 26's script stops at its last `waitidle` (same with it9: a script issue) |

Server images this iteration: ~125 (Watson's 10 cycles with extra seeds).

## Sprite iteration 3: per-room grades (LMY-62, 2026-11-23)

**Watson stop run 74-80 by eye:** no second figure. `extra_figure` reached 0.054-0.074 because the redrawn
scarf hangs further forward than the 1996 silhouette. Frames 77-78 have small dark cut-out leftovers beside
the legs (alpha); a cleanup item, not a gate failure. For Watson the gate threshold could reasonably be
raised to 0.08, or the check made to ignore pixels connected to the figure; left at 0.05 for now.

**`remaster.grades`** (delegated, `p3-4-grades`, passed on attempt 1 in 809 s): for each hero resource, the
palette-qualified walk extraction (`extracted/palette-walk-all-terra-20261031`) has 10 palette projections
over the 80 rooms. The reference projection is the one matching `extracted/sprites/<res>` (the palette
the masters were drawn from: rooms 1, 30, 41, 73). Per projection, a 3x4 matrix on sRGB 0..1 is fitted from
the pairs (reference RGB, room RGB) of every used index, weighted by how many sprite pixels use the index,
with a tiny ridge towards identity; written as Phase 4 `scene_NNN/grade.json`. Review changes: weights
normalised and ridge set to 1e-5 (the delegate's 1e-4 on raw pixel counts did nothing; 1e-3 on normalised
weights biased real fits), plus a guard that skips fits with rms > 10 or a diagonal below 0.3.

| Projection (rooms) | Holmes rms | Watson rms | Note |
| --- | ---: | ---: | --- |
| 53 rooms (2-17, 19, ...) | 0.95 | 0.73 | near identity |
| 71, 81, 92-98 | 1.39 | 1.87 | |
| 20, 29, 35, 38, 57 | 0.68 | 0.52 | |
| 26 | 3.93 | 3.01 | Holmes green x1.19, blue x0.79 |
| 43, 45 | 4.28 | 8.93 | strongest: red gain 1.23 / 1.47 |
| 18, 68; 54, 69; 53 | 1.3-2.2 | 1.3-1.7 | |
| 91 | 59.5 | 62.2 | **skipped**: not a colour shift (a scrambled projection); ungraded |
| 1, 30, 41, 73 | 0 | 0 | reference; no grade written |

Most rooms change the walk sprites' colours only slightly: the 1996 palettes kept sprite indices nearly
constant, so the grade is mostly a light trim. Full report: `work/phase3/grades-p3c3.json`.

**Candidate pack 3: `generated/playable-overrides-2x-sprites-p3c3`** = candidate 2 + `grade.json` in 75
rooms. Sidecar validator clean; smoke 80/80 on `scummvm-phase4-haze2`.

**The grades are applied, and they are subtle.** My first check counted pixels changing by more than 6/255 and
found none; Phase 4 measured room 26: 23,750 hero pixels change, by at most 6/255. A strong test matrix
visibly reddens Holmes, and keys match case-insensitively (`work/engine/p4-tests/runs/g-*`). Each row of a
fitted matrix sums to about 0.98 with an offset near 0.01, so the dark, desaturated coats barely move. That
is a faithful result: the 1996 palettes recoloured the walk sprites very little from room to room.

**Consequence:** palette-derived grades cannot make the photoreal heroes take on each room's light (plan
decision 7's intent). That needs a grade measured from the *redrawn* room: for example the colour statistics
of the redrawn plate along the walk zones against the neutral studio grey of the masters, fitted to a matrix
with a strength cap. Follow-up issue filed; the palette grades stay in the pack as the baseline.

## Sprite iteration 4: frozen texture objects (LMY-75, 2026-11-23)

`remaster.freeze_objects` (written by Opus: shorter than its spec would be) replaces every frame of a named
animated room object with the pack's redrawn background under the object's box, keeping the frame's alpha.
Applied to room 18's `18WTR01`, `18WTR02`, `18FOAM01-03` (10 frames each) and room 53's `53HOOKA` in
**candidate pack 4: `generated/playable-overrides-2x-sprites-p3c4`** (= candidate 3 + these frames).

- **Room 18: fixed.** The band of 1996 dithered water across the bottom steps is gone; the redrawn quay and
  water show. The water no longer animates; animating the redraw (flow transfer from the original frames)
  is later work.
- **Room 53: not a sprite problem.** The translucent rectangle around the hookah is baked into the background:
  Phase 4 traced it to the geometry stage pasting the hookah layer back with partial alpha over its whole box
  (`work/geometry/scene_053/.../L2-clean-s47/final.png`; the redraw itself is clean). Handed to Phase 2;
  the frozen `53HOOKA` frame is correct and stays.
- Checks: rooms 18 and 53 render (scene-start smoke on haze2); dumps in `work/playtest/lmy75/`.

## Sprite iteration 5: story-state props (LMY-67, 2026-11-23)

`props` stage (`tools/remaster/stages/props.py`, delegated: `p3-5-props`, 1,810 s, attempt 1; review fixed the
room crop's 1x/2x scale). Scope: room images of 1-8 frames placed by an `active_bg_shape` or `hidden`
object (hidden = later story states), unscaled, without an assemble override, in redrawn rooms.

**Pilot 1 (10 jobs) failed in two ways:** with a crop of the redrawn room as a second reference, the model often
drew the room instead of the object (banners, the "Closed" shutter, small props came back as kiosk or brick
wall), and props carrying writing lost it (the newspaper headline banners). Changes: no room reference
(light comes from the grades); props named like writing are skipped (`SKIP_NAMES`: BAN, SIGN, NEWS, PAPER,
NOTE, BOOK, FORMULA, CLOSED, RECEIPT, DOC, MAP, LABEL, CARD, ...); and a **drift gate**: if the blurred
redraw differs from the blurred original inside the figure by more than 45 (mean abs, 0-255) on any frame,
the whole prop stays on old art. Pilot 2 (15 jobs): faithful redraws (cat, door, wardrobe, chest of drawers,
panels, bedspread, clothes), 4 rejected.

**Full run:** 435 props planned, **339 redrawn (534 frames in the pack), 96 rejected** by the drift gate (they keep
1996 art), about 1,100 server images. Props skipped for writing are not counted.

**Candidate pack 5: `generated/playable-overrides-2x-sprites-p3c5`** = candidate 4 + the prop frames. Sidecar
validator clean; smoke 80/80 on haze2. In game: rooms 29 (the small red-coated figure, the ducks) and 23 (the
table cushion) show the redrawn props (dumps `work/playtest/p3c5/`); rooms 1 and 3 showed no change in their
start frames (their redrawn props belong to other story states).

Known limits: the original 1x alpha (binarised, nearest 2x) gives stair-stepped edges on large props (the
room 23 rail); soft alpha re-segmented from the redraw, seeded by that mask, would fix it. Hidden props
were not seen in game (they need their story states).

## NPC pilot (LMY-60, 2026-11-23)

`npcs` stage (`tools/remaster/stages/npcs.py`): the props route (per-frame edit, chained prior, original alpha,
drift gate) for room animations of 9-200 frames; a separate stage so the props jobs keep their fingerprints.
Scope in redrawn rooms: 425 animations, about 22,500 frames; 89 of them (5,328 frames) are drawn by default
and unscaled. Pilot: 5 default-visible animations, 94 frames, ~6 minutes of server time.

| Animation | Frames | Result | By eye |
| --- | ---: | --- | --- |
| `29CAB1` (cab) | 9 | ok (drift 38) | carriage good; the grey horse comes out white and spotted |
| `Whit14a` (patient in a bed frame) | 10 | ok (42) | good, faithful |
| `Mcca15a` (man in an apron) | 27 | ok (20) | photoreal, but the black apron turns navy and blotchy along the chain |
| `12WSIT` (Watson sitting down) | 28 | ok (30) | suit drifts to blue trousers; scarf stays 1996 beige instead of his cast's stripes |
| `Wats67a1` (Watson) | 20 | rejected (55) | |

**Not shipped:** no NPC frames went into a pack. What the pilot shows:

1. Long chains drift in colour (black -> navy). The hero route's anchor (first frame's redraw warped onto each
   frame) stopped that for the heroes; the NPC route needs it too.
2. The drift gate (blurred difference <= 45) is too loose for slow colour creep; add a colour-agreement
   check against the *original* frame's colours (as `colormatch`, against the input instead of a cast sheet).
3. Recurring characters (Watson, Holmes, Mrs Hudson, ...) inside room animations must use their cast sheet,
   like the hero walks; one-off NPCs use the original frame's colours as the reference.

Next: route NPC animations through `sprite_test.run_test` in `chained-anchor` mode (with a cast sheet for
recurring characters, none for one-offs) plus a colour gate against the original, then rerun this pilot.

## NPC pilot 2: the hero method (LMY-60, 2026-11-23)

`npcs` now runs each animation through `sprite_test.run_test` in chained-anchor mode (frames copied to
`work/baseline/sprites/npc_sNNN_rNNN`), with the original alpha on the 2x canvas, the props drift gate and a
new **colour gate** (mean colour inside the figure may not move more than 25 per channel from the original).
Recurring characters are mapped by object name (`[sprites.npcs] characters`) and reuse their cast sheet;
one-off figures get a cast sheet made from their middle frame. Written by Opus (the change sits inside a
stage that already existed and is small); tests `test_remaster_npcs.py`.

| Animation | Character | Result | Crawl ratio | Colour shift max | By eye |
| --- | --- | --- | ---: | ---: | --- |
| `12WSIT` (Watson sits down) | watson | **ok** | **1.29** | 16 | steady; striped scarf, dark suit throughout |
| `Wats67a1` (Watson writing) | watson | **ok** | **1.11** | 11 | steady; but adds his bowler hat, which the 1996 frames do not have indoors |
| `29CAB1` (cab) | one-off | rejected | 6.13 | 29 | |
| `Whit14a` (patient) | one-off | rejected | 5.31 | 44 | |
| `Mcca15a` (man in apron) | one-off | rejected | 1.45 | 50 | |

- **With a cast sheet, room animations pass the 1.5x crawl gate**: the first redraws in Phase 3 to do so
  (the walks crawl more because their per-frame motion is larger).
- **One-offs fail**: a cast sheet generated from one frame of an unknown figure strays from the original
  (colour shift 29-50). Options: no cast sheet for one-offs (images = frame, anchor), or the original frame
  itself as the reference.
- Costume per scene: the cast sheet carries the outdoor costume (hat). Rooms where a character is hatless
  need a per-animation description override.

**Candidate pack 6: `generated/playable-overrides-2x-sprites-p3c6`** = candidate 5 + the two Watson
animations (48 frames). Sidecars clean; rooms 12 and 67 render on haze2.

## NPC pilot 3: one-offs and a costume note (LMY-60, 2026-11-23)

- One-off figures now use their original middle frame (on studio grey) as the reference instead of a cast
  sheet generated from it; `[sprites.npcs] descriptions` sets per-animation text (Watson hatless indoors).
- `Wats67a1` (Watson writing, hatless): **ok**, crawl **1.02**, colour shift 12: steady and no hat now.
- `29CAB1` (cab): passed drift (23) and colour (10) but crawl **11.1**: the driver changes from frame to
  frame. So the stage now also gates crawl (`max_twe_ratio`, default 3.0); the cab is kept out.
- `Whit14a` (patient in a bed frame): rejected (colour 63): the person-oriented prompt ("photograph of the
  actor ...") made the model draw a man walking, ignoring the scene.
- `Mcca15a` (man in an apron): rejected (colour 41): the dithered black apron is read as a navy waistcoat.

Lessons: the hero method works for **people who are recurring characters**. For one-offs, the person prompt is
wrong for scenes (a patient in traction) and the 1996 dither misleads colours; next is a scene-neutral
prompt for one-offs (as `props`: "the same subject, same pose and colours") and a de-dithered input.

**Candidate pack 7: `generated/playable-overrides-2x-sprites-p3c7`** = candidate 6 with Watson's writing
animation replaced by the hatless redraw. Sidecars clean; room 67 renders on haze2.

## Hero re-matte (LMY-89, 2026-11-23)

The occlusion session found a pale grey ghost beside the heroes' legs inside their own alpha
(`docs/occlusion-options.md`; `tools/sprite_halo_audit.py` flagged 39 of 95 Watson and 7 of 95 Holmes
frames). Cause: the hero frames' alpha came from GrabCut seeded by the 1996 silhouette; where the redrawn
figure is narrower, studio grey stayed inside the alpha.

Rules on the final PNGs failed (they store black, not studio grey, under the transparent pixels; Holmes's
grey coat matches the studio grey, so colour thresholds and edge-aware floods either missed the ghost or cut
the coat). **`remaster.rematte`** reruns GrabCut on the stored full-canvas redraw with better seeds: sure
background far from the 1996 silhouette, probable background where a pixel near it matches the local
studio grey, sure foreground inside it where a pixel is clearly not studio grey; the largest figure is
kept, with a one-pixel soft edge. Where a stored canvas no longer matches the frame (27 Watson frames whose
job folders were overwritten by the iteration-2 rerun) the 2x frame itself is re-seeded on a grey margin.

| | Flagged before | Flagged after | Frames changing area > 12% |
| --- | ---: | ---: | ---: |
| `watson_vgs` | 38-39 | **0** | 0 |
| `svgawalk_vgs` | 7 | **0** | 0 |

Side effect: the old cut clipped the top of the hats; the new one keeps them. In game (room 15, the
morgue, where the ghost was found) the patch is gone (`work/playtest/p3c8/`).

**Candidate pack 8: `generated/playable-overrides-2x-sprites-p3c8`** = candidate 7 with the re-matted hero
frames. Sidecars clean; smoke 80/80 on haze2. Old frames kept in `work/hero-walks/*-pre-rematte`.

Gate: `rematte.halo_share` (the audit's heuristic) must be <= 0.04 on every hero frame before a pack ships;
`python -m remaster.rematte` runs after `hero-walks` until the re-seeded cut moves into the stage itself
(that would change every hero-walk fingerprint and redraw 190 frames, so it waits for the next hero rerun).

## Scene 14 "Gentleman in White" (`Whit14a`, LMY-89 follow-up, 2026-11-24)

The play-test saw his legs as semi-transparent against the redrawn bed. Cause: his 10-frame animation has no
override (its redraws were rejected in NPC pilots 2 and 3), so the 1996 dithered white figure is drawn over
the redraw. Pilot 1's props-route frames (`work/npcs-pilot/scene_014/room_010`) tried in a test pack
(`generated/playable-overrides-2x-sprites-p3c9`, **not** the working pack): photoreal, but he wears light-blue
trousers (colour shift 32-41, over the gate's 25: the "Gentleman in White" is a story clue), and the frame box
brings its own floor, a pale strip under the chairs. Next: redraw with a scene prompt plus the note "dressed
entirely in white, bandaged", and cut the alpha to the figure and bed, not the whole box. The ghost the
play-test saw on the heroes in scenes 1, 4, 13 and 14 is the hero-matte defect fixed in candidate 8 (their
pack carried p3c7 frames).

**Fixed (pilot 4, 2026-11-24):** `npcs` gained per-animation `routes` (`props` = the props stage's scene
prompt, no "actor"), a description note appended to that prompt, and `colour_shift_by_name` for scene-sized
objects. `Whit14a` on the props route with "a man dressed entirely in white ... keep him all white": he stays
white, in the original pose, solid against the bed. The box's colour shift (30-40) comes from the bed linen
turning cream like the room's own redrawn bed, so his limit is 45 (reason in `remaster.toml`).
**Candidate pack 9: `generated/playable-overrides-2x-sprites-p3c9`** = candidate 8 + these 10 frames (now
the working pack); room 14 renders on haze2.

## Candidate 10 on it13 (2026-11-24)

`remaster.sprite_pack BASE NEW --freeze ...` layers all Phase 3 work onto any background pack: hero frames
(re-matted) + `frames.json`, redrawn props and room animations from `work/props/` (never over a base folder
that holds a `frames.json`, i.e. Phase 2's re-cut room objects), frozen texture objects only in unwarped
rooms, and hero grades merged into the base's `grade.json`.
**`generated/playable-overrides-2x-sprites-p3c10`** = it13 (62 redrawn rooms, warp, re-cut room objects) +
heroes (95 + 95), 334 prop/animation folders (0 collisions with re-cut objects), room 18's water and foam
frozen (room 53's hookah skipped: the room is warped), grades in 75 rooms. Halo audit 0/0; sidecars clean;
smoke 80/80 on haze2; rooms 14 and 15 checked by eye. This is now the working pack.

## Hero poses and hero cAnims (F3 / LMY-83, 2026-11-24)

The play-test's "idle hero is the 1996 cut-out" (F3, F11) is not the walk resources. Each hero has three
20-frame **talk/turn resources** that the engine draws whenever he stands or talks: Holmes `TRIGHT`, `TDOWNRG`,
`TUPRIGHT`; Watson `TWRIGHT`, `TWDOWNRG`, `TWUPRIGH` (`.SEQ` sequences 16-27). In p3c10 they are still SR frames
(bowler, grey-brown scarf), while the walk redraws wear the cast sheet's striped orange-and-blue scarf.
Costume variants (`coat3`, `coatwalk`, `green`, `nohat`, `opium`, `tux` and their `3t*`/`ct*`/`gt*`/`ht*`/`it*`/
`jt*`/`qt*` pose sets), Mycroft, Toby and Wiggins are also original; they come after the base heroes.

Scripted hero animations (**cAnims**, `work/extract/canimations/`, 767 in all, 33k frames) are also original:
540 Holmes (`NNH*`, 24k frames), 49 Watson (`NNW*`, 1.8k frames), the rest other people and objects. Their 1996
frames carry room pixels inside the figure's outline (`08WMATC2`: floor debris inside Watson's coat and legs).

**Stage `hero-poses`** (`tools/remaster/stages/hero_poses.py`, `[sprites.hero_poses]`): one sprite_test
chained-anchor run per pose resource or named cAnim, with the hero's walk cast sheet (so standing matches
walking). Input: the 2x frames the pack carries (`enhanced/sprites-temporal`, or the assembled cAnim frames) with
binary alpha. The re-seeded GrabCut of `remaster.rematte` runs inside the stage (it drops the baked room pixels),
then gates: crawl `twe_ratio` <= 3.0, colour shift <= 40 (the scarf is meant to change), halo <= 0.04 per frame.
A failing run leaves the original frames. Outputs: `work/hero-walks/<res>/` (pose resources, next to the walks)
and `work/hero-walks/canims/scene_NNN/canim_NNN/`; `sprite_pack` copies both, writing `frames.json`
(`alpha: own`; graded for pose resources, not for cAnims). A new stage, so the walk jobs' fingerprints are
untouched.

Queued 2026-11-24: 6 pose resources (120 frames) and a scene 8 cAnim pilot: `08WMATC1`, `08WMATC2` (Watson
kneels and strikes a match at the debris), `08HPKUP` (Holmes picks up), 115 frames. The runner was paused by
disk (8 GB free vs the 15 GB floor, LMY-93).

### First pilot run (2026-11-24, afternoon)

Disk recovered to 16 GB and the nine hero-poses jobs ran. Only Holmes `TRIGHT` finished, in 20 min. It was
rejected on halo (frame 0 at 0.0439, frame 10 at 0.0378, the rest at 0.012 or less). Its numbers: twe 2.71,
colour shift 14.3 at most, `pose_iou_min` 0.885. The other eight failed three times each because the image
server at 10.0.0.26:8000 timed out (it answered once in between).

**By eye the run is wrong, and the gates did not catch it.** The original `TRIGHT` is Holmes standing still,
gesturing with a hand forward. The redraw is Holmes walking: striding legs, swinging arms, no gesture. The cause
is `sprite_test.CHAIN_PROMPT` ("a moment earlier in the same walk") plus the walk cast sheet. Silhouette IoU
cannot see it: a stride fits inside the standing outline, and seed-free leg IoU is low on every frame
(0.42–0.53), so it does not separate them either. Contact sheet, local only:
`work/hero-walks/jobs/holmes/tright_vgs/strip.jpg`.

**Change:** `hero_poses` now appends `pose_note` to every description: "not walking, keep legs and feet as in
the first image, standing or kneeling; only head, arms and hands move; copy the arm and hand position". It
can be set in `[sprites.hero_poses]`. `sprite_test` was left alone so the walk fingerprints stay the same.
All nine jobs are re-queued with the new fingerprint. Run them with `uv run remaster run --stage hero-poses`
when the image server is reachable. Judge them **by eye for pose** first; a pose gate still needs a good
redraw to calibrate against. p3c11 is not built: there are no new hero frames yet, so p3c10 stays the
working pack.

### Second run with the pose note (2026-11-24, evening)

The image server came back and all nine jobs ran, at 3.5–7 min each.

| job | gates | twe | colour | halo | pose IoU min |
|---|---|---|---|---|---|
| Holmes TRIGHT | rejected: halo | 2.37 | 8.5 | 0.052 | 0.93 |
| Holmes TDOWNRG | ok | 2.02 | 14.8 | 0.023 | 0.91 |
| Holmes TUPRIGHT | rejected: twe, halo | 3.86 | 16.4 | 0.073 | 0.87 |
| Watson TWRIGHT | ok | 2.31 | 15.5 | 0.005 | 0.90 |
| Watson TWDOWNRG | rejected: twe, halo | 3.48 | 28.2 | 0.062 | 0.85 |
| Watson TWUPRIGH | rejected: twe | 6.09 | 36.8 | 0.008 | 0.87 |
| 08WMATC1 (s8 c11) | rejected: colour, halo | 1.55 | 45.8 | 0.32 | 0.86 |
| 08WMATC2 (s8 c23) | rejected: colour, halo | 1.60 | 49.6 | 0.31 | 0.85 |
| 08HPKUP (s8 c15) | rejected: halo | 2.44 | 18.8 | 0.12 | 0.88 |

**By eye the stance is still lost, including in the two that passed.** The arms and gestures now follow the
input, but the legs walk. Watson TWRIGHT strides in every frame. Holmes TDOWNRG drifts into a stride halfway.
In 08WMATC2, frame 0 kneels and every later frame is a standing walker (the chain copies the previous redraw).
The two "ok" outputs are moved out of the pack path to `work/hero-walks/rejected-by-eye/`, so p3c11 is
**not built** and p3c10 stays the working pack.

**Independent mode does not fix it.** In a scratch pilot of TWRIGHT frames 0/5/10/15 with the walk cast
sheet, the arms were right and the legs still stepped: twe 4.06, pose IoU 0.88. The FLUX.2 klein
reference-edit route invents a stride from a dark 1996 leg blob plus a walking cast sheet. The silhouette
gates cannot see this, because a stride fits inside the standing outline.

**What a fix needs:** a route that is told the leg geometry, not just asked for it in the prompt. Options:
- a pose or edge ControlNet from the 1996 frame (the SDXL/Z-Image ControlNet tools exist in `tools/img2img`);
- a standing cast sheet, made from a pose frame, for these resources;
- redraw the upper body only and composite it on SR-cleaned legs.

A cheap leg-stance gate (leg gap or ankle spread vs the input) should land with whichever fix is chosen.

### Hand-over: hero-pose legs (2026-11-24, night)

This session stopped at its context limit. Decision from the coordinating session (LMY-83):

1. **First, land a leg-stance gate** in `hero_poses.run_job`, delegated to OpenCode, so every route is judged
   the same way. Spec:
   - **Inputs.** Compare the 1996 input's binary alpha (`work/baseline/sprites/<res>/frame_NNN.png`) with the
     output alpha after the crop back to base size (the `out` image in `run_job`). Use the input's bounding
     box, height H.
   - **Ankle spread.** Horizontal extent of alpha > 127 in the bottom 8% of H.
   - **Leg gap.** Widest interior background run between the outer edges, in the band 10–25% of H above the
     bottom.
   - **Gate.** The frame fails if `|spread_out − spread_in| > 0.06·H`, or if the input has no gap (feet
     together) and the output has a gap > 0.03·H, or the reverse.
   - **Record.** Add `leg_fail` (a frame list) and `leg_spread_delta` (max) to the summary.
   - **Settings.** `max_leg_spread_delta = 0.06` and `max_leg_gap = 0.03` in `settings()`.
   - **Tests.** Extend `tests/test_remaster_heroposes.py` with a fake that draws a stride: it must reject.
   - **Calibrate** on the saved run-2 redraws. The outputs that passed are in
     `work/hero-walks/rejected-by-eye/{tdownrg_vgs,twright_vgs}/` and every job's raw frames are in
     `work/hero-walks/jobs/<character>/<res>/frames/`. TWRIGHT must fail. The 95-frame walks, scored against
     their own inputs, should pass.
2. **Pilot on Watson TWRIGHT and 08WMATC2 only**, two routes:
   - **(a) Upper-body redraw on 1996 legs.** Redraw as now, then take the legs (bottom ~45% of H, below the
     coat hem for Holmes) from the SR-cleaned 2x input (`enhanced/sprites-temporal/<res>` or the cAnim's
     `work/assemble/backgrounds/...` frames). Feather the seam at the waist over about 6% of H and colour-match
     the legs to the redraw's trousers. Watch the 08WMATC2 kneeling frames: the cut line follows the knee,
     not a fixed height.
   - **(b) Pose or edge ControlNet** from the 1996 frame, using `tools/img2img/sdxl_controlnet.py` or
     `z_image_controlnet_cuda.py`. Those files have uncommitted edits by another session: read them and leave
     them alone. First check where they can run (the CUDA box? the image server at 10.0.0.26 only serves the
     FLUX.2 klein reference-edit API) and say which hardware. Skip (b) if it can't run.
   - **Dropped:** the standing-cast-sheet idea. It still leaves the legs to the model.
3. **Pick the route** that passes the leg gate and looks right by eye. Then re-queue and run all 9
   (`uv run remaster hero-poses --enqueue-only`, then `uv run remaster run --stage hero-poses`). Build p3c11:
   ```
   cd tools && uv run python -m remaster.sprite_pack ../generated/playable-overrides-2x-remaster-it13 \
     ../generated/playable-overrides-2x-sprites-p3c11 --freeze 18:18WTR01 18:18WTR02 18:18FOAM01 18:18FOAM02 18:18FOAM03 53:53HOOKA
   ```
   Room 53 is skipped as warped, as in p3c10. Then run the halo audit
   (`tools/sprite_halo_audit.py PACK tright_vgs tdownrg_vgs tupright_vgs twright_vgs twdownrg_vgs twuprigh_vgs
   svgawalk_vgs watson_vgs`), the occlusion gate on scene 8 and Baker Street, and the haze2 smoke test. Check
   that the engine applies the cAnim `frames.json` (alpha own), which no render has verified yet.

State:
- Commits: 74a3c1a (stage), ba93749, d985f6a (pose note), 3184de2.
- 9 jobs are in the queue as done/rejected under the current fingerprint; they re-queue once the code
  changes.
- Disk was at 16 GB, just above the 15 GB floor.
- Scratch independent-mode pilot: not kept, finding recorded above.

### Leg gate and route (a): 1996 legs under the redraw (2026-11-24, night, LMY-83)

**Leg-stance gate** (`hero_poses.leg_stance` / `leg_check`, delegated as `p3-6-leg-gate`; review fixed the
gap band, which was measured from row 0 instead of the figure's top). It compares the output alpha with the
1996 input's: ankle spread in the bottom 8% of H (fail if the change is > 0.06·H) and the widest interior gap
10–25% of H above the bottom (fail if one side has a gap > 0.03·H and the other has none). The summary
records `leg_fail` and `leg_spread_delta`.

**Calibration: it does not meet the hand-over's acceptance.** It catches a lost kneel or a front-view
stride (08WMATC2 run 2: 30 of 38 frames fail, Holmes TDOWNRG: 7 of 20). It **passes the run-2 TWRIGHT stride**
(0 of 20). The re-matte is seeded from the 1996 silhouette, so a stride outside that outline is cut away
before any alpha gate sees it. The model's own `NNN_rgba.png` is clipped the same way, and a matte keyed off
the studio grey picks up the floor shadow, so every frame fails, walks included. The 95-frame walks fail it
against their own inputs (Holmes 44, Watson 22 of 95), so it is no walk gate either. It stays as a backstop.
A profile stride needs an image-content check, not a silhouette one.

**Route (b), pose/edge ControlNet: skipped, no hardware.** `z_image_controlnet_cuda.py` and SDXL fp16 need
CUDA, and there is no CUDA host. The image server at 10.0.0.26 only serves the FLUX.2 klein edit API. The MLX
route (`z_image_controlnet.py`, mflux, would run on this M2 Max) has only stub caches here (the base
weights are not downloaded, ~6 GB, with disk at the 15 GB floor). It also takes no cast-sheet reference, so
it would not match the walk costume.

**Route (a), chosen** (`hero_poses.composite_legs`, delegated as `p3-7-leg-composite`): for pose resources,
the redraw is kept above a seam at `leg_cut` of H (Watson 0.55, Holmes 0.78 at his coat hem). Below the seam
come the SR-cleaned 1996 frame's pixels and binary alpha, colour-matched to the redraw's band below the seam.
The seam is feathered over 6% of H. cAnims keep the plain redraw. Scratch pilot on the saved run-2 redraws:
TWRIGHT stands correctly by eye. **08WMATC2 does not work with either route.** After frame 0 the chained
redraw loses the head and floats the scarf, and the 1996 legs carry floor debris, so the composite is worse
than the input.

**Run 3, all 9 jobs** (same redraws as run 2, which is deterministic; only the composite and the gate are new):

| job | result | twe | colour | halo | leg fails |
|---|---|---|---|---|---|
| Watson TWRIGHT | **ok** | 2.31 | 15.5 | 0.001 | 0 |
| Watson TWDOWNRG | rejected: twe | 3.48 | 28.2 | 0.011 | 0 |
| Watson TWUPRIGH | rejected: twe | 6.09 | 36.8 | 0.011 | 0 |
| Holmes TRIGHT | rejected: halo | 2.37 | 8.5 | 0.051 | 0 |
| Holmes TDOWNRG | rejected: legs | 2.02 | 14.8 | 0.026 | 5 |
| Holmes TUPRIGHT | rejected: twe | 3.86 | 16.4 | 0.031 | 0 |
| 08WMATC1 / 08WMATC2 / 08HPKUP | rejected: colour, halo, legs | | | 0.12–0.32 | 26–31 |

The remaining rejections are upper-body problems that route (a) does not touch. Holmes TDOWNRG's "legs"
fail is his arm hanging beside the coat at hem height. The redraw also turns his 3/4 view into a profile,
so the rejection stands. The alpha feather at the seam leaves a half-transparent strip where the redrawn
coat is wider than the 1996 hem. A hard alpha switch at the seam removes it, with no change to any gate
result (not applied).

**`generated/playable-overrides-2x-sprites-p3c11`** = p3c10's recipe on it13 + Watson TWRIGHT (route a).
No cAnim passed, so the engine's cAnim `frames.json` (alpha own) is still unverified. Halo audit 0/0 on all
eight hero resources. Sidecars clean. By eye: Watson stands still with his feet planted, and the gestures
follow the 1996 frames. The 1996 legs are visibly softer than the redrawn coat.
Smoke 80/80 on haze2 (`work/smoke/p3c11.log`). Occlusion gate v2 on rooms 8, 1, 2 (`work/occlusion/gate_c11`):
room 1 fails 1 of 1 judged (on_edge 0.51), the same cut p3c10 failed (0.49, `gate_c10c`). Room 2 passes 4 of 4.
Room 8 has no judgeable sample. No regression: the room objects are p3c10's. **p3c11 is the working pack.**

Next: the five rejected pose resources fail on the upper body (crawl in Watson TWDOWNRG/TWUPRIGH and Holmes
TUPRIGHT, halo in TRIGHT frame 8, a profile turn in TDOWNRG), not on the legs. The scene-8 cAnims need a
non-chained route (every frame from its own 1996 frame plus a kneeling reference) and debris-free legs. A
profile-stride check needs image content (for example leg edges vs the input), not the silhouette.

### Route (b) pilot after all: MLX Z-Image ControlNet (2026-11-25, LMY-83)

No download was needed. `mflux-community/z-image-turbo-controlnet-union-2-1-mflux-q8` in the shared HF cache is a
complete model (transformer with the ControlNet, text encoder, VAE; 11.0 GB of real files in `hub/blobs`,
which per-repo `du` does not show). It loads with `HF_HUB_OFFLINE=1` through the mflux uv tool
(`ZImageTurboControlnet`, `model_path` = that repo) on the M2 Max, at ~150 s per 384x768 frame, 8 steps.
That is ~10 h for the 235 frames of the 9 jobs.
Pilot: each frame from its own 1996 frame (canny of the SR frame + silhouette outline, strength 0.9, seed 7),
not chained. Holmes TDOWNRG 0/9/13, 08WMATC2 0/12/24/30. Scratch only, not kept.

- **Pose: right.** Watson kneels in every 08WMATC2 frame, including the getting-up frame 30. Holmes stands
  in his 3/4 view with the gesture, feet together. The leg composite is not needed.
- **Costume and identity: wrong.** The pipeline is text-to-image plus control, with no reference input.
  Watson has no striped scarf and wears a black leather-looking coat. His face changes from frame to frame,
  and the floor debris inside the 1996 outline turns into patches on the coat. Holmes has the cape and
  deerstalker but is a different, red-haired actor in every frame. Neither matches the walk cast sheets.
- **Stopped:** not run on the other 8, no p3c12.

A route that could work: use this pose-correct frame as the *input* image of the FLUX.2 klein reference edit,
with the walk cast sheet as the reference ("same pose, dress and face as the reference"). Klein invented
strides from a dark 1996 leg blob, but it may keep the stance of a clean photoreal figure. For the cAnims,
mask the debris out of the control (silhouette plus strong edges only).

### Two-stage pilot: ControlNet pose, then klein identity (2026-11-25, LMY-83) — works

Stage 1: the MLX Z-Image ControlNet frame (above), each frame from its own 1996 frame. For the cAnim, the control
is debris-masked: blur 2.5, canny 60/160 plus the silhouette outline. Stage 2: `imagegen.generate(cfg,
"remote-flux2-klein-4b", prompt=sprite_test.FRAME_PROMPT + pose_note, images=[stage-1 frame, the job's walk
cast.png], size=(384, 768), seed=7)`, ~7 s per frame. Same frames as before: Holmes TDOWNRG 0/9/13, 08WMATC2
0/12/24/30. Scratch only (scratchpad scripts `cn_controls2.py`, `cn_gen.py`, `klein_stage2.py`), not kept.

**By eye: works.** Klein keeps the stance of a clean photoreal figure. Watson kneels in all four frames, and
the debris is gone. He has the striped orange-and-blue scarf, the brown suit, the bowler and the walk frames'
moustached face, consistent across frames. Holmes stands still in his 3/4 view as the walk frames' dark-haired
actor, with the deerstalker and Inverness cape, consistent across frames. Faults: Holmes frame 9's gesture hand is a
pale glove-like blob (from stage 1), and his cape is closed where the walk frames show it open. In 08WMATC2
frame 0 **the lit match is not visible** (a story-relevant light source: check every match frame).

Numbers (re-matted with the stage's own GrabCut path, mapped to base size):

| frame | halo | IoU vs 1996 | leg gate |
|---|---|---|---|
| TDOWNRG 0 / 9 / 13 | 0.002 / 0.004 / 0.049 | 0.92 / 0.90 / 0.92 | pass / fail (hand at hem) / pass |
| 08WMATC2 0 / 12 / 24 / 30 | 0.006 / 0.008 / 0.008 / 0.006 | 0.94 / 0.95 / 0.90 / 0.93 | fail (Δ 0.15) / pass / fail (Δ 0.11) / pass |

The leg-gate failures are **false positives on frames that look right.** The kneeling back foot reaches past
the 1996 frame's debris-blurred bottom row, and Holmes's hand hangs at hem height. As a hard reject the gate
would throw out good kneel frames.

### Hand-over: wire the two-stage route (2026-11-25)

This session stopped near its context limit. Next session, per the coordinating session's go-ahead (LMY-83):

1. **Wire it as a `hero-poses` route** (delegate to OpenCode): a setting `route = "controlnet-klein"` (default for
   all 9 jobs). Per frame, independent, not chained:
   - Control: the SR 1996 frame on the sprite_test canvas (`fit_canvas`, 384x768), blur 2.5, canny 60/160,
     OR the silhouette outline.
   - Stage 1 runs in a subprocess of the mflux uv tool (`~/.local/share/uv/tools/mflux/bin/python -I`, with
     `HF_HUB_OFFLINE=1`, model `mflux-community/z-image-turbo-controlnet-union-2-1-mflux-q8`, canny strength
     1.0, `controlnet_strength` 0.9, 8 steps, seed 7). Load the model once per job, not once per frame (the
     first step is ~95 s). Prompt: the character description + "standing still, feet together" / "kneels on one
     knee" per resource (a `descriptions` entry) + a plain grey studio backdrop.
   - Stage 2 is the call above.
   - Then the existing re-matte, crop-back and gates.
   - Disable `legs_from_input` for this route. Make the leg gate **record-only** (summary, not a reject
     reason) for this route, since it misfires on kneels.
   - Add the route settings to the fingerprint.
   - Tests: a fake stage 1 and a fake `imagegen.generate`.
2. **Run the 8 remaining jobs** (TWRIGHT has a good route-(a) result; re-run it too only if the costume should
   match the others): ~150 s per frame on the Mac for stage 1, so ~10 h in the background (235 frames).
   Judge by eye, against the walk frames: stance, scarf/coat/face, consistency, and the match in 08WMATC1/2.
3. **Build p3c12** with the p3c11 command, using the new output name. Then: halo audit, sidecars, the haze2
   smoke, the occlusion gate on 8/1/2, and confirm the engine applies the cAnim `frames.json` (first time a
   cAnim will be in a pack).

Disk: ~15 GB free; nothing was downloaded (the q8 model is already cached).

### Two-stage route, full run and p3c12 (2026-11-25, LMY-83)

`hero_poses` has a `route = "controlnet-klein"` setting (668a5d9, delegated as `p3-8-controlnet-klein`; review
removed a duplicated test method and added a contact strip: 1996 input, stage 1, final). Stage 1 is
`tools/remaster/zimage_stage1.py` under the mflux tool's Python, cached in `work/hero-walks/stage1/`; stage 2 is
the klein edit with the walk cast sheet. The leg gate is record-only. Each resource has a posture sentence in
`[sprites.hero_poses.poses]` (pose resources also ask for bare, empty hands, ba63dd8). All 235 stage-1 frames
rendered overnight (~150 s each). Stage 2 needed three more passes because the image server stopped answering.

| resource | gates | twe | colour | halo max | leg fails (record) | by eye | in p3c12 |
|---|---|---|---|---|---|---|---|
| Holmes TRIGHT | twe, halo (frames 1, 12) | 3.40 | 15.4 | 0.054 | 2 | stance kept; invented sheet of paper, black gloves, extra hanging hand | no |
| Holmes TDOWNRG | halo (frame 13) | 2.98 | 18.9 | 0.043 | 7 | stance kept, consistent; a black object at his face in frame 8 | no |
| Holmes TUPRIGHT | twe | 3.30 | 26.6 | 0.004 | 14 | good: stance, coat, consistent | no |
| Watson TWRIGHT | pass | 2.80 | 8.6 | 0.006 | 0 | **front leg raised in every frame** | no (p3c11's route-a frames) |
| Watson TWDOWNRG | halo (17 frames) | 2.48 | 16.6 | 0.146 | 1 | front leg raised in every frame | no |
| Watson TWUPRIGH | pass | 2.13 | 14.1 | 0.001 | 0 | stands; scarf, coat, hat match; a few trimmed sleeve ends | **yes** |
| 08WMATC1 | pass | 1.47 | 18.6 | 0.017 | 23 | kneel and costume good; **match flame gone** | no |
| 08WMATC2 | pass | 1.54 | 10.4 | 0.016 | 6 | kneel and costume good; **match flame gone** | no |
| 08HPKUP | halo (frames 17, 20) | 2.67 | 10.9 | 0.040 | 20 | second figure while crouching; turned round in frame 0 | no |

4 of 9 pass the gates; **1 of 9 (TWUPRIGH) also passes by eye**. The match is story content (Watson lights the
dark lounge), so both match animations stay original.

What the run shows:
- **Stage 1 is sound.** Stance, kneel, facing and the lit match are in the stage-1 frames. The failures above
  come mostly from stage 2: raised leg, lost flame, extra hand or figure, turned figure. The pilot's seven good
  frames did not predict this.
- **The gates miss the raised leg.** TWRIGHT passes every gate with 0 leg fails: the matte is seeded from the
  1996 outline and cuts the raised foot off.
- **Stage 2 is cheap to retry** (cached stage 1; ~7 s a frame when the server is healthy, ~90 s on 2026-11-25).
- **Prompt test 1** (scratch): an edit-style prompt ("keep the first image's pose") fixed Watson's standing
  legs but replaced kneeling frames with the cast sheet's front view and added matches to standing frames.
- **One server timeout fails every later job in a run:** `imagegen.availability` caches the failed health check
  for the life of the process.

`generated/playable-overrides-2x-sprites-p3c12` = p3c11's recipe on it13 + the new Watson TWUPRIGH; TWRIGHT is
p3c11's, copied back into `work/hero-walks/twright_vgs`. The rejected two-stage outputs are in
`work/hero-walks/rejected-by-eye/two-stage/`. No cAnim is in the pack, so the engine's cAnim `frames.json`
(alpha own) is still unverified. Halo audit 0 flagged on all eight hero resources.

Checks on p3c12: smoke 80/80 on haze2 (`work/smoke/p3c12.log`). Occlusion gate v2 on rooms 8, 1, 2
(`work/occlusion/gate_c12`, exit 1):

| room | p3c11 judged / failed | p3c12 judged / failed | p3c12 median on_edge |
|---|---|---|---|
| 8 | 0 / 0 | **1 / 1** | 0.08 |
| 1 | 1 / 1 | 0 / 0 | - |
| 2 | 4 / 0 | 4 / 0 | 0.855 |

The room objects are unchanged, so the differences follow the hero frames (or the idle animation's phase between
the gate's two renders). The new room 8 failure (sample 1, 98 px) shows by eye as a speckle along Watson's coat
edge below the elbow, with the new TWUPRIGH frame drawn; no visible bite is taken out of him. The cause is not
established.

**Left to do (LMY-83):** eight of the nine resources. No further prompt round without the coordinating session's
go-ahead. Candidates, untested unless said:
- stage 2 without the word "kneeling" for standing resources (prompt test 2 was stopped after one image, so it
  has no result);
- composite the match flame from the stage-1 frame or the 1996 frame, deterministically;
- other seeds for single bad frames (TDOWNRG 13, TRIGHT 12);
- a pose check on image content that sees a raised foot;
- `imagegen.availability` should not cache a failed health check for a whole run.

## Room 14's traction patient: matte from the redraw (LMY-105, 2026-11-26)

The p3c9 frames of `scene_014/room_010` (`Whit14a`, `Whit14a2`) carried the whole box, with their own bed,
chairs and floor, over the redrawn ward. `sprite_pack.matte_to_plate` (cut from the 1996 non-plate pixels)
removed the box but sliced the traction rails, which the redraw moves by a few pixels. `remaster.traction_matte`
cuts them from the redraw instead (GrabCut for the patient; colour rules for rails, weights and hair) and is
listed in `sprite_pack.REDRAW_MATTES`. The patient stays all in white; the room plate supplies bed and chairs.

The it14 sprite pack was updated in place: `room_010`, and the lamp `room_006` (`14LGT3`), whose redraw drew a
small mismatched patch over the wall lamp (`matte_to_plate` leaves it fully transparent, as a new pack would).
Checked in room 14 from `p9_ward.000` (dumps `work/playtest/lmy105/`). Rails and weights keep some ragged edges.

## Close-out run: fallbacks and the baseline layer (2026-11-26, orchestration item 4)

**Wrong walk frames (LMY-120).** `[sprites.pack] keep_1996` lists Holmes 0-23 and 60-94 and Watson 0-11 and
60-94; `sprite_pack` leaves the base pack's upscaled frames there. A per-frame `alpha: native, graded: false`
sidecar entry made the engine show the dithered 1996 art, so the kept frames use the resource defaults.
In game, a stopped Watson stands as in 1996 and the walk-away standing frame shows his back. No redraw with a
back view was tried (provisional).

**Hero poses (LMY-83).** Retry with per-frame stage-2 seeds (`frame_seeds`): TDOWNRG's halo is fixed but crawl
is 3.07 (limit 3.0); TUPRIGHT crawl 3.25; TRIGHT crawl 3.67 and halo 0.050; TWDOWNRG unchanged (halo 0.146,
raised leg). They keep the upscaled 1996 frames. TWUPRIGH is as in p3c12. TWRIGHT's two-stage output passes the
gates but raises a leg, so the route-a frames of p3c11 were copied back from `work/hero-walks/p3c12-keep/`.
The scene 8 cAnims stay original: the match animations lose the lit match (story content), 08HPKUP draws a
second figure.

**Risk: do not rerun `hero-poses` before the release pack is built.** It overwrites TWRIGHT with the leg-raising
output, and `[sprites.hero_poses] canims` still lists the three scene 8 cAnims, so a run in which the match
animations pass the gates would put them in the next pack.

**Room images with no redraw (LMY-60).** The pack lacked 801 room image folders (27,801 frames, mostly NPC
animations), so the game drew them from the dithered 1996 art. `sprite_pack` now fills them from
`enhanced/room-remaster-20261031` (upscaled baseline, 0 size mismatches; `--baseline-rooms none` disables).
They have no sidecar, so the 1996 outline and occlusion are unchanged. Fallback reason for these figures:
one-off NPC redraws failed pilots 1-3 and long chains drift in colour.

**Candidate `generated/playable-overrides-2x-sprites-p3f`** (it16 backgrounds, same freezes as it16):
sidecars checked, smoke 80/80 with the Phase 5 engine (`work/smoke/p3f.log`; it ran before the kept frames'
sidecar entries were dropped), rooms 13, 26, 28, 52, 53 and 56 compared with it16 by eye. Occlusion gate on
rooms 8, 1, 2: room 1 fails 1 of 1 judged (0.44; p3c11 also failed it), room 2 passes 4 of 4. Halo audit
(before the sidecar fix): 0 flagged on `watson_vgs` and both pose resources; 6 flagged in `svgawalk_vgs`, in
kept 1996 frames.

Pitfall: `tools/playtest_story.py --pack` and `--engine` need absolute paths; a relative pack is silently not
loaded.
