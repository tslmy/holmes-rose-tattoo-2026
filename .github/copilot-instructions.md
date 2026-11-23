# Copilot instructions for Rose Tattoo Modernization Lab

## Project shape

This repository is a tooling workspace for modernizing and validating graphics for *The Lost Files of Sherlock Holmes: The Case of the Rose Tattoo*. The tracked code centers on a Python pipeline under `tools/` that:

1. extracts room backgrounds and prompt metadata from local game data,
2. upscales or redraws those backgrounds,
3. builds ScummVM-ready override packs, and
4. runs validation captures against a local ScummVM build.

Treat `scummvm/`, `extracted/`, `enhanced/`, `generated/`, `mods/`, `validation/` and `work/` as workspace/output areas rather than source-of-truth code. `scummvm-src/` is a Git submodule (a personal ScummVM fork, `claude/sherlock-playtest-input` branch) - it *is* tracked (as a submodule pointer), unlike the other directories listed here.

## Commands

The pipeline runs through one command, configured by `remaster.toml` (see `tools/README.md` and `CLAUDE.md`):

```sh
uv sync
uv run remaster --help
uv run remaster extract prepare
uv run remaster run
uv run pytest tools/tests
```

Standalone scripts that stay in `tools/` (extractors, ESRGAN sprite upscaling, audits, play-test drivers,
`build_remaster_pack.py`) are run by path with `uv run python3 tools/<script>.py`. The August scripts
that this file used to list were removed; `docs/code-archive.md` says what each did and which commit has it.

## High-level architecture

`tools/remaster/` is the pipeline package (`remaster` CLI, stages under `tools/remaster/stages/`, job
runner, review queue). `tools/extract_rosetattoo_assets.py` and the other extractors write per-scene
folders with the raw background plus metadata and prompt sidecars, which the `extract` stage drives.
`tools/build_remaster_pack.py` builds the playable override pack from the `assemble` stage's output.
`tools/run_rosetattoo_validation.py` launches ScummVM with Rose Tattoo-specific paths and
`SCUMMVM_SHERLOCK_TATTOO_*` environment variables for local validation.

## Key conventions

- Use `scene_###` directories for generated scene assets and matching `background.png`, `metadata.json`, and `prompt.txt` sidecars.
- Keep generated artifacts in ignored output trees; do not commit extracted game data or derived art.
- Prefer command-line flags already used by the scripts over introducing new workflow conventions.
- Validation tooling assumes ScummVM scene jumping and capture flows on macOS, with `window` capture as the default and `screen` capture only when needed.
- High-resolution validation and override generation use the local patch conventions exposed as `SCUMMVM_SHERLOCK_TATTOO_*` environment variables.
- When adjusting enhancement logic, preserve the output/report shapes written by the existing scripts so downstream validation and manifests continue to work.
- The repo's ScummVM strategy is to track a personal fork as a Git submodule at `scummvm-src/` (branch `claude/sherlock-playtest-input`), rather than a pile of hand-maintained `.patch` files, so engine changes get normal Git history.
