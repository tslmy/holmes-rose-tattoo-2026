# Unattended run to the finish (2026-11-25 to 2026-12-05)

The user asked for the rest of the project to run unattended, aiming to finish
within 10 days, by **2026-12-05**. Work runs as **one workstream at a time**,
each in a fresh session (Sonnet unless the item says otherwise) with a short
brief. Routine coding is delegated to OpenCode (`uv run remaster delegate`).

## How the chain works

- Each workstream session, when its item is done (or it hits its time box),
  does three things:
  - updates the item's line below: status, commit IDs, Linear issues;
  - commits this file with its other work;
  - starts the next `todo` item as a new session (`start_session`,
    `initiation: "user_asked"`, `context: "fresh"`, `use_worktree: false`,
    a Sonnet model), passing this file's path and the item's text as the brief.
  The user gave standing approval for this chain on 2026-11-25.
- If an item is blocked (disk under the 15 GB floor, image server down), mark
  it `blocked: <reason>` and start the next unblocked item. Retry blocked items
  before the final one.
- Decisions go to Linear "Needs approval" issues with a provisional default,
  never blocking.
- Time boxes are firm. When one runs out, record what is left as a Linear
  issue and move on.
- Usage rules from `CLAUDE.md` apply: stay lean, and write a hand-over and
  start a fresh session for the same item near ~200K context.

## Standing rules for every item

- Read `CLAUDE.md` and `docs/story-guide.md` first.
- Plain git on `claude/integration`. Stage only your own files.
  `git diff --no-ext-diff`. No push, no PR.
- Never commit game files or game-derived images. Never upload them to Linear.
  Never read the image API key. Do not open the user's personal folders.
- Do not delete old pilot trees, frozen engine binaries or model caches.
  Delete only scratch output you made.
- Current packs: `generated/playable-overrides-2x-sprites-it14`, a full pack
  of it14 backgrounds plus p3c12 sprites.
- Current engine: `work/engine/p4-tests/frozen/scummvm-phase4-haze2-downup-invmenu`.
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
   — status: in progress. Pass 8 done (docs commit "eighth pass"): Illuminate
   reached; findings F18-F23 (LMY-102, LMY-103, comments on LMY-100 and
   LMY-89). Holmes's half not started; one more session (pass 9) takes it, then
   moves to item 2.
2. **Phase 2 iteration 13: room fixes from play-tests** (2 days; needs disk
   ≥15 GB and the image server):
   - room 81: keep the police sign and take the card panel out of the plate
     (LMY-97);
   - room 7: dim ruin, candles and lamps out, period portraits (LMY-99);
   - room 8: chandelier and table kept, chain straight (LMY-100);
   - room 15: white sheet (LMY-96);
   - any new background findings from item 1.
   Build pack it15 plus its sprite pack, then run the smoke and occlusion
   checks. — status: todo
3. **Engine fixes** (1.5 days):
   - TTF hover names (LMY-101);
   - room 46 camera occlusion (LMY-89);
   - engine findings from item 1;
   - the open Phase 4 items in Linear, by priority.
   Freeze a new binary and run smoke. — status: todo
4. **Phase 3 close-out: sprites** (3 days):
   - Hero poses (LMY-83): one day at most on the 8 remaining poses. Poses
     still failing keep their 1996 frames, upscaled, with the reason recorded.
   - NPCs and cAnims (LMY-60) and props (LMY-67): redraw the recurring and
     on-screen-large NPCs first; the long tail keeps the ESRGAN baseline with
     the reason recorded.
   - Build the final sprite pack and run smoke and occlusion.
   — status: todo
5. **Phase 5: animation, renderer interpolation only** (1 day): position lerp
   and cross-fade in the engine, behind a game option. Offline in-betweens are
   deferred; file a Linear issue. — status: todo
6. **Phase 6: validation and release** (1.5 days):
   - a natural-entry play-test continuation as far as the time box allows;
   - `docs/reproducing.md` reduced to a handful of commands;
   - a final pack and binary named as the release;
   - Linear milestones updated;
   - a short final report in this file: what is done, what is left, and the
     open Needs-approval issues.
   — status: todo

Waiting on the user, not blocking: the docs site (LMY-66), the Needs-approval
issues (LMY-20, 42-48, 54, 71, 92), and free disk when it is under the floor.
