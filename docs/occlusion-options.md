# Occlusion, cut-outs and hotspots after picture-space redraws (LMY-89)

> **Note (2026-12-08):** some scripts this page runs were removed from the repository; see
> [`code-archive.md`](code-archive.md) for what each did and the commit that still has it.

Report: in the St Bart's morgue (scene 15) Watson's legs are cut wrongly and the body table's leg is cut
off; "almost all screenshots" show it. Pack `work/playtest/story-setup/pack` (it12 backgrounds + p3c7
sprites), engine `work/engine/p4-tests/frozen/scummvm-phase4-haze2`. Local evidence (game-derived, not
committed) is under `work/occlusion/`.

## How the engine decides what covers an actor

Rose Tattoo has no mask layer. Everything that can cover a person is a **room object** (bg shape,
`TattooScene::drawAllShapes`, `engines/sherlock/tattoo/tattoo_scene.cpp`), drawn with its own sprite
frame and that frame's 1996 alpha:

1. objects flagged BEHIND, then all NORMAL objects and people sorted by their bottom Y (a person is
   covered by a NORMAL object whose bottom edge is lower than the person's feet), then FORWARD objects
   (always in front: here the sheet "Corpse1", table "15TBL3", tray "15TBL1B").
2. Each draw is replayed into the hires scene layer (`Screen::queueRoseTattooHiresSceneSprite`) in the
   same order, and a pixel of that layer is shown only if the native framebuffer still holds the pixel
   its last writer put there (`roseTattooSceneOwnsPixel`).
3. The hires frame of a room object is `sprites/scene_NNN/room_III/frame_000@2x.png`. `assemble`
   (`room_sprites`) cuts it out of the **warped-back** redraw (logic space) but keeps the **1996 alpha**.
4. The whole layer (objects and people) goes through the room warp (`blendRoseTattooHiresWarpedLayer`),
   exactly like the background. Hotspots, zones, exits and walk zones stay logic-space rectangles and
   the mouse is mapped through the inverse warp.

So the warp is applied to occluders, as the coordinator suspected it might not be; the pixels inside
an occluder also match the background. What is wrong is the **shape**: the cut-out is the 1996 outline
carried by a smooth 16 px warp, while the redraw's table, sheet or piano has its own outline. Where the
1996 outline covers floor in the redraw, a person is cut for no reason (an invisible occluder made of
background pixels); where the redraw object sticks out of the old outline, the person is drawn over it.
Animated room objects (shadows, bowl, lamp, 15TSHDW*) are not cut by `room_sprites` (plate.json lists
them as "animated"), but the pack does carry re-based 2x frames for them (`sprites/scene_015/room_003`,
`room_005`, ...) and the engine draws those; Phase 3 confirmed that removing them brings the 1996 shadows
back. Their alpha is still the 1996 one, so they are outside the re-cut (v1) but not native.

## Evidence

* Morgue repro: `SDL_MAC_BACKGROUND_APP=1 python3 tools/playtest_story.py work/occlusion/s_dump.txt
  work/occlusion/r1 --save work/playtest/story-saves/morgue.000` (2 s). Frame: `work/occlusion/r1/dumps/morgue.png`.
* Outlines of the 1996 silhouettes, warped, over the redraw: `work/occlusion/audit/overlay_15.png`
  (the body-table silhouette sits 4-8 native px off its leg and ends where the redraw bench continues;
  the sheet silhouette is a blob wider than the redraw's), `overlay_22.png` (piano legs and bench are
  20-40 hires px off the redraw's), all rooms `overlay_NN.png`. Red = FORWARD, green = NORMAL.
* **Watson's pale patch is a second, separate defect, in the sprite.** The redrawn frames carry a pale
  grey ghost (matte or cast shadow) beside the legs inside their own alpha (`alpha: own`, so it is
  drawn): see `work/occlusion/watson_frames.png` (frames 0, 66, 73, 80, 94). `tools/sprite_halo_audit.py`
  flags 39 of 95 `watson_vgs` frames and 7 of 95 `svgawalk_vgs` frames (heuristic: pale unsaturated
  pixels in the lower half; hand-check). The straight vertical cut on Watson's right side is the
  occluder (15TBL2's 1996 edge).

## Scope (80 rooms, 72 with room objects and a background)

`tools/occlusion_audit.py` resamples the redraw into logic space with the engine's lookup and compares
edges with the original. The numbers are a **proxy**: photoreal versus dithered edges correlate
poorly, so small shifts are noise. Unwarped rooms (baseline or warped-back; 17 rooms) are the noise
floor.

| | warped rooms (55) | unwarped (17) |
|---|---|---|
| room-object layers whose outline sits on a clearly stronger edge elsewhere (>2 px) | 135 of 338 (40%) | 29 of 119 (24%) |
| 32 px tiles with a clear texture match and a residual >3 px / >6 px | 36% / 23% of 10,625 | 3% / 2% of 5,760 |
| hotspot boxes shifted >3 px / >6 px against the redraw | 78 of 329 (24%) / 38 (12%) | 4 of 271 / 3 |

* 546 occluder layers in 72 rooms, 473 within reach of a walk zone, in 69 of 72 rooms: the problem is
  not local to the morgue. Worst by outline count: 91-98 (close-ups), 17, 29, 7, 8, 37; by the eye
  (overlays): 22 (piano), 15, 46 (camera), 7 (bar).
* Residual warp error is 2 px median in warped rooms (tile median 1-7 px per room, `audit/summary.md`).
  Most hotspot boxes are tens of px wide, so a 3-6 px shift mostly still hits; small hotspots
  (plaques, tags, 20x10 px) are the ones to check. Walk zones are rectangles in logic space and the
  feet are warped with them, so a person walks where the picture's floor is only as well as the warp fits.
* Not measurable by this proxy: shape differences with no net shift (the sheet in the morgue). Only a
  render test (below) or a human overlay check settles those.

## Options

| | What | Cost | Risk |
|---|---|---|---|
| (a) engine | warp is already applied to occluders; nothing to add. A depth/priority mask in picture space would be new engine work | high | high, and it does not fix the shape |
| (b) re-cut alpha from the redraw, keep priorities | per static room object, refine the 1996 outline against the redraw (GrabCut prior, `tools/occlusion_recut.py`), ship the frame with `frames.json` `alpha: own` + `origin`; same draw order, same logic-space object positions | days: one assemble step, an overlay review per room | medium: GrabCut fails on look-alike colours (sheet on a pale floor), so a human checks overlays; animated objects (shadows, lamps) keep their 1996 alpha |
| (c) regenerate masks, hotspots, walk zones from the new art | segmentation or depth from a local model per room (none installed; SAM-class model needed), human-checkable overlays, new hotspot rectangles and zones | weeks; new tooling; hotspots and zones also need a data path into the engine | highest; changes gameplay data (Phase 4 plan keeps hotspots on 1996 geometry) |
| (d) hybrid | (b) for every static object now; (c) only for the rooms (and the animated objects) where (b) fails review; hotspots only where the audit shows >6 px on a small box | b + a few days | low |

**Recommendation: (d), starting with (b).** It needs no engine change (sidecar format v1 already allows
an own-alpha frame of any size with an origin), keeps all game logic, and fixes the visible bug. The
user's offer to regenerate regions is best spent on reviewing the overlays, not drawing masks.
Separately, Phase 3 re-matte the Watson frames.

## Prototype (b) on the morgue, 22 and 46

`uv run python tools/occlusion_recut.py <pack> <out pack> --scenes 15,22,46` (PYTHONPATH=tools; clones
the pack with `cp -c`, writes only the patched scenes; the shared pack is untouched). Result in the
morgue (`work/occlusion/ba15.png`, `ba15w.png`, before | after): the body-table legs are whole, the
bench no longer hides Watson's right side, the sheet follows the redraw. Watson's ghost remains
(sprite, not occluder). Rooms 22 and 46 re-cut fine (`recut_report.json`, `ba22_s.png`); no actor
stands behind an occluder in those first frames, so the render check there is still open. Known
limits: GrabCut is unreviewed, shapes are not feathered against the floor shadow, flipped and shared
layers are skipped.

## QA gate that would catch this

1. **Render test**: in each room put Watson and Holmes at ~12 positions on the walk zones (the
   play-test hook plus `waitidle`), render once with the pack and once with a "ghost" pack whose
   occluders are the redraw's true outlines (or with no occluders), and fail where an actor's visible
   pixels differ from the expected by more than a few px near an occluder edge.
2. **Outline overlay contact sheet** per room (this audit's `overlay_NN.png`) reviewed by a human before
   a pack ships; fast because the outline either rides the object's edge or does not.
3. Frame audit: `sprite_halo_audit.py` (and an alpha-connectivity check) in the Phase 3 gate.

## The gate, as built (`tools/occlusion_gate.py`)

Engine: branch `claude/occlusion-place` in the fork (worktree `work/occlusion/engine`, from
`claude/sherlock-engine-phase4`; one commit adds the play-test command `place X Y`, which puts the hero's
feet at scene coordinates; binary `work/occlusion/engine-bin/scummvm-occ`). Clicking cannot place him:
most floor near furniture is a hotspot and opens a menu.

Per room, sample feet positions on the walk zones where his body overlaps room objects (a NORMAL object only
counts while his feet are above its bottom edge), render each twice (pack under test, and the same pack with
every room-object frame of the room made transparent), and judge H = pixels the pack hides. The cut boundary
inside the actor must lie on an edge of the room picture (`on_edge` >= 0.55 of cut pixels within 3 px of
a strong background edge). Exit code 1 on any failure; `cut_NN.png` shows H (green) and the cut (magenta).

```sh
PYTHONPATH=tools uv run python tools/occlusion_gate.py PACK OUT --save work/playtest/story-saves/baker.000 \
  --engine work/occlusion/engine-bin/scummvm-occ --scenes 15,22,46,7
```

First results on the prototype pack (re-cut 7, 15, 22, 46) against the current pack, hero rendered
at up to 8 points per room (`work/occlusion/gate_before`, `gate_after`):

| room | current pack: judged / failed | re-cut pack: judged / failed |
|---|---|---|
| 15 | 7 / 3 | 8 / 1 |
| 46 | 4 / 3 | 5 / 2 |
| 22 | not testable: the walk zones allow only 1 spot behind an object | same |
| 7 | 6 samples, the hero is never cut (he stands in front of everything reachable) | same |

So the gate finds cuts that run along no edge and the re-cut reduces them, but does not remove them.
The remaining morgue failure (hero at 373,347 behind the instrument table, `work/occlusion/gate_cut05.png`)
is a cut under the table top that the re-cut did not fix; 46's are in the review list. Caveats: the metric
is lenient (photoreal rooms have edges everywhere, a bad cut can still land near one), a few samples
differ between runs by animation frame, and a missing occluder is not detected. Thresholds should be
re-calibrated on the next pack.

### Gate on pack it13 (re-cut, Phase 2) with the p3c8 hero frames

Run 2026-11-24 on `generated/playable-overrides-2x-remaster-it13` with `watson_vgs` and `svgawalk_vgs`
overlaid from `...-sprites-p3c8` (clone at `work/occlusion/pack13`, results `work/occlusion/gate13`):

| room | judged / failed | note |
|---|---|---|
| 15 | 7 / 2 | (382,376) on_edge 0.54, just under 0.55; (373,347) 0.17, the cut under the instrument-table top that the prototype also left |
| 13 | 5 / 0 | |
| 14 | 7 / 1 | (148,334): 1,406 cut px, on_edge 0.49, to be looked at by eye (`gate13/scene_14/cut_*.png`) |
| 7 | 6 / 0 | the hero is never cut at the reachable spots |
| 22, 46, 1, 4 | skipped | the walk zones leave fewer than 3 spots where he stands behind an object |

On Phase 3's pack `generated/playable-overrides-2x-sprites-p3c10` (it13 plus re-matted heroes; run
`work/occlusion/gate_c10`): room 15 7 judged / 2 failed (the same two samples), 13 3 / 0, 14 4 / 1
((217,343), on_edge 0.46), 7 0 judged. The morgue's instrument-table cut remains the one clear failure.

The gate cannot yet judge 22, 46, 1 and 4: sampling needs positions off the walk zones (the `place`
command allows it) or a second actor. The pass line (0.55) is untuned: one failure is a near miss.

### Gate v2 (2026-11-24): every room judgeable, used as a before/after comparison

Changes: samples are taken anywhere in the lower room (`place` ignores walk zones), only inside a box
around the hero (animating NPCs no longer count), cuts under 80 px are not judged (a shoe tip), and
`--reuse` re-judges stored frames. Run on `generated/playable-overrides-2x-sprites-p3c10` against the
story pack (it12 + p3c7), 8 samples per room, rooms 15, 22, 46, 7, 1, 4, 13, 14
(`work/occlusion/gate_c10c`, `gate_base`):

| room | p3c10 failed / judged | story pack failed / judged |
|---|---|---|
| 15 | 1 / 6 | 1 / 4 |
| 22 | 0 / 8 | 5 / 8 |
| 46 | 2 / 4 | 3 / 3 |
| 13 | 3 / 8 | 3 / 6 |
| 4 | 3 / 3 | 6 / 7 |
| 1 | 1 / 1 | 1 / 2 |
| 7, 14 | 0 / 0 | 0 / 0 and 0 / 1 |
| total | 10 / 30 (33%) | 19 / 31 (61%) |

* The morgue instrument-table "failure" was a short cut (46-67 px) at the table's back edge, a shoe tip
  disappearing correctly; it was a metric artefact and is gone with the 80 px minimum.
* Room 22 (piano) went from 5 of 8 bad cuts to none: the re-cut works there.
* Remaining failures in 4, 1, 13 and 46 are partly noise: other sprites in front of the hero (NPCs, the
  carriage) and pose differences between the two renders leave boundaries that are not picture edges. Room 4
  is unwarped (baseline plate), so its failures are the noise floor (6 of 7 on the old pack too). Treat the
  gate as a regression check (failure share must not rise per room) plus `cut_NN.png` for review, not as
  an absolute pass/fail. Room 46's camera and tripod (kept native by the re-cut guard) show a real straight
  rectangular cut (`gate_c10c/scene_46/cut_03.png`): that is the segmentation-fallback candidate, not done.

## Corroboration from the story play-test (2026-11-24)

The play-test session reports the same pale strip beside the hero's legs in scenes 1, 4, 13 and 14
(`work/playtest/story-occlusion/scene*_*.jpg`, not re-checked here). Scenes 1 and 4 have few or no
occluders near the hero, which supports the diagnosis that this strip is the ghost baked into the hero
frames' alpha (Phase 3), not an occluder. New and separate: in scene 14 the "Gentleman in White"
patient's legs look semi-transparent against the redrawn bed. Phase 3 explains it: `Whit14a` (room_010) has no override yet, so the dithered 1996 figure is
drawn and reads as semi-transparent; a redraw is queued on their side (docs/phase3-sprites.md). Not an
occlusion defect and not covered by the re-cut. The pale strip itself is fixed by the p3c8 hero frames
(my story pack still carried p3c7).

## Hand-offs

Phase 2 (assemble): call the re-cut in `room_sprites` and write `frames.json`; Phase 3: re-matte
`watson_vgs` / `svgawalk_vgs`; Phase 4: nothing required, optionally a "composite-without-occluders"
debug mode for the render test.
