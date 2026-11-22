# Code archive: what each removed script did, and where to get it back

On 2026-11-22, after Phase 2 closed, the scripts in `tools/` were checked against the current pipeline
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

## Removed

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

## Kept, and why

Used by the pipeline or its tests:

- Extractors driven by the `extract` stage: `extract_rosetattoo_assets.py`, `extract_rosetattoo_sprites.py`,
  `extract_rosetattoo_room_sprites.py`, `extract_rosetattoo_canimations.py`, and the extraction audit
  `audit_rosetattoo_extraction.py`.
- `upscale_rosetattoo_sprites.py` (ESRGAN; `baseline` stage, `remaster.toml`) and `smoke_rosetattoo_scenes.py`
  (smoke stage).
- `build_remaster_pack.py` (builds the playable pack; tested), which calls
  `assemble_rosetattoo_playable_pack.py`, and `redraw_rosetattoo_map.py` (the redrawn map, `--map`).
- `sprite_metadata.py`: shared helper imported by the sprite scripts and tests.
- `tools/opencode/`: used by `remaster delegate`.

Needed to rebuild trees we keep, or tested, or referred to by current docs:

- The October sprite work that made the kept `enhanced/*-remaster-20261031` baselines and the contour
  trees: `temporal_upscale_rosetattoo_sprites.py` (`enhanced/sprites-temporal`, which every pack ships),
  `prepare_rosetattoo_shared_sprites.py`, `extract_rosetattoo_palette_walks.py`,
  `extract_rosetattoo_vgs_variants.py`, `refine_rosetattoo_sprite_alpha.py`, and their audits
  `audit_rosetattoo_palette_walks.py`, `audit_rosetattoo_sprite_contours.py`, `audit_rosetattoo_pack.py`,
  `validate_rosetattoo_contour_plan.py`, `assemble_rosetattoo_modernized.py`. Each has a test; Phase 3
  compares against these baselines.
- `upscale_rosetattoo_backgrounds.py`: made `enhanced/esrgan-hires-backgrounds` (kept; `--method external`).
- `prepare_animation_redraw.py`: made `generated/animation-redraws`, which `build_remaster_pack.py` still
  passes to every pack.
- `playtest_rosetattoo.py`, `playtest_ui_suite.py`, `playtest_canim_suite.py`, `tools/playtest_scripts/`:
  the Phase 6 play-test tooling (`playtest-input-script.md`).
- `run_rosetattoo_validation.py`: the ScummVM launcher (tested; root README).
- `polish_rosetattoo_prompts.py` and `profiles/neural/prompt-briefs/`: the prompt briefs, read by
  `tools/img2img/common.py`; `local-models.md` documents the current invocation.
- `generate_rosetattoo_state_masks.py`: story-flag masks mirroring the engine's object rule. Unused now,
  but kept because the Phase 3/4 story-state work (objects from other states, `01WLLCVR`) may need it.
- `tools/img2img/` (`common.py`, `sdxl_controlnet.py`, `z_image*.py`, `download_zimage_cuda_models.py`):
  not used by the pipeline, but `common.py`, `sdxl_controlnet.py` and `z_image_controlnet_cuda.py` had
  uncommitted edits from another session on 2026-11-22, so they were left alone. Candidates for the next
  prune once that work lands or is dropped.
- `thor-package/`: a Flatpak ScummVM launcher and `.desktop` entry for a Linux machine (stock ScummVM,
  no overrides). Not part of the pipeline, but 24 lines and the only record of that setup.
