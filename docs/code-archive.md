# Code archive: what each removed script did, and where to get it back

Two prunes so far. On 2026-11-22, after Phase 2 closed, the scripts in `tools/` were checked against the current pipeline
(Linear LMY-57). This is the code counterpart of [`pack-archive.md`](pack-archive.md), which covers the
art packs these scripts produced. A script was removed only when nothing used it: not the `remaster` CLI
(`tools/remaster/`), not `remaster.toml`, not a test under `tools/tests/`, not another kept script, and no
tree we still keep needs it to be rebuilt. All the removed scripts come from the August 2026
ChatGPT/Codex effort.

Every removed file is still in `origin/main` at `3426470` (the last commit before the removal). The
"Last change" column is the last commit that edited the file. To restore one:

```sh
git show 3426470:tools/flux_redraw_rosetattoo_backgrounds.py > tools/flux_redraw_rosetattoo_backgrounds.py
```

## First prune (2026-11-22): removed

| Script | Lines | Last change | What it did | Method / pack |
| --- | ---: | --- | --- | --- |
| `tools/flux_redraw_rosetattoo_backgrounds.py` | 578 | `e2b9c93` | FLUX.1-schnell img2img redraw of the room backgrounds, run in-process through `diffusers` on `mps`, with an optional hard resource/edge geometry lock. Wrote a contact sheet and a ScummVM override tree. Setup in [`flux-setup.md`](flux-setup.md) (now marked archived). | `generated/flux-geometry-locked`, `mods/flux-geometry-locked` (pruned, samples kept). Replaced by FLUX.2 klein through mflux and the `redraw-bg` stage. |
| `tools/img2img/flux.py` | 5 | `2ccf758` | Wrapper that ran the FLUX.1 script above. | Same. |
| `tools/openai_image_rosetattoo_pass.py` | 144 | `399cdeb` | Optional paid GPT Image edit pass over every background, using `protect_mask.png` as the edit mask, with request hashes in a manifest. | `generated/openai-image-pass` holds only one scene's edit mask, so it never ran through. No pack was made from it; Phase 1 did not use it. |
| `tools/img2img/gpt_image.py` | 5 | `2ccf758` | Wrapper that ran the GPT Image script above. | Same. |
| `tools/generate_rosetattoo_candidates.py` | 500 | `b1f0d9d` | Built per-scene review sheets of background enhancement candidates (resamplers and filters), each with its own override tree and optional live ScummVM captures. | August Lanczos/filter candidates (`generated/candidates`). Replaced by `remaster review`. |
| `tools/build_variant_contact_sheet.py` | 226 | `9a50bd4` | Contact sheet comparing the same scenes across the `mods/` variant packs, plus the original. | The August `mods/*` packs, all pruned (see `pack-archive.md`). |
| `tools/build_playable_rosetattoo_hires.py` | 226 | `b1f0d9d` | One-shot pack builder: extract if needed, Lanczos-upscale every background, write `mods/hires-backgrounds` with an RGBA32 launch manifest, optionally validate. | The first playable packs (`mods/hires-backgrounds`). Replaced by `assemble_rosetattoo_playable_pack.py` and then `build_remaster_pack.py`. |
| `tools/batch_validate_rosetattoo.py` | 248 | `dd68b32` | Captured several scenes through `run_rosetattoo_validation.py` and built a contact sheet plus `report.json`. Only `build_playable_rosetattoo_hires.py` called it. | August validation of the hires packs. Replaced by `tools/smoke_rosetattoo_scenes.py` (scene-start smoke) and the play-test suites. |
| `tools/compose_character_sheet_redraws.py` | 143 | `3d40fe8` | Composited a generated ten-pose character sheet onto each walk frame's opaque box ("lifelike" sprites). | `enhanced/sprites-lifelike*` and the v2-v5 playable packs (pruned, samples kept). Rejected: a pose sheet cannot stand in for each motion frame, so poses snap and identity drifts. |

9 files, 2,075 lines. The docs that ran these scripts (`tools/README.md`, `reproducing.md`,
`flux-setup.md`, `.github/copilot-instructions.md`) now point here instead.

## Second prune (2026-12-08): removed

After the project was shelved ([`shelved-2026-12.md`](shelved-2026-12.md)), the tree was checked again: every
tracked reference (code, `remaster.toml`, `profiles/release/`, tests, delegate task specs, docs) plus imports from
the git-ignored r2c7 pipelines under `work/` (`gaming-pc-canims/`, `r2c7/`, `mattes/`, `audit/`). Those scripts
import `remaster.contact_shadow`, `remaster.rematte` and `remaster.stages.sprite_test`, and importing any stage
loads every stage, so the `remaster` package stays whole apart from two standalone benchmarks.

Every file below is in `585d123` (`585d1239c034a7a4ac6b7881900e193058090a77`, the shelving hand-over, the last commit before this prune). Permalink:
`https://github.com/tslmy/holmes-rose-tattoo-2026/blob/585d1239c034a7a4ac6b7881900e193058090a77/<path>`. To restore one:

```sh
git show 585d123:tools/occlusion_gate.py > tools/occlusion_gate.py
```

