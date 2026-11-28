# Pack archive: what each pruned art pack was, and where its samples are

On 2026-11-22 free disk was ~8 GB, under the runner's 15 GB floor (`min_free_disk_gb`), blocking Phases 3
and 4 (Linear LMY-56). The repo held ~66 GB of generated packs (`generated/`, `enhanced/`, `mods/`). Most
were superseded intermediate packs. Each one is summarised below. A few representative files were kept as
APFS clones under `work/pack-archive/<tree>__<pack>/` (gitignored; local only), so the article can still
show what each method looked like and where it went wrong. `work/pack-archive/index.json` lists every
sample and its path in the original pack.

The samples are mostly the same views in every pack, so packs can be compared side by side:

- **Backgrounds:** golden scenes 4 (the sign on the police station, the writing test), 9 (the dark room),
  26 (the billiard-academy interior with the engine fixtures) and 36 (a scrolling street) where the pack
  has them. The Claude iteration packs add rooms that changed between iterations (6, 29, 44, 57, 92).
- **Sprites:** Holmes (`svgawalk_vgs`) and Watson (`watson_vgs`) walk frames 24-27 and the cast frame 88.
- **Scene 26 pilots:** room objects `room_001`..`003` and the exit cutscene `canim_000` (`26HEXIT`).
- Manifests, generation JSON and prompt files where they exist. These record the settings.

Sizes are `du -sh` on 2026-11-22. See [`pilot-lessons.md`](pilot-lessons.md) for the original index of
these trees and [`bakeoff-results.md`](bakeoff-results.md) for the iteration results.

## Kept in full, and why

| Tree | Size | Why it stays |
| --- | ---: | --- |
| `generated/playable-overrides-2x-remaster-it9` | 3.2G | The current playable pack (Phase 2 result, 65 of 80 rooms redrawn). |
| `enhanced/canimations-remaster-20261031` | 2.8G | Read by `assemble` (`[assemble] canim_upscaled`): figure pixels of every cAnim frame. |
| `enhanced/sprites-temporal` | 232M | `tools/build_remaster_pack.py --sprite-dir` default: the sprites every pack ships. |
| `enhanced/sprites` | 454M | The first ESRGAN pass over every shared sprite: the sprite baseline Phase 3 compares against. |
| `enhanced/room-remaster-20261031`, `palette-walk-remaster-20261031`, `shared-remaster-20261031` | 1.9G, 1.4G, 255M | The October ESRGAN baselines of room sprites, palette-qualified walks and shared sprites (the source of the contour trees). Kept as the Phase 3 sprite fallback. |
| `enhanced/esrgan-hires-backgrounds` | 134M | The ESRGAN 2x background set every October pack used. Small. |
| `generated/animation-redraws` | 1.5M | Opt-in input of the August assembler. Small. |
| `generated/character-redraws`, `z-image-turbo`, `sdxl-controlnet`, `upscale-benchmark-20261031-kGlUy5` | 35M, 1.9M, 1.1M, 36M | Small. Samples copied as well. |
| `enhanced/*-pilot-20261031`, `palette-watson26-*`, `shared-vgs-*` | under 30M each | The scene-26 pilots and VGS variants. Small, and their audits in `validation/` point at them. |
| `validation/` | 210M | Audits, smoke-test logs and figures (including `rosetattoo-blog-figures-20261031`). |
| `work/`, `extracted/`, `review/`, `models/` | | Live stage outputs, the extracted originals, the review queue, the ESRGAN weights. |

## Claude iterations it1-it8 (November 2026)

All of them were built the same way: FLUX.2 klein 9B L2 redraws on the image server, the Phase 1c QA
gates, `assemble` (warp back onto the 1996 layout, re-base room objects and cAnims), plus
`enhanced/sprites-temporal`. Each iteration is described in [`bakeoff-results.md`](bakeoff-results.md),
and `work/` still holds every redraw and QA record behind them. The pack is the only part that is
dropped. Packs from it5 on are ~3.2 GB because they carry 33,189 re-based cAnim frames. Spot checks on
2026-11-22 found no identical files between iterations, so each pack's blocks are its own.

