# Rose Tattoo remaster: system architecture

| | |
|---|---|
| **Status** | Draft for design review |
| **Author** | Claude (for Ming) |
| **Date** | 2026-12-08 |
| **Describes** | `585d123` (the shelving hand-over), plus the git-ignored scripts under `work/` that built pack r2c7. The second prune (`ec3ddba`) removed some scripts named here; those link to their last version |
| **Supersedes** | The "Target pipeline" section of the Linear document *Remaster plan* (2026-11-22). The plan's design decisions 1-11 stand unless this doc says otherwise. |
| **Related work** | Art-consistency study (shared per-character identity), codebase cleanup (removing obsolete code), journey article |

## 1. Summary

The project has spent four months exploring: four generation families (neural upscaling, image-to-image,
image-to-video, 3D pre-render), about twenty packs and an engine fork with its own sidecar format. The
exploration worked: r2c7 plays end to end with 80/80 scene starts. But the code that built r2c7 is not the
pipeline the repository describes. The tracked `remaster` CLI (stages, a resumable job queue, content
fingerprints, a review queue) built the backgrounds and the Phase 3 baseline. Everything after that was done by
about 10k lines of git-ignored scripts in `work/`, hard-coded hosts and pack paths, per-asset knowledge kept in
Python literals, and packs that were cloned and then edited in place, with backup folders standing in for
version history.

This doc proposes one architecture that keeps what already works and fixes three structural gaps:

1. **No asset model.** Assets are known only by pack paths (`sprites/scene_001/canim_008`). Nothing in the
   system knows that `01HSCARF`, `01HROCK` and the walk set `svgawalk_vgs` are all *Holmes in his cape*. That is
   why each was generated on its own and why faces and costumes drift between them. The fix is a **catalog**
   in which characters, costumes and their **identity sources** are first-class, and every resource is linked
   to who and what it shows.
2. **No artifact provenance.** A pack is a mutable folder. The fix is a **content-addressed artifact store**
   and a **pack lock file**: a pack is built, never edited, from a list of chosen artifacts, each of which
   records the inputs, recipe, backend, model and seed that made it.
3. **Backends are wired into scripts.** The fix is a **backend interface** with an explicit unit of work
   (frame, sequence or *identity group*) so an upscaler, an image editor, a video model and a 3D renderer are
   interchangeable per asset, and new models can be trialled without rewriting the pipeline.

Gates (flicker, crawl, identity, occlusion, sidecar validity, smoke) become one interface with one result
format, and the engine contract (sidecar v1 plus the fallback rules that are currently only in `screen.cpp`)
becomes a versioned, tested spec.

Migration is incremental and starts by importing r2c7 as the baseline lock, so nothing that plays today is
lost. Section 12 lists the steps and their exit criteria.

## 2. Context: what exists today

### 2.1 The game, as data

Read from the r2c7 pack and the extractors:

| Kind | Engine source | Count (r2c7) | Pack path today |
|---|---|---:|---|
| Room background | `RESnn.RRM` | 80 rooms | `scene_NNN/background@2x.png` |
| Room object (static or animated shape in a room) | `RESnn.RRM` shapes | 2,175 slots | `sprites/scene_NNN/room_NNN/` |
| Cutscene animation (cAnim) | room data | 767 | `sprites/scene_NNN/canim_NNN/` |
| Sprite set (walks, turns, talk poses, UI, map, darts) | `VGS.LIB`, `WALK.LIB` | 184 folders | `sprites/<name>_vgs/`, plus `variants/<md5>-s0a0/` for the five names that differ between the two libraries |
| Per-room sprite grade | derived from palette projections | 80 | `scene_NNN/grade.json` |
| Room warp | derived from redraw vs original | 60 | `scene_NNN/geometry.json` |
| Typeset signs | `remaster.toml` `[typeset]` | 17 | `typeset.json` |

In all: 68,181 PNGs, 1,722 `frames.json` sidecars, 4.0 GB at 2x.

Facts from the plan that still constrain everything: hit tests are rectangle-based on the *native* frame, logic
runs at 30 Hz, frame indices are logic-visible, and game files and anything derived from them never enter git
or Linear.

### 2.2 The two pipelines

**Pipeline A, tracked** (`tools/remaster/`, about 11.5k lines, tested): `uv run remaster <stage>` with stages
`extract, prepare, brief, baseline, redraw-bg, geometry, qa, sprite-test, hero-walks, hero-poses, props, npcs,
clean-plates, assemble` (plus stubs `cast`, `redraw-sprites`, `interpolate`, `smoke`). Its good parts:

- `jobs.py`: a SQLite queue where a job is `<stage>:<key>`, idempotent by **fingerprint** (hash of input bytes
  and settings), with prerequisites, crash recovery and review-item tags.
- `runner.py`: one runner, child process per job, disk checks, `caffeinate`.
- `stages/common.py`: `fingerprint()`, `install_dir()` (atomic replace), `.remaster-stamp.json` per output.
- `review.py` and `linear_sync.py`: provisional defaults, tagged jobs re-queue when a default is overturned,
  answers arrive from Linear.
- `sidecars.py`: reference validator for the engine sidecar format (`docs/sidecar-format.md`).
- `[image.backends.*]` in `remaster.toml`: a first sketch of pluggable backends (HTTP, mflux), keyed by
  asset class.

