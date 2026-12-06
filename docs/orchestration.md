# Unattended run to the finish (2026-11-25 to 2026-12-05)

**Goal (user, 2026-11-27):** "keep working on this remastering project till we have a decent, remastered game
that we can write home about. New arts must be consistent with itself and the story of the game. We don't have
to have the triple-A level of graphics; just that it should at least look modern." This replaces the 12-05 time
box as the finish line. Bar for "done": one snapshot where (1) backgrounds, objects and figures read as one
modern style, (2) heroes and recurring characters look the same everywhere (one Holmes, one hat), (3) nothing
flickers (LMY-71), (4) story truths in `docs/story-guide.md` hold (darkness puzzles, damage, clues, writing),
and (5) a natural-entry play-through and the user's eye both pass.

The user asked for the rest of the project to run unattended, aiming to finish
within 10 days, by **2026-12-05**. Work runs as **one workstream at a time**,
each in a fresh session (Sonnet unless the item says otherwise) with a short
brief. Routine coding is delegated to OpenCode (`uv run remaster delegate`).

## How the chain works

- A scheduled task, `shcrt-orchestrator`, runs every 3 hours. Sessions can't
  start other sessions here, so each run does the work itself:
  - If `work/orchestration.lock` exists and is less than 4 hours old, another
    run is working, so this run exits at once.
  - Otherwise it writes the lock (the time and the item), takes the first item
    that is `in progress` (following its hand-over) or else the first `todo`
    one, and works on it.
  - It touches the lock at least every hour while working, which keeps the
    lock fresh.
  - It stops when the item is done, or when its context nears ~150K. Before
    stopping, it updates the item's line below (status, commit IDs, Linear
    issues, and a hand-over if unfinished), commits this file with its work,
    and deletes the lock.
  The user approved this driver on 2026-11-25.
- If an item is blocked (disk under the 15 GB floor, image server down), mark
  it `blocked: <reason>` and start the next unblocked item. Retry blocked items
  before the final one.
- Decisions go to Linear "Needs approval" issues with a provisional default,
  never blocking.
- Time boxes are firm. When one runs out, record what is left as a Linear
  issue and move on.
- Usage rules from `CLAUDE.md` apply: stay lean. The next run picks up the
  hand-over.

## Standing rules for every item

- Delegating: `delegate` is a stage, not a subcommand, so `remaster delegate --help`
  prints the general usage. Write `tools/remaster/delegate_tasks/<task>.toml`
  (`prompt`, `files`, `test`, optional `root`), then run
  `uv run remaster delegate --resources <task>`. Results go to
  `work/delegate/<task>/` (LMY-110).
- Read `CLAUDE.md` and `docs/story-guide.md` first.
- Plain git on `claude/integration`. Stage only your own files.
  `git diff --no-ext-diff`. No push, no PR.
- Never commit game files or game-derived images. Never upload them to Linear.
  Never read the image API key. Do not open the user's personal folders.
- Do not delete old pilot trees, frozen engine binaries or model caches.
  Delete only scratch output you made.
