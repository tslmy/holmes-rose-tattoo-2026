# Rose Tattoo remaster: state when shelved (2026-12-05)

The user shelved the project on 2026-12-05, to revisit when a stronger image-to-video model is available. This
page is the hand-over: what the r2c7 pack is, what is still wrong, how the engine decides what reaches the screen,
and where to start again.

## The build

- Pack: `generated/playable-overrides-2x-sprites-r2c7` (git-ignored). Engine: `scummvm-phase5-fin` (fork commit
  `fe2615c73`, branch `claude/darts-hires`). Run command: `docs/reproducing.md` §3 and Linear LMY-161; a fish/zsh
  helper that loads a play-through save is in the session log of 2026-12-05 (`rt SAVE [SCENE]`).
- Full smoke test: 80 of 80 (`work/r2c7/final13/report.json`).
- Natural play-through: `docs/playtest-story.md` (eighteenth pass and the twelve audit rechecks after it).
- Review request: LMY-161 ("Needs approval").

## What was done in the last stretch (2026-12-04/05)

Details are in `docs/r2c-review.md` (items after 38) and `docs/playtest-story.md`. In short: the camera and floor
safe in room 51, the sailor disguise, an audit of older art issues (title sky, map, Diogenes light, rope, lever,
pedals, felt, blanket, morgue and cot edges), 29 NPC and hero-costume walk/turn sets redrawn (LMY-186), Mycroft in
bed (77), Holmes's bow and the knighting head (56), the evening dress, the morgue's right-hand body, and the
ambiguous VGS variants (below).

## How the engine decides what you see (learned the hard way)

Read from `work/engine/src-darts/engines/sherlock/screen.cpp`:

1. **Whole-frame fallback to 1996 pixels** happens when the override frame is not used:
   - missing file;
   - wrong size: without a per-frame entry in `frames.json` the PNG must be exactly 2x the native frame; with an
     entry it may be up to (native + 128) x 2 (`hiresSidecarExtentOk`);
   - **person sprites in palette-safe mode** (walk/turn VGS sets) need `frames.json` with `"graded": true`, or the
     engine looks for per-palette `variants/.../palettes/<md5>/palette.bin` and otherwise draws native pixels
     (`queueRoseTattooHiresPersonSprite`). The sailor walk and 29 NPC sets lacked this until 2026-12-05;
   - **five ambiguous VGS names** (`htuprigh`, `jtdownrg`, `jtright`, `jtuprigh`, `nohat`) exist with different
     bytes in VGS.LIB and WALK.LIB. The engine never uses the bare folder for them; it looks in
     `sprites/<res>/variants/<md5 of the decompressed stream>-s0a0/` (frames + `frames.json`). The md5s are
     computed by `tools/extract_rosetattoo_vgs_variants.py`; both variants now hold the redraw. This is why Watson
     bare-headed looked 1996 in scene 56 even after its redraw.
2. **Transparent override pixels** inside the native outline show the hires room plate, not 1996 pixels (the
   sprite layer claims them). So cutting an object to its shape is safe.
3. **Blocky 1996 look inside a loaded override** means the override itself is an upscale or a partial redraw (the
   old 82WPIPEC, 15PBUTT, 77MTALK). No engine setting fixes that; it needs a redraw.
4. `active_bg_shape` objects are drawn into the scene; several fixes "plate-filled" their 1996 outline (harmless
   given rule 2, and sometimes it hid baked-in leftovers). Hidden/animated objects never need it.

## Audit (`work/audit/audit_fallback.py`)

- Rule 1 for room objects and cAnims: **no frame fails to load** (2942 resources checked). VGS sets without a sidecar
  are only UI, map and darts sets, which draw through other paths.
- Pixel tests cannot tell a restyle from an upscale reliably: a colour-matched video restyle of a dark suit scores
  like an upscale on both a colour-distance and a fine-detail test (`work/audit/audit1*.json` are kept as a negative
  result). Use provenance instead: the pack manifest's layers list what each pipeline produced.
- By provenance, **97 cAnims (3831 frames) were never restyled** (`work/audit/untouched_canims.json`): the lab-table
  close-ups in scenes 92-98 (Holmes's hands and glassware, 85 cAnims), the card close-ups in 71/81 (15) and the
  Baker Street opening `01OPEN`. They draw as clean 2x upscales of the 1996 art.

## Known open issues

- **Outro Watson `82WPIPEC`** (`scene_082/canim_000`, 95 frames): a mix of redrawn and blocky 1996 pixels. It is in
  `docs/kept-cutscenes.md` as "pipe close-up, no figure matte", but it shows Watson at the desk and the user noticed.
  Prepared but not run: mattes made from the 1996 alpha (`work/mattes/scene_082/canim_000/`), wrapper
  `canim7.py` (points `lib.PACK` at r2c7, since `lib.PACK` is r2c6), costume `watson_indoor`. Rerun
  `canim.py prepare 82:0:watson_indoor`, `refs`, `gen`, `post`, then copy `work/gaming-pc-canims/sprites/scene_082/
  canim_000/` into the pack.
- **Character consistency across animations** (the user's main concern): every walk, talk and cutscene was generated
  separately (Wan 2.1 VACE 14B Q4 on a 12 GB card, Qwen image edit for references), so faces and costumes drift
  between them, and some animations shimmer. A systematic fix is one locked identity per character (a reference
  set or LoRA) and regenerating all of that character's resources together with a face-similarity gate. This is the
  thing to redo with a newer model.
- **Provisionally accepted** (user not yet confirmed; listed in LMY-161): the knighting sword (the old blocky blade),
  a lapel patch and chin strip in the knighting, soft morgue sheet edges, pale ticks under a cot in 53, a smear and
  strands round Mycroft's papers and trousers in 77.
- The 97 untouched cAnims above, and the room objects classed "kept as r2c7" in `docs/npc-inventory.md`.

## Where things are

- Pipelines (all git-ignored, under `work/gaming-pc-canims/`): `canim.py` (hero/NPC cAnims), `roomobj.py` (room-object
  people), `walkset.py` (walk and turn sets), `opiumwalk.py`/`coatwalk.py` (single hero walks), `helpers/pcedit.py`
  (image edits of backgrounds, objects and the map), `helpers/roomcut.py` (cut objects to their shape),
  `pc_gen.py` (runs on the PC; walk cycles now padded to 4k+1 frames). `lib.PACK` is r2c6: scripts that write the
  pack must name r2c7 themselves (`walkset.py` does; `canim.py` needs the wrapper).
- Gaming PC: ComfyUI on E: (`E:\shcrt-pilot\ComfyUI_windows_portable`, port 8199), restart with
  `helpers/comfy_restart.py`. Models: Wan 2.1 VACE 14B Q4 GGUF + lightx2v LoRA, Qwen image edit, SAM 2.1 + ViTMatte
  for mattes.
- Backups of everything replaced in the pack: `work/r2c7-*-backup/` (bgfix, overlay-cut, walkset, opium,
  room-people-backup2), and r2c6's original walk frames in `work/r2c6-walkset-originals/`.
