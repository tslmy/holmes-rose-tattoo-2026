# 3D re-projection: build the asset in 3D, render it back in the 1996 camera

Study, 2026-11-26. A fourth route beside upscaling, image-to-image redraws and image-to-video: model an asset in
3D (by hand-written script or with an image-to-3D model), fit its camera and per-frame pose to the 1996 frames, and
render it back to 2D. Exploratory; it does not block release r1. Experiment files are untracked under
`work/3d-pilot/` (game-derived; not in git).

> Images below are local only: they point into `work/3d-pilot/` (game-derived, untracked), so they show in this
> checkout and not on GitHub or the docs site.

## Answer first

**User review (2026-11-27): for Holmes walking away, the 3D renders look worse than video generation**
(Seedance and VACE): the coat hem balloons and the gait looks stiff, whatever the metrics say. So the
recommendation below stands for rigid props only. Hero walks and poses go the video-generation route (gaming-PC
pilot); 3D for heroes is shelved unless video generation fails, and at most as a pose or depth guide for it.

**Props, 2026-11-27:** the room 44 fan and the room 50 piano pedals are built as a candidate override layer
(`work/3d-pilot/ship/`, merge steps in its `MERGE.md`); both pass the warp-error gate (0.76 and 0.84). The lever in
room 53 is blocked on its background; the other rigid candidates already look right in r1. See "Shippable rigid
props".

- **Temporal stability is solved by construction.** A rigid or skinned mesh with a fixed texture cannot flicker:
  the fan's warp-error ratio is 0.79 against the 1996 floor with the gate's own flow (gate 1.5), and the walk
  render's own-flow ratio is 0.37, against 0.92 for Seedance and 3-4x the floor for per-frame redraws.
- **Pose and facing come from the 1996 frames, not from a prompt.** The camera and per-frame joint angles are
  fitted to the 1996 silhouettes, so the walk-away loop faces away and keeps the 1996 timing (12 frames, loop
  closed by a periodic fit). This is the LMY-120 failure mode, removed.
- **Not yet a release look for the hero.** Leg-silhouette IoU is 0.84, just under the 0.86 bar (Seedance), because
  the coat shape is wrong (shorter, flared hem from the A-pose reference), and skinned cloth is stiff. The fan
  meets every bar.