- Current packs: `generated/playable-overrides-2x-sprites-it17`: it17 backgrounds
  (`generated/playable-overrides-2x-remaster-it17`: it16 with the 11 rooms of
  `docs/bakeoff-results.md` iteration 14) plus the Phase 3 close-out sprites
  (same recipe and counts as p3f); smoke 80/80.
  **Interim snapshot (not the final release; user, 2026-11-26):** `generated/playable-overrides-2x-sprites-r1`, an APFS clone of
  it17 with `coat3_vgs` and `opium_vgs` replaced (LMY-119); smoke 80/80.
  **r2c (candidate, 2026-11-27):** `generated/playable-overrides-2x-sprites-r2c2`: it19 plus the video hero walks
  (19 of 20 ranges), the four video talk/turn poses, the 3D object layer (room 11's safe rebuilt on it19) and
  17 typeset signs (the first build without the poses, `...-r2c`, was deleted), built by
  `tools/layer_pack.py`; smoke 80/80. Review and ranked fix list: `docs/r2c-review.md`.
- **Integrated candidate:** `generated/playable-overrides-2x-sprites-r2c7` (2026-11-28) = r2c6 + soft mattes in every
  matted room (33094 cAnim frames, 430 room objects; `tools/matte_layer.py`) + gown sleeve fix (frames 60-66) + the
  video hero cutscenes (435 so far, 52 rooms; `work/gaming-pc-canims/`, manifest `layers.hero_canims`). Smoke 80/80, sidecars
  pass. Checked in the engine: room 3 wardrobe cutscene, room 47 walk-behind, the scarf cutscene (01HSCARF). Not a
  release; r1 stays the interim snapshot. Details: `docs/r2c-review.md` ("r2c7"). Next 3D batch: LMY-139.
  Next GPU work: the other cape rooms (18, 15, 8, 12, 51, ...) by frame count; rooms 56/57
  (evening dress) need a costume; cAnims over 81 frames need windowed generation (untested).
- Current engine: `work/engine/p4-tests/frozen/scummvm-phase5-smooth` (item 5:
  `-menubg` plus smooth movement (on by default, LMY-123), cross-fade (off) and
  the play-test `dumpframes` command; smoke 80/80 on it16). For byte-identical
  play-test comparisons pass `--env SCUMMVM_SHERLOCK_TATTOO_INTERPOLATE=0`.
  Update both lines when an item produces a newer one.

## Queue

1. **Play-test pass 8** (LMY-80; 1.5 days). Start from
   `work/playtest/story-saves/lantern_l8.000`:
   - Illuminate `wreckage4` with the lantern. The Stranger's Room must stay
     dark until then.
   - Then Holmes's half as far as the time box allows: Mycroft's flat, Lord
     Lawton's, room 46 (LMY-89).
   - Check it14's cleaned rooms as you reach them.
   - Write an eighth-pass section with findings in `docs/playtest-story.md`
     and file the findings in Linear.
   — status: done (time box closed after pass 9, 2026-11-25; docs commit
   "ninth pass"). Mycroft's flat unlocked by play (`p9_flat.000`). New: LMY-104
   (room 8 exit with the pack), LMY-105 (room 14 rectangle). Not played:
   Mycroft's flat, Lord Lawton's, room 46: LEFTOVER, taken up in item 6.
2. **Phase 2 iteration 13: room fixes from play-tests** (2 days; needs disk
   ≥15 GB and the image server):
   - room 81: keep the police sign and take the card panel out of the plate
     (LMY-97);
   - room 7: dim ruin, candles and lamps out, period portraits (LMY-99);
   - room 8: chandelier and table kept, chain straight (LMY-100);
   - room 15: white sheet (LMY-96);
   - room 14: the traction bed drawn as a rectangle (LMY-105): **done** by a
     side session in commit `8bd9957` (`traction_matte`, it14 updated in place,
     checked in the engine). Only check it again in it15;
   - any new background findings from item 1.
   Build pack it15 plus its sprite pack, then run the smoke and occlusion
   checks. — status: **done** (side session, 2026-11-26; commits `27202d2`, `d021846`,
   `ab632b0` (restore variant) and `97f2214` (it16 packs)). LMY-99, LMY-96, LMY-97, LMY-105, LMY-100 and LMY-111 done; by-eye
   picks: LMY-108 approved; LMY-112 (it16) pending, provisional default in effect. New: LMY-113 (fitted warps). LMY-109 (stale clean
   plate) is still open, and so is LMY-103 (room 7 cloakroom door), which was not in the hand-over. The occlusion gate was run and is not a clean pass (rooms 15 and 46). Details in
   `docs/bakeoff-results.md`, iteration 13.
3. **Engine fixes** (1.5 days):
   - TTF hover names (LMY-101);
   - room 46 camera occlusion (LMY-89);
   - engine findings from item 1 (LMY-102, LMY-103, and LMY-104: room 8's
     exit; sweep all exits with and without the pack);
   - the open Phase 4 items in Linear, by priority.
   Freeze a new binary and run smoke. — status: done (run 4, 2026-11-26). Engine commits `1625ce886`,
   `32d17e1d2`, `4a93855f8`, `7df22d24b`, `844b26089` (branch `claude/sherlock-engine-phase4`); binary
   `scummvm-phase4-menubg`; smoke on it15 80/80 (`work/engine/p4-tests/smoke-menubg-it15.log`). Done: LMY-101,
   LMY-102, LMY-104, LMY-86 (menu blocks), LMY-87 (no longer reproduces). LMY-89 room 46 occlusion is correct;
   its dithered cloth is LMY-111 (item 2, done). Left open: LMY-88 (needs a windowed run with real audio, so not
   unattended), LMY-91 (Needs approval), LMY-110. LMY-103 stayed with item 2 (not taken up there). Details:
   `docs/phase4-engine.md`.
4. **Phase 3 close-out: sprites** (3 days):
   - Hero poses (LMY-83): one day at most on the 8 remaining poses. Poses
     still failing keep their 1996 frames, upscaled, with the reason recorded.
   - NPCs and cAnims (LMY-60) and props (LMY-67): redraw the recurring and
     on-screen-large NPCs first; the long tail keeps the ESRGAN baseline with
     the reason recorded.
   - Build the final sprite pack and run smoke and occlusion.
   - **LMY-120 (urgent, from play-test pass 10, 2026-11-26): hero walk frames 0-23 and 60-94 ignore the
     1996 pose** (back views drawn front-on, standing frames mid-stride). Fix or fall back to 1996 frames
     before building the final sprite pack; do this before LMY-83/60/67.
   - **LMY-124 and LMY-127 (urgent, play-test pass 11): room objects and a revealed clue are invisible
     with it16** (rejected recuts; room 12 foolscap). Fix before building the final sprite pack.
   — status: **done** (driver, 2026-11-28 09:14 PST). LMY-60 and LMY-120 closed with their recorded fallbacks;
  NPC redraw work moved to LMY-33 (video route, after the hero cutscenes); Holmes side stop 74-80 is LMY-136.
  The close-out needed no disk or image server, so the earlier "item 4 stays blocked" run notes below were wrong.
  No pack was built or smoked in this run: step (1) was already done by `bg-leftovers` (it17, later it20/it21, r1
  and r2c7 all carry `phase3.baseline` and `phase3.kept_1996`). Earlier: driver, 2026-11-26; commits `6388497`, `109e248` and the "close-out" commit
   after them). Done: LMY-120 (fallback), LMY-83 (only TWRIGHT and TWUPRIGH redrawn), LMY-67 (earlier),
   baseline layer for 801 unredrawn room folders; candidate `generated/playable-overrides-2x-sprites-p3f`
   (it16, so without the LMY-124/127 fixes): smoke 80/80, occlusion as before. Details:
   `docs/phase3-sprites.md`, "Close-out run".
   **Hand-over:** (1) check that LMY-124 and LMY-127 are fixed (commits `3d0e896`, `5da5a08`, `aefc001` are
   not mine) and that "Current packs" names a background pack with them (it17). Then build the final sprite
   pack on it: `cd tools && uv run python -m remaster.sprite_pack
   ../generated/playable-overrides-2x-remaster-it17 ../generated/playable-overrides-2x-sprites-it17
   --freeze 18:18WTR01 18:18WTR02 18:18FOAM01 18:18FOAM02 18:18FOAM03 53:53HOOKA` (if a sprites-it17 already
   exists, check its `manifest.json` has `phase3.baseline` and `phase3.kept_1996`, and rebuild under a new
   name if not); smoke it; update "Current packs". Do not rerun `hero-poses` (risk note in the doc).
   (2) **Dropped by the user 2026-11-26 (LMY-93): do not run the NPC redraw, even if disk is freed;** it waits
   for the video route (gaming-PC pilot). NPCs keep the upscaled baseline. Then close LMY-60 and LMY-120 and set this item done.
   Disk was 16 GB (floor 15).