| Pack | Date | Rooms redrawn | Method change / characteristic issue | Samples |
| --- | --- | ---: | --- | --- |
| `remaster-it1` | 11-16 | 14 | 9B `L2-fix` at 4 seeds. **Issue:** shipped `plate.png` with objects baked in, so walkers show twice in 57 and 60 and a ghost head appears in 9. 1996 static objects sit over the redraw. Scene 6 loses its fire damage. | bg 4, 6, 9, 26, 29, 44, 57, 92 |
| `remaster-it2` | 11-17 | 14 | Static-only plates; 726 room-object overrides cut from the redraw. **Issue:** the model adds people on its own (347 candidates). Animated ambience (lights, fan in 44) shows as 1996 rectangles. | same |
| `remaster-it3` | 11-18 | 22 | `L2-clean`: added people detected and painted out; animated objects re-based. **Issue:** patches where frames differ from the plate (35 pools, 74 lettering, 59 stove). | same |
| `remaster-it4` | 11-19 | 55 | Floor/objects gates made relative to the original; 4 more seeds. **Issue:** haze rooms (7, 8, 18, 53, 68) show native pixels over the redraw, so they go back to the baseline. | same |
| `remaster-it5` | 11-21 | 55 | cAnims re-based on the redraw (first pack with cAnim overrides). **Issue:** cAnim figures are still the October upscales, and the 221B door in `01WOUT` is old art over a new room. | same + `scene_044/canim_004` frames 0-1 |
| `remaster-it6` | 11-21 | 57 | `L2-repair` of near-miss rooms. **Issue:** restoring "missing" objects duplicated displaced ones (room 16's bottle); room 81 loses its red tint. | same |
| `remaster-it7` | 11-21 | 59 | Objects-gate calibration (partial matches). **Issue:** room 29's railing and bushes are still old art over the redraw; room 92's s41 redraw is rejected by eye (invented lamp). | same |
| `remaster-it8` | 11-21 | 65 | Room overrides moved under `sprites/` (they had never reached the game); room 81 tint; redrawn map. **Issue:** blurry rubble patch in 6, blurry smoke in 74; room 2 rejected by eye. Differs from it9 only in room 2, so it is not needed as a rollback. | same |

The Phase 2 session confirmed on 2026-11-22 that no current tool reads it1-it8. It9 is rebuilt from git +
`work/` with `tools/build_remaster_pack.py` (`work/assemble/backgrounds`, `enhanced/sprites-temporal`,
`generated/animation-redraws`, `work/map/it8-s47`), and so can any older pack. Only a docstring example in
`tools/playtest_ui_suite.py` names it5.

### Old play-test and capture evidence in `work/`

The Phase 2 session also listed these as old iteration evidence that no current tool reads. From each one,
the top-level contact sheets, findings and JSON (`sheet-*.jpg`, `*.md`, `*.json`) were kept under
`work/pack-archive/work__<dir>/`. From the per-room capture folders (`work/assemble/play*`), the rooms 4,
9, 35, 44, 57, 60 and 69 were kept, or the first six captures where those rooms are missing. Paths that
`bakeoff-results.md` cites for these folders (`work/playtest/it7/ingame-29-61.jpg`,
`canims-it5*/sheet-*.jpg`, `wardrobe-it4-vs-it5.jpg`, the `work/assemble/play*` captures) now live there.

| Folder | Size | What it was |
| --- | ---: | --- |
| `work/playtest/ui-it5`, `-r2`, `-r3`, `-r4` | ~0.75G each | UI play-test runs on it5 (exits, map, inventory, journal); findings stay in `work/playtest/ui-findings.md`. |
| `work/playtest/canims-it5`, `canims-it5-slot1`, `canims-it5-room45` | 0.5G, 0.6G, 16M | cAnim play-test on it4 vs it5 (38 distinct cAnims, every one clean on it5). |
| `work/playtest/it8-survey` | 154M | Room dump of it8; superseded by `it9-survey` (kept, LMY-20). |
| `work/playtest/it4-wardrobe`, `it5-wardrobe`, `it7`, `it9-noplayer-test` | ~9-11M each | Spot checks (wardrobe cAnim; rooms 29/61; it9 without the player sprite). |
| `work/assemble/play`, `play-it2`, `play-it3`, `play-it4b`, `play-it4c` | 258M, 286M, 288M, 32M, 9M | Room-start captures of each iteration's pack (iteration 1: doubled walkers in 57/60, ghost head in 9). |
| `work/assemble/smoke-it4`, `smoke-it4b`, `smoke-it6` | ~5M each | Scene-start smoke logs. |

Kept in `work/` (Phase 2 needs them): `work/assemble/backgrounds`, `work/map`, `work/engine`, `work/smoke`,
`work/playtest/survey`, `survey-slot1`, `it9-survey` and `it8-map`.

## Claude iterations it9-it12 and sprite candidates p3c1-p3c11 (pruned 2026-11-25)

Free disk was 11 GB, under the 15 GB floor, with the unattended run to the finish just started
(`orchestration.md`). The user approved deleting these packs and the old occlusion gate runs, and asked
for a short record of what each tried and where it fell short. Samples were cloned to
`work/pack-archive/generated__playable-overrides-2x-<pack>/` (local only, listed in `index.json`).

**Backgrounds.** All were built from git plus `work/` with `assemble` and `tools/build_remaster_pack.py`,
and any of them can be rebuilt the same way. it13 and it14 stay; so does it9-haze, which is small.

| Pack | Date | Aim | What was still wrong (fixed in) | Samples |
| --- | --- | --- | --- | --- |
| `remaster-it9` | 11-21 | Phase 2 closes: 65 of 80 redrawn; haze rooms (7, 8, 18, 53, 68) on their baseline. | Redraws were warped back to the 1996 layout, which squashed them. Haze rooms were still old art (it10). | bg 6, 8, 18 |
| `remaster-it10` | 11-22 | The engine warps the world onto redraws shipped in picture space (`geometry.json`); haze rooms take their redraws. | Every writing or clue object was pasted back as a 1996 box, leaving rectangles in 59 of 68 rooms. Room 8 was a warm, lit library instead of a dark ruin (it12). | bg 6, 8, 18; `scene_006/geometry.json` |
| `remaster-it11` | 11-22 | An interim build after the by-eye calls on rooms 6, 8 and 19. Not written up; superseded the next day. | As it10. | manifest |
| `remaster-it12` | 11-23 | No more pasted boxes (LMY-79); room notes keep 8 dark and 6 damaged, and 19 keeps its one candle. | Room objects kept their 1996 silhouettes, so actors were cut where the redraw shows floor (it13, LMY-89). | bg 6, 8, 19 |

Lesson from it12: describe objects, not the absence of light. Naming candles or lamps, even as "unlit",
makes FLUX.2 draw them lit. Lesson from it13 to it14: plates built with every story flag off paint in
objects that should come and go with the story.

**Sprite candidates.** Each was the background pack of its day plus Phase 3's sprite layers
(`phase3-sprites.md`). p3c12 and `sprites-it14` (the working pack) stay.

| Pack | Date | Aim | What was still wrong (fixed in) | Samples |
| --- | --- | --- | --- | --- |
| `sprites-p3c1` | 11-22 | First redrawn hero walks (190 frames, keyframes plus flow), own alpha, ungraded. | Heroes drew ungraded in every room; Watson had no scarf (p3c2, p3c3). | Holmes and Watson walk frames 24-27, cast frame 88 |
| `sprites-p3c2` | 11-22 | Moved onto it10; Watson's scarf. | No per-room colour grade (p3c3). | manifest |
| `sprites-p3c3` | 11-23 | Per-room `grade.json` in 75 rooms. | Grades were subtle. Room 18's 1996 dithered water band still showed over the redraw (p3c4). | manifest |
| `sprites-p3c4` | 11-23 | Frozen texture objects: room 18's water and foam taken from the redraw. | The water no longer animates. Props were still 1996 art (p3c5). | manifest |
| `sprites-p3c5` | 11-23 | Redrawn story-state props (LMY-67). | Watson's own animations were still old (p3c6). | manifest |
| `sprites-p3c6` | 11-23 | Watson's two animations redrawn (48 frames). | Watson wore his hat indoors while writing (p3c7). | manifest |
| `sprites-p3c7` | 11-23 | A hatless Watson writing. | Light halos around the hero cut-outs (p3c8). | manifest |
| `sprites-p3c8` | 11-23 | Heroes re-matted; a halo gate (`halo_share` <= 0.04). | The "Gentleman in White" in room 14 was still old art (p3c9). | Holmes and Watson walk frames 24-27, 88 |
| `sprites-p3c9` | 11-24 | Room 14's Gentleman in White redrawn. | He came out in light-blue trousers, but his white clothes are a story clue, and his frame brought its own floor strip. | bg 14 |
| `sprites-p3c10` | 11-24 | Everything moved onto it13 (re-cut room objects). | Hero pose resources (standing, gestures) turned into walks or changed costume (LMY-83). | manifest |
| `sprites-p3c11` | 11-24 | Watson TWRIGHT via route (a): 1996 legs under the redrawn upper body. | The 1996 legs are visibly softer than the redrawn coat. Route (b), ControlNet then klein, came next in p3c12. | Watson `twright_vgs` frames 0-3 |

**Occlusion gate runs** (`work/occlusion/`). Each run cloned the pack once per room, removed the
occluders and rendered both. The clones (`free_pack_*`, and the copies `pack`, `pack13`,
`gate2_before/after/free_pack_*`) are deleted. The results (`gate.json`, `gate.md`, `scene_*/cut_*.png`)
and logs stay in place, so the paths `occlusion-options.md` and `phase3-sprites.md` cite still work. The
runs: `gate_before` and `gate_after` (the first re-cut), `gate13` (on p3c8 with it13), `gate_base` and
`gate_c10`/`c10b`/`c10c` (p3c10), `gate_c11`, `gate_c12`, `gate2_*` (rooms 7 and 22). The `lmy94_*` runs
are kept whole: they are the reference renders for scoring it14.

**Second prune (2026-11-26).** With `it16` current, these were deleted too (user-approved), with no new
samples because each is written up where it was made:
- `remaster-it13` (objects re-cut, `bakeoff-results.md` iteration 11) and `remaster-it14` (story-gated
  objects painted out, iteration 12);
- `remaster-it15` (iteration 13, run 1: room 7 dark, room 81 baseline, room 15 sheets);
- `sprites-p3c12` (`phase3-sprites.md`, two-stage poses) and `sprites-it14`, `sprites-it15`;
- the pack copies inside `work/occlusion/lmy94_it14` and `lmy94_p3c12`. Their `gate.json`, `gate.md` and
  cut images stay.

Kept: `remaster-it16`, `sprites-it16` (current) and `it9-haze`.

## August 2026: ChatGPT/Codex diffusion packs

Made before November by the earlier ChatGPT/Codex effort, on A1111 (SDXL, a remote PC at
`192.168.1.79`), locally through mflux, and with a CUDA SDXL run on Windows. The shared lesson
(`pilot-lessons.md`): once the strength is high enough to look different, every model drifts the
geometry, moves or invents objects and garbles signage. Characters were the weakest part.
Most of the scripts that made these packs were removed too; [`code-archive.md`](code-archive.md) says
what each did and which commit still has it.

| Pack | Size | Method / settings | Did well | Characteristic issues | Samples |
| --- | ---: | --- | --- | --- | --- |
| `generated/neural-redraws-cinematic-full` | 611M | A1111 SDXL img2img + Canny ControlNet, profile `photographic-cinematic`, Juggernaut-XL v9, denoise 0.4, 32 steps, CFG 4.5, CN weight 1.0. All 80 scenes. Also stores a `background_faithful@2x.png` per scene. | Strongest restyle: photographic light and texture. | Geometry and signage drift, invented detail. Fed every v2-v6 playable pack. | bg + faithful variant for 4, 9, 26, 36; prompts and metadata for 4, 26 |
| *Note* | | `tools/assemble_rosetattoo_playable_pack.py` (August) defaulted `--background-dir` to `generated/neural-redraws-cinematic-full`. Since 2026-11-22 it defaults to `work/assemble/backgrounds`, which `build_remaster_pack.py` passes anyway. | | | |
| `generated/neural-redraws-faithful-full` | 705M | A1111 SDXL, profile `photographic-faithful`, DreamShaper XL turbo, denoise 0.36, 16 steps, CN 0.92. Its manifest records 1 scene in the last run. | Less drift. | Barely visible change. | bg 4, 9, 26, 36 + metadata |
| `generated/sdxl-cuda-full-2x` | 150M | SDXL + Canny ControlNet (xinsir v2) on CUDA, strength 0.25, 28 steps, control 0.85, boundary mask, seed 42. | Protect masks kept walk zones and hotspots. | Rejected for geometry drift (remaster plan); low strength means little restyle. | bg 4, 9, 26, 36 + generation JSON |
| `generated/sdxl-playable-backgrounds` | 150M | Playable copy of the above. | | Same as above. | bg 4, 9, 26, 36 |
| `generated/flux-geometry-locked` | 134M | FLUX.1-schnell img2img with a hard resource/edge geometry lock (`flux_redraw_rosetattoo_backgrounds.py`), protect feather 8, edge threshold 50; scene 4 at strength 0.85, 24 steps. | With the lock at ≤0.25 strength it kept geometry and text. | At ≥0.35 it garbled signage and invented people and props. The lock shows as visible seams (compare `geometry_free` and `geometry_lock`). | scenes 4 and 26: flux output, geometry-free, geometry-lock, prompt, settings |
| `generated/playable-overrides-2x-v2`..`v6` | ~345M each | August assembler: cinematic SDXL backgrounds + temporal ESRGAN sprites, plus lifelike sheet sprites (`sprites-lifelike-v2` in v2/v3/v5, `-v4` in v4) or the pose-matched animation redraw (v6, one frame). | Exercised the override contract (`SCUMMVM_SHERLOCK_TATTOO_ASSET_OVERRIDES`). | Photographic rooms with sprite-art characters. Sheet sprites lose per-frame motion. | manifest, bg 4 and 26, Holmes/Watson frames |
| `enhanced/sprites-lifelike` (+ `-v2`, `-v4`, `-seeded`, `-seeded-v2`, `-seeded-v4`) | 34-51M each | Character-sheet redraws composited onto walk frames (`compose_character_sheet_redraws.py`). "Seeded" means before the temporal pass. | More lifelike faces and clothes on single frames. | A ten-pose sheet cannot stand in for each motion frame: poses snap and the identity drifts. A generic prompt loses who the character is. | Holmes walk 24-27 and 88, Watson 24-25 and 88 |
| `mods/sdxl-hires-backgrounds` | 382M | Mod pack of the SDXL ControlNet backgrounds. | | Rejected for drift. | manifest, bg 4, 26 |
| `mods/neural-hires-backgrounds-faithful-refined` | 180M | Faithful ControlNet where available, Lanczos fallback elsewhere. | | Mostly Lanczos: soft. | manifest, bg 4, 26 |
| `mods/flux-geometry-locked` | 131M | Mod pack of the FLUX geometry-locked backgrounds (no manifest). | | As the generated tree. | bg 4, 26 |
| `mods/esrgan-hires-playable` | 364M | ESRGAN backgrounds + temporal sprites + animation redraws. | Clean, faithful 2x. | No restyle; dither scaled up. | manifest, bg 4, one Holmes frame |
| `mods/esrgan-hires-backgrounds` | 137M | Backgrounds-only ESRGAN pack (its source `enhanced/esrgan-hires-backgrounds` is kept). | | | manifest, bg 4 |

## October 2026: ESRGAN + contour pilots (mods)

Real-ESRGAN 2x on every asset, then a series of scene-26 pilot packs that settled alpha, palette and
contour handling (`sprite-remaster.md`, `sprite-contour-audit.md`). Each pilot pack is the ESRGAN
backgrounds plus one more layer of sprite handling. The trees they were assembled from stay in `enhanced/`.

| Pack | Size | What it added / what it showed | Samples |
| --- | ---: | --- | --- |
| `mods/room-remaster-pilot-20261031` | 368M | First October pack: scene-26 room sprites drew in the right order (lamp, bartender, bar, patron). | manifest, scene-26 room 1-3 |
| `mods/room-remaster-alpha-pilot-20261031` | 391M | Soft alpha on shared and scene-26 sprites; soft and binary alpha differ at the edges. | same |
| `mods/room-remaster-canim-pilot-20261031` | 392M | + the `26HEXIT` cAnim, layered like the native `BEHIND` order. | + canim_000 frames 0-1 |
| `mods/room-remaster-identity-pilot-20261031` | 419M | VGS variants keyed by stream identity: overrides under the wrong name fall back to native. | same |
| `mods/room-remaster-palette-pilot-20261031` | 419M | Palette-qualified walks; the nine-scene smoke pilot. | same |
| `mods/room-remaster-watson26-pilot-20261031` | 426M | Watson in room 26's palette; 343 lookups hit. | same + Watson frames |
| `mods/room-remaster-feather-pilot-20261031`, `-guard-pilot-20261031` | 419M each | Feathered alpha and thin-guard variants; not adopted. | same |
| `mods/room-remaster-support-pilot-20261031` | 426M | `--preserve-support` contours in the engine: the selected direction. | same |
| `mods/canim44-baseline-fallback-pilot-20261031` | 132M | Whole-resource fallback for `scene_044/canim_004`, the one frame the contour pass changed. | manifest, canim_004 frames 0-1 |

## October 2026: the contour candidate and its staging trees (second tier)

| Pack | Size | What it is | Samples |
| --- | ---: | --- | --- |
| `mods/rosetattoo-contour-candidate-20261031` | 6.3G | The October result: ESRGAN backgrounds + the five contour trees, 87,656 frames; all 80 scenes reached the start marker. It9 now plays all 80 scenes with redrawn rooms, so this pack is only the "ESRGAN-only" reference point. | manifest, bg 4 and 26, scene-26 room 1-3, `26HEXIT` frames 0-1, Watson 24-25 |
| `enhanced/{room,canimations,palette-walk,shared}-contour-staging-20261031` | 1.8G, 2.7G, 1.3G, 252M | `refine_rosetattoo_sprite_alpha.py --method scale4-box --radius 0.35 --thin-guard --preserve-support` over the `*-remaster-20261031` baselines (kept). The audits found alpha changes only (no RGB, support or topology changes) except `scene_044/canim_004`. Deterministic, so they can be rebuilt from the kept baselines. | scene-26 room 1-3 and `26HEXIT`; Holmes/Watson walk 24-25 per palette |

## Status

The deletion list (each path, size, total) went to the user for an explicit yes before anything was
deleted. The outcome and the measured free disk are recorded on Linear LMY-56.

## Third prune (2026-11-27)

Deleted with the user's yes: `playable-overrides-2x-sprites-p3f` (the Phase 3 close-out candidate on it16) and
`playable-overrides-2x-sprites-it16` (it16 backgrounds with the sprite layer). Both were superseded by it17 and r1,
which use the same sprite recipe (`docs/phase3-sprites.md`, "Close-out run"; `docs/bakeoff-results.md`). Free disk
went from 14 GB to 16 GB.
Also deleted with the user's yes (2026-11-27): `playable-overrides-2x-remaster-it16`, the it16 background pack,
superseded by it17 and it18.

## Pruned 2026-11-28 (user: "delete packs that are already replaced by new ones")
Deleted: `sprites-r2c2` … `sprites-r2c5` (replaced by r2c6), `sprites-it17/18/19` and `remaster-it17/18/19`
(replaced by it20/it21). Kept: `remaster-it20/21`, `sprites-it20` (3D rebuild base), `sprites-it21` (r2c6 base),
`sprites-r1` (interim snapshot), `sprites-r2c6`, `sprites-r2c7trial`, `remaster-it9-haze`, `typeset-c1`.
Recipes in `docs/r2c-review.md` rebuild any of them from the kept bases and the `work/` layers.