- **Recommendation:** adopt after r1 for two asset classes: (1) **rigid animated props** (fans, wheels, clock
  hands, doors, the hookah if it is ever animated) as script-built meshes; (2) **the two heroes' walk and pose
  sets** as one rigged mesh each, since one asset then serves all 95 frames per hero and every direction with the
  same identity (the story guide's "must look the same in every room and every walking direction"). Do not use it
  for rooms (2D redraws already pass) or for the long tail of one-off NPC cAnims (the per-asset set-up cost does not
  pay back). Details and caveats below.

## Survey (2026-11-26)

Where each tool could run: **Mac** = M2 Max, Apple Silicon, no CUDA. **Server** = the image server at 10.0.0.26
(only `/v1/images/generations` with `flux2-klein-4b`, `flux2-klein-9b`, `flux3-image-klein`; up to 8 input
images, `strength`, `steps`, `guidance`; no 3D or video). **PC** = the gaming PC, RTX 4070 Ti 12 GB, 32 GB RAM,
Windows, driver 610.

### Image to 3D (objects and characters)

| Tool | What it gives | Licence | VRAM | Runs on |
| --- | --- | --- | --- | --- |
| [TRELLIS.2-4B](https://huggingface.co/microsoft/TRELLIS.2-4B) (Microsoft, Dec 2025) | textured PBR mesh from one image | MIT (nvdiffrast/nvdiffrec deps have their own licences) | 24 GB stated on [mirror cards](https://huggingface.co/henrybit/TRELLIS.2-4B); 16 GB at 512³ per [a news summary](https://www.codesota.com/news/trellis-2-3d-generation) (unverified) | none of ours; community GGUF and Windows forks exist ([stableprojectorz](https://github.com/IgorAherne/TRELLIS.2-stableprojectorz)), not tried |
| [Hunyuan3D-2.1](https://huggingface.co/tencent/Hunyuan3D-2.1) (Tencent) | shape (3.3B DiT) + PBR paint | Tencent Hunyuan 3D 2.1 Community License: not in EU/UK/South Korea, separate licence above 1M MAU | shape ~10 GB, paint ~21 GB ([model card summaries](https://deepwiki.com/Tencent-Hunyuan/Hunyuan3D-2.1/2.1-shape-generation-pipeline)) | **PC: shape only** (native ComfyUI nodes, used in this pilot); paint does not fit |
| [Hunyuan3D-2mini](https://huggingface.co/tencent/Hunyuan3D-2mini) | 0.6B shape | same family licence | ~5-6 GB | PC |
| [Hunyuan3D-Omni](https://arxiv.org/abs/2509.21245) | shape conditioned on a skeleton pose, point cloud, voxels or box | Tencent community licence | not stated | PC, probably; would make the A-pose mesh directly |
| [SAM 3D Objects](https://github.com/facebookresearch/sam-3d-objects) (Meta, Nov 2025) | object shape + texture + layout from one image, handles occlusion | SAM License (commercial use allowed, conditions) | 32 GB, Linux ([docs index](https://docsearch.algolia.com/mcp/docs/repo/facebookresearch/sam-3d-objects), unverified) | none of ours |
| Multi-view diffusion (Hunyuan3D-2mv, MV-Adapter, SV3D) | 4-6 consistent views, then reconstruct | SV3D is Stability non-commercial; others vary | 12-24 GB | PC for the smaller ones |
| Gaussian splats / NeRF from few views | view synthesis | mostly research licences | 8-24 GB | PC |

Splats and NeRF need several consistent views of the same pose. Each 1996 sprite pose exists in one view only, so
they only make sense after a multi-view generator, and then a mesh is easier to rig and light. Not pursued.

### Rigged humans

- **Parametric bodies.** SMPL-X is [licensed for non-commercial research only](https://smpl-x.is.tue.mpg.de/modellicense.html)
  (commercial via Meshcapade), and every single-image animatable-avatar method found builds on it:
  [LHM](https://openaccess.thecvf.com/content/ICCV2025/papers/Qiu_LHM_Large_Animatable_Human_Reconstruction_Model_for_Single_Image_to_ICCV_2025_paper.pdf),
  [AniGS](https://arxiv.org/pdf/2412.02684), [DiGS-Avatar](https://arxiv.org/pdf/2608.20759),
  [Forwardrobe](https://www.alphaxiv.org/abs/2607.29106) (garment layer for loose clothing). Holmes's Inverness
  cape and long coat are the loose-garment worst case these papers name as open.
- **Per-frame body pose from the 1996 frames:** [SAM 3D Body](https://huggingface.co/facebook/sam-3d-body-dinov3)
  (SAM License, gated weights, VRAM not published). This pilot fits pose by silhouette instead, because a back view
  with a cape hides most joints and the silhouette is what the gate measures.
- **Rigging a generated mesh:** Blender's heat-diffusion weights (GPL, used here) need a watertight mesh with
  separated limbs; [UniRig](https://arxiv.org/abs/2504.12451) predicts skeleton and weights for arbitrary meshes
  (licence not checked). Image-to-3D of a person whose legs touch gives fused legs, so the reference must be an
  A-pose first (here: one klein edit on the server).

### Rooms and scenes from one image

[MoGe-2](https://github.com/microsoft/moge) gives a metric point map plus camera intrinsics from one image (code
MIT; weights licence to confirm). [Depth Pro](https://arxiv.org/abs/2410.02073) (Apple) gives sharp metric depth;
its licence was not confirmed here. Depth to mesh with the image projected back gives a 2.5D room whose camera is the
1996 camera by construction. For this game the backgrounds already pass their gates in 49+ of 80 rooms as 2D
redraws, the camera never moves, and nothing is re-lit, so a room mesh buys little; its uses are small: clean plates
behind animated objects, occlusion masks, and depth guides for an image-to-image pass.

### Rendering and restyling

- **Blender Cycles** (GPL) renders a sprite-sized frame in under a second on the PC's CPU (measured, fan pilot);
  it runs natively on the Mac too (Metal), though not used here because of disk space.
- **Differentiable renderers** for fitting: PyTorch3D (BSD), nvdiffrast (NVIDIA source licence,
  non-commercial). This pilot fits with a 10-line numpy splat rasteriser instead; good enough for silhouettes.
- **Back to the painted look:** a render can be the depth/normal/edge guide of an image-to-image pass (FLUX
  ControlNets, or klein edit with `strength` on our server). Doing that per frame brings the flicker back (LMY-71).
  Two stable alternatives: (1) restyle **once in texture space** (paint or edit the reference/texture, re-project,
  re-render), or (2) restyle keyframes and propagate with the **renderer's exact motion vectors**, which removes the
  optical-flow failures that limited `propagate.py` (legs, disocclusions).

## Where 3D could win

The cases r1 left on the upscaled 1996 art (`docs/phase3-sprites.md`, "Close-out run"; `docs/bakeoff-results.md`):

| Case | Why 2D failed | Why 3D fits |
| --- | --- | --- |
| Hero walk cycles (LMY-120): Holmes 0-23 and 60-94, Watson 0-11 and 60-94 keep the 1996 frames | redraws ignored the 1996 pose (faces on walk-away frames, standing frames mid-stride); flicker 3-4x the floor (LMY-71) | facing and pose are geometry; texture is fixed to the surface |
| Hero poses (LMY-83): TDOWNRG, TUPRIGHT, TRIGHT fail crawl/halo gates | per-frame redraws crawl | same rig as the walk |
| Animated room objects (`44FAN` shows 1996 wallpaper; `53HOOKA`, room 18 water and foam are frozen) | the redraw paints its own object in one pose; frames are cut from the 1996 art | rigid motion is trivial to render; the clean plate comes from one edit |
| NPCs (801 room folders on the upscaled baseline) | one-off redraws failed pilots 1-3; long chains drift | only recurring NPCs with many frames would repay a rig (Watson first) |
| Water, smoke, fire | | 3D does not help; keep 2D or flow-based |

## Pilot 1: the room 44 ceiling fan (`44FAN`, 10 frames)

![Fan, animated: 1996 upscale, r1 as shipped, 3D render over a clean plate](../work/3d-pilot/fan/r2_compare.gif)

*Top to bottom: the 1996 frame upscaled; r1 as it ships (wallpaper shows between the blades); the 3D fan rendered
over a clean plate. Animated.*

- **Fit (Mac, numpy, 8 s).** Blade pixels per frame = difference from the 10-frame median. A projected
  paddle-blade model (blade count, turn per frame, radius, camera elevation and distance, blade pitch, motion blur)
  was fitted by silhouette IoU. Free per-frame angles were noisy; constraining to steady rotation gave the answer:
  **3 blades turning 12° a frame clockwise**, so the 10 frames are exactly a third of a turn and loop seamlessly.
  Mean blade IoU 0.42 (the 1996 masks are thin, dithered and motion-blurred; the residual is in blade width, not
  angle). Note the r1 room redraw paints a 4-blade fan; the 1996 animation has 3.
- **Clean plate (server, 1 image, 5 s).** One `flux2-klein-4b` edit of the redrawn background removes the
  painted fan; seed 8 was clean, seed 7 kept a rod stub.
- **Model and render (PC CPU, Blender 4.5.9, 0.5 s a frame).** A ~90-line script builds a lathed brass housing,
  downrod, brass blade irons and pitched walnut paddles, keys the fitted rotation, and renders 396x94 RGBA frames with
  motion blur in the fitted camera; composited over the plate.
- **Result.** In the fan region the warp-error ratio to the 1996 floor is **0.79** with the 1996 flow (the gate's
  definition) and **0.29** with the render's own flow. The redraw's wall now shows between the blades (the r1 bug).
  The look needs an artist pass (housing proportions to match the redraw's fan, wood grain); that is look
  development, not a pipeline limit.
- Files: `work/3d-pilot/fan/` (`fan_blender.py`, `r2/comp_*.png`, `r2_compare.gif`, `r2_metric.json`),
  `work/3d-pilot/fan_fit3.py`, `fan_fit.json`, `fan_plate_s8.png`.

### Fan follow-up: image and video models on the same fan (2026-12-08)

Asked in the article review. Same input (the 1996 fan pasted on the clean plate, in the redraw's room), scored
against the 1996 upscale with the gate's crawl metric. Details, method and pictures: `work/fan-models/README.md`
(`out/compare.gif`, `out/compare_strip.jpg`, `out/compare_hub_zoom.jpg`, `out/metrics.json`).

| Route | Crawl (gate 1.5) | Wall change | Blade IoU vs fitted rotation |
| --- | ---: | ---: | ---: |
| 3D render | **0.76** | **0.0** | 0.75 (self) |
| Qwen-Image-Edit 2511, per frame | 3.82 | 13.3 | 0.15 |
| Qwen, chained + anchored (sprite route) | 4.95 | 19.0 | 0.14 |
| Wan 2.1 VACE, depth control | 2.40 | 4.7 | 0.13 |
| Wan 2.1 VACE, frames as control | 1.95 | 5.4 | 0.18 |

The image model paints one good-looking fan and repeats it (no rotation, a blade drawn up in front of the
housing in every frame); chaining is worse because optical flow cannot follow thin blades turning 12 degrees a
frame. VACE moves the blades but changes their count and shape every frame and swaps front/back at the hub; with
raw frames as control it falls back to the 1996 look. FLUX.2 klein was not run (its server was offline).
Conclusion unchanged: rigid rotating props go to 3D.

## Shippable rigid props (2026-11-27)

Follow-up to the user's review: build the rigid props for real and hand over a candidate override layer. Layer:
`work/3d-pilot/ship/` (`sprites/` in pack layout, `manifest-3d.json`, `MERGE.md`). Not merged into any pack.

### Room 44 ceiling fan, final

![44FAN in the room, animated: 1996 upscaled | r1 as shipped | 3D](../work/3d-pilot/44FAN_compare.gif)

*Left to right: the 1996 frames upscaled, r1 (ESRGAN of the 1996 frames, wallpaper inside the box), the 3D fan.
Shown in the room at the object's box, 10 fps, all 10 frames.*

- **Look pass.** The housing was re-modelled to the 1996 proportions (flared cup, neck, body, disc and finial,
  37 px tall at 1x; the first pilot's was a tall gourd), the blades widened to the 1996 paddles, motion blur over a
  full frame. Colour comes from the redraw itself: the redraw's own painted fan (redraw minus clean plate) is split
  into brass and wood by brightness and saturation, and each material of the render gets a per-channel gain to that
  colour, keeping the render's shading. A first attempt with mean-and-contrast transfer turned the wood purple;
  gain alone is stable. Then a 0.7 px blur to the plate's sharpness (high-pass energy 12.1 vs the plate's 12.8)
  and composite over the plate (`fan/lookmatch.py`).
- **Still different from 1996:** the blades are solid where 1996's are blurred and translucent, and the housing is
  smoother than the redraw's painted one. Judge by eye in the GIF.
- **Gates:** warp-error ratio **0.76** against the r1 floor with the 1996 flow (gate 1.5), 0.24 with its own flow.
- **Engine:** clone of r1 with only `scene_044/room_001` replaced, frozen `scummvm-phase5-smooth`, post-load jump to
  scene 44, `dumpframes` 24 frames: the fan turns through its frames, no seam at the box edge, the old wallpaper is
  gone (`work/3d-pilot/fan/engine_check.png`, `engine_r1_vs_3d.gif`). The smoke marker renders for both packs.
  The clone was deleted afterwards; r1 was not touched.

### Other candidates

Every animated room object in the 80 scenes was listed from the room metadata (592 animated objects matching
always-running or mechanical names, `work/3d-pilot/candidates_raw.txt`); the rigid or hinged ones were viewed in
the room against r1 (`candidates.png`, `cand_context.png`).

| Object | Room | Frames | r1 today | Visible in play | Verdict |
| --- | --- | ---: | --- | --- | --- |
| `44FAN` ceiling fan | 44 | 10 | 1996 upscale, old wallpaper in the box | always running | **done** |
| `50PUMP` player-piano pedals | 50 (and 61) | 31 | 1996 upscale: bright old pedals and floor patch over the dark redraw | when the piano plays (a story moment; no verb of its own) | **done for 50**; 61 has a different redraw, left as r1 |
| `53LEVER1` wall lever, opium den | 53 | 10 | 1996 upscale, dark box | when used | **blocked**: the redraw paints a wall lamp where the lever's slot is, so the background needs fixing first |
| `02DOOR` / `67DOOR` 221B door | 2, 67 | 5 | 1996 upscale | when someone enters | not needed: the "second door" seen while it swings is in the 1996 original too (its background has the door painted shut) |
| `24MOBILE` hanging mobile | 24 | 34 | re-based on the redraw, clean | always running | not needed |
| `35DIAL` gauge | 35 | 8 | re-based, clean | always running, 16x14 px | not needed |
| `29CAB1`, `69TRAIN`, fire, water, people | | | | | not rigid; out of scope |

Clue objects (story guide) were left alone; the hookah stays frozen.

### Room 50 player-piano pedals

![50PUMP in the room, animated: 1996 upscaled | r1 as shipped | 3D](../work/3d-pilot/50PUMP_compare.gif)

*Left to right as above, all 31 frames at 10 fps; the front pedal is pressed in frames 9-11, 13-14 and 17-18.*

- **Timing from 1996:** only three states occur: rest; half press (frames 9, 11, 18, tip down 1 px at 1x); full
  press (10, 13, 14, 17, 3 px). Only the front pedal moves.
- **Model:** the front pedal is a board hinged at the piano (x ≈ 1200 in the 2x picture). The redraw's own painted
  front pedal is cut out by its outline, rotated about the hinge so its tip drops 3.6° (half) or 10.1° (full),
  scaled from the 1996 drop by board length, and laid over the redraw with the gap it leaves inpainted. At rest the
  frame equals the redraw exactly, so there is no seam and no 1996 floor patch. This is a planar version of the
  same idea (one rigid part, one hinge, pose from 1996, texture from the redraw); no Blender needed
  (`pump/build.py`).
- **Placement:** room 50 is warped (`geometry.json`); the box is cut at the warped anchor (591.3, 380.1 native;
  local scale 0.999 x 1.022) and resized to the native 130x106.
- **Gates:** warp-error ratio **0.84** with the 1996 flow, 0.22 with its own flow (the floor is small because the
  object is mostly still).
- **Engine:** room 50 loads clean with the layer (post-load jump, `dumpframes` 60). The pedals only animate when a
  piano roll plays, which a scene jump does not reach, so the animation itself was checked offline at the warped
  box, not in the engine.

### Packaging

`work/3d-pilot/ship/MERGE.md` has the exact steps: build the pack as usual, confirm scenes 44 and 50 still use the
r1 backgrounds (both objects carry background pixels in their boxes), copy `ship/sprites/` over the pack, run
`python -m remaster.sidecars`, the smoke test on scenes 44 and 50, and the fan `dumpframes` check. The sidecar
validator passes on the test clone. Each object has a `frames.json` with the defaults (`alpha: native` keeps the
1996 box mask, which is the full box for both).

Routine scripting was not delegated to OpenCode this time: each script was under 60 lines and shaped by what the
previous image showed, so writing a task file would have cost more than the script.

### Inventory of r1's upscaled object sprites (2026-11-27)

`work/3d-pilot/batch/inventory.py` lists every r1 room-sprite folder whose frames are byte-identical to
`enhanced/room-remaster-20261031` (a pure upscale): **801 folders**. By name, description and a contact sheet
(1996 in its room | r1 in the redraw | the redraw alone at the warped box; `batch/sheet_*.png`), 125 are inanimate
objects; the rest are figures, sound/timer placeholders, and close-up screens (scenes 71, 91-98). For each object,
`batch/classify.py` measures how far the 1996 frames differ from the 1996 background under them (`d96`, 0-255) and
how visible r1's box is on the redraw. That splits the objects by route:

| Class | Route | Examples (scene:room) |
| --- | --- | --- |
| Background-restore or small-change sprites (d96 ≤ 5) | cut the redraw at the warped box; keep only the 1996 pixels that change | `21WALL`, `Stit49a4`, `01FRONT`, leaks in 35: **batch 1, done** |
| Rigid animated objects that the redraw does not paint | Blender rigid model or planar re-projection, motion fitted to 1996 | `18BOAT` family (68:28-29 always on screen, 18:21-23) and `40DCLOSB`: **batch 2, done** |
| State objects (open or closed) whose closed state the redraw paints | hinge on the redraw's own part, or a graded restore cut | `16STVOPN` stove (clue), `15WARD` wardrobe (clue), `25COALO/M`, `11SAFCL/OP`, `Bust2`, kiosk shutter 1:27, `02RTOPEN`: **batch 3, done**; `23BALLSH` waits for a ball-free plate (LMY-134) |
| Small pickups the redraw leaves out | graded restore cut where the 1996 box carries old background; otherwise keep r1 until a look pass | `03WDDOOR`, `16NOTES4`, `24WORDRO`, `02RTOPN2`, `08BDOWN`, `Bank Notes`: **batch 4, done**; `Lantern`, `Match Box`, ...: r1 |
| Not for this route | see "What 3D can't do" below | flames, fish, signs, figure poses |

### Batch 1: background-restore and small-change sprites

![Batch 1 in the room, animated: before (r1) and after, alternating](../work/3d-pilot/batch/batch1_before_after.gif)

*Animated, 1.2 s per state: each tile alternates r1 as shipped (orange label) and the layer (white label), frame 0,
in the room at the object's box.*

Many hidden room sprites in 1996 repaint the background under them (to restore it after a story change) or change
it only a little (steam, a shard). r1 shows them as ESRGAN boxes of 1996 art over the redraw, for example the dark
square on room 21's wall and the old reversed shop lettering in room 49's window. Each frame is now the redraw cut
at the object's warped box (`batch/build_restore.py`), resized to the frame's 2x size, plus the 1996 pixels that
differ from the 1996 background by more than a threshold (24 by default, 70 for the vial shards, whose dark ground
otherwise left a halo), feathered by 1.5 px. For the faint steam of the three leaks in room 35, the signed 1996
change is added to the redraw instead, so the puff stays visible over the new pipes.

| Object | Room | Frames | Patch r1 → layer | Warp-error ratio, 1996 flow / own flow |
| --- | --- | ---: | --- | --- |
| `Stit49a4` window, Rumsey's | 49 | 1 | 30.4 → 1.3 | static |
| `03BEDPAP` papers on the bed | 3 | 1 | 11.9 → 2.2 | static |
| `01FRONT` kiosk front | 1 | 1 | 11.1 → 1.2 | static |
| `48VILSMH` smashed vial (shards kept) | 48 | 1 | 8.5 → 1.8 | static |
| `21WALL` wall | 21 | 1 | 7.4 → 0.3 | static |
| `35LEAK05` / `02` / `03` steam leaks | 35 | 4 each | 3.3 / 1.9 / 2.6 → 0.5 / 0.1 / 0.5 | 2.49 / 0.78; 1.24 / 0.63; 1.44 / 0.87 |
| `13LEAVE` wall | 13 | 1 | 2.4 → 0.3 | static |
| `caution2` sign | 4 | 5 | 1.2 → 0.4 | 0.60 / 0.55 |
| `02CHR1`, `02SLIPPR`, `02ARM4H`, `02DSKCNR` | 2 | 1 each | ≤ 0.9 → 0.0 | static |

*Patch: mean absolute difference to the redraw (0-255) over the box plus 40 px, object composited at its warped
box. The pure restore sprites keep 0.3-1.3 in warped rooms from resampling the cut at a fractional box.*

- **Gates.** Static frames: the patch measure above. Animated frames: `objcompare.py`. The leaks pass with their own
  flow (no flicker; 0.63-0.87) but not with the 1996 flow (1.24-2.49): the 1996 frames are a dark, almost flat
  patch, so their flow is noise, and warping the detailed redraw texture with it costs more than warping r1's flat
  patch. As for re-posed assets, own flow is the meaningful gate here; by eye there is no flicker.
- **In-game check.** A partial APFS clone of r1 (only scenes 1, 2, 3, 4, 7, 13, 21, 35, 48, 49 and the shared
  sprite folders, because the disk was under its 15 GB floor) with and without the layer; sidecar validator passed;
  frozen `scummvm-phase5-smooth`, post-load jump, `waitidle` and a dump per scene. All 10 scenes passed in both.
  The dumps are pixel-identical except in room 4, where the caution sign is drawn at load and now has no old patch
  beside the lettering (`batch/b1_engine4.png`). The other 13 sprites are hidden until a story trigger, which a
  scene jump does not reach, so they were checked offline at their warped boxes. The clone was deleted afterwards.
- **Dropped from the batch.** `07PAPR02` (room 7, torn wallpaper, 3 frames): the 1996 frames animate a sheet of
  paper that the redraw paints differently. The mix fails the own-flow gate (1.30) and loses the motion. It needs
  its own redraw, not this route.
- **Writing.** Room 49's 1996 sprite repaints the reversed window lettering ("Rumsey") that the redraw left out.
  The layer now matches the redraw, so the shop name is gone from the window in both states. This is for the
  typeset-signs step (LMY-44), not for this layer.

### Batch 2: rigid animated objects

![Room 68 boat, animated: 1996 upscaled | r1 as shipped | rigid re-projection](../work/3d-pilot/68_18BOAT_compare.gif)

*Room 68's boat hull, all 20 frames at 10 fps; left to right the 1996 upscale, r1, the layer. Room 18 uses the same
art.*

![Room 40 cabinet door, animated: 1996 upscaled | r1 as shipped | hinged panel](../work/3d-pilot/40DCLOSB_compare.gif)

*Room 40's cabinet door swinging shut, all 18 frames.*

| Object | Rooms | Frames | Route | Warp-error ratio, 1996 flow / own flow |
| --- | --- | ---: | --- | --- |
| `18BOAT` hull | 68 (on screen whenever room 68 is), 18 | 20 | rigid planar | 0.52 / 0.38 |
| `18BSEAT` seat layer | 68, 18 | 20 | rigid planar | 0.51 / 0.34 |
| `18BBOW` bow layer | 18 | 20 | rigid planar | 0.66 / 0.51 |
| `40DCLOSB` cabinet door | 40 (on screen at load) | 18 | hinged panel | 0.98 / 0.67 |

- **Boat (rigid planar, `work/3d-pilot/boat/build.py`).** The 1996 boat is a pre-rendered 3D boat rocking by
  about 1° with sub-pixel shifts, and r1 upscales each frame on its own, so the planks crawl. One texture (r1's
  frame 10, the middle of the loop) is moved by the affine motion fitted to each 1996 frame. The fit uses ECC on a
  blurred mix of silhouette and grey, so the dither does not drive it. The texture's 2 px ESRGAN edge halo is
  dropped and its inside colours extended, so each frame's 1996 mask is filled from the boat itself. The alpha
  stays 1996's.
  - Fit residual against r1's own frames: 2.6-3.8 (0-255).
  - First attempts went wrong: fitting on raw grey with frame 0 as reference drifted to a 7% scale, and the warp
    was applied in the wrong direction. Both gave a doubled rim that the gate missed (1996-flow ratio 1.9) but the
    engine dump showed.
- **Look of the boat.** The room 68 and 18 redraws are as bright as the 1996 rooms around the boat: the
  per-channel gain from the nearby wall and water is 0.99-1.00, so the boat keeps r1's colour. Two restyle edits
  of the boat in its room (`flux2-klein-4b`, seed 7) were tried and not used:
  - keep 0.6: plausible weathered planks, but the edit reshapes the bow and adds a mooring rope, which gives
    double outlines under the 1996 mask;
  - keep 0.8: the shape holds, but it adds only faint grain.

  A real look pass needs a boat model (Blender, as for the fan) or a restyle constrained to the outline.
- **Cabinet door (hinged panel, `batch/build_quad.py`).** The sprite is the door itself: its alpha is the
  door's quad, narrowing from 96 to 28 px as it swings shut about the table leg. One texture (r1 frame 0, the most
  open view) is warped by the homography between frame 0's quad and each frame's quad, taken from the corners of
  the 1996 alpha. The last three frames (under 6 px wide) stay r1.
- **In-game check.** A partial APFS clone of r1 (scenes 18, 40 and 68 plus the shared sprite folders), with and
  without the layer, ran `waitidle`, `objects` and `dumpframes` 30. All runs passed and the sidecar validator
  passed. The clone was deleted afterwards.
  - Room 68: the boat rocks with the 1996 timing and stays solid (`batch/b2_engine68.gif`, r1 left, layer right).
    Other differences between the two runs are the water animation's phase, which shifts between runs.
  - Room 40: the door shows at load in its almost-closed frame, with no edge halo.
  - Room 18: the boat is hidden until the story brings it, so it was checked offline.
- **Gate measure.** `objcompare.py` now places each frame at its own offset and measures over the union of the frame
  boxes in the room, so objects whose frames change size (the boat, the door) can be measured. For same-size
  frames the result barely moves: room 4's sign went from 0.60 to 0.62.
- **Not taken into this batch.**
  - `57LAMP1A` and `57DOOR2A` (the bomb in the prologue): fire and explosion, not rigid.
  - `23BALLSH` (the cue shot in room 23): the redraw paints the balls at rest on the table, so moving balls would
    double them. It needs the balls out of the plate first (batch 3 below, LMY-134).

### Batch 3: state objects (open and closed)

![Batch 3 in the room, animated: before (r1) and after, alternating](../work/3d-pilot/batch3_before_after.gif)

*Animated, as for batch 1: each tile alternates r1 as shipped and the layer, in the room at the object's box.*

These are the hidden sprites that show an object in its other story state: the stove opened, the wardrobe opened,
the painting swung off the safe. The redraw paints the object in its first state, so r1 shows the 1996 upscale in a
box over a differently drawn object. Each one got the simplest route that reads right next to the redraw.

| Object | Room | Route | Patch r1 → layer |
| --- | --- | --- | --- |
| `16STVOPN` stove, open (clue: the formula paper is inside) | 16 | hinge on the redraw's own door (`batch/build_stove.py`) | 5.0 → 0.7 |
| `16Paper`, the paper in the open stove | 16 | 1996 paper over the new open stove, raised 4 px | (shown with the stove) |
| `11SAFCL` / `11SAFOP` safe behind the painting | 11 | hinge on the redraw's own painting (`batch/build_safe.py`) | 26.9 / 28.7 → 17.6 / 18.9 |
| `Bust2`, the bust moved | 11 | r1's redrawn `Bust1` moved (`batch/build_bust.py`) | 9.8 → 10.3 |
| `15WARD` wardrobe, open (clue) | 15 | restore cut, graded (`15:27@g`) | 14.3 → 7.4 |
| `Closed`, kiosk shutter | 1 | every 1996 pixel, graded (`1:27@-1g`) | 33.0 → 33.0 |
| `25COALO`, `25COALM` coal box | 25 | restore cut, graded | 2.8 → 1.7 |
| `02RTOPEN` roll-top, open | 2 | restore cut, graded | 3.7 → 3.1 |

*Patch as in batch 1. For a state sprite the change from the redraw is the point (an open door must differ), so
the number only tracks seams and old-art boxes; the judgement is by eye.*

- **Stove.** The 1996 open stove is a dark hole over an older stove design. The layer opens the redraw's own grille
  door on its left hinge: the door leaf, mirrored (its back) and in shade, is warped to a narrow quad left of the
  hinge, and the opening is a dark, cold firebox (the story says the stove is cold). The paper sprite (`16Paper`)
  was an opaque 1996 box. It is now the new open stove plus the 1996 paper pixels, raised 4 px into the redraw's
  smaller opening, so the clue is in place and readable.
- **Safe.** The redraw's painting is larger and in a different place from the 1996 one. The layer removes it,
  refills the wall from the redraw's own wallpaper (it repeats every 21 px across; each hidden pixel copies the
  clean strip right of the painting, with a smoothed per-row gain), puts the 1996 safe face back, and warps the
  redraw's painting to the 1996 open quad (hinged on the right, in shade).
- **Bust.** `Bust1` and `Bust2` are one silver bust in 1996 that moves 29 px left. r1 redrew `Bust1` as a cream bust,
  and the redraw also paints that bust into the plate. The layer's `Bust2` is r1's `Bust1` sprite moved by the warped
  shift, with its own alpha, so the moved bust is the same bust. The plate's painted copy still stays at the old
  place while `Bust2` is up, as in r1: two busts. That needs the bust out of the plate (LMY-134).
- **Graded restore (`@g`).** `build_restore.py` can now grade the kept 1996 pixels to the redraw: a per-channel
  mean/std transfer measured on a 12 px ring around the box (1996 background → redraw), applied by saturation. So
  the wardrobe's mahogany door becomes the redraw's oak while the grey suit keeps its 1996 greys. `T=-1` keeps every
  1996 pixel (the kiosk shutter, whose planks match the 1996 kiosk too closely for a threshold).
- **Not taken.** `23BALLSH`: the plate paints three balls at rest, and the 1996 shot draws them moving, so they are
  doubled in r1 and in any sprite-only fix. With a ball-free plate it is a plain restore sprite
  (`build_restore.py 23:27@40` builds it). Recorded in LMY-134.
- **Update, it19 (LMY-134):** pack `it19` has the ball-free plate (room 23) and no painted bust (room 11), so
  `23BALLSH` and `Bust2` can ship on it. Build the shot with
  `SHCRT_BASE_PACK=generated/playable-overrides-2x-sprites-it19 python work/3d-pilot/batch/build_restore.py 23:27@40`
  and merge it on it19 only (on r1 it would still double the painted balls). Not yet seen in the engine; see
  `docs/bakeoff-results.md`, iteration 16.
- **In-game check.** A partial APFS clone of r1 (scenes 1, 2, 11, 15, 16, 25 and the shared sprite folders), with
  and without the layer. All 12 runs passed, and the sidecar validator passed. Only room 1's shutter shows at load
  (`batch/b3_engine1.png`: warmer planks, no box). The other dumps are pixel-identical, because the other sprites
  wait for a story trigger, so they were checked offline at their warped boxes. The clone was deleted afterwards.

### Batch 4: item and state sprites with old background in the box

![Batch 4 in the room, animated: before (r1) and after, alternating](../work/3d-pilot/batch4_before_after.gif)

The remaining single-frame sprites were ranked by how much of each 1996 frame is just the 1996 background (within
24 levels). Where that share is high, r1's box shows old background around the item, and the graded restore cut
(`build_restore.py sc:ri@g`) replaces it with the redraw.

| Object | Room | Old background in the 1996 frame | Patch r1 → layer |
| --- | --- | ---: | --- |
| `03WDDOOR` wardrobe door | 3 | 87% | 5.6 → 2.3 |
| `16NOTES4` notes on the table | 16 | 81% | 21.0 → 7.4 |
| `24WORDRO` wardrobe | 24 | 78% | 4.9 → 3.1 |
| `02RTOPN2` roll-top | 2 | 75% | 2.7 → 1.8 |
| `08BDOWN` board down | 8 | 74% | 5.2 → 2.7 |
| `Bank Notes` | 61 | 30% | 2.5 → 2.1 |

- **Kept as r1.**
  - `02GUN`, `18Gun`, `spring`: no visible change (patch under 0.6 either way).
  - `51safee`: its 1996 frame differs from the 1996 floor across the whole box, so the cut keeps the old box.
  - The other pickups (`Lantern`, `Match Box`, `05BOOK`, ...): the 1996 frame is the item alone, with no
    background to replace. They wait for a look pass that restyles the item itself.
  - Banners, figure sprites and the piano front: see the list below.
- **In-game check.** A partial clone (scenes 2, 3, 8, 16, 24, 61) with and without the layer: all 12 runs passed,
  and the sidecar validator passed. The dumps at load are pixel-identical, because all six sprites wait for a story
  trigger, so they were checked offline. The clone was deleted afterwards.

### Inventory items (`item01_vgs`..`item84_vgs`): pilot of six, 3D loses (2026-11-27)

**Verdict for 3D: it loses. No batches, nothing added to the layer.** An image-to-image redraw, tried next on the
same six, wins: see "Inventory items: image-to-image redraw" below.

Where items are seen: in the engine code the override is drawn only in the inventory widget (70x70 cells, so the
`@2x` sprite is shown 1:1 in the 1280x960 frame). There is no separate close-up of an item, and the item carried on the
cursor is the native 1996 frame. The 3x sheet below stands in for a large display.

Pilot: key (74), bottle (57), revolver (29), casket (15), chocolate bar with lettering (47), lantern (10). Papers,
cards and photographs are flat and were not tried. Pipeline: r1 sprite on white → Hunyuan3D-2.1 shape (PC GPU) → view
pose fitted to the silhouette (the generator returns a canonical pose) → r1 colours projected onto the vertices →
orthographic Blender CPU render with a gentle form shade, back down to the sprite's own canvas.

![Six inventory items at the size the game shows them: 1996, r1 upscale, 3D](../work/3d-pilot/items/pilot_1x.png)

*Game size. Columns: 1996 (doubled), r1 upscale, 3D.*

![The same six items enlarged three times](../work/3d-pilot/items/pilot_3x.png)

*3x.*

| Item | Silhouette IoU, 3D vs r1 | What the 3D render shows |
| --- | --- | --- |
| 74 key | 0.85 | closest to r1; ward and bow slightly softer, pale spots along the shaft |
| 57 bottle | 0.78 | grey smears at both shoulders |
| 29 revolver | 0.37 | mesh broken: grip gone, 41% of r1's area |
| 15 casket | 0.80 | shape misfits the painted perspective; grey striped wedge under it |
| 47 chocolate bar | 0.76 | lettering readable, but the same striped wedge; end of the bar wrong |
| 10 lantern | 0.85 | ragged rim on the lamp glass and cap; needed a third seed (two gave a flat card) |

- **No case where 3D is better.** The only colour source is the one view the game shows, so a good render is at best
  r1's pixels on a mesh outline. Where the outline disagrees with the painting, there is nothing to put there.
- Clipping the render to r1's alpha would hide the wedges and give back r1.
- Hunyuan shape also failed outright on thin or boxy inputs: a flat card for the lantern (seeds 7, 11), a partial
  revolver. Its input must be flattened onto white; transparent pixels otherwise arrive black.
- Seen on the way, not a 3D matter: r1's item upscales have light specks along the silhouette on the dark inventory
  background (revolver, casket, chocolate bar); the 1996 frames do not.

Files (untracked): `work/3d-pilot/items/` (`prep.py`, `pc/`, `compare.py`, `judge.py`, renders, candidate sprites in
`out/`). Meshes stay on the PC under `E:\shcrt-3d\out\comfy\items`.

### Inventory items: image-to-image redraw wins (2026-11-27)

**Candidates for 45 of the 84 icons in `work/3d-pilot/ship-items/`; awaiting the user's approval, in no pack.**

Route (`work/3d-pilot/items/redraw.py`): the r1 icon on the inventory's dark brown at 512x512 → FLUX.2 klein 4B on the
image server, reference edit with the `props` prompt plus a per-item material note (about 5 s each) → broad Lab colour
taken back from r1 → r1's silhouette, anti-aliased, back on the sprite's own canvas.

![Six pilot items, 3x: 1996, r1, free edit, img2img keeping 0.6](../work/3d-pilot/items/redraw/redraw_3x.png)

*The six pilot items at 3x: 1996, r1, reference edit, img2img keeping 0.6 of the input.*

![All 48 redrawn items at game size, r1 on the left of each pair](../work/3d-pilot/items/redraw/batch_1x.png)

*Game size, in pairs: r1 left, redraw right.*

- **Wins at game size** on the solid objects: real materials (the pistols, camera, apple, bread, sacks, jar, hat,
  iron spike), and r1's light edge specks are gone. Some icons look about the same as r1; none of the 45 was judged worse.
- **Colour has to be locked.** Without it the lantern came out blue, the key pale and the casket white.
- **Reference edit over img2img 0.6:** img2img reshaped the key's bow.
- **It invents writing and patterns.** A made-up name on the feed sack, lettering on the peppermint tin and stripes on
  the candy sack were redone with a plainer note. The bank bundle (76) still has small made-up figures, unreadable at
  game size, and the marmalade jar (46) a redrawn label pattern.
- **Lettering is not improved.** The chocolate wrapper reads garbled in 1996, r1 and the redraw; img2img wrote
  "Choccelate". Real lettering is a typeset job (LMY-44).
- **Kept as r1 (39):** the chocolate bar (47, lettering), toothpick and pencil (59, 64: stair-stepped at this
  thinness), and 36 flat or written items and pictures, not tried (papers, cards, photographs, drawings, money, clock face).
- Judged on composited sheets, not in the running game. The batch was one command, so it was run directly rather than
  as a delegate task.

### What 3D can't do (running list)

| Objects | Why |
| --- | --- |
| `05CNDL1-4` candle flames (room 5), `39FIRE3`, `20CAN2` bin fire, `57LAMP1A` and `57DOOR2A` (the bomb) | fire is not rigid; video or keep r1 |
| `55FISH` (aquarium fish), `Birds`, `Cage` krait, `Bhouse` mongoose | animals: the video route |
| `01BAN2-5`, `01NOBAN` headline banners, room 49's window lettering | writing: the typeset step (LMY-44) |
| `02HREADT`, `07CARPW`, `08CLOCKW/H`, `26NOOPEN`, `54TOOLH`, `Cksafe`, `10CDOOR` | a figure is part of the sprite: the video route |
| `07PAPR02` torn wallpaper | paper animation that the redraw paints differently; needs a redraw (above) |
| `Pebble`, `Formula` (room 1) | 1996 placeholder labels, not art |
| `50ROLLIN`, `50NOROLL`, `50PIANO` (rooms 50, 61) | the piano front is redrawn differently; with room 61's pedals (LMY-132) |
| `53LEVER1` | blocked by the redraw's lamp (LMY-132) |
| `23BALLSH` cue shot (room 23) | the plate paints the balls at rest; needs a ball-free plate (LMY-134) |
| `item01_vgs`..`item84_vgs` inventory items | one painted view to colour from; image-to-3D adds mesh errors and no detail; the image-to-image redraw is the route (above) |

## Pilot 2: Holmes walking away (`SVGAWALK` 0-11)

![Walk-away loop, animated: r1, Seedance, 3D inflated, 3D Hunyuan, 3D Hunyuan with coat damping](../work/3d-pilot/walk/compare.gif)

*Animated. Columns: the 1996 upscale as in r1; Seedance (video); 3D inflated silhouette; 3D Hunyuan mesh; 3D
Hunyuan with coat damping.*

![Three frames side by side, same columns](../work/3d-pilot/walk/compare_strip.png)

*Three frames of the loop, same columns, for a still comparison.*

Pipeline, each step a script under `work/3d-pilot/walk/`:

1. **A-pose reference (server, 1 image, 11 s).** Image-to-3D fuses legs that touch, and a fused mesh cannot be
   rigged, so `backref.png` (the fal back view) was edited to stand feet apart, arms off the coat
   (`apose_s7.png`). Matte by grabcut as in `cut.py`, floor shadow removed (`prep.py`).
2. **Mesh (PC GPU, 74 s, 8.5 GB peak).** Hunyuan3D-2.1 shape through ComfyUI 0.46's native nodes
   (`pc/hy_workflow.json`: 30 steps, cfg 5, seed 7, octree 384, surface net), from a copy of the video pilot's
   ComfyUI portable at `E:\shcrt-3d\comfy` (GPU slot agreed with that session). 250k vertices, decimated to
   92k triangles. It built a sensible back and an invented front, and fused a floor slab from the reference's floor
   shadow to the feet (cut below 1.5 cm in `rig.py`; before the cut it pulled the camera fit to a 27° pitch).
   Baseline without any 3D model: the A-pose silhouette inflated to a 2.5D
   shell (`inflate.py`, 23k vertices), to prove the rest of the chain and to measure what the model adds.
3. **Rig (PC CPU, Blender, 30 s; `pc/rig.py`).** Upright and scale normalised; a 13-bone skeleton placed from
   body proportions and leg/hand vertex clusters; Blender heat-diffusion weights, nearest-bone fallback.
4. **Colour.** The reference projected orthographically onto the rest mesh as vertex colours (`colors.py`). Only
   the back is ever seen in this loop.
5. **Fit to 1996 (Mac CPU, 40 s; `fit.py`).** Linear blend skinning in numpy; orthographic camera from behind
   (pitch, scale, offset) fitted on the rest pose; shared arm/leg abduction; then per-frame hip, knee, ankle, arm
   swing, sway and sideways shift by coordinate descent on 0.5 x full-silhouette IoU + 0.5 x leg-silhouette IoU.
   The angles are then replaced by a 2-harmonic Fourier fit over the 12-frame loop: no pose jitter and a closed
   loop.
6. **Render (PC CPU, Blender Cycles, ~1 s a frame; `pc/render.py`).** The posed vertex arrays from step 5 go
   straight into the mesh, so the fit and the render deform identically. 142x370 RGBA, the 1996 canvas.

Results (`evaluate.py`; leg IoU as in `work/fal-pilot/cut.py`; warp error against the r1 frames' floor of 2.85):

| Loop | Leg-silhouette IoU (bar 0.86) | Warp-error ratio, 1996 flow | Warp-error ratio, own flow | Timing |
| --- | ---: | ---: | ---: | --- |
| 1996 upscale (r1) | 1.00 | 1.00 | 1.00 | 1.20 s, 12 frames |
| Seedance 2.5 (fal pilot) | 0.85 | 2.21 | 0.92 | 1.21 s |
| 3D, inflated silhouette | 0.84 | 2.03 | 0.32 | 1.20 s by construction |
| 3D, Hunyuan3D-2.1 mesh | 0.85 | 2.18 | 0.40 | 1.20 s by construction |
| 3D, Hunyuan3D-2.1 + coat damping | 0.84 | 2.01 | 0.37 | 1.20 s by construction |

Coat damping: above the hem the thighs drive the coat at 35% and the shins not at all, the rest follows the
pelvis. Without it, linear blend skinning tears the coat open between the legs mid-stride (frame 4); with it the
tear is gone but the hem balloons slightly. Leg IoU is still just under the 0.86 bar set by Seedance; the residual
is shape, not pose: the A-pose edit flared the coat, so the 3D coat is shorter and wider at the hem than 1996's,
and the hands are hidden in the cape. By eye: one identity in all 12 frames, faces away, no texture crawl, legs
move as in 1996; but it reads as clean CG, the cape is boxier than 1996's, and the hem shape is wrong.

Reading the warp-error columns: the gate's definition warps with the **1996** flow, so it also charges any
difference in pose geometry, not only texture flicker. A re-posed asset whose legs move a few pixels differently
from 1996 scores above 1 even if it is perfectly stable. The own-flow column isolates flicker; for 3D it is below
the 1996 floor because the 1996 art itself has dither crawl. For re-posed assets, gate on leg IoU for pose and
own-flow warp error for flicker.

Animations: `work/3d-pilot/walk/compare.gif` (columns: r1, Seedance, 3D inflated, 3D Hunyuan, 3D Hunyuan + coat damping), `compare_strip.png`, `hy_coat_strip12.png`; fan: `work/3d-pilot/fan/r2_compare.gif`.

## Cost per asset and reproducibility

| Step | Fan | Walk loop |
| --- | --- | --- |
| Server images | 1 (plate) | 1 (A-pose) |
| GPU (PC) | none | 74 s, 8.5 GB (shape); paint not run (21 GB) |
| CPU | fit 8 s, render 5 s | rig 30 s, fit 40-90 s (Mac), render ~12 s (1 s a frame) |
| Design time | ~1 h script once; the next rigid prop is parameters | rig/fit/render scripts reusable for every hero direction |

Every step is seeded or deterministic: the two server images and the mesh have fixed seeds, the fits have no
randomness, and the renders are scripted with fixed samples. Bit-for-bit repeatability was not checked (Cycles'
denoiser can differ across hardware), but the outputs are defined by inputs plus scripts, which the
image-to-image and video routes cannot offer. The scripts are in `work/3d-pilot/` (untracked, next to their
game-derived inputs): `fan_fit3.py`, `fan/fan_blender.py`, `fan/comp.py`, `fan/metric.py`, `walk/prep.py`,
`walk/inflate.py`, `walk/colors.py`, `walk/fit.py` (`--coat` for coat damping), `walk/evaluate.py`,
`walk/pc/{rig.py,render.py,hy_workflow.json,hy_client.py,hy_run.ps1}`. Move them into `tools/` before building on
them.

**Reuse is the economic point.** One rigged Holmes covers his 95 `SVGAWALK` frames and the three pose resources;
only the camera yaw and a pose fit per direction change, and identity cannot drift between directions.

## What does not work yet

- Loose cloth is skinned, not simulated: the cape and coat hem swing with the thighs instead of draping. At sprite
  size from behind this reads as acceptable; side views will need a cloth layer (Blender cloth on the coat,
  baked per loop) or corrective shapes.
- Only the side seen in the reference is textured. Every new direction needs its reference view (the cast sheet
  has front and side; back came from the fal edit) or a multi-view texturing step (Hunyuan paint needs 21 GB).
- The fit uses silhouettes only. Arm swing inside the cape outline is barely constrained.
- Look: the renders are clean CG; the painted 1996 look or the photoreal redraw look must come from the texture
  (restyle once in texture space) or from a keyframe restyle propagated with the renderer's exact motion vectors,
  never from a per-frame image-to-image pass.

## Recommendation

**Adopt after r1, for two classes, in this order.**

1. **Rigid animated room objects: yes, now-grade.** The fan pilot meets every bar (warp-error ratio 0.79 with
   the gate's own definition, seamless loop, the 1996 rotation fitted to the frame) for about an hour of scripting
   per object type, one server image for the clean plate and seconds of CPU. Candidates: `44FAN` first (it fixes
   the wallpaper-between-blades bug from iteration 3), then any rotating or hinged object that r1 freezes or cuts
   from 1996 art. Keep clue objects (story guide) recognisable and in place; the hookah is frozen and a clue, so
   leave it unless it is animated in game.
2. **Hero walk and pose sets: shelved (user review, 2026-11-27: worse than video generation).** Original text: The pilot proves the hard parts: facing
   and timing come from the 1996 frames, flicker is gone (own-flow ratio 0.37 vs 0.92 for the best video model and
   3-4x for redraws), identity cannot drift, and one rig serves all of a hero's 95 frames and directions. What it
   does not yet have is a release look. Needed, roughly in cost order: (a) a reference without coat flare
   (A-pose by a better edit, or front/back/side views from the cast sheet fed to Hunyuan's multi-view
   conditioning), (b) cloth simulation of the coat and cape baked per loop in Blender, (c) a texture from more than
   one view, (d) the photoreal look from the texture once, or from keyframe restyles propagated along the
   renderer's exact motion vectors. Estimate: 1-2 days of scripting per hero, then minutes per direction. Do
   Holmes first, then Watson (scarf pattern is a texture, so it cannot change between frames).
3. **Not worth it:** rooms (2D redraws pass, the camera never moves), water/smoke/fire, and one-off NPC
   animations (set-up per asset is too high for a few frames each). Recurring NPCs with many frames are a later
   maybe, once the hero pipeline is cheap.

**Gate change needed for any re-posed asset:** keep leg IoU (pose fidelity) and add warp error with the asset's
own flow (flicker). The current `temporal_warp_error` with 1996 flow mixes the two and fails every re-posed loop,
including Seedance's.

**Hardware:** everything here ran on the gaming PC (Hunyuan shape on the GPU, Blender on its CPU) and the Mac
(fits, metrics) plus two images on the image server. The Mac cannot run the image-to-3D models (CUDA kernels);
TRELLIS.2, SAM 3D Objects and Hunyuan paint need 21-32 GB cards. Downloads (user-approved 2026-11-26): Blender
4.5.9 portable (399 MB) and the Hunyuan3D-2.1 shape checkpoint (7.4 GB, Tencent licence: not for EU/UK/South
Korea) on the PC's E: drive.