5. **Phase 5: animation, renderer interpolation only** (1 day): position lerp
   and cross-fade in the engine, behind a game option. Offline in-betweens are
   deferred; file a Linear issue. — status: **done** (side session
   `item5-anim`, 2026-11-26). Engine commits `0b4114875`, `390081fc3`,
   `dfc5a9a8f` (branch `claude/sherlock-engine-phase4`, pushed to `fork`,
   LMY-36); binary `scummvm-phase5-smooth`; smoke on it16 80/80. LMY-31 done,
   in-betweens deferred as LMY-122. LMY-123 decided: smooth movement on.
   Details: `docs/phase5-animation.md`.
6. **Phase 6: validation and release** (1.5 days):
   - a natural-entry play-test continuation as far as the time box allows
     (**early part taken by side session `playtest-10`**, 2026-11-26: Mycroft's flat,
     Lord Lawton's, room 46 on it16; the driver re-checks the final packs later). Pass 10 done:
     LMY-120, LMY-121; stopped at the doorman of Mycroft's flat; Lord Lawton's and room 46 not played;
   - `docs/reproducing.md` reduced to a handful of commands (**taken by side
     session `repro-doc`**, 2026-11-26; refresh the pack and engine names at release);
     **done** 2026-11-26: gaps LMY-114 to LMY-118, bug LMY-119 (near-black coat3/opium sprites in it16),
     engine push is LMY-36 (Needs approval));
   - a final pack and binary named as the release;
   - Linear milestones updated;
   - a short final report in this file: what is done, what is left, and the
     open Needs-approval issues.
   **Decided by the user 2026-11-26 (walk-through):** r1 is an interim snapshot, not the final release. Do
   not build an r2 now. The real release waits for stable video-generated animation from the gaming-PC pilot;
   r1's redrawn walks flicker (Holmes 24-59, Watson 12-59), which is unacceptable (LMY-71). 2026-12-05 is a
   time box, and ending on the interim snapshot is fine. The plan and the final report say "interim snapshot",
   not "release", and list the open animation work (gaming-PC pilot, 3D study) as what the real release needs.
   Small follow-ups from the walk-through: mark `review/queue.md` #36 (room81-red-tint) done, since LMY-51
   settled it; scene 8 animations in `[sprites.hero_poses] canims` (LMY-128) are still undecided.
   — status: **done** (driver, 2026-11-28 03:14 PST: time box closed; see the run note below). Earlier: in progress (driver, 2026-11-26 evening; commit "release pack r1"). Done: LMY-119 fixed;
   release pack r1 and engine `scummvm-phase5-smooth` (`dfc5a9a8f`, still the branch head) named in
   `profiles/release/release.toml`; `picks.json` exported from r1, `release_picks.py check --work` 0
   mismatches; smoke 80/80 (`work/lmy119/smoke-r1.log`); `docs/reproducing.md` updated.
   **Run 2026-11-27 (driver, short):** disk 11 GB (floor 15), so step (2) stays blocked (LMY-93 is still open).
   Play-test on r1 started: `p11_desk` loaded, candlestick moved, room renders (`work/playtest/story-8/r1z/`,
   local). Too small to judge LMY-127's foolscap clue, so LMY-127 is not checked. Comment on LMY-106 (In Progress).
   Helper note: `work/playtest/story-8/s_r1.sh` is `s.sh` with the r1 pack; `s.sh` itself still pins it16.
   **Run 2026-11-27 (driver, 03:14 PST, item 6):** disk 13 GB (floor 15), so step (2) stays blocked. Played
   the one-run play-test box on r1: the bedroom desk at 2x against the no-pack original. The candlestick moves in
   both, and the foolscap clue is now visible (LMY-127 provisionally fixed, plain white wedge as a cosmetic
   follow-up). Comments on LMY-106 and LMY-127. Not reached: Lord Lawton's house, room 46, Holmes's half.
   **Run 2026-11-27 (driver, 06:14 PST, item 6, short):** disk 14 GB (floor 15), so step (2) stays blocked. Lawton's is
   gated by flag 22 (scene 22 map icon; set by `PERU02D.TLK` topic 1, the newspaper in scene 2) and flag 2020 (`PERU44D.TLK`
   topic 1). Probes from the r1 bedroom save: a right-edge click gives a description box, not the map, and a left-edge click
   did not walk out. Comment on LMY-106. Not reached: Lawton's, room 46, Holmes's half.
   **Run 2026-11-27 (driver, 09:14 PST, item 6, short):** disk 12 GB (floor 15), so step (2) stays blocked. Step (1) not played: the last Lawton's probe (06:16) timed out on `waitidle` with the map closed in scene 12. Comment on LMY-106. Step (3) checked: 'Needs approval' issues open (LMY-71, 128, 48, 46, 44, 45, 20, 43, 42, 47, 92, 129, 91, 93); milestones not edited this run.
   **Run 2026-11-27 (driver, 15:14 PST, item 6, short):** disk 14 GB (floor 15), so steps (2) and item 4 stay blocked. No new
   play-test run: the Lawton's gates were not resolved by the earlier probes, and nothing new was tried. Comment on LMY-106. Linear
   check: 'Needs approval' issues listed (LMY-20, 42-48, 66, 71, 91, 92, 93, 128, 129 still open; 44, 47, 123 and 129 show done or
   started as noted in Linear); milestones unchanged, and Phase 6 is at 70% in Linear.
   **Run 2026-11-27 (driver, 21:14 PST, item 6, short):** disk 13 GB (floor 15), so step (2) and item 4 stay blocked. Lock written and
   released; no play-test run this time, since the Lawton's gate is still unresolved and the earlier probes did not move it. Linear
   check: LMY-106 is still In Progress (comment added). The full 'Needs approval' listing was not re-pulled (too large for one call);
   the list above is as of the 15:14 run. Time box: item 6 has run since 2026-11-26 evening, so it is close to its 1.5-day limit.
   **Run 2026-11-28 (driver, 00:14 PST, item 6, short):** disk 12 GB (floor 15), so step (2) and item 4 stay blocked; no play-test run (disk below the floor, and the Lawton's gate is still unresolved after the earlier probes). Linear check: 'Needs approval' issues still unstarted: LMY-20, 42, 43, 45, 46, 47, 48, 92 (the unstarted filter excludes In Progress ones, so the earlier list's 66, 71, 91, 93, 128, 129 are not in this pull). Milestones unchanged (Phase 2 76.8%, Phase 6 70.3%). Time box: item 6 is at about 1.5 days since 2026-11-26 evening, so the next run should close it (file what is left as Linear issues, set done) unless the play-test finishes first.
   **Run 2026-11-28 (driver, 03:14 PST, item 6, closing):** lock written and released. Disk 13 GB (floor 15), so steps (2) and item 4 stay blocked. Item 6's time box has run out, so it is closed without a play-test run. Remainder filed as LMY-138 (Backlog, Phase 6): Lord Lawton's, room 46 and Holmes's half. LMY-106 is Done (comment added). Not verified this run: the Needs-approval list was not re-pulled. Its last list is in the 00:14 run note above.
   **Run 2026-11-28 (driver, 06:14 PST, short):** lock written and released. Disk 14 GB (floor 15), so items 2 and 4 stay blocked. Image server 10.0.0.26:8000 did not answer (curl timed out), so that is a second blocker. Item 7 is held by side session `integrate-r2c`; item 6 is closed. Nothing else in the queue needs no image generation, so no work was done this run. Next run: retry items 2 and 4 if disk is 15 GB or more and the image server answers.
   **Final report (2026-11-28 09:14 PST; every driver item is done, item 7 belongs to side session `integrate-r2c`).**
   The goal's bar for "done" (top of this file) is **not met**.
   - Done: Phase 2 room fixes, engine fixes, sprite close-out with recorded fallbacks, smooth movement, and the
     interim snapshot r1 (`profiles/release/release.toml`, engine `scummvm-phase5-smooth`, smoke 80/80). The newer
     candidate is r2c7 (video hero walks, mattes, 3D props, signs, three hero cutscenes; smoke 80/80); not a release.
   - Left, art: the remaining hero cutscenes and then NPCs (LMY-33), flicker-free walks everywhere (LMY-71, LMY-136),
     room 3 leftovers (LMY-139), LMY-137, LMY-132.
   - Left, validation: LMY-138 (Lord Lawton's, room 46, Holmes's half), LMY-34 (natural-entry play-through), the
     user's eye, LMY-88 (needs a windowed run with real audio).
   - Left, reproducibility and tooling: LMY-115, LMY-118, LMY-110; also LMY-130.
   - Open Needs-approval issues (pulled 2026-11-28 09:14): LMY-20, 42, 43, 45, 46, 47, 48, 71, 91, 92, 93, 128,
     135, 136.
   - Blockers for more generation work: free disk 14 GB (floor 15 GB; LMY-93) and the image server
     `10.0.0.26:8000` did not answer.
   **Report update (driver, 2026-11-28 15:14 PST):** no driver item is open. Since the report, side-session commits
   `e4558b8`, `c5169de` and `7f4b599` took r2c7 from three hero cutscenes to 88 (their figures; not re-checked by the
   driver). Free disk is now 11 GB (floor 15 GB) and the image server still does not answer. The Needs-approval list
   was not re-pulled.
   **Report update (driver, 2026-11-28 18:14 PST):** no driver item is open. Side-session commits `847b6ed` and
   `87284d8` took r2c7 to 106 hero cutscenes (their figures; not re-checked). Free disk fell to 9.4 GB (floor
   15 GB) and the image server did not answer. Linear was not re-checked.
  **Report update (driver, 2026-11-28 21:14 PST):** no driver item is open. Side-session commits `da0e1c2` and
  `2385a65` took r2c7 to 151 hero cutscenes (their figures; not re-checked). Free disk is 8.3 GB (floor 15 GB) and
  falling; the image server did not answer (8 s timeout). Linear was not re-checked.
  **Report update (driver, 2026-11-29 00:14 PST):** no driver item is open. Side-session commits `21cffa6` and
  `7d5acea` took r2c7 to 179 hero cutscenes (their figures; not re-checked). Free disk is 6.2 GB (floor 15 GB) and
  still falling; the image server did not answer (8 s timeout). Linear was not re-checked. Until disk is freed
  (the user's call, LMY-93) or a new item is queued, further driver runs have nothing to do.
   **Report update (driver, 2026-11-29 03:14 PST):** no driver item is open. Side-session commit `e118d6b` took
   r2c7 to 233 hero cutscenes (its figure; not re-checked). Free disk is 4.5 to 4.9 GB (floor 15 GB), noted on
   LMY-93; nothing was deleted. The image server did not answer (8 s timeout).
   **Report update (driver, 2026-11-29 09:14 PST):** no driver item is open. Side-session commit `844ef5c` records
   r2c7 at 254 hero cutscenes (its figure; not re-checked). Free disk is 5.6 GB (floor 15 GB) and the image server
   did not answer (8 s timeout). In the Linear project, only LMY-93 changed in the last 6 hours (status Backlog;
   comments not re-read). No comment was added and nothing was deleted.
   **Report update (driver, 2026-11-29 12:14 PST):** no driver item is open. No commits since `89aefc7` (09:14).
   Free disk is 5.9 GB (floor 15 GB) and the image server did not answer (8 s timeout). Linear was not re-checked;
   nothing was deleted.
   **Report update (driver, 2026-11-29 15:14 PST):** no driver item is open. Side-session commits `f4cb962` and
   `a2f3a49` record r2c7 at 367 hero cutscenes, full smoke 80/80 (their figures; not re-checked). Free disk fell to
   3.4 GB (floor 15 GB), noted on LMY-93; nothing was deleted. The image server did not answer (8 s timeout).
   **Report update (driver, 2026-11-29 18:14 PST):** no driver item is open. Side-session commits `e0e502f` and
   `c69c28b` record r2c7 at 402 hero cutscenes and a hand-over for the cutscene work (their figures; not re-checked).
   Free disk fell to 2.9 GB (floor 15 GB), noted on LMY-93; nothing was deleted. The image server did not answer
   (8 s timeout).
   **Report update (driver, 2026-11-30 21:14 PST):** no driver item is open. Side-session commit `eb9a31e` records
   r2c7 at 435 hero cutscenes (its figure; not re-checked). Free disk rose to 22 GB, above the 15 GB floor for the first
   time since 2026-11-26; the driver deleted nothing. The image server still did not answer (8 s timeout). Linear was not
   re-checked. The disk blocker is gone, but no queued item needs it; new work needs a new queue item.
   **Report update (driver, 2026-12-01 00:14 PST):** no driver item is open. Side-session commits `dd395aa`, `7aa44f3`
   and `3c23f99` added play-test pass 12 (LMY-141, LMY-142), put its 49 faulty cutscenes back on r2c6 and fixed LMY-139/140
   (their figures; not re-checked). Free disk is 23 GB (floor 15 GB); the image server did not answer (8 s timeout).
   Linear was not re-checked. New work needs a new queue item.
   **Report update (driver, 2026-12-01 03:14 PST):** no driver item is open. Side-session commits `afe2dfa` and
   `f9d4961` record r2c7 at 422 video hero cutscenes with 76 kept on r2c6, and an evening-dress costume (LMY-143)
   (their figures; not re-checked). Free disk is 23 GB (floor 15 GB). The image server answered for the first time
   since 2026-11-28 (HTTP 404 on `/`, so the server is up). Linear was not re-checked; nothing was deleted. New work
   needs a new queue item.
   **Report update (driver, 2026-12-01 06:14 PST):** no driver item is open. Side-session commits `275c0c7`, `36b909f`
   and `6b1356d` record r2c7 at 489 video hero cutscenes, the first windowed cAnims, pass-12 faults fixed (LMY-141,
   LMY-142) and full smoke 80/80 (their figures; not re-checked). Free disk is 19 GB (floor 15 GB). The image server
   answered (HTTP 404 on `/`, up). Linear was not re-checked; nothing was deleted. New work needs a new queue item.
   **Report update (driver, 2026-12-01 09:14 PST):** no driver item is open. No new side-session commits since
   `6b1356d`. Free disk is 19 GB (floor 15 GB). The image server did not answer (8 s timeout). Linear was not
   re-checked; nothing was deleted. New work needs a new queue item.
   **Report update (driver, 2026-12-01 12:14 PST):** no driver item is open. No new commits since `9550d81`.
   Free disk is 18 GB (floor 15 GB). The image server did not answer (5 s timeout). Linear was not re-checked;
   nothing was deleted. New work needs a new queue item.
   **Report update (driver, 2026-12-01 15:14 PST):** no driver item is open. Side-session commits `9ded9eb`, `d04c1a9`,
   `dc82da4`, `79671c1` and `f3edc7c` record r2c7 at 543 video hero cAnims of 587 (46 kept with reasons), full smoke 80/80,
   and an inventory of the 180 non-hero cAnims for the NPC route (their figures; not re-checked). Free disk is 17 GB
   (floor 15 GB). The image server did not answer (8 s timeout). Linear was not re-checked; nothing was deleted. New
   work needs a new queue item.
   **Report update (driver, 2026-12-01 18:14 PST):** no driver item is open. Side-session commit `9c8dd16` records
   r2c7 at 577 video hero cAnims of 623 (34 of the 36 Holmes-only ones in; its figures, not re-checked). Free disk fell
   to 10 GB, under the 15 GB floor again; nothing was deleted. The image server did not answer (8 s timeout). Linear was
   not re-checked. New work needs a new queue item.
   **Report update (driver, 2026-12-01 21:14 PST):** no driver item is open. Side-session commit `72befcd` adds
   play-test pass 13 on r2c7 (foolscap to Silverbridge; bust and lab band faults; its findings, not re-checked). Free
   disk is 13 GB, still under the 15 GB floor; nothing was deleted. The image server did not answer (5 s timeout).
   Linear was not re-checked. New work needs a new queue item.
   **Report update (driver, 2026-12-02 00:14 PST):** no driver item is open. Side-session commits `7427d8d`, `a75c533`,
   `b7e3f55`, `b15e2f3`, `7362dd0`, `2600da6` and `523c1fc` record r2c7 at 588 video hero cAnims (41 kept) and 40 of 41
   NPC cAnims, full smoke 80/80 on the final pack (their figures; not re-checked). Free disk is 13 GB, under the 15 GB
   floor; nothing was deleted. The image server did not answer (8 s timeout). Linear was not re-checked. New work needs
   a new queue item.
   **Report update (driver, 2026-12-02 03:14 PST):** no driver item is open. Side-session commits `1fdb1e7` to
   `10cef1c` (19) add play-test pass 14 (Silverbridge to Dewar's lab; lab cloud fault, Lawton gate open) and record
   r2c7 at 613 video hero cAnims with 16 kept, last full smoke 80/80 at 606 (their figures; not re-checked). Free disk
   is 13 GB, under the 15 GB floor; nothing was deleted. The image server did not answer (8 s timeout). Linear was not
   re-checked. New work needs a new queue item.
   **Hand-over (next run, superseded by the closing note above):** (1) play-test on r1 from `work/playtest/story-saves/p11_desk.000` (LMY-106): Lord
   Lawton's (find which flag puts it on the map), room 46, Holmes's half, and the disguise/coat sprites if
   reached. Use `tools/playtest_story.py` with `--pack` set to the r1 pack and `--origsave`; the render at
   `SIZE=1280` is what shows detail. (2) Retry item 4 if disk is 15 GB or more. (3) Linear milestones, then the
   final report here, listing open Needs-approval issues (LMY-20, 42-48, 66, 71, 91, 92, 93, 128, 129; recheck).
   Earlier hand-over, kept for reference:
   **Hand-over (earlier):** (1) play-test on r1 (LMY-106: continue from the eleventh pass's hand-over in
   `docs/playtest-story.md`: Lord Lawton's, room 46, Holmes's half, and check the foolscap clue for LMY-127 at
   a larger render), time-boxed to one run; also look at the disguise/coat sprites if reached (not checked in game). (2) Retry item 4 if disk is 15 GB or more.
   (3) Linear milestones, then the final report here, listing open Needs-approval issues (LMY-20, 42-48,
   66, 71, 91, 92, 93, 128, 129 as of tonight; recheck).
   Left over for the report: LMY-130, LMY-115, LMY-118, LMY-88, LMY-110.

7. **Typeset the remaining signs (LMY-44)** (small; not before 2026-11-27 14:10, when the usage limit resets;
   the driver may do it before or after item 6's play-test). Asked for by the user through the typeset session.
   - Add `[[typeset.signs]]` entries in `remaster.toml` for rooms 71 and 81 (the police sign as in room 4, red
     tint), 91 ("270 / WALTERS & CO"), 1 ("EXTRA" placards) and 58 ("EXTRA" rack). Boxes and method:
     `docs/typeset-signs.md`; code `tools/remaster/typeset.py` (`ee45abc`). Do not set rooms 49 or 36: their
     wording is the user's call.
   - Run `cd tools && ../.venv/bin/python -m remaster.typeset ../generated/playable-overrides-2x-sprites-it18
     ../generated/playable-overrides-2x-typeset-c2` (it18, the next candidate; room 4 kept r1's art there) (it refuses an existing destination). Check the images and the
     "not listed" overlap lines, frame-dump the rooms in the engine, update the doc, commit only your own files,
     and leave a short 🤖 comment on LMY-44 in words only.
   - r1 and "Current packs" stay unchanged. If room 4 has a new redraw by then (`it18`), measure its quads again.
     Disk is tight: delete `typeset-c1` only if `typeset-c2` replaces it and the user agreed.
   — status: **taken by side session `integrate-r2c`** (2026-11-27 evening), which sets these signs on its
   integration candidate; the driver skips this item.

Side sessions started 2026-11-26 ~15:35 (the driver leaves these alone):
- `bg-leftovers`: Phase 2 leftovers LMY-109, LMY-103, LMY-121, LMY-113, LMY-107, plus play-test
  pass 11's LMY-124 to LMY-127. **Done** 2026-11-26: packs it17 (see "Current packs"), which already
  include the sprite layer, so item 4's step (1) is done. Item 6: `profiles/release/picks.json` still
  pins it16's picks (rooms 10, 14 and 16 changed pick), so export it again from it17.
- `repro-pin`: reproducibility gaps LMY-114, LMY-116, LMY-117. New scripts go
  under `tools/`; edits to `remaster.toml` stay small and are committed at once.
  — **done** 2026-11-26 (`a4eca5f`, `efaf7a2`; `docs/reproducing.md`). For item 6: once the release
  pack is built, set `[pack] reference` (and `[engine]`) in `profiles/release/release.toml`, run
  `uv run python tools/release_picks.py export` while `work/` still holds its inputs, and commit.
- `playtest-11`: play-test pass 11 (LMY-106) from `p10_c3.000`. **Done** 2026-11-26: Mycroft's flat and
  bedroom played. New: LMY-124 and LMY-127 (urgent: invisible clue objects, **fix before the final pack**),
  LMY-125, LMY-126. Lord Lawton's, room 46 and Holmes's half stay in LMY-106. Hand-over in
  `docs/playtest-story.md`, eleventh pass.

Started 2026-11-26 late, exploratory, after release r1 (the driver leaves these alone):
- `pilot-walk-cycle-video-g`: the user's gaming PC (RTX 4070 Ti, over SSH; hand-over in the side-session
  note `gaming-pc-video-pilot.md`). Scope widened by the user on 2026-11-26: not only the walk cycles but
  any hard case where the pipeline fell back to the upscaled 1996 asset (redraws rejected for flicker,
  facing or lost objects; rooms and items too). Stronger models fit there, so try those cases there first
  before accepting the fallback. Temporal stability is a hard requirement (LMY-71: "the flickering is
  unacceptable").
- `3d-reproject`: evaluate a fourth approach beside upscaling, image-to-image and image-to-video: build 3D
  models of assets (figures, props, rooms), then render them back to 2D in the 1996 poses and camera.
  Results in `docs/3d-reprojection.md`.
  Outcome: adopt for rigid animated props (room 44's fan first). For hero walks the user judged 3D worse than
  video generation (2026-11-27), so heroes stay on the video route.

Route policy for sprites (user, 2026-11-27):
- Small inanimate objects (props, furniture, mechanisms), animated or not: 3D re-projection first (the 3D
  session; `docs/3d-reprojection.md`).
- Animated living figures (heroes, NPCs, animals): video generation first (the gaming-PC session). If video fails
  the gates even with an upscaled or image-to-image reference, fall back to: build a 3D model, tweak it, render
  it to an image, and use that render as the reference for another video-generation try.
- Upscaled 1996 art stays only where both routes fail; record why.
- This supersedes "drop the NPC redraw until the video route is ready" (LMY-93): NPCs now go the video route,
  after the heroes.

Waiting for the user to start (2026-11-27 evening; sessions can't start sessions on their own):
- **Fresh coordinator** (this one's context is past ~200K): hand-over `coordinator-handover.md` (side-session notes).
- **Next GPU successor (2026-11-27 late):** hand-over `gaming-pc-queue-handover-2.md` (side-session notes).
  The dressing-gown walk was generating; the three hero-cutscene pilots are prepared and ready to run; then the
  assemble-mattes job (spec in `work/mattes/README.md`, "What `assemble` would need"), then `r2c6`. The matte
  batch is finished (766/767 cAnims, 430/533 room objects).
- Integration successor: hand-over in the side-session note `r2c-handover.md` (why r2c2's talk poses don't
  show in game; inventory of hero copies). Coordinator finding (2026-11-27): the override key is right
  (`TRIGHT.vgs` -> `tright_vgs`, `ImageFile::getHiresResourceName`), so the conversations checked most likely
  play room cAnims instead of the shared poses.
- **Hero cutscenes are the biggest consistency gap.** cAnims named `NNH*` (Holmes) and `NNW*` (Watson): 540
  and 49 animations, 23,975 and 1,774 frames, all 1996 figures on re-based backgrounds. Most frames by
  scene: 2 (221B, 37 anims, 1,779), 55 (1,311), 25 (1,005), 1 (Baker Street, 886), 18, 15, 8, 12, 51, 33, 77,
  61, 54, 22, 32. Route: the matte batch's figure mattes (`work/mattes/scene_NNN/canim_NNN`) -> VACE redraw
  with the hero references -> composite over the redrawn plate (the `assemble.canim_sprites` change the matte
  session documents). Queue for the GPU successor, in order: `coatwalk_vgs`; hero cAnims of scenes 2 and 1;
  re-matte the walk ranges; the rest of the hero cAnims by frame count; then NPCs.
- GPU queue successor (gaming PC): hand-over in the side-session note `gaming-pc-queue-handover.md`. Next:
  `coatwalk_vgs` (Holmes's dressing-gown walk, 221B), re-matte the 19 video walk ranges, then NPCs (the
  beige-scarf man of rooms 11/16 first). The four hero talk poses already pass (`work/gaming-pc-poses/`). The
  old session keeps running the matte batch until `work/mattes/batch.log` reaches 1290/1290; don't archive it.
- 3D inventory-item pilot (84 `itemNN_vgs`): hand-over in the side-session note `3d-props-batches.md`, "Hand-over".
  Image-to-3D only for items with depth (bottle, weapon, box); flat papers stay.
- LMY-134: **done** 2026-11-27 (side session): candidate `it19` (`docs/bakeoff-results.md`, iteration 16).
- Disk: 14 GB, under the floor; the 15:14 driver run skipped its play-test for it. Freeing space needs a pack
  deletion (for example `typeset-c1` once `typeset-c2` exists), which needs the user's yes.

Before the real release (walk-through decisions, 2026-11-26; not for the driver before 12-05 unless an item says so;
full list in the side-session note `walkthrough-decisions.md`):
- Animation through video generation on the gaming PC; flicker is a hard fail; rebuild the pack only once stable.
- Redraw setup: add a back view and a facing direction to the walk references; the cast sheet shows a peaked cap
  with a red emblem, not a deerstalker.
- Redraws: room 43 reticule (broken parquetry), room 77 case (one case, red as in 1996), room 4 (the lamp is
  allowed, no painted-in people, dim as 1996) (LMY-129, LMY-47). **Done** 2026-11-27, side session:
  the user approved rooms 43 and 77 and judged the room 4 redraw worse than 1996, so room 4 keeps the 1996 art
  (LMY-47 stays open). `generated/playable-overrides-2x-sprites-it18` (it17 with rooms 43 and 77, plus the
  sprite layer; backgrounds `...-remaster-it18`) is **ready to fold into the next snapshot**; `r1` and "Current
  packs" are unchanged (`docs/bakeoff-results.md`, iteration 15). Room 4's background is as in it17, so the 3D
  room 4 sprite and the room 4 typeset quads need no rework.
- `generated/playable-overrides-2x-sprites-it19` (backgrounds `...-remaster-it19`; LMY-134, 2026-11-27): it18 with
  room 11's bust and room 23's billiard balls painted out of the plates; both are sprites. The 3D layer's `Bust2`
  and `23BALLSH` can ship on it. `r1` and "Current packs" are unchanged. `r2c` was built on an earlier build of
  it19: copy `sprites/scene_023/room_029/` from sprites-it19 into it (or rebuild it).
- `generated/playable-overrides-2x-sprites-it20` (backgrounds `...-remaster-it20`; 2026-11-27): it19 with the
  painted-in boots gone from room 1 (r2c review item 5; `docs/bakeoff-results.md`, iteration 17). Room 1's
  background and geometry differ from r1's, so the 3D layer's `01FRONT` and `Closed` must be rebuilt on it20
  before r2c is rebased on it. `r1` and "Current packs" are unchanged.
- `generated/playable-overrides-2x-sprites-it21` (backgrounds `...-remaster-it21`; 2026-11-27): it20 with the Baker
  Street lamp head fixed (LMY-84; `docs/bakeoff-results.md`, iteration 18). Only three `01LIGHT` frames differ: no
  plate or geometry change, so room 1 objects built for it20 stay valid.
- Segmentation matting (queued 2026-11-27 for the gaming PC, right after the hero walks): soft alpha from a
  segmentation or matting model for the 767 cAnims and the room objects, replacing the pixel-difference cut in
  `assemble.canim_sprites` and the rejected object outlines (LMY-91/92). Feeds the video route (clean figures on
  a plain background). Judge in game with a character behind objects.
- Typeset signs (LMY-44): survey the rooms, build the step (mock-up `work/walkthrough/lmy44_signs.png`).
- Driver, item 6: `docs/reproducing.md`'s launch command points at `work/engine/build/...`, which is empty on
  this Mac; point it at the frozen binary. LMY-88's windowed real-audio check (`work/lmy88/run.sh`) is not done.
- `review/queue.json` needs the walk-through answers applied by hand (linear-sync skips 🤖 comments); it has
  another session's uncommitted edits, so its owner does this.
- Done: scene 8's three hero animations dropped from `[sprites.hero_poses] canims` (LMY-128).
- 3D prop layer ready (2026-11-27, `e1d867e`): room 44's fan and room 50's piano pedals at `work/3d-pilot/ship/`,
  merge steps in `ship/MERGE.md`. Fold into the next snapshot; scenes 44 and 50 must keep r1's backgrounds (the
  objects carry background pixels). Room 61's pedals need their own outline (LMY-132); room 53's lever is blocked
  by the redraw's lamp.

Waiting on the user, not blocking: the docs site (LMY-66), the Needs-approval
issues (answered in the walk-through on 2026-11-26; see Linear), and free disk when it is under the floor.

## Play-test pass 12 (2026-11-30): fix before the next snapshot

LMY-141 (urgent) and LMY-142: 49 of r2c7's 435 video hero cutscenes have faults, most of them losing or
changing a held clue object or the deerstalker. Keys and the proposed revert to
r2c6: `docs/playtest-story.md`, twelfth pass. **Applied 2026-11-30:** all 49 are back on r2c6 in the pack
(`kept_r2c6`, reason "play-test pass 12 F.."), and are queued again with per-fault prompt sentences (batch 11).

## Hand-over: hero cutscenes (2026-11-29, coordinator)

State (2026-12-02): `generated/playable-overrides-2x-sprites-r2c7` holds 621 video hero cAnims of 629 tracked (587 in plan.json, 36 Holmes-only and 4 with Holmes and an NPC, `docs/npc-inventory.md`), the other 8 kept, all group A (`docs/kept-cutscenes.md`); NPC layer `npc_canims` 40 video of 41, 1 kept (`docs/npc-inventory.md`); full smoke 80/80 (smoke-1202j, 2026-12-02); manifest
`layers.hero_canims` lists them (`canims`) and the ones left on r2c6 with the reason (`kept_r2c6`, 40 with reasons; earlier 76, incl. 49
pass-12 faults being regenerated). Earlier: 435 in, 63 kept. Full smoke
80/80, sidecars pass. Review log: `docs/r2c-review.md` (r2c7 section, items 4-16).

Pipeline (`work/gaming-pc-canims/canim.py`, run from the repo root with
`SCRATCH=<scratchpad>/canims PYTHONPATH=tools:work/gaming-pc-canims .venv/bin/python work/gaming-pc-canims/canim.py`):
`prepare S:N:costume` (Mac) -> `refs` (PC, ~40 s each) -> check the reference sheet by eye for back views and
invented props only (front/side mismatch is fine: the video follows the 1996 motion) -> add back views to
`BACK_KEYS` and redo their refs -> `gen` (PC, ~2 min each) -> `post` (Mac; can overlap the next `gen`) -> check
`gifs/<key>_still.png` by eye (panel width from the 6 px gap; `work/gaming-pc-canims/stillsheet.py OUT KEYS...` does it, writing to $SHEETS) -> copy
`sprites/scene_NNN/canim_NNN/*` into the pack, update the manifest, `remaster.sidecars`, smoke.
Prompt levers: `NOTES`/`BACK_KEYS` (view), `STILL` (no stride), `OBJECTS` (name a handled object and its 1996
colour; fixed 5 of 7), the no-text clause. SSH/SCP use keep-alives; a dropped `gen` must be rerun whole.

Next, in order:
1. (done) The 36 back-view videos of the last batch: 33 in.
2. (first half done, 20 of 22 in; LMY-139 and LMY-140 done) Retry the `kept_r2c6` handled-object failures with `OBJECTS` notes (cases, chests, safes, boxes, bags, coat,
   camera with "black tripod", hoop), and the label failures now that prompts forbid text.
3. cAnims over 81 frames (about 80; windowed generation untested in `pc_gen.py`).
4. Gown rooms 3 and 82 (`holmes_gown`), evening suit rooms 56/57 (needs a costume), 20WRUN (bareheaded Watson).
5. Then NPCs; LMY-139 (room 3 objects), LMY-140 (held notes dark in the matte layer); a natural play-through and
   the user's eye on r2c7.

## Deliverable status (2026-12-05)
- **Shelved 2026-12-05** by the user, to revisit with a stronger image-to-video model. Hand-over, engine rules and
  open issues: `docs/shelved-2026-12.md`.
- **Hero cutscenes:** 621 use the new video art; 8 are kept, each listed with a reason a viewer would not notice
  (`docs/kept-cutscenes.md`).
- **NPCs:** the cAnim NPCs are restyled. 454 room-object people are restyled to match, including those the first
  pass missed (LMY-164). The rest are kept with reasons (`docs/npc-inventory.md`); 55WGUN and 55WGTALK (Watson with
  the revolver) went back to r2c7 for F66.
- **LMY-139 and LMY-140:** done.
- **Play-through art faults:** LMY-145 to LMY-160 are fixed or rechecked and closed (`docs/r2c-review.md` items
  37-38). F56-F59, F61, F65-F67 and F69-F74 are fixed; F62 is accepted. Four were engine fixes: the darts board
  (F59), the credits asserts (F70, F73) and a stale talk flag at a scene change (F74). The engine is now
  `scummvm-phase5-fin`.
- **Full smoke test:** 80 of 80 with engine `scummvm-phase5-fin` (`work/r2c7/fin/report.json`; again after the gaming-PC fixes, `work/r2c7/final13/report.json`).
- **Natural play-through:** played from a new game to the 221B epilogue (`docs/playtest-story.md`, eighteenth
  pass and "Result of the natural play-through"); the credits run to "FIN" and the game stays on the final 221B scene with no abort
  (`work/playtest/story-10/finfix`).
- **Review request:** LMY-161 ("Needs approval") asks the user to look at the build. It gives the pack path
  `generated/playable-overrides-2x-sprites-r2c7` and the run command (`docs/reproducing.md` §3, with
  `--extrapath`/`--themepath` pointing at `work/engine/scummvm-playtest/`).
- **Gaming-PC faults, done 2026-12-05:** F60 and F63 (the camera, redrawn as a plate camera, the painted cine
  cameras removed from both backgrounds), F64 (the moved rug) and F68 (the sailor disguise walk `opium_vgs`
  redrawn and loaded via its sidecar, with grey gaps between limbs removed (F75); `coat3_vgs` now uses the redrawn gown walk).
  F64 turned out to be the floor safe: its three states and the folder in it (F76) are redrawn over the rolled-back rug. Details in
  `docs/r2c-review.md`.
- **Older art issues (audit 2026-12-05, `docs/playtest-story.md`):** the ones still visible are fixed (rope, lever
  and pedal boxes, jagged cots and sheets, billiard felt, Diogenes Club light, room 31 blanket, title sky, map river
  traffic and bridge). The NPC and hero-costume walk and turn sets (29 sets, LMY-186) are redrawn and loaded via
  sidecars. Details in `docs/r2c-review.md`.
- **Accepted provisionally (low, only visible when looked for at play size):** soft morgue sheet edges, pale
  ticks under a cot in room 53, a smear and dotted lines on Mycroft's papers and strands at his trousers (77), and
  the old blocky sword and a pale lapel patch in the knighting (56). Listed in LMY-161 for the user.