**Pipeline B, untracked** (`work/`, 209 Python files, about 10.5k lines): what actually produced the r2c line.

- `work/gaming-pc-canims/`: `canim.py` (hero and NPC cAnims: matte, Qwen edit reference, Wan VACE on 1996 depth,
  matte, colour match, grade, contact shadow), `walkset.py`, `roomobj.py`, `opiumwalk.py`, `coatwalk.py`,
  `helpers/*.py` (about 30 one-off fixes), `pc_gen.py` (runs on the gaming PC under ComfyUI's Python).
- `lib.py` hard-codes the PC's IP address, SSH key path, Windows paths and `PACK = r2c6` (scripts that write
  r2c7 must override it; `canim.py` needs a wrapper).
- Per-asset knowledge is code: `BACK_KEYS` (212 cAnim keys whose frame 0 is a back view, "checked by
  eye"), `FRONT_KEYS`, `NOTES`, `OBJECTS` (colours of props the video must not recolour), costume names in
  `plan.json`.
- Packs are built by `tools/layer_pack.py`: APFS-clone a base pack, copy layers over it, append to
  `manifest.json` `layers`. After that, fixes were applied in place, with `work/r2c7-*-backup/` folders (twelve
  of them) as the only undo.

### 2.3 The engine

The fork is a submodule (`scummvm-src`, branch `claude/sherlock-playtest-input`), but the binary r2c7 is
validated on was built from `work/engine/src-darts` (branch `claude/darts-hires`, `fe2615c73`). The pack
contract is `docs/sidecar-format.md` (v1) plus rules discovered by reading `screen.cpp` and written down in
`docs/shelved-2026-12.md`: whole-frame fallback to 1996 pixels on a missing file, a wrong size, or a person
sprite without `"graded": true`; md5-keyed variants for the ambiguous VGS names; transparent override pixels
show the hires plate.

### 2.4 What went wrong, structurally

| Symptom (from the hand-over and play-tests) | Structural cause |
|---|---|
| Holmes's face, hair and costume differ between walks, talks and cutscenes | Generation unit is one resource. No entity links resources of the same character; no shared identity source; no cross-asset gate. |
| Watson's scarf pattern flickers frame to frame | Generation unit was one frame (pre-video). The temporal gates existed in `sprite_test.py` but were not enforced for every route. |
| New art drifts from the 1996 idea | Conditioning (references, prompts, view notes) was assembled ad hoc per batch, so fidelity rules weren't applied uniformly. |
| 97 cAnims never restyled, found only by an audit | No catalog to ask "which assets have no accepted redraw?". The audit had to infer it from manifest layers. |
| A pixel audit cannot tell a restyle from an upscale | Provenance was not recorded per frame. |
| `lib.PACK` pointed at r2c6 while the target was r2c7 | Pack identity is a path, packs are mutable, and scripts carry their own targets. |
| Engine "silently" drew 1996 pixels for 29 NPC sets | Fallback rules lived only in C++; no pack-level contract test checked them. |

## 3. Goals

1. **Consistency, on all three levels Ming named** (project memory, 2026-12-07):
   fidelity to the 1996 originals, the same character identical across separate assets, and no frame-to-frame
   drift. The architecture must make each level *measurable* and *enforceable*, not just a prompt.
2. **Backend agnosticism.** Swapping or mixing upscaler, image edit, video and 3D pre-render per asset (or per
   character) is a configuration change plus, at most, one new adapter. A new model can be trialled on a slice
   and compared against the current choice with the same gates.
3. **Reproducibility and provenance.** For any pixel in a shipped pack, one command answers: which artifact,
   made by which recipe, backend, model weights, seed and inputs, approved by whom and when.
4. **Immutable, declarative packs.** A pack is a pure function of a lock file and the artifact store. Building
   it twice gives the same bytes. No in-place edits, no backup folders.
5. **Everything that produced a shipped asset is tracked in git** (code, recipes, annotations), with game data
   and derived pixels kept out.
6. **Unattended operation stays first-class.** Keep the queue, the runner, provisional defaults and Linear
   approvals. Nothing waits for a human.
7. **Engine contract as a spec.** Versioned, with fixtures and a pack-level conformance check that predicts
   what the engine will draw.

## 4. Non-goals

- **Changing gameplay.** Logic space, hotspots, walk zones, scripts and saves stay the game's own (plan decision 1).
- **Choosing the art route or model.** That is the consistency study's job. This doc makes the choice cheap to
  make and change.
- **A general-purpose workflow engine or a distributed scheduler.** Three machines, one at a time per GPU. The
  existing SQLite queue is enough.
- **Shipping the pack.** It stays a locally generated artifact (copyright; README).
- **Bit-exact regeneration on GPUs.** Diffusion and video on CUDA/MPS are not deterministic across drivers.
  Reproducibility here means *re-derivable with the same recipe* and *the original bytes kept*.
- **Refactoring code now.** This doc is for review; code changes follow the migration plan once agreed.

## 5. Architecture overview

```mermaid
flowchart LR
    subgraph Inputs
        G[(Game files<br/>RES*.RRM, VGS.LIB...)]
        A[Annotations<br/>catalog/*.toml<br/>in git]
        R[Recipes<br/>recipes/*.toml<br/>in git]
    end
    G --> X[extract]
    X --> C[Catalog<br/>resources, characters,<br/>costumes, identity sources]
    A --> C
    C --> P[plan<br/>expand recipes into jobs]
    R --> P
    P --> Q[(Job queue<br/>jobs.sqlite)]
    Q --> W1[prepare<br/>controls, mattes, plates]
    Q --> W2[identity<br/>build identity sources]
    Q --> W3[generate<br/>backend adapters]
    Q --> W4[post<br/>matte, colour, grade, shadow]
    W1 & W2 & W3 & W4 --> S[(Artifact store<br/>content-addressed)]
    S --> GT[gates]
    GT --> S
    S --> SEL[select<br/>candidates -> lock]
    SEL --> L[pack.lock<br/>in git]
    L --> B[pack build]
    S --> B
    B --> PK[(Pack<br/>immutable)]
    PK --> CF[conformance + smoke<br/>+ play-test]
    CF --> REL[release]
    SEL -. needs approval .-> LIN[Linear review]
    LIN -. answer .-> SEL
```

Five ideas carry the design:

1. **The catalog is the source of truth about the game's content**: what resources exist, who and what they
   show, and what has been decided about them. It is built from extraction plus human annotations in git.
2. **Recipes describe how an asset (or a group of assets) is made**: backend, conditioning, post-steps, gates.
   They are data, versioned in git, and assigned to catalog entries by selectors ("every resource showing
   `holmes` in `cape`").
3. **Every stage output is an artifact**, stored by content hash with a provenance record. Stages never write
   into packs.
4. **Selection is explicit**: for each pack slot, a lock file names the artifact that fills it. Gates and
   reviews produce the evidence; the lock is the decision.
5. **The pack is a build output** from the lock, validated against the engine contract before it is played.

## 6. Asset model

### 6.1 Resource identity

Every engine-visible thing gets a stable, path-independent **resource id**, and one function maps ids to pack
paths (the only code that knows the engine's layout):

| Kind | Id form | Example | Pack path |
|---|---|---|---|
| Background | `bg:<scene>` | `bg:051` | `scene_051/background@2x.png` |
| Room object | `obj:<scene>:<slot>` | `obj:077:012` | `sprites/scene_077/room_012/` |
| cAnim | `canim:<scene>:<index>` | `canim:001:008` | `sprites/scene_001/canim_008/` |
| Sprite set | `vgs:<name>[@<md5>]` | `vgs:nohat@3f2a…` | `sprites/nohat_vgs/` or `sprites/nohat_vgs/variants/<md5>-s0a0/` |
| Grade, geometry | `grade:<scene>`, `geom:<scene>` | | `scene_NNN/*.json` |
| UI, font, cursor, map | `ui:<name>` | `ui:map` | as today |

Each resource also carries its **1996 name** (`01HSCARF`) where one exists, because humans, play-test notes and
Linear refer to assets by it. Today the name-to-slot table exists only inside the r2c7 manifest's `layers`.

A **frame** is `<resource id>#<index>`. Frame indices are logic-visible, so a resource's frame count and native
frame rectangles are part of its identity and come from extraction.

### 6.2 Semantic entities

These are the new, first-class entities. They are the reason this doc exists.

```mermaid
erDiagram
    CHARACTER ||--o{ COSTUME : wears
    COSTUME ||--o{ IDENTITY_SOURCE : "locked by"
    RESOURCE }o--o{ APPEARANCE : contains
    APPEARANCE }o--|| COSTUME : "shows"
    RESOURCE }o--|| LOCATION : "set in"
    RESOURCE ||--o{ FRAME : has
    FRAME ||--o{ ANNOTATION : "view, held objects, notes"
    RESOURCE ||--o{ ANNOTATION : "objects to keep, story truths"
```

- **Character**: `holmes`, `watson`, `mycroft`, `lestrade`, … plus "extras" for one-off NPCs.
- **Costume**: a character's look in a part of the story (`holmes/cape`, `holmes/gown`, `holmes/evening`,
  `holmes/sailor`, `watson/street`, `watson/indoor`, `watson/bare_head`). Today these are strings in
  `canim.py`'s `plan.json`.
- **Appearance**: "resource R shows costume C", optionally restricted to a frame range and a region (a cAnim
  can show Holmes and Watson together; a room object can show a crowd). Most links can be proposed
  automatically from palette index ranges and VGS names, then confirmed by a person once.
- **Location**: a room or room group with its lighting (feeds grades and the story guide's "darkness that is a
  puzzle").
- **Identity source** (versioned): whatever pins down how a costume looks, in a form a backend can consume.
  Kinds, all behind one interface:
  - `reference_set`: approved images (turnaround, face close-up, costume detail), the plan's "cast sheet";
  - `lora`: a trained adapter for a given base model, with its training set as a child artifact;
  - `model3d`: a rigged or posed 3D model plus materials (the 3D pre-render route);
  - `palette`: the 1996 palette range and dominant costume colours, always present, used by gates.

  A costume may have several identity sources (one per backend family). Each is an artifact with provenance and
  an approval state. Regenerating an identity source invalidates everything generated from it, which is exactly
  what a consistency fix needs.
- **Annotation**: facts a human or a model established about a resource or frame: view (`back`, `front`,
  `three_quarter`), held objects, objects whose colour must not change, story truths ("the sheet covers the
  body", "lantern unlit until …"), known engine quirks. Today these are `BACK_KEYS`, `FRONT_KEYS`, `NOTES`,
  `OBJECTS`, `HAIR` in `canim.py` and prose in `docs/story-guide.md` and `docs/npc-inventory.md`.

### 6.3 Where the catalog lives

Two layers, merged at load:

- **Extracted facts** (generated, git-ignored, rebuilt by `extract`): resources, frames, native rectangles,
  palettes, 1996 names, md5 variants. Stored as `work/catalog/extracted.sqlite` (or JSON per scene; size is
  small either way).
- **Annotations** (hand-written or reviewed, in git): `catalog/characters.toml`, `catalog/appearances.toml`,
  `catalog/annotations/<scene>.toml`. These contain ids, names and words, never pixels or extracted text, so
  they are safe for git under the existing rule.

Example:

```toml
# catalog/characters.toml
[holmes]
name = "Sherlock Holmes"
costumes = ["cape", "gown", "evening", "sailor", "opium"]

[holmes.cape]
palette_hint = "1996 indices 0x40-0x4F"      # from extraction; checked by the palette gate
identity = { reference_set = "idsrc:holmes-cape@3", lora = "idsrc:holmes-cape-lora@1" }

# catalog/appearances.toml
[[appearance]]
costume = "holmes/cape"
resources = ["vgs:svgawalk", "canim:001:001", "canim:001:008", "canim:002:*"]

# catalog/annotations/055.toml
["canim:055:000"]
view = { "0" = "back" }
keep_colour = []
story = ["Holmes reads the letter; the letter stays legible as a white sheet"]
```

`remaster catalog` answers the questions the hand-over had to answer by audit: *which resources show
`watson/indoor`?*, *which have no accepted redraw?*, *which frames are back views?*

## 7. Pipeline stages and their interfaces

Stages keep the existing contract (`NAME`, `plan(cfg, args) -> [JobSpec]`, `run_job(cfg, params, fp) -> dict`),
so the runner, queue and delegate tooling carry over. What changes is what they read and write: catalog in,
artifacts out.

| Stage | Input | Output artifacts | Existing code it absorbs |
|---|---|---|---|
| `extract` | game files | catalog (extracted layer), `native` frames | `stages/extract.py`, `extract_rosetattoo_*.py`, VGS variant md5s |
| `annotate` | catalog, optional VLM | proposed annotations (for review), never auto-merged into git | view notes in `canim.py`, `npc-inventory.md` |
| `prepare` | native frames, plates | `control` artifacts: de-dithered frames, depth, edges, 1996 masks, plates, driving pictures | `stages/prepare.py`, `dedither.py`, `plates.py`, `work/mattes/prep.py`, `pc_gen.depth_maps` |
| `identity` | catalog costume, selected native frames, recipe | `identity_source` artifacts (reference sets, LoRAs, 3D models) | `canim.py refs`, `npc_cast.py`, `backcast.py`, `stillsheet.py` |
| `generate` | controls, identity sources, recipe | `raw` artifacts (frames or sequences, unmatted) | `pc_gen.py gen`, `imagegen.py`, `stages/redraw_bg.py`, ESRGAN, the 3D pilot |
| `post` | raw, controls, catalog | `final` artifacts: matted, colour-matched, graded master, contact shadow, `frames.json` fragment | `lib.gen_figure`, `lib.held`, `lib.colour_match`, `contact_shadow.py`, `matte_layer.py`, `rematte.py` |
| `gate` | any artifact plus its references | `gate_result` records attached to the artifact | `sprite_test.py` metrics, `lib.gates`, `stages/qa.py`, [`occlusion_gate.py`](https://github.com/tslmy/holmes-rose-tattoo-2026/blob/585d1239c034a7a4ac6b7881900e193058090a77/tools/occlusion_gate.py), [`sprite_halo_audit.py`](https://github.com/tslmy/holmes-rose-tattoo-2026/blob/585d1239c034a7a4ac6b7881900e193058090a77/tools/sprite_halo_audit.py) (both removed in the prune; to be restored as gates) |
| `select` | candidates with gate results, review answers | updates to `pack.lock` (proposed, then committed) | `release_picks.py`, review queue |
| `pack` | `pack.lock`, artifact store | immutable pack folder plus manifest v2 | `layer_pack.py`, `stages/assemble.py`, `build_remaster_pack.py`, `typeset.py` |
| `conform` | pack, engine contract | conformance report (what the engine will draw, per frame) | `sidecars.py`, `work/audit/audit_fallback.py` |
| `smoke`, `playtest` | pack, engine binary | reports | `smoke_rosetattoo_scenes.py`, `playtest_*.py` |
| `release` | pack, reports, approvals | release bundle (pack, engine build id, report, lock) | `build_release_pack.py` |

Background-specific stages (`brief`, `redraw-bg`, `geometry`, `clean-plates`) stay as they are and become
recipes over the same artifact model. They are the most mature part and are not where consistency problems
come from.

### 7.1 The artifact

```jsonc
// work/store/meta/<artifact id>.json        (artifact id = sha256 of the canonical record below)
{
  "kind": "final",                  // native | control | identity_source | raw | final | gate_result | pack
  "subject": "canim:001:008",       // resource id, costume id, or scene
  "frames": [0, 47],                // range covered, for frame/sequence artifacts
  "recipe": "recipes/hero-canim-vace.toml@<git sha>",
  "stage": "post",
  "inputs": ["<artifact id>", "..."],       // controls, identity sources, raw
  "backend": { "name": "comfy-wan-vace", "model": "wan2.1-vace-14b-q4", "weights": "sha256:…",
               "lora": ["lightx2v@sha256:…"], "seed": 1234, "params": { "steps": 6 } },
  "host": "gaming-pc", "created": "2026-12-08T05:00:00Z", "duration_s": 512,
  "files": { "frame_000@2x.png": "sha256:…", "...": "...", "frames.json": "sha256:…" },
  "code": "<git sha of tools/>"
}
```

- Files are stored once by hash under `work/store/objects/`, so cloning a pack or keeping old candidates costs
  only what is new (this replaces both APFS clones and backup folders).
- The job fingerprint in `jobs.py` already hashes inputs and settings; it becomes the artifact's
  **input key**. A finished job with the same input key is a cache hit, as today.
- `gate_result` artifacts point at the artifact they judge, so re-running a gate with new thresholds never
  touches the pixels.

### 7.2 Recipes

A recipe is a TOML file in `recipes/` that says, for a set of catalog subjects, how to make them:

```toml
# recipes/hero-canim-vace.toml
selector = { appearance = ["holmes/*", "watson/*"], kind = "canim" }
unit = "sequence"                      # frame | sequence | group
identity = "reference_set"             # which identity source kind the backend consumes

[prepare]
controls = ["depth", "native_mask", "dedither"]
pad_native_px = 8

[generate]
backend = "comfy-wan-vace"
window = { max_frames = 81, overlap = 9 }
prompt = "prompts/hero-canim.md"       # template; view, held objects and keep_colour come from annotations

[post]
steps = ["segment_matte", "held_objects", "colour_match_per_sequence", "neutral_master", "contact_shadow"]

[gates]
required = ["frame_size", "flicker<=1.3", "crawl<=1.5", "identity>=0.82", "pose>=0.7", "palette"]
fallback = "recipes/canim-esrgan.toml"
```

Prompt text that is now spread over Python constants (`PROPS`, `STILL`, `BACK`, `FRONT`, `HAIR`) becomes a
template plus annotation-driven clauses, so the same rule ("a back view stays a back view") applies to every
backend and every asset.

### 7.3 Pack lock and build

```toml
# packs/r3.lock.toml     (in git: ids and hashes only, no pixels)
base_contract = 1
scale = 2
engine = "scummvm-fork@fe2615c73"

[slots]
"bg:051"          = "a3f9…"       # artifact id
"canim:001:008"   = "7c01…"
"vgs:svgawalk"    = "5e2d…"
"vgs:nohat@3f2a…" = "5e2d…"       # one artifact can fill several slots (the ambiguous VGS names)
"canim:092:*"     = "native-2x"   # explicit: upscaled 1996 art, with the reason below

[reasons]
"canim:092:*" = "lab close-ups not yet restyled (shelved hand-over, 97 cAnims)"
```

`remaster pack build packs/r3.lock.toml` hard-links (or clones) files from the store into
`generated/<pack>/`, writes sidecars and the manifest, and refuses to write into an existing folder. Every slot
the catalog knows about must appear in the lock, explicitly, even if its value is `native-2x`. That turns "97
cAnims were silently never restyled" into a visible line in a reviewed file.

Manifest v2 records the lock hash, contract version, engine build and, per slot, the artifact id. That makes
the provenance audit in the hand-over a lookup.

## 8. Generation backends

### 8.1 Interface

```python
class Backend(Protocol):
    name: str
    unit: Literal["frame", "sequence", "group"]
    consumes: set[str]            # control kinds and identity source kinds it can use
    hosts: list[str]              # where it can run: "mac", "laptop", "gaming-pc"

    def available(self, cfg) -> bool: ...
    def estimate(self, job) -> Cost: ...          # seconds, VRAM, disk; the runner schedules on it
    def submit(self, job: GenJob) -> Handle: ...  # job = subject, controls, identity sources, params, seed
    def collect(self, handle) -> RawResult: ...   # files + backend metadata for the artifact record
```

**Transports** are separate from backends: `local` (in process or subprocess), `http` (the laptop's image
server, today's `[image.backends.*] tool = "http"`), `ssh` (the gaming PC: push job folder, run, pull results;
today's `lib.push/run_pc/pull`). Host addresses, users and key paths move into `remaster.toml` /
environment, out of code.

### 8.2 Units of work, and why "group" matters

| Unit | Consistency it can guarantee | Backends |
|---|---|---|
| `frame` | none across frames; needs temporal post-processing or a strong identity source | ESRGAN and other SR, image edit (FLUX klein, Qwen edit), Z-Image ControlNet |
| `sequence` | within one animation | Wan VACE (windowed), future image-to-video, frame SR with temporal stabilisation (`temporal_upscale_rosetattoo_sprites.py`) |
| `group` | across every resource of one costume | 3D pre-render (one model, many poses and cameras), LoRA-conditioned video/image runs scheduled together, any model taking many references at once |

The cross-asset problem (goal 1, level 2) cannot be solved inside a resource-level unit. The architecture
offers two ways, and the consistency study can pick either per character:

1. **Shared identity source, independent jobs.** All jobs for `holmes/cape` consume the same versioned
   identity source (reference set or LoRA) and the same seed policy and colour target, and pass an identity
   gate against it. Cheap, parallel, works with any backend that accepts references.
2. **Group generation.** One job produces every resource of a costume (3D: one model rendered to every frame's
   pose; video: reference-locked batch with shared latents or keyframes). Strongest guarantee, more coupling.

Either way, the planner groups jobs **by costume**, not by room or by pipeline script, and the colour match
moves from "one Lab transform per animation" (`lib.colour_match`) to "one target per costume, then the room
grade", so the same coat has the same base colour everywhere.

### 8.3 How each family fits

| Family | Unit | Identity source | Typical role |
|---|---|---|---|
| Neural upscaler (ESRGAN) | frame | palette only | Baseline and fallback for every slot; fidelity reference for gates |
| Image edit / img2img (FLUX klein, Qwen edit) | frame | reference set | Backgrounds (L2 edit), identity-source creation, single stills, fixes |
| Image-to-video (Wan VACE, successors) | sequence | reference set, LoRA | Walks, talks, cutscenes; the current hero route |
| 3D pre-render | group | model3d | Props and room objects today (`work/3d-pilot`), candidate for characters |
| Hybrids | any | any | e.g. 3D render as the control for a video model; a recipe can chain backends through `control` artifacts |

A new model (the "stronger image-to-video model" the shelving note waits for) is one adapter plus a recipe.
`remaster trial <recipe> --subjects costume:holmes/cape --limit 5` produces candidates beside the current ones,
and the gate report compares them on the same metrics.

## 9. Quality gates

### 9.1 Interface and result

```python
class Gate(Protocol):
    name: str
    level: Literal["frame", "sequence", "identity", "scene", "pack"]
    def applies(self, artifact, catalog) -> bool: ...
    def run(self, artifact, refs) -> GateResult: ...   # refs: native frames, identity source, neighbours

@dataclass
class GateResult:
    gate: str; artifact: str; verdict: Literal["pass", "fail", "unknown"]
    score: float | None; threshold: float | None; detail: dict; gate_version: int
```

`unknown` (a VLM timed out, a reference is missing) is never a pass; the selection policy decides whether it
blocks. Thresholds live in recipes and are calibrated against the ESRGAN baseline (as the flicker and crawl
ratios in `lib.gates` already are: ratio to the upscaled 1996 sequence).

### 9.2 Catalogue of gates

| Level | Gate | Measures | Status |
|---|---|---|---|
| frame | `frame_size`, `origin_caps` | engine size and extent rules (sidecar v1 caps) | exists in `sidecars.py`, `layer_pack.py` |
| frame | `pose` | silhouette/keypoint agreement with the 1996 frame | partial (`sprite_test.py`) |
| frame | `view` | back/front matches the annotation | new (was the reason for `BACK_KEYS`) |
| frame | `halo`, `held_objects` | matte edges, held objects kept | existed ([`sprite_halo_audit.py`](https://github.com/tslmy/holmes-rose-tattoo-2026/blob/585d1239c034a7a4ac6b7881900e193058090a77/tools/sprite_halo_audit.py), removed in the prune; LMY-140 held-object rule is in `stages/assemble.py`) |
| sequence | `flicker`, `crawl` | temporal delta and warped high-frequency error vs the 1996 sequence | exists (`sprite_test.py`, `lib.gates`) |
| sequence | `loop_seam` | first vs last frame of cyclic walks | new (walks padded to 4k+1 in `pc_gen.py`) |
| identity | `face_similarity` | face embedding vs identity source, per frame and across resources | new, needed for level 2 |
| identity | `costume_palette` | dominant costume colours vs the costume target | new |
| identity | `cross_resource` | the same costume compared across all its accepted resources (the "line-up" check) | new; also produces the line-up contact sheet for review |
| scene | `objects`, `order`, `warp`, `protected`, `vlm`, `floor` | background gates | exists (`stages/qa.py`) |
| scene | `occlusion` | walk-behind order in engine captures | existed ([`occlusion_gate.py`](https://github.com/tslmy/holmes-rose-tattoo-2026/blob/585d1239c034a7a4ac6b7881900e193058090a77/tools/occlusion_gate.py), removed in the prune) |
| scene | `story` | story-guide truths, as VLM questions generated from annotations | partial |
| pack | `conformance` | every slot loads and is drawn as an override (no silent 1996 fallback) | exists as a one-off (`work/audit/audit_fallback.py`); becomes standard |
| pack | `smoke` | 80/80 scene starts | exists |
| pack | `playtest` | scripted and natural play-throughs | exists (Phase 6 tooling) |

### 9.3 Human review

Unchanged in spirit: provisional defaults, `review/queue.json`, Linear "Needs approval" issues, the
`linear-sync` job. Two additions:

- The unit of review becomes the **costume line-up** (all resources of `holmes/cape` side by side, one frame
  each, plus a motion strip per sequence) rather than single assets. Approving the identity source and the
  line-up covers dozens of resources at once.
- Selection writes a *proposed* lock diff; accepting it is the review action. That gives a natural diff to look
  at ("these 41 slots change artifact").

## 10. Engine contract

- **One engine source.** Pick one fork branch as the release line and make the submodule point at it. Today the
  submodule (`claude/sherlock-playtest-input`) and the validated binary (`work/engine/src-darts`,
  `claude/darts-hires`) differ.
- **Spec in the repo**: `docs/sidecar-format.md` stays the format spec; a new section "Resolution rules" moves
  in the fallback rules from `docs/shelved-2026-12.md` (missing file, size rule, `graded` requirement for person
  sprites, md5 variants, transparent pixels show the plate, `active_bg_shape` drawing).
- **One resolver, two implementations.** The Python `conform` stage implements the same resolution rules as
  `screen.cpp` and reports, per slot and frame, *override* or *1996 fallback, because …*. Synthetic fixture
  packs (allowed in git) are run through both the Python resolver and the engine in a headless test, so the two
  cannot drift.
- **Versioning** as today: `version` per sidecar, `sidecar_format` and `runtime_contract` in the manifest,
  engine ignores what it can't read. The lock names the contract version it targets.

## 11. Storage, hosts and operations

```
repo (git)                         local only (git-ignored)
├─ tools/remaster/   code          ├─ scummvm/            game files
├─ catalog/          annotations   ├─ work/catalog/       extracted catalog
├─ recipes/          recipes       ├─ work/store/objects/ content-addressed files
├─ prompts/          templates     ├─ work/store/meta/    artifact records
├─ packs/*.lock.toml locks         ├─ work/state/         jobs.sqlite, logs (as today)
├─ docs/             specs         └─ generated/<pack>/   built packs (disposable)
└─ scummvm-src/      engine
```

- **Garbage collection** by reachability: anything reachable from a committed lock, a pinned trial or an
  identity source in use is kept; the rest can be pruned through a review item (plan rule: never delete
  without approval). Old pilot trees stay where they are, outside the store.
- **Hosts**: Mac (orchestration, catalog, post, gates, pack build, engine), second laptop (LLM, FLUX server),
  gaming PC (ComfyUI, video, mattes). The runner already serialises jobs; it gains a per-host lane so the PC
  and the laptop can work at the same time, each one job at a time.
- **Delegation** (`remaster delegate`, OpenCode on local models) is unchanged and is how most of the migration
  code should be written: each migration step below is sized to be a set of delegate tasks with an acceptance
  test.

## 12. Migration plan

Principle: every step leaves a playable pack, and r2c7 stays reproducible from the store until a successor
passes the same checks.

| Step | Work | Exit criterion |
|---|---|---|
| **M0. Land the cleanup; bring production code under git** | Cleanup thread removes dead code. Move `work/gaming-pc-canims/` and the other r2c scripts into `tools/remaster/legacy/` as-is, with hosts, keys and pack paths moved to config. No behaviour change. | `git status` clean of production scripts; `canim.py` runs from the repo against r2c7 without the wrapper. |
| **M1. Catalog** | `extract` writes the extracted catalog with resource ids and 1996 names. Import the r2c7 manifest's `hero_canims`, `npc_canims`, `room_people` tables and `plan.json` costumes as `catalog/appearances.toml`; import `BACK_KEYS`, `FRONT_KEYS`, `NOTES`, `OBJECTS` as annotations. `remaster catalog` queries. | `canim.py` reads view notes and costumes from the catalog; the query "resources with no restyle" reproduces the hand-over's 97 cAnims. |
| **M2. Artifact store and lock** | `store` module; ingest r2c7 into the store (one artifact per slot, provenance marked `imported`, layer source from the manifest). Write `packs/r2c7.lock.toml`. `remaster pack build`. | Building from `r2c7.lock.toml` gives a pack byte-identical to `generated/playable-overrides-2x-sprites-r2c7` (excluding manifest), and smoke 80/80. `layer_pack.py` retired. |
| **M3. Backends and transports** | `Backend` protocol; adapters for ESRGAN, the laptop HTTP server, ComfyUI-over-SSH (Wan VACE, Qwen edit, SAM/ViTMatte), and the 3D pilot renderer. New jobs write artifacts with full provenance. | One cAnim regenerated through the adapter matches the legacy script's output within gate tolerance; its artifact record names model weights and seed. |
| **M4. Identity first-class** | `identity` stage and identity source artifacts; costume-grouped planning; `face_similarity`, `costume_palette`, `cross_resource` gates; line-up review sheet. **This is where the consistency study's chosen route plugs in.** | For one costume (proposed: `holmes/cape`), all resources regenerated from one identity source pass the identity gates, and the line-up passes Ming's review. |
| **M5. Gates and conformance as standard** | `Gate` protocol over all existing checks; `conform` replaces `audit_fallback.py`; pack build refuses a lock with failing required gates unless the slot has a recorded reason. | Release candidate built from a lock with zero unexplained fallbacks; smoke and play-test pass. |
| **M6. Retire Pipeline B and duplicate stages** | Remove `legacy/` scripts as their recipes replace them; fold `hero-walks`, `hero-poses`, `npcs`, `props` stages into recipes. | No code path writes into `generated/` except `pack build`. |

M0 to M2 are mechanical and low-risk (mostly delegate work). M3 and M4 can overlap with the consistency
study's pilot: the pilot can run on legacy scripts and its outputs be ingested later, since ingestion is a
supported path from M2 onward.

## 13. Alternatives considered

- **Keep the scripts, add discipline.** Cheapest, but it leaves the cross-asset problem without a home: there is
  still nothing that knows two resources show the same costume. Rejected.
- **Adopt DVC (data versioning) for the store and pipelines.** DVC gives content-addressed storage and
  stage caching, which overlaps sections 7.1 and 7.3. But its unit is files and directories declared in YAML,
  not 70k catalog-addressed frames with gate results, and the existing queue already does stage caching.
  Worth revisiting for remote backup of the store only.
- **Dagster / Prefect.** Asset-oriented scheduling is a good conceptual fit, but they bring a server and a UI to
  a three-machine, one-GPU-each setup that already has a working runner and Linear for review. Rejected for
  now; the asset/artifact split here would map onto Dagster later if needed.
- **ComfyUI as the pipeline.** It is the right runtime for the video and matting models on the PC, and stays
  behind the ComfyUI adapter. As the orchestrator it has no catalog, no provenance and no gates. Rejected as
  the top level.
- **One pack per route and pick the best pack.** Hides per-asset choices. The lock lets every slot use the best
  route.

## 14. Risks

| Risk | Mitigation |
|---|---|
| Migration stalls and two systems live side by side for good | M2's byte-identical r2c7 rebuild is the commitment point; after it, new work only lands through the store. |
| Appearance tagging (about 3,200 resources) is laborious | Propose links automatically (palette ranges, VGS names, r2c7 layer tables, a VLM pass) and review in batches by costume. The r2c7 manifest already names 1,115 of them. |
| Identity gates are noisy on 100-px figures at 2x | Calibrate on accepted and rejected r2c7 assets first; keep `unknown` distinct from `pass`; use gates to rank, and the line-up review to decide, until calibrated. |
| Store size | Dedup by content; GC by reachability; the r2c7 import costs about 4 GB once. Disk floor checks stay in the runner. |
| GPU non-determinism makes "reproducible" mean less than it sounds | Keep the produced bytes; record everything needed to re-derive; never promise regeneration of identical pixels. |
| Over-engineering a hobby project | Scope is set by the three pains (consistency, provenance, swapping backends). No server, no new scheduler, reuse `jobs.py` and `runner.py`. |

## 15. Questions for the review

1. **Group generation vs shared identity source**: should the architecture treat group generation (one job,
   many resources) as the default for characters, or as an option per costume? The consistency study's pilot
   should answer it; the design supports both.
2. **Release engine line**: which fork branch becomes the single release line (`claude/darts-hires` is what
   r2c7 was validated on)?
3. **Annotation ownership**: are annotations reviewed like code (PRs) or written by agents directly on
   `claude/integration` with a later review? Proposed: agents commit, Ming reviews costume line-ups rather
   than TOML.
4. **Scale target**: the plan says sprites at 2x first, 4x later. Should the store and lock assume mixed scale
   from the start (proposed: yes, the sidecar format already allows it)?
5. **First costume for M4**: `holmes/cape` (largest, most visible) or `watson/street` (where the scarf flicker
   was first seen)?

## Appendix A. Where today's code goes

| Today | Becomes |
|---|---|
| `tools/remaster/jobs.py`, `runner.py`, `review.py`, `linear_sync.py` | kept; jobs gain an artifact output and a host lane |
| `tools/remaster/stages/common.py` `fingerprint`, stamps | artifact input key; stamps replaced by artifact records |
| `tools/remaster/stages/{extract,prepare,brief,redraw_bg,geometry,qa,clean_plates}.py` | kept as stages, outputs become artifacts |
| `tools/remaster/stages/{hero_walks,hero_poses,npcs,props,sprite_test}.py` | folded into recipes; metrics move to gates |
| `tools/remaster/stages/assemble.py`, `tools/build_remaster_pack.py`, `tools/layer_pack.py` | `pack` stage from a lock |
| `tools/remaster/sidecars.py` | kept; joined by the `conform` resolver |
| `remaster.toml` `[image.backends.*]` | backend adapter configuration |
| `work/gaming-pc-canims/lib.py` (SSH, push/pull) | `ssh` transport |
| `work/gaming-pc-canims/pc_gen.py` | ComfyUI adapter's remote worker (in git) |
| `work/gaming-pc-canims/canim.py`, `walkset.py`, `roomobj.py`, `*walk.py` | recipes plus shared `post` steps |
| `canim.py` `BACK_KEYS`, `FRONT_KEYS`, `NOTES`, `OBJECTS`, `HAIR`; `plan.json` costumes | `catalog/annotations/*.toml`, `catalog/appearances.toml` |
| `work/gaming-pc-canims/helpers/*.py` one-off fixes | a `fix` recipe kind (a scripted edit on an artifact, producing a new artifact with the script as provenance) |
| `work/audit/audit_fallback.py` | `conform` stage |
| `work/r2c7-*-backup/` | unnecessary once the store exists; kept on disk under the existing "don't delete" rule |
| r2c7 `manifest.json` `layers` | imported into the catalog (names, appearances) and the store (provenance `imported`) |