| Files | Lines | Last change | What it did | Why removed |
| --- | ---: | --- | --- | --- |
| `tools/occlusion_audit.py`, `tools/occlusion_gate.py`, `tools/occlusion_recut.py` | 667 | `711fdaa`, `97b52c6` | LMY-89 investigation of actors cut wrongly after picture-space redraws: resampled the redraw into logic space and compared outlines (audit), a GrabCut re-cut prototype (recut), and an engine render-test gate that walked the hero behind objects with and without hires occluders (gate). See [`occlusion-options.md`](occlusion-options.md). | The re-cut went into the pipeline as `tools/remaster/recut.py` (`167f314`); the gate was a one-off measurement. |
| `tools/recut_overlays.py` | 124 | `167f314` | Overlay sheets (1996 outline red, re-cut cyan) to review the LMY-89 re-cuts by eye. | Review done, re-cuts shipped. |
| `tools/remaster/mflux_smoke.py`, `tools/remaster/remote_profile.py` | 203 | `575723a`, `a0785c9` | Time and peak-memory smoke tests of each mflux backend, and timing of the remote image server's models ([`local-models.md`](local-models.md)). | Benchmarks only; generation moved to ComfyUI on the gaming PC. The backends themselves (`imagegen.py`) stay. |
| `tools/upscale_rosetattoo_backgrounds.py` | 363 | `b94d847` | August Lanczos or external-command background upscaler; wrote `enhanced/esrgan-hires-backgrounds` and 2x override trees. | Backgrounds are redrawn, not upscaled; no config or pack reads that tree. |
| `tools/generate_rosetattoo_state_masks.py` | 189 | `f49b9fc` | Per-story-flag geometry masks using the engine's `checkSceneFlags()` rule. | Never wired in; story-gated objects are handled by `tools/remaster/gated.py` (`71a3d48`). |
| October contour-selection pipeline: `assemble_rosetattoo_modernized.py`, `validate_rosetattoo_contour_plan.py`, `audit_rosetattoo_sprite_contours.py`, `refine_rosetattoo_sprite_alpha.py`, `audit_rosetattoo_pack.py`, their five tests, and `docs/contour-selection-plan.md`, `docs/sprite-contour-audit.md` | 1,921 | `c671d2b`, `c0c84eb`, `b61c4ed`, `6083b40`, `3a6f043` | Codex's October sprite packs: contour-smoothed alpha, a root-manifest plan validator, a fingerprinted contour audit and the modernized pack assembler ([`sprite-remaster.md`](sprite-remaster.md)). | Kept in the first prune only as Phase 3 baselines; Phase 3 closed 2026-11-26 and r2c7's sprites are video redraws. The `enhanced/*-20261031` trees stay on disk. |
| `tools/warp_exit_sweep.py` | 80 | `c555af9` | LMY-104: how much of each exit zone still takes the click through a room warp. | The engine fix landed (exits take the unwarped click). |
| `tools/sprite_halo_audit.py` | 34 | `711fdaa` | Counted pale grey matte ghosts on redrawn hero frames. | The same heuristic is `halo_share` in `tools/remaster/rematte.py`. |
| `tools/playtest_exits.py`, `tools/playtest_sheet.py`, `tools/playtest_story_gen.py` | 34 | `af601d0`, `8ab4add` | Helpers from the first story play-test passes: print exit zones, contact sheet, talk/save macro builders. | One-offs; later passes used `playtest_story.py` and the play-test scripts. |
| `docs/flux-setup.md` | 167 | `9d4a24e` | FLUX.1 + diffusers setup, already marked archived after the first prune. | Nothing runs it. |

About 3,600 lines of code, 1,350 of tests (`test_modernized_assembly.py`, `test_contour_selection_plan.py`,
`test_sprite_contour_audit.py`, `test_sprite_alpha_refinement.py`, `test_pack_audit.py`) and 480 of docs. Docs
that describe past runs keep their text and carry a note pointing here; links to the two removed docs now go to
their permalinks.

## Kept, and why (as of 2026-12-08)

- The release build: `build_release_pack.py`, `build_remaster_pack.py`, `assemble_rosetattoo_playable_pack.py`,
  `release_picks.py`, `build_engine.py`, `redraw_rosetattoo_map.py`, `profiles/release/`.
- Extractors and their audits, including `extract_rosetattoo_vgs_variants.py` (the md5s the engine uses for the
  five ambiguous VGS names) and `extract_rosetattoo_palette_walks.py`.
- `upscale_rosetattoo_sprites.py` (ESRGAN, `baseline` stage), `temporal_upscale_rosetattoo_sprites.py`
  (`enhanced/sprites-temporal`, shipped by every pack), `prepare_rosetattoo_shared_sprites.py`,
  `prepare_animation_redraw.py`, `sprite_metadata.py`.
- The whole `tools/remaster/` package and its tests (see above), `layer_pack.py` and `matte_layer.py` (r2c7 layers),
  `tools/opencode/` and `tools/remaster/delegate_tasks/` (the record of each delegation).
- `tools/img2img/` and `tools/remaster/zimage_stage1.py`: generation tooling the art-consistency work may reuse;
  three img2img files had uncommitted edits in the working tree on 2026-12-08.
- Smoke and play-test tooling: `smoke_rosetattoo_scenes.py`, `playtest_rosetattoo.py`, `playtest_story.py`,
  `playtest_talk.py`, `playtest_ui_suite.py`, `playtest_canim_suite.py`, `tools/playtest_scripts/`,
  `run_rosetattoo_validation.py`.
- `polish_rosetattoo_prompts.py` and `profiles/neural/prompt-briefs/`, `site/`, `thor-package/`, and every
  phase and review doc (the project's history).
