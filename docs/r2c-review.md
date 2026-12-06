# r2c: integrated candidate and consistency review (2026-11-27)

`generated/playable-overrides-2x-sprites-r2c2` (r2c with the talk poses, below) is one candidate that combines everything finished since `r1`.
It is a candidate only: `r1` stays the interim snapshot. The judgement is against the Goal in
`docs/orchestration.md`: one style, one Holmes and one Watson, no flicker, and the story truths in
`docs/story-guide.md`.

## What is in it

Built by `tools/layer_pack.py` (test `tools/tests/test_layer_pack.py`), which writes the layers into
`manifest.json` under `layers`:

```sh
P=work/gaming-pc-pilot/sprites_vace
python tools/layer_pack.py --base generated/playable-overrides-2x-sprites-it19 \
  --dest generated/playable-overrides-2x-sprites-r2c2 \
  --walks ${P}_holmes_{000,012,024,036,048,060,067,081,088} ${P}_watson_* \
  --poses work/gaming-pc-poses/sprites \
  --three-d work/3d-pilot/ship --three-d-ref generated/playable-overrides-2x-sprites-r1 \
  --three-d-extra work/r2c/ship11 --typeset
```

| Layer | Source | Count |
|---|---|---|
| Base | `...-sprites-it19`: it18 (rooms 43 and 77 redrawn) plus LMY-134 (room 11 with one bust, room 23 without the balls in the plate) | 80 rooms |
| Hero walks | video generation (VACE, gaming PC), `work/gaming-pc-pilot/sprites_vace_*` | 19 of 20 ranges, 190 frames |
| Holmes 74-80 (side stop) | the 1996 frames (upscaled), as in it19: video fails the crawl gate | 7 frames |
| 3D objects | `work/3d-pilot/ship` (`MERGE.md`), checked against r1's backgrounds | 38 objects, 240 files |
| Room 11 safe | `11SAFCL` and `11SAFOP` rebuilt on it19 (`work/r2c/ship11/build_safe_it19.py`): it19 changed 1,133 pixels inside their box (the bust removal) | 4 files |
| Signs | `[typeset]` in `remaster.toml`: rooms 4, 13, 42 as before, plus 1, 58, 71, 81, 91 (LMY-44) | 17 signs |

Rooms 49 and 36 are not set (their wording is the user's call). The walk frames replace both r1's flickering
redraws (LMY-71) and the 1996 frames r1 kept (LMY-120).

Checks: smoke 80/80 on `scummvm-phase5-smooth` (`work/r2c/smoke-r2c.log`); `remaster.sidecars` passes;
occlusion gate on ten 3D-object rooms (`work/r2c/occ_r2c`, `occ_r1`; run on the first, it18-based build,
before the rebase on it19): no regression.
Room 44 improves (1 failed sample instead of 2, the 3D fan). Room 11 has one new failed sample, a cut along
the music-stand book, which is the book's real edge. Rooms 16, 25 and 61 fail as in r1.

### The new signs

Left it18, right r2c: rooms 71/81 (the police sign, red tint), 91 ("270 / WALTERS & CO"), 1 (the "EXTRA"
placards), 58 (the rack).

![signs before and after](../work/r2c/review/signs_ba.png)

![rooms 91 and 1 after tuning](../work/r2c/review/signs_ba3.png)

Rooms 1 and 91 also patch the engine objects that carry a copy of the old lettering (`01FRONT`, `01KIOSK2`,
`91CITY2`). Left as is: a faint grey smudge under "WALTERS & CO" where the old letters ran past the board,
and the placard face behind "EXTRA" is a little darker than the paper around it.

## How it was judged

Frame dumps with smooth movement on (the default): the hero walks across each room and stops twice, from
`holmes_street.000` (Holmes playing, Watson following) and `holmes221.000` (221B). Rooms 1-4, 11, 15, 16, 21,
23-25, 35, 42, 44, 48, 50, 58, 61, 71, 81 and 91. GIFs and stills in `work/r2c/dumps*/`; strips of the moving
figures in `work/r2c/review/strip_*.png`. Pack frames compared side by side in
`work/r2c/review/heroes_pack.png`.

## Update: video talk/turn poses (r2c2, 2026-11-27 evening)

The gaming-PC session's four talk/turn poses (`TRIGHT`, `TDOWNRG`, `TUPRIGHT`, `TWDOWNRG`; 80 frames,
`work/gaming-pc-poses/`, all passing the gates) are layered with `--poses`. r2c2: smoke 80/80, sidecars pass.

In the pack they close the gap: one hat, coat and scarf per hero, steady across each pose's 20 frames
(`work/r2c/review/poses_r2c2_frames.png`). Top row r2c, bottom r2c2; yellow labels changed:

![talk poses, r2c and r2c2](../work/r2c/review/heroes_poses_before_after.png)

**In the engine they did not show up.** Two conversations were dumped in both builds:
- **Baker Street:** Holmes talks to Watson.
- **Room 11:** Holmes talks to Watson's room sprite `WATS11a`.

In both, Holmes is drawn the same in r2c and r2c2, as a blocky 1996 figure.
- In room 11 that figure is a scripted animation (checked deerstalker, another cape).
- On Baker Street it was not traced; only Watson's side changes slightly.

The engine switches heroes to these poses through the talk scripts' speaker and listener sequences
(`TattooPeople::setListenSequence`, `WALK_LIB_NAMES` in `people.cpp`). So either these talks never call them,
or the override is looked up under another key (WALK.LIB versus VGS.LIB, or a palette-qualified key).
Baker Street, r2c above and r2c2 below:

![Baker Street talk, r2c and r2c2](../work/r2c/review/room01_talk_before_after.png)

Room 11 while Holmes speaks:

![room 11, Holmes talking](../work/r2c/review/room11_holmes_talking.png)

**Verdict.** Items 1 and 2 are closed in the pack but **not confirmed in game**. Next steps:
1. Log which resource and frame the engine draws for Holmes during a talk.
2. Find a conversation that calls the T*.VGS sequences.

Room 11's beige-scarf man is Watson's own room sprite `WATS11a` (1996), not an NPC. With Holmes playing,
the following video Watson stands beside him, so the room shows two Watsons. That may be an artefact of
jumping into the scene; check in a natural play-through. Holmes 74-80 stays open (LMY-136).

## What still breaks consistency, by how often the player sees it

### 1. Watson changes when he talks facing the camera, and a 1996 double stands beside him

Watson's talk/turn pose towards the camera (`TWDOWNRG.VGS`, 20 frames) is still the 1996 upscale. In the walks
he has the bowler, the moustache and the striped orange and blue scarf. In this pose he has a brown hat,
another face, a plain beige scarf and the soft 1996 look (pack frames under item 2, Watson's row, fifth).
How often the engine shows this pose was not counted.

Worse, a 1996 Watson in a brown hat and beige scarf (room 11's room sprite `WATS11a`, see the update above;
room 16 likely the same) stands next to the video Watson and reads as a second, older Watson. Room 11 on the it19 build: Holmes and
Watson (video stops) beside the NPC.

![room 11: the heroes and the 1996 man in the beige scarf](../work/r2c/review/room11_heroes.png)

**Fix:** the video route for the talk/turn resources, starting with `TWDOWNRG`; then that NPC first in the NPC
queue (item 4). Owner: the hero-poses session (`local_d4f6a055`, "GPU matting, then hero poses and NPCs").
`TWRIGHT` and `TWUPRIGH` are redrawn already and match the walks.

### 2. Holmes's stops and talk poses are 1996 upscales next to video walks

All three Holmes talk/turn poses (`TRIGHT`, `TDOWNRG`, `TUPRIGHT`) and his side stop (walk frames 74-80) are
1996 upscales. Every time he stops after walking sideways, or talks, he changes from the crisp video figure
to a flatter, blockier one with a different face. The back view's head is a brown block. Pack frames,
left to right: video walk, 1996 stop, video stop, then the three 1996 talk poses. Watson's row below:

![hero frames in r2c](../work/r2c/review/heroes_pack.png)

In the engine (Baker Street): Holmes in the 1996 side stop beside Watson in his video stop.

![room 1: Holmes 1996 stop, Watson video stop](../work/r2c/review/room01_stop_pair.png)

**Fix:** same session, same route. Holmes 74-80 failed the crawl gate twice (1.77 against 1.65, also with
a 3D side reference). Either loosen that gate for stop ranges (they hold still, so crawl matters less), or
render the side stop from the 3D model. The user decides the gate (provisional default: keep the 1996 frames).

### 3. Holmes's dressing-gown walk in 221B is the 1996 upscale

At home in 221B (prologue and the lab work) Holmes walks in `coatwalk_vgs`: 95 frames, all 1996 upscale,
grainy, with another face. 221B is the hub of the early game.

![221B: the dressing-gown walk](../work/r2c/review/strip_221b_gown.png)

**Fix:** add `coatwalk_vgs` (and its talk poses, if any) to the video walk queue on the gaming PC
(`docs/orchestration.md`, "Route policy for sprites").

### 4. NPCs are 1996 upscales among video heroes

Every room with people shows it: the kiosk man (1), the clerk in the window (42), Dewar's white coat (16),
burnt out to flat white, the man in the beige scarf (11, 16), the coroner (15), the aerodrome crowd (48). They are softer and lower in detail than
the heroes and the redrawn rooms.

![room 16: Dewar's coat](../work/r2c/review/strip_s16_walkB.png)

**Fix:** the NPC video route, already queued after the heroes (LMY-93 superseded).

### 5. Baker Street: painted-in boots

The room 1 redraw has a pair of boots with their shadow painted into the pavement by the lamp post, where
nobody stands (left: the background, right: in game). A second pair stands by the railing near Holmes's
feet in the stop picture above (source not traced). Baker Street is the first room and the hub, so this is
seen constantly. It breaks "redrawn backgrounds must be people-free plates".

![room 1: boots in the plate](../work/r2c/review/room01_boots.png)

**Fix:** a restore edit on room 1's plate, like LMY-134's room 23 (`[bakeoff.restore]`). Owner: the
bg-leftovers session or the driver.

### 6. Matte leftovers on the video walks

The walks pass the gates, but the pilot measured halo above 0.04 on Holmes 0-11 (walking away: 11 frames,
up to 0.156) and on a few frames of 12-23, 36-47 and 60-66: grey patches between the legs and some floor
shadow. At game size they are hard to see; in the strips the outline is clean against light floors.

**Fix:** the segmentation-matting step (`local_d4f6a055`) re-mattes the walk frames before the next
candidate.

### 7. Smaller things seen in passing

- Rooms 71 and 81 (the card trick): the red-tinted plate bands heavily on the floor (posterised). As before,
  not new.
- The heroes keep the same brightness in every room. Dark rooms (8, the Stranger's Room) were not dumped,
  so whether they glow there is unchecked.

## Not checked

- Room 13 (St Bart's): the scene jump from this save does not load it, so its signs were not seen in the
  engine this time (they were for `typeset-c1`).
- Watson as the player (early game) and the hero cAnims (540 Holmes, 49 Watson; still 1996).
- Flicker by eye in a window. The walks pass the flicker metric (0.91-1.31), and the strips show one costume per hero
  within a walk. The visible jumps are the switches between video and 1996 frames (items 1-3).
- A full play-through.

## Update: r2c3 on it20 (coordinator, 2026-11-27 night)

`generated/playable-overrides-2x-sprites-r2c3` = r2c2's layers on `it20` (Baker Street without the painted-in
boots, `f528aec`). Room 1's two 3D objects (`01FRONT`, `Closed`) were rebuilt on it20 with the options in
`work/3d-pilot/batch/build_log.json` (`SHCRT_BASE_PACK=...-it20`, a copy of `build_restore.py` writing to
`work/r2c3/extra/`, log `work/r2c3/build_log.json`), and passed as `--three-d-extra` together with room 11's safe:

```sh
P=work/gaming-pc-pilot/sprites_vace
python tools/layer_pack.py --base generated/playable-overrides-2x-sprites-it20 \
  --dest generated/playable-overrides-2x-sprites-r2c3 \
  --walks ${P}_holmes_{000,012,024,036,048,060,067,081,088} ${P}_watson_* \
  --poses work/gaming-pc-poses/sprites \
  --three-d work/3d-pilot/ship --three-d-ref generated/playable-overrides-2x-sprites-r1 \
  --three-d-extra work/r2c3/extra --typeset
```

Smoke 80/80 (`work/r2c3/smoke.log`), sidecars pass. Not yet looked at in the engine by eye. Open: the talk
poses in game (hand-over `r2c-handover.md`), the hero cutscenes (`docs/orchestration.md`), the inventory
icon candidates (`work/3d-pilot/ship-items/`, awaiting the user).

## Update: r2c4, pose sidecars and light grades (coordinator, 2026-11-27 night)

`generated/playable-overrides-2x-sprites-r2c4` = the r2c3 build command (now with `79e72cd`: layered pose
folders get `frames.json` with own alpha and graded, so the engine no longer clips the video poses to the 1996
silhouette or skips the room grade), then
`cd tools && uv run python -m remaster.light_grades ../generated/playable-overrides-2x-sprites-r2c4 --resources
svgawalk_vgs watson_vgs twright_vgs twuprigh_vgs twdownrg_vgs tright_vgs tdownrg_vgs tupright_vgs`
(`1cd0628`; report `work/r2c3/light-grades-r2c4.json`). The light grade compares each room's lower band with the
median room: dark rooms take the heroes down to about 0.6 (54, 8, 23, 39), Baker Street warms them slightly
under the lamp (1.15, 1.11, 0.90).

Still pasted on: no contact shadow at the feet. Next: a baked soft contact shadow in the hero frames.

## Update: r2c5, contact shadows (coordinator, 2026-11-27 night)

`generated/playable-overrides-2x-sprites-r2c5` = r2c4 plus
`cd tools && uv run python -m remaster.contact_shadow ../generated/playable-overrides-2x-sprites-r2c5 --resources
svgawalk_vgs watson_vgs twright_vgs twuprigh_vgs twdownrg_vgs tright_vgs tdownrg_vgs tupright_vgs --bottom 16`
(`b62eebf` and the fix after it). Each hero frame is padded 8 native px left and right and 8 below, with a soft
dark ellipse under the feet (opacity 0.45) and a `frames.json` entry per frame. Without the per-frame entries
the engine rejected the new size and fell back to the 1996 art; caught by eye in Baker Street. Sidecars pass.
In Baker Street the heroes now stand on the pavement instead of floating on it.
- `r2c5` also carries it21's three Baker Street lamp frames (`sprites/scene_001/room_044`, LMY-84, `3d9f84a`),
  copied in place and noted in its `manifest.json` under `layers.patched_from_it21`; it20 and r2c5 had the same
  files there, and nothing else differs between it20 and it21 but the manifest. Sidecars pass.

## Update: r2c6, the dressing-gown walk (coordinator, 2026-11-27 night)

`generated/playable-overrides-2x-sprites-r2c6`: the r2c5 recipe on `it21` (lamp fix included, so no patch), with
`work/gaming-pc-coatwalk/sprites` added to `--walks` (Holmes's 221B dressing-gown walk, `coatwalk_vgs`, 95 frames by
VACE; all ten ranges pass: flicker 0.84-1.10, outline IoU at least 0.898, halo at most 0.03), then light grades
and contact shadows over the nine hero resources including `coatwalk_vgs`. Smoke 80/80, no rejected frames,
sidecars pass. In 221B Holmes walks in the new gown; the seated Watson is still a 1996 cutscene figure (the hero
cAnim gap). Glitch to fix later: gown frames 60-64 show one white shirt sleeve instead of the gown sleeve.

## r2c7 trial: soft mattes in the pack (2026-11-28)
`assemble` now builds cAnim frames and static room objects from the segmentation mattes (`work/mattes/`,
commit 77d5392; on with `[assemble] mattes`). `tools/matte_layer.py BASE DEST [scenes]` layers them onto a
cloned pack: only frames that have a matte are replaced; 3D-layer objects and restore/baseline objects are left.

Trial `generated/playable-overrides-2x-sprites-r2c7trial` = r2c6 + mattes for rooms 16, 10, 45, 22, 46, 47, 49:
2816 cAnim frames, 31 room objects; smoke 7/7, no rejected frames. Before/after sheet (local):
`work/r2c7/matte-trial-sheet.jpg`.
- cAnims: better everywhere checked (no blocky leg holes, no old-door flecks, solid dark clothes).
- Room objects: the backgrounds under all 31 equal the redraw the mattes were cut from, so the still picture is
  unchanged; only what hides an actor walking behind changes. Mostly better (stool, camera tripod, piano legs,
  table, bench, window). Weaker: room 16 brick pipe and room 47 chair get a soft smear (an actor behind shows
  faintly), room 46 drawing has specks above it, room 45's armchair matte follows the sofa in the redraw.
- Cost: about 0.12 MB per replaced frame; all 33k matted frames about 3.8 GB. Needs disk before the full build.
- Added rooms 2, 1, 55, 25 (5364 cAnim frames, 12 room objects; the 3D objects in room 1 kept): 11 rooms matted.
- Gown sleeve fixed: frames 60-66 of `coatwalk_vgs` had a white shirt sleeve (back view); the white pixels are
  recoloured to the gown's tan with their shading kept (`work/r2c7/gownfix/fix.py`, local). Shirt front and cuffs
  in the other frames are untouched.
- `r2c7trial` smoke 80/80, no rejected frames. r2c6 unchanged. The other matted rooms wait for disk.
- Room 3 matted too (881 cAnim frames, 6 objects). **Played in the engine:** the wardrobe cutscene (`03WARD`,
  `tools/playtest_scripts/room03_open_wardrobe.txt`) on r2c6 and r2c7trial. r2c6 shows a blocky hole at Holmes's
  head and gaps at the legs; r2c7trial is clean. Dumps: `work/r2c7/ward-*/attempt-01/dumps/` (local).
- Same run, both packs: room 3's newspaper (`Npaper`) is a broken patch, the gramophone cylinders (`03CIL1-3`)
  are white boxes, the fire (`03FIRPLC`) is 1996 art. LMY-139; 3D route for the next 3D batch.
- Walk-behind check, room 47 (both packs, `work/r2c7/r47-*/`): Holmes stops behind the round table and the
  armchair (the chair back with the smeared matte is out of reach); he is hidden the same way on both packs,
  no visible smear or halo.

## r2c7 (2026-11-28)
`generated/playable-overrides-2x-sprites-r2c7` (the trial renamed after the full build):
1. Base r2c6 (cloned), then `uv run python tools/matte_layer.py ...-r2c6 ...-r2c7 [scenes]` for every matted
   scene: 33094 cAnim frames, 430 room objects (logs `work/r2c7/matte-layer-*.json`).
2. Gown fix: `work/r2c7/gownfix/fix.py` on `coatwalk_vgs` frames 60-66.
3. Hero cAnim pilot from the gaming PC (`work/gaming-pc-canims/canim.py prepare|refs|gen|post`): 01HSCARF (cape),
   02HWARM (gown), 01WLOOK (Watson). Gates: crawl 1.26/1.23/1.10, flicker 0.95/1.11/0.86, all pass; identity by
   eye matches the video walks. Copied over `sprites/scene_00{1,2}/canim_*`.
Checks: smoke 80/80 (`work/r2c7/smoke-full.log`), `remaster.sidecars` passes. In the engine, `holmes_street.000`,
right-click the scarf on the railing, Remove: 01HSCARF plays with the new Holmes (r2c6 shows the 1996 figure).
4. Room 1 hero batch (2026-11-28): 01HROCK HTOSS HPLOOK HCGIVE HENTER HCHOC HBUTT HTBUTT HEAT HSHOW HPITCH HPET,
   all gates pass (crawl 1.03-1.54, flicker 0.91-1.12); by eye each follows the 1996 pose and props. Sidecars
   pass, rooms 1-2 load. The first reference prompt ("keep whatever the figure holds") made the reference
   pictures invent props (papers, flag, gloves); caught by the user on the reference sheet before any video was
   made. It is now "hands empty unless the 1996 frame clearly shows an object; add nothing".
   Left for later: 01HPBUY/HHILT/HBRAND (over 81 frames: windowed generation untested), 01WIN/WOUT (door).
5. Room 2 (221B) batch (2026-11-28): 25 new cAnims (Holmes in the gown, Watson indoors) plus 01WLOOK and
   02HWARM redone with the fixed prompt. All 28 generated pass the gates (crawl 1.01-2.33, flicker 0.87-1.22).
   Two Watson references were wrong before any video was made (bowler hat indoors on 02WKNOCK, no moustache on
   02WPOKE) and were redone with seed 43. By eye, 26 go in; two keep r2c6: 02HRUN (the figure turns to face the
   camera where 1996 runs off with his back to it) and 02HTAKE (the back of the gown renders black). A seed-43
   redo of their references is still wrong (front views; a prop in 02HTAKE's hand): back-view actions need a
   back-view reference. Manifest `layers.hero_canims` lists all 39 cAnims in the pack and the two kept.
   Sidecars pass; smoke rooms 1-2 render. Left: 2:1 2:2 2:10 2:26 2:38 (over 81 frames), stool/sitting 21 28 29
   36 37.
6. Rooms 55 and 25 (2026-11-28): 45 cAnims of 81 frames or fewer (Holmes in the cape; 25WBEADS/25WSMELL Watson
   in the street suit). The first references turned 26 back views (1996 frame 0: back three-quarters to camera)
   into side or front views, which would make him turn round in the video. Fix in `canim.py`: `NOTES`/`BACK_KEYS`,
   a per-cAnim "seen from behind" sentence chosen by eye from the 1996 frame; redone references all show the back.
   All 45 pass the gates; by eye 40 go in (18 + 22), 6 keep r2c6 (manifest `kept_r2c6`): 55HBITE (garbled sign),
   55HBOOK and 25HMATCH (navy trousers), 25HCOALA/25HMATCH/25HMATCA (the brown box turns gold), 25WBEADS (red
   suit, grey slab at the bead curtain). 02HTAKE now goes in (back-view note fixed the gown back); 02HRUN still
   turns to face camera and keeps r2c6. Sidecars pass; smoke 2, 25, 55 render. Pack total: 79 hero cAnims.
   Back-view check is now part of the reference review for every batch. Remaining in 55: 55HDESK, 55HULOCK,
   55HDESKD (over 81 frames).
7. Review-sheet bug and recheck (2026-11-28): the comparison sheets cropped the still into four equal columns, but
   the still's last column (street walk) is narrower, so the "new" panel I reviewed for rooms 2, 55 and 25 was
   partly the r2c6 panel. Fixed (panels located by the 6 px gaps) and all 74 rechecked. Changes: 55HBOOK goes in
   (its navy trousers were in r2c6, not the new video); out again: 55HDOWN (navy trousers), 25HPAPR2/25HPAPR3 (the
   papers, a clue object, are missing from his hand); those three are back on r2c6 frames (no matte).
8. Rooms 8 and 15 (first part): 13 generated, 11 in (room 8 all 8, incl. lying/kneeling; room 15 Holmes 3). Out:
   15WCABIN (white door panel), 15WCABIC (navy suit, gold door). Room 8 figures carry the dark room grade, like the
   walk. The morgue body in room 15 is a room object, not part of the cAnim, so it stays. Sidecars pass; smoke 8,
   15, 25, 55 render. Pack total: 88 hero cAnims, 11 kept on r2c6 (manifest `kept_r2c6`).
   Reference lessons: front three-quarter poses come out as profile or mid-stride; a stance rule that lists
   "kneels" makes standing figures kneel. Rule now: "if he stands still, he stands with both feet on the ground".
   Found in passing: in the r2c7 matte version of 15HNOTE the note in his hand comes out dark, not white
   (the matte leaves held paper out; the video version keeps it).
9. Rooms 8, 15, 18 (second part): references redone with the back-view note and the stance rule. Back views now
   come out right; front three-quarter views still turn to profile, mid-stride, and crouching or lying figures
   stand up, so those stay on r2c6 (next try: a second identity picture, standing and facing the camera). 18
   generated, 11 in (room 8: 6; room 15: 15HSERCH, 15HCABIC, 15HEXAM; room 18: both 18HBUTT). Out: 15HOPEN1-3
   (garbled plaque on the morgue drawer; 2 and 3 also misplaced, IoU 0.36), 15HHAT and 15HCABIN (turn to face the
   camera at the end), 18HABRT1/2 (the pole he holds is missing). Sidecars pass; smoke 8, 15, 18 render. Pack:
   99 hero cAnims, 18 kept on r2c6.
10. Front-facing poses (2026-11-28): neither prompt notes nor a second identity picture (`holmes_cape_front`,
   standing, facing the camera; `refs/front_id_s43` on the PC) make the reference face the camera; it stays in
   profile. But the video follows the 1996 motion: 5 standing cutscenes made from profile references (08HLITE1/2,
   18HCHECK, 18HPOCK, 18HFLIP) come out facing the camera like 1996. All 5 in. Also: the pole in room 18 is a room
   object, not part of the cAnim, so 18HABRT1/2 were wrongly rejected; both in. Pack: 106 hero cAnims, 16 kept.
   Queued: the other front-facing and crouching cAnims of rooms 8, 15, 18 straight to video.
11. Front-facing and crouching cAnims of rooms 8, 15, 18 straight to video (16): 14 in; the video follows the 1996
   pose even where the reference is in profile or stands. Out: 18HGAFF (the wooden boat hook turns pale teal) and
   08HCLCK3 (turns to face the camera at the end of a back view). Sidecars pass; smoke 8, 15, 18 render. Pack: 120
   hero cAnims, 18 kept on r2c6. Rule from here: references are checked for back views and invented props only;
   front/side mismatch is no longer a reason to redo.
12. Rooms 12, 51, 54, 22 (2026-11-28): 63 cAnims of 81 frames or fewer. 23 back views got the back-view note
   before any video; the other 40 went to video: 31 in, 9 out, all for the same reason: an object Holmes handles
   is part of the cAnim and the video redraws it in the wrong colour or with a fake logo (12HLCASE/12HOCASE red
   case white or yellow, 51HCAM camera yellow, 51HLOOK/51HEXAM/51HTAKE/51HNUMB grey box tan, 54HBOX logo, 54HBOX2
   box white). Pack: 151 hero cAnims, 27 kept on r2c6. Smoke 12, 22, 51, 54 render; sidecars pass.
   Pattern to fix next: handled objects. Idea: name the object colour in the prompt from the 1996 frame, or paste
   the 1996 object (cAnim alpha outside the figure) back over the video frame.
   Back views of rooms 12, 51, 54, 22 (23, references redone with the back-view note first): all 23 in. Pack: 174
   hero cAnims, 27 kept on r2c6.
13. Handled objects: the figure matte includes objects he handles (the 51HTAKE box is inside it), so the video
   redraws them. Objects often enter after frame 0, so the reference can't carry them. Fix: `OBJECTS` in `canim.py`,
   a per-cAnim phrase naming the object and its 1996 colour, added to the video prompt. Retry of the 7: 5 in
   (12HOCASE red case; 51HLOOK/EXAM/TAKE/NUMB dark wooden box with brass and white papers). Still out: 12HLCASE
   (blue trouser hems), 51HCAM (tripod came out light wood; the note said "wooden"; now "black tripod").
   Pack: 179 hero cAnims, 22 kept on r2c6.
14. Rooms 44, 11, 24, 20, 46, 43, 16, 27 (2026-11-29): 89 cAnims (81 frames or fewer). 31 back views got the note
   first (all right on the redo); 20WRUN not generated (1996 Watson bareheaded in a dark suit, no costume for it).
   The 57 others: 54 in. Out: 24HSHAKE (framed pictures turn into a gold sheet), 16HNOTE (note gets a red logo),
   27HDESK (garbled text label on the desk). Sidecars pass; smoke on all 8 rooms renders. Pack: 233 hero cAnims,
   26 kept on r2c6. The 31 back-view videos and the 51HCAM retry are generating.
   Back views of those 8 rooms (32 incl. a 51HCAM retry; the first run died on an SSH drop after 21, and `gen`
   clears each key's output, so all were redone; SSH/SCP now send keep-alives): 21 in. Out: 11HCHAIR (turns to face
   the camera), 11HPORTO/11HSAFEO/11HSAFER/11HSAFEC (dark wall safe and portrait turn white), 24HCLOTH (figure lost),
   46HSNIFF/46HLOAD/27HCGLOB/27HOGLOB (garbled text labels), 51HCAM (tripod white this time). The video prompt now
   ends "No text, letters, labels or signs anywhere." Pack: 254 hero cAnims, 36 kept on r2c6.
15. Rooms 32, 29, 7, 40, 49, 34, 42, 45, 37, 31, 17, 41, 14, 6, 13, 36 (2026-11-29): 129 cAnims. 43 back views got
   the note first (all right on the redo; 07WCLOAK reference showed two people, redone with seed 43). 5 not
   generated: 41HSLOT1/2, 45HLSPIK, 45HREAD (figure partly hidden or head only), 14WDOORC (door in the drive).
   Of the other 80: 75 in. Out: 32HDOPEN (a flag appears), 32HTAKE (logo box), 34HSWEAT (garbled sign); these
   prompts predate the no-text rule. 14WDOORO and 14WREAD fail the crawl gate. Sidecars pass; smoke on all 16 rooms
   renders. Pack: 329 hero cAnims, 46 kept or not generated. The 44 back-view videos are generating.
   Scheduling: `gen` of the next set now overlaps `post` of the last (post only reads from the PC), so the GPU
   doesn't idle while the Mac post-processes.
   Back views of those 16 rooms (44 incl. 07WCLOAK): 38 in. Out: 40HART (a camera appears; the 1996 figure is half
   hidden), 34HSWEAT and 31HSTILT (turn to face the camera), 31HHOOP (dark hoop becomes a grey disc), 14HDOORO (white
   blob on the door), 06HTORCH (a flag appears). Pack: 367 hero cAnims, 52 kept or not generated. Full smoke 80/80,
   sidecars pass.
16. Last cape rooms 4, 5, 10, 19, 21, 23, 26, 28, 30, 33, 35, 38, 47, 48, 50, 52, 61, 73, 74 (2026-11-29): 79 cAnims.
   36 back views (incl. Watson's 04WWIN/04WLOSE) got the note first; 48HSERCH (a body lies in the cAnim) and
   74WSCARF (Watson half hidden) not generated. Of the other 41: 35 in. Out, all handled objects: 19HCLOSE/
   19HTOPEN/19HTCLOS (the wooden chest's lid or tray turns silver, white or yellow), 26HCOAT (the tan coat he lifts
   turns pale), 48HGUN (bag turns black), 48HBLANK (orange bag appears). Sidecars pass; smoke on the 14 rooms
   renders. Pack: 402 hero cAnims, 60 kept or not generated. The 36 back-view videos are generating.
   Room grades tint the coat (green in rooms 10, 23, 50; warm in 20) like the walk there, so it reads as light.
   Back views of the last cape rooms (36): 33 in. Out: 19HOPEN (chest turns yellow; gates fail), 33HBOX (small text
   label), 74HSCARF (turns to face the camera). Pack: 435 hero cAnims, 63 kept or not generated. Full smoke 80/80,
   sidecars pass. All cape rooms are now done for cAnims of 81 frames or fewer.
17. Retries, play-test pass 12, LMY-139 and LMY-140 (2026-11-30):
   - Handled-object and label retries: 43 of the kept cAnims got an object note (the 1996 colour of the box, chest,
     safe, camera, hoop or paper) or a trouser-colour sentence. First half (22): 20 in. Out: 25HBOX2 (the dark box
     turns cream) and 12HLCASE (the red case turns blue); both are queued again with seed 11. Second half (21): 16 in. Out: 15HOPEN1, 15HOPEN2, 27HDESK, 32HTAKE
     and 34HROLL; the video still invents a garbled text label even with the no-text prompt, so they stay on r2c6.
   - Play-test pass 12 found 49 video cAnims that lose a clue paper or photo, blank a printed page, erase Mycroft's
     bust or swap the deerstalker (F33-F40). Those are back on r2c6 in the pack, listed in `kept_r2c6` with the
     fault, and the video files are kept in `work/r2c7/pass12-video/`. They are queued again with per-fault prompt
     sentences (`EXTRA` in `work/gaming-pc-canims/canim.py`). Pack after all of this: 422 video hero cAnims, 76 kept.
   - LMY-140 (held objects the matte dropped) is fixed in `tools/remaster/stages/assemble.py` (commit dd395aa).
   - LMY-139: room 3's newspaper, wax cylinders and fire are repainted over the redraw (one Qwen edit each, native
     alpha; for the fire, only the flame pixels inside the dark grate opening). The wardrobe base (room_004) lost its
     purple fringes. Checked in the engine (`work/r2c7/l139-room3/`). Script: `work/r2c7/lmy139/make.py`.
   - Sidecars pass. Rooms 56/57 use the new costume `holmes_evening` (evening dress; LMY-143 asks the user,
     comparison `work/r2c7/evening-suit-refs.png`).
18. Gown rooms, evening dress and the first long cAnims (2026-12-01): 12 cAnims.
   - 01HPBUY (85 frames) and 01HHILT (110) are the first windowed videos: two windows with a 9-frame overlap. The
     seam (frames 76-86) is smooth, and both pass the gates.
   - Gown rooms 3/82: 03HWARD-type wardrobe back views, 03HVIO2, 82HVDOWN, 82HPDOWN.
   - Evening dress in room 56 (`holmes_evening`, LMY-143) and 56WBOW. Two references showed two men; redone with
     seed 43.
   - 11 in. Out: 57HBOMB2, which turns to face the camera at the start (1996: back view).
   - Pack: 433 video hero cAnims, 76 kept. Sidecars pass.
   - Held papers: the regenerated pass-12 cAnims still lost their papers. The raw video has them; the PC's SAM matte
     cuts them out. `post` now adds held objects back to the matte (`held()` in `work/gaming-pc-canims/lib.py`):
     pixels that touch the figure, sit above the knees and differ from the local studio grey, with a lower
     threshold where the 1996 frame has something.
   - Scene 77 is room 12 ransacked. Its cAnims with frames identical to room 12 reuse room 12's video, graded for
     room 77.
19. Pass-12 regenerations and scene 77 (2026-12-01):
   - Of the 51 regenerated cAnims (seed 11, per-fault prompt notes, new held-object matte), 45 are in after a by-eye
     check against 1996 (paper, photo, pages, hat, case; zoom crops on the paper).
   - Out, kept on r2c6 with a reason: 02HREAD (the newspaper becomes a navy book), 02HPHOT1 (the photo stays dark),
     20HPUP (brimmed hat), 11HBUSTM/11HBUSTP (the bust becomes a white blob), 25HPAPER (turns to the camera).
   - Scene 77: 11 cAnims reuse room 12's video.
   - Kept with a reason, not generated:
     - 02HCOFF/02HCON: coat change inside the cAnim;
     - 15HHUBEX/15HHUBLA/15HXPRAB/15HXPRAR/15HSHEET: the covered body is part of the cAnim;
     - 82WPIPEC: no figure;
     - 57WINDC: fire.
   - LMY-141 and LMY-142 are done. Pack: 489 video hero cAnims, 40 kept. Sidecars pass.
   - Full smoke on r2c7 at 489 video hero cAnims (2026-12-01): 80/80 scenes render (`work/r2c7/smoke-1201/`).
20. Batch 12, long cAnims and leftovers (2026-12-01):
   - 57 cAnims: every hero cAnim over 81 frames (windowed generation) plus the short leftovers from rooms 1, 2, 8 and
     15 and scene 77. The first run died after 26 windows (the PC's GPU driver reset and ComfyUI went down); rerun
     after a restart.
   - 56 pass the gates; 48 are in after a by-eye check against 1996. The seam at frame 81 is smooth (frames 77-85
     checked on 33HVIO, 74HRESC, 48HDOC, 55HDESK).
   - Room 50/61 cAnims have an olive cast on the grey cape. This is the room grade: the room-50 cAnims accepted
     earlier have the same cast, so the room stays consistent.
   - Out, retried in batch 13 with prompt notes (seed 11):
     - 01WIN/01WOUT: the 221B door turns white as it opens;
     - 02HGASO: turns to face the camera in the first frame;
     - 02WFAN: faces the camera (1996: back view), and the stool turns white;
     - 11HBOOKT: a white bookcase appears behind him;
     - 15WLOOK: Watson's face is pale white;
     - 18HGGUN: the gun becomes a glowing tube;
     - 24HTRASH: the grey bin becomes a cardboard box;
     - 02WMATCH: fails the crawl gate (3.27).
   - Also in batch 13: 02WCLOCK and 02WLAB (new refs with hair; the first refs made Watson bald) and
     57HBOMB2.
   - Pack: 537 video hero cAnims and 40 kept, of 587 hero cAnims (`plan.json`). The 12 above are not yet in either
     list. Sidecars pass.
21. Batch 13, retries of the batch-12 faults (2026-12-01, seed 11, prompt notes per fault):
   - All 12 pass the gates.
   - In (4): 02WFAN (back view, dark stool), 18HGGUN (wooden gun), 24HTRASH (grey metal bin), 57HBOMB2 (back view).
   - Kept on r2c6 after two tries (5), with the reason in the manifest:
     - 01WIN/01WOUT: grey patches beside the opening door;
     - 02HGASO: the gas fitting becomes a grey blob;
     - 11HBOOKT: the opened bookcase becomes a white cabinet;
     - 15WLOOK: pale face.
   - 02WCLOCK and 02WLAB now have hair. They and 02WMATCH turn the dark stool pale, so they are retried in batch 14
     with a stool note (seed 23).
   - Pack: 541 video, 45 kept, of 587 hero cAnims; 3 in batch 14. Sidecars pass.
22. Batch 14, stool retry (2026-12-01, seed 23):
   - In: 02WCLOCK and 02WLAB (dark stool, Watson with hair, back views as 1996).
   - Kept: 02WMATCH fails the crawl gate again (3.31) and faces the camera.
   - Every hero cAnim in `plan.json` (587) is now either video or kept with a reason: 543 video, 46 kept. Sidecars
     pass.
   - Full smoke on r2c7 at 543 video hero cAnims (2026-12-01): 80/80 scenes render (`work/r2c7/smoke-1201b/`).
23. Batches 15 and 16, the 36 Holmes-only cAnims outside `plan.json` (2026-12-01; see `docs/npc-inventory.md`):
   - Batch 15 (refs checked by eye, 10 back views redone with seed 43): 28 of 36 in.
   - Faults: five room-3 cAnims faced the camera where 1996 shows his back (03DRESS also showed stray watermark
     text); 15OPEN4's morgue cabinet became a screen; in 67PACE1 and 67VIO the violin became white paper.
   - Batch 16 (seed 29, a prompt note per fault): 03REMOVE, 03PINUP, 03DRESIN, 15OPEN4, 67PACE1 and 67VIO in.
     03MODEL1 and 03DRESS still face the camera, so they stay on r2c6 with a reason.
   - Every hero cAnim is now tracked: 623 (587 in `plan.json` plus these 36). 577 are video and 48 kept with
     reasons (manifest `kept_r2c6`). Sidecars pass.
24. NPC cAnims, the 41 in `docs/npc-inventory.md` (2026-12-01, layer `npc_canims`):
   - Casting: one modern picture per character, made from a 1996 frame (12 characters, `npc_cast.py`). The capman's
     moustache and the lace woman's modern hair were redone at seed 47.
   - Refs: back views and seated or lying poses drifted to standing front views; redone with pose notes (seed 43).
   - Half A (seed 7): 17 in. Half B (19, redone refs): 17 in. 50MDUST faced the camera, and 52SPASS turned round in a
     scarf and failed the crawl gate (3.49).
   - Retries: the cupboard doors in 39DOCAB and 39DCCAB, the kneeling man in 56QKNIGT (a white bust), and 50MDUST
     are in. 42VCLOSE (door panes go white, then a pink blob) and 52SPASS (white patches) keep the 1996 sprite, as
     does 42VOPEN (the man only shows through the panes).
   - Total: 38 video, 3 kept. Sidecars pass.
25. The 4 cAnims with Holmes and an NPC (2026-12-01, layer `hero_canims`, costume holmes_cape):
   - Refs show both people: Holmes from his costume picture, the other person described in the prompt (`TWO` in
     `canim.py`). 10CGRAB's first ref had three people (redone).
   - In: 35THRO1 (the bald man throws Holmes), 48PDIE (the soldier dies at his feet), and 10CGRAB (the man in the bowler
     grabs Holmes). 10CGRAB needed a ref with the two men placed as in 1996; with Holmes on the left of the ref, the
     video swapped their coats.
   - Kept: 10CSHAKE (three tries; the bowler man turns grey like Holmes, and dark blobs appear on the door).
   - Hero layer total: 629 tracked, 580 video and 49 kept with reasons. Sidecars pass.
   - Full smoke on the final r2c7 (2026-12-02, 580 video hero cAnims and 38 NPC cAnims): 80/80 scenes render
     (`work/r2c7/smoke-1202/`).
26. Kept cutscenes, invented labels (2026-12-02, `docs/kept-cutscenes.md` B2):
   - Lever: paste r2c6 pixels back over the label in the video sprites (`helpers/patch.py`; the video sprite is
     padded 16 px).
   - In: 32HTAKE, 15HOPEN1, 34HROLL and 27HDESK.
   - Left: 15HOPEN2.
   - Hero layer: 584 video, 45 kept. Sidecars pass.
   - Same lever on broken objects: 02HREAD and 11HBUSTP are in; 11HBUSTM is not clean yet. Hero layer: 586 video,
     43 kept. Sidecars pass.
   - Also in: 01WIN, 01WOUT, and the NPC cAnims 42VCLOSE and 52SPASS. Hero layer: 588 video, 41 kept. NPC layer: 40
     video, 1 kept (42VOPEN). Sidecars pass.
27. Kept cutscenes, face-turns (2026-12-02, `docs/kept-cutscenes.md` B1):
   - Lever: back-view identity pictures per costume (`backcast.py`).
   - 11 of 12 in. Two of them (34HSWEAT, 25HPAPER) use r2c6 frames for the few turned frames at one end.
   - Left: 02HRUN.
   - Hero layer: 599 video, 30 kept. Sidecars pass.
28. Kept cutscenes, retries (2026-12-02):
   - In: 20WRUN, 14WREAD, 15WLOOK and 15HSHEET (recoloured).
   - Still kept: the morgue set (the sheet turns into a coat), 48HSERCH (uniform colour), 24HCLOTH, 02HRUN and
     02HGASO.
   - Hero layer: 603 video, 26 kept. Sidecars pass.
   - Full smoke on r2c7 at 603 video hero and 40 NPC cAnims (2026-12-02): 80/80 scenes render
     (`work/r2c7/smoke-1202b/`).
   - 48HSERCH in after a regen with a uniform note. Hero layer: 604 video, 25 kept. Sidecars pass.
   - Full smoke at 604 video, 25 kept (2026-12-02): 80/80 scenes render (`work/r2c7/smoke-1202c/`).
   - 20HPUP in (back-view identity, seed 97). Hero layer: 605 video, 24 kept. Sidecars pass.
   - 25WBEADS in (regen plus slab pixels from r2c6). Hero layer: 606 video, 23 kept. Sidecars pass.
   - Full smoke at 606 video, 23 kept (2026-12-02): 80/80 scenes render (`work/r2c7/smoke-1202d/`).
   - 02HPHOT1 in (photo note, seed 107). Hero layer: 607 video, 22 kept. Sidecars pass.
   - 11HBOOKT in (bookcase note, seed 109); 11HBUSTM still kept. Hero layer: 608 video, 21 kept. Sidecars pass.
   - 15HOPEN2 in (drawer note, seed 113). Hero layer: 609 video, 20 kept. Sidecars pass.
   - Morgue: 15HHUBEX, 15HHUBLA and 15HXPRAR in (sheet note, seed 127); 15HXPRAB still kept. Hero layer: 612 video,
     17 kept. Sidecars pass.
   - 02HGASO in (glassware note, seed 131); 15HXPRAB still kept. Hero layer: 613 video, 16 kept. Sidecars pass.
   - 15HXPRAB in (ref with the body, seed 137). Hero layer: 614 video, 15 kept. Sidecars pass.
   - 24HCLOTH in (cloth in ref, rack pasted from r2c6). 11HBUSTM still kept. Hero layer: 615 video, 14 kept.
     Sidecars pass.
   - Full smoke at 615 video, 14 kept (2026-12-02, `work/r2c7/smoke-1202e/`): 79/80 render. Scene 8 hit
     `SDL_BlitSurface ... 'src' is invalid` in all 5 attempts, then rendered on a re-run alone (`smoke-1202e8`). Its
     sprites are unchanged since smoke-1202b/c/d, which passed, so this reads as a flake: 80/80.
   - 02HCON in (coat-change note, seed 151); 02HCOFF still kept. Hero layer: 616 video, 13 kept. Sidecars pass.
   - Full smoke at 616 video, 13 kept (2026-12-02): 80/80 scenes render (`work/r2c7/smoke-1202f/`).
29. Lab 16 window clouds (play-test F43, LMY-147; 2026-12-02):
   - Fault: the pack's cloud objects `16CLOUD1-3` (`sprites/scene_016/room_012..014`) held crops of brick wall and
     stove pipe (in r2c6 too), not clouds.
   - Fix: replaced with 2x Lanczos plus a light blur of the 1996 cloud sprites, origin 0,0. The old files are in
     `work/lab16-clouds-backup/`.
   - Sidecars pass; scene 16 smoke renders. Not yet checked by eye in the engine.
30. Room 11 mantel bust (play-test F41, LMY-145; 2026-12-02):
   - Fault: in r2c7 the `Bust1` object (`sprites/scene_011/room_012`) was a crop of wallpaper in the bust's
     shape, so the bust vanished.
   - Fix: the modern r2c6 bust recoloured silver as in 1996, with the r2c6 origin. The old files are in
     `work/room11-bust-backup/`.
   - Sidecars pass; scene 11 smoke renders. Not yet checked by eye in the engine.
31. Room objects that became background crops (found 2026-12-02 from F41 and F43):
   - In r2c7, the lab-16 cloud objects and the room-11 bust held crops of the room background (brick, wallpaper)
     instead of the object.
   - A scan of all 2175 room objects against the 1996 sprites is in `work/r2c7/objscan-1202.txt` (mean colour
     difference at 1x; "no overlap" means the alpha shapes do not meet). 37 objects have no overlap.
   - Redraws legitimately change colour, so a high score is not proof. These need an eye check, starting with
     the "no overlap" list and close-up 94 (F42, LMY-146: a pale box behind the steaming beaker).
   - Second scan: r2c7 vs r2c6 distance to 1996 (`work/r2c7/objscan-r2c6-1202.txt`). By eye, the top 12 show
     three objects the matte layer emptied. All three were restored from r2c6 (backup
     `work/r2c7-object-restore-backup/`); sidecars pass and scenes 6, 7 and 74 render.
     - 006/011: the wrecked cart's wheels.
     - 007/006: the door's hatchet and gouges, which are clue damage.
     - 074/007: a rug piece.
   - 003/021 (room 3: the fireplace reduced to the fire) may be the LMY-139 fire work; it was left as is.
   - The rest of the list (from rank 13) is not yet checked.
   - Ranks 13-30, by eye: three more objects emptied by the matte layer were restored from r2c6. Scenes 15, 37 and
     42 render.
     - 015/021: the body under the sheet on the morgue slab (story-critical).
     - 042/005: a dark post.
     - 037/025: the dark edge of a board.
   - The rest of ranks 13-30 are redraw style changes or the LMY-139 room-3 work.
   - Full smoke after the object restores, cloud and bust fixes (2026-12-02): 80/80 render (`work/r2c7/smoke-1202g/`).
32. Lab close-up 94 band (play-test F42, LMY-146), diagnosis only (2026-12-02):
   - Cause: the parchment cAnim (`sprites/scene_094/canim_004`, the same in r2c6 and r2c7) is an opaque rectangle
     carrying its own copy of the shelf and bottles, lit lighter than the room background. Once the parchment is
     gone, its edges read as a pale band behind the beaker (`work/playtest/story-10/keep/lab94_band_pack_vs_orig.png`).
   - Fix to do: a matte for canim_004 (parchment, steam and beaker only), or grade its background to the room.
   - Fix applied (2026-12-02): `work/gaming-pc-canims/helpers/bgmask.py` makes canims 0, 1, 3, 4 and 5 of scene 94
     transparent wherever the 1996 frame equals the 1996 room background at the cAnim's position (tolerance 40, 1 px
     grow, soft edge). The redrawn room now shows behind the beakers and the parchment. Backup in
     `work/r2c7-lab94-backup/`. Sidecars pass; scene 94 smoke renders. Not yet checked by eye in the engine.
33. Chemistry close-ups 92-98 (2026-12-02):
   - The same opaque-background cAnims as lab 94 are in 92, 93 and 95-98: 60 cAnims are at least 30% a copy of the
     1996 room background.
   - All 60 are now masked with `helpers/bgmask.py`. By eye on 12 random samples, 11 are clean (glassware only); one
     (a stirring rod at a shelf) keeps its background, as before.
   - Backup in `work/r2c7-closeup-backup/`. Sidecars pass; scenes 92-98 render. Not yet checked by eye in the
     engine.
34. Engine check of lab 16 (2026-12-02): `playtest_story.py` with `--save baker.000 --origsave --pack
   generated/playable-overrides-2x-sprites-r2c7` and `POSTLOAD_SCENE=16`. Without `--pack`, the tool uses an old
   pack (`work/playtest/story-setup/pack`, 2026-11-23); the first check used it by mistake (frame `work/r2c7/lab16-after-cloudfix.png`).
   - The brick and pipe chunks are gone. The cloud sprites are now soft and 45% opaque.
   - Still wrong:
     - The top pane rows were speckled. Cause: 16WINDX (`room_024`) has three frames and only frame 0 had been
       denoised. All three are now median- and bilateral-filtered (backup `work/lab16-clouds-backup/`). The speckle
       is gone in the engine; those panes are a slightly flatter grey.
     - With r2c7, Dewar (a room object) is a smooth 2x of the 1996 actor, but his coat is a flat blown-out white
       next to the redrawn room. People drawn as room objects are not restyled (`docs/npc-inventory.md`, gap).
   - Full smoke after the close-up masks and lab 16 fixes (2026-12-02): 80/80 render (`work/r2c7/smoke-1202h/`).
35. Kept cutscenes, last levers (2026-12-02, `docs/kept-cutscenes.md`): four of the five noticeable keeps are now video.
   Hero layer: 620 video and 9 kept.
   - 02HRUN: split clip. Video frames 0-8 kept, frames 9-26 generated as their own job
     (`helpers/split.py make/merge`, alias key `c002_220`). The ref picture is pinned as the four known lead-in frames
     (`pc_gen.py` `known_ref`, `canim.py` `KNOWN_REF`). Depth control cannot tell a back from a front; without the
     pinned frames every try turned him to the camera. He now walks away with his back to us, as in 1996.
   - 02HCOFF: split clip. The cape run is kept for frames 0-93; frames 94-123 are generated with holmes_gown (alias
     `c002_201`). The coat stand of frame 93 is pasted into the tail frames so that it does not change at the seam.
   - 11HBUSTM: composite (`helpers/figover.py`). The r2c6 frame (silver bust, blue wall panel) with the video Holmes
     on top, only inside his dilated 1996 matte. Pale pixels (the invented cream bust) and olive pixels over the slate
     panel are left out; holes where the old hat would show are inpainted. Fixes LMY-145's cutscene.
   - 14WDOORO: new matte. The 1996 matte had lost his legs and included the door. `helpers/rematte.py` rebuilds the
     drive and prior from |1996 frame - 1996 room| inside a box that stops at the door's edge. Video at seed 197 keeps
     his back to us; the grey studio halo is inpainted (`helpers/dehalo.py`), and right of the door's edge the room's
     own door and handle are restored.
   - 10CSHAKE: still kept. `helpers/two_over.py` composites the r2c6 door, the bowler-man video and a Holmes video
     generated alone (alias `c010_203`, matte split at the column that best separates the black coat from the grey cape,
     `rematte.py PICK=right`). Both men read as video, but a hand fragment floats in the handshake (frame 33) and the
     bowler man going back in (frames 45-55) looks ghosted.
   - Sidecars pass. Full smoke at 620 video and 9 kept: 80/80 render (`work/gaming-pc-canims/smoke-1202i.log`).
36. 10CSHAKE in (2026-12-02): hero layer 621 video, 8 kept (all group A in `docs/kept-cutscenes.md`).
   - `helpers/two_over.py c010_002 sprites_head sprites scene_10` with `HAND=28-43 CLOSED=0:18,47:68 EARLY=19:21`.
     The bowler man comes from the bowler-identity video (`sprites_head/`). Holmes comes from a video of him alone over
     frames 22-68 (alias `c010_203`, seed 211). The door comes from r2c6 while it moves, and from the redrawn room
     while it is shut.
   - Holmes is taken where his sprite differs from the pack room (the sprite is opaque over its plate). In 28-43,
     pixels beyond his leading hand are dropped (the video drew the other man's sleeve there). Grey and pale
     studio pixels round the bowler man are dropped, except his shirt inside his own silhouette.
   - Left as is: frames 19-21 show the r2c6 Holmes as a sliver in the door gap; the door shuts two frames early (47).
   - Sidecars pass. Full smoke at 621 video and 8 kept: 80/80 render (`work/gaming-pc-canims/smoke-1202j.log`).

37. Play-through overlay faults (2026-12-04, pass 16 issues). Fixed with `work/gaming-pc-canims/helpers/roomcut.py`:
    for an overlay object at one fixed place, keep only the pixels that differ from the 1996 room background,
    so the new background shows around it. Old frames are in `work/r2c7-overlay-cut-backup/`.
    - F49 (LMY-154), Croydon 48: 48CUTROP and 48CUTRP2 carried a triangle of 1996 ground. Now only the cut rope
      draws (engine check from `p16_croy4.000`).
    - F50 (LMY-155), Croydon 48: 48SMOKE carried a rectangle of 1996 sky, building and shed. Now only smoke
      (`p16_sword.000`).
    - Close-up 74: 74SMOKE had a balloon edge and drew as dither speckle. It is cut and softened into grey haze
      (`helpers/smokesoft.py`; `p16_croy8.000`).
    - F42 (LMY-146), lab close-up 94:
      - 94BK7 (beaker and steam) carried 1996 shelf wood and book spines; it is cut to the beaker and steam.
      - 94BURNER sat on a pale box; it is identical to the background, so it is now fully transparent and the
        background's burner shows.
      - The parchment objects (94SLIST, 94LIST and the A variants) add the parchment and are left as they are.
    - Croydon 48, follow-ups from the same engine checks:
      - The rope objects are re-cut thin (`CLOSE=3 DIL=1`), so the rope no longer reads as a broad band.
      - 48PCUT (the colonel with the sword) carried the same ground triangle; it is cut.
      - The lying colonel 48PTALK and 48PDEAD sat on a mound of 1996 dirt. It is removed with
        `helpers/dirtcut.py` (flood-fill from the bottom edge through ground colour, tolerance 14).
    - Re-checked and no longer reproducing in the current pack:
      - F43 (LMY-147), lab 16 clouds;
      - F41 (LMY-145), room 11 bust: drawn when `p11_flat.000` is loaded in normal play;
      - F53 (LMY-158), piano haze: 50OPIANO draws cleanly from `p16_s61k.000`.
    - Full smoke test after these fixes: 80 of 80 scenes render (`work/r2c7/smoke-1204.log`); sidecar check passes.

38. Play-through background and object faults (2026-12-04, pass 16 issues LMY-149 to 153, 156, 157, 159, 160).
    Targeted edits use `work/gaming-pc-canims/helpers/pcedit.py`: crop a box from the pack background, give the
    PC's image-edit job (the `refs` job) the crop plus, where useful, the 1996 crop, then paste the result back with
    a 16-px feather. Crops, results and before/after previews are in `work/r2c7/bgfix/<tag>/`. Original backgrounds
    are in `work/r2c7-bgfix-backup/`.
    - F44 (LMY-149), morgue 15: the r2c7 frame of 15HXPBOD (`scene_015/room_022`) had a giant face drawn into the
      sheet. It is redrawn from the 1996 frame as a body under a plain white sheet, with the 1996 outline as alpha
      (`obj15_body`). Checked from `morgue.000`.
    - F45 (LMY-150), St Bart's 13: the speckle strip was the 1996 frame of 13COLM2 showing through. The r2c7 frame
      was narrower (88 px against 108), and the engine draws the uncovered part of the 1996 frame. Found by rendering
      with sprites left out of a symlinked test pack.
      - `helpers/padcover.py` pads every room-object override that does not cover its 1996 frame (180 frames, 104
        objects across the pack) with transparent pixels and moves the sidecar origin to match.
      - The strip score dropped from 25.6 to 8.8.
    - F46 (LMY-151), Needham's hovel 19:
      - The shoes clue is drawn back by the chair (`bg19_shoes`).
      - The room is dimmed by 0.6 with `helpers/dimroom.py`: the background, every sprite under
        `sprites/scene_019` and the walk-sprite grade matrices. Mean L is now 17.9 (1996: 20.3); the top decile is
        35.7 (1996: 35.7).
      - Needham's speckled shirt is fixed by the room-people restyle.
    - F47 (LMY-152), Fanshawe 28: the statue group is painted in the 1996 colours (`bg28_statue`).
    - F48 (LMY-153), Kensington 47: the background flag is the German imperial black-white-red (`bg47_flag`). The
      exit object 47EXIT (`scene_047/room_022`) drew its own US-style flag over it. Its flag pixels are replaced
      from the corrected background (located exactly, error 0).
    - F51 (LMY-156), shed close-up 74: the side-wall gibberish is now faded, worn lettering, as unreadable as in
      1996. The front keeps the 1996 stencil "LIGHTER THAN AIR CLUB" look.
    - F52 (LMY-157), Lloyd-Jones 50: the invented man at the window is removed (`bg50_man`).
    - F54 (LMY-159), Spitalfields 36: the phrenologist sign reads "Phrenologist / Brains evaluated and /
      Handwriting Analyzed". The model misspelt "evaluated" at three seeds, so that line is typeset in Georgia Bold
      over an inpainted line.
    - F55 (LMY-160), phrenologist 38: the bodiless legs under the table are removed (`bg38_legs`).
    - Engine checks for 13, 15, 19, 28, 36, 38, 47, 50 and 74 are in the session scratchpad.
    - Full smoke test: 80 of 80 (`work/r2c7/smoke-1204b.log`). The sidecar check passes.
    - F56 (LMY-162), Ratchet's 39: 39FIRE1-3 (`scene_039/room_024`-`026`) were opaque rectangles carrying 1996
      bricks. They are cut to the flames and grate with `helpers/roomcut.py`; FIRE2 is rebuilt from the 1996 frame
      (`FROM1996=1`). Backups: `work/r2c7-overlay-cut-backup/scene_039/`.
    - F57 (LMY-163), Turkish baths 34: the bather 34BATH1 was shredded r2c7 art. It is restyled whole in the
      missed-people pass (docs/npc-inventory.md, LMY-164).
    - F58 (LMY-166), Lawton's drawing room 22: green colour-key residue in all six 22FIRE frames
      (`scene_022/room_003`, the lamp and its floor glow) made transparent. Backups:
      `work/r2c7-overlay-cut-backup/scene_022/room_003/`.
    - F59 (LMY-167), Billiard Academy darts: an engine fix. Darts draws over scene 26 without a scene change, so the
      room's hires background covered the board. `Darts::playDarts` clears it, and returning to scene 26 reloads it.
      Engine `af4df732d` (branch `claude/darts-hires`), frozen as `scummvm-phase5-darts`; the release profile,
      `docs/reproducing.md` and the smoke script use it. Checked from `p16_darts.000`
      (`work/playtest/story-10/f59/d2.png`).
    - F61 (LMY-169), Hargrove Studios 40: the green at Hargrove's feet was 40SHADW5 (`scene_040/room_005`), a
      foreground strip of floor and stool foot whose three pack frames were green and blue noise. Rebuilt from the
      redrawn background at the object's place (1x 540,362) with the 1996 outline as alpha. Backups:
      `work/r2c7-overlay-cut-backup/scene_040/room_005/`.
    - F62 (LMY-170), Hargrove's private studio 51: accepted. The red-shaded lamp stands where 1996 hangs a red
      safelight; no story use. Reopen for a PC edit if wanted.
    - F65 (LMY-173), import/export office 54: the clue calendar is 54PAPER2 (`scene_054/room_009`), whose redrawn frame
      was only the plain pillar. Replaced with the 1996 calendar upscaled 2x with the local Real-ESRGAN. Backup:
      `work/r2c7-overlay-cut-backup/scene_054/room_009/`.
    - F66 (LMY-174), manager's office 55: 55WGUN (`scene_055/room_010`) reverted to its pre-restyle r2c7 frames,
      which keep Watson's revolver (kept as r2c7 like 35WSWEAT). The play-through recheck found Watson still empty-handed:
      in that state the engine draws `wats55a`, image 55WGTALK (`scene_055/room_009`, 35 frames), so that object is
      reverted the same way; rechecked from `p16_mgr.000` (`work/playtest/story-10/mgun/a.png`). Restyled frames kept
      in `work/r2c7-restyled-reverted/scene_055/`.
    - F67 (LMY-175), manager's office 55: 55FTANK2 (`scene_055/room_026`) had been regenerated on a grey backdrop;
      its 1996 frame equals 55FTANK frame 41, so it is now a copy of that pack frame. Backup:
      `work/r2c7-overlay-cut-backup/scene_055/room_026/`.
    - F60 (LMY-168), F63 (LMY-171), F64 (LMY-172), Hargrove's camera and the moved rug in 40 and 51: need the PC.
      Jobs `obj40_cam`, `obj51_cam`, `bg51_cam`, then `objbg51_rug` in `work/gaming-pc-canims/helpers/pcedit.py`.
      The redraw painted the camera (an engine-drawn background shape at 1x 163,267) into scene 51's background, so
      a second camera stays when it is moved.
    - F69 (LMY-177), opium den 53: the redraw was a bright, daylit room; 1996 is dim and lamp-lit ("Dim, smoky" in
      docs/story-guide.md). The 1996 lighting is carried over at coarse scale (gain = blurred 1996 / blurred redraw,
      sigma 24 px at 2x, plus a mild colour cast), which keeps the redraw's detail; mean brightness 55 -> 30 (1996: 30).
      Backup: `work/r2c7-bgfix-backup/scene_053/`. Checked in game from `p16_den.000` (`work/playtest/story-10/mden/a.png`).
    - F70 (LMY-178), credits: an engine assert. `BaseSurface::SHoverrideBlitFrom` ignored `clip()` returning false,
      so credit lines scrolled wholly off the surface were drawn out of bounds. Fork commit `9f15bab6e` (branch
      `claude/darts-hires`), frozen as `scummvm-phase5-credits`; release profile, `docs/reproducing.md` and the smoke
      script use it. Ending replayed from `p16_den.000` through the scrolling credits (`work/playtest/story-10/fincr`).
    - F71 (LMY-179), 221B epilogue 82: the "VR" bullet holes in the 1996 wallpaper were missing. Holes found in the
      1996 background (dark spots 2-40 px, more than 18 below an 11 px median, in the wall box 40,20-205,215) and the
      same local darkening applied to the redraw at 2x. Backup: `work/r2c7-bgfix-backup/scene_082/`. Visible in the
      credits frame `work/playtest/story-10/fincr/dumps/f16.png`.
    - F68 (LMY-176), the sailor disguise: `opium_vgs` (95 frames) was never redrawn; every pack frame is a black
      placeholder, so the engine shows the 1996 sprite. Needs a walk-set restyle on the PC (`coat3_vgs` is the same).
    - F72 (LMY-180), opium den 53: after the re-lighting, the brazier 53BRAZ (`scene_053/room_002`, 6 frames) showed
      the light fringe it was cut out with. Light, desaturated pixels in its outer band are blended to dark brass
      (alpha kept, so the thin legs stay). Backup: `work/r2c7-overlay-cut-backup/scene_053/room_002/`.
    - F73 (LMY-181), after "FIN": `WidgetCredits::eraseCredits` indexed the cleared credit list once the last line
      had scrolled away (the credits stay flagged active). It now returns when the list is empty.
    - F74 (LMY-182), seen once at the scene change after the Weary Punt shooting: upstream's
      `assert(!_talk->_talkToAbort)` at a scene start now logs a warning and clears the flag instead of aborting.
      Both in fork commit `fe2615c73`, frozen as `scummvm-phase5-fin`; release profile, `docs/reproducing.md` and
      the smoke script use it. Finale replayed with the play-through's `fin4.txt` from `p16_den.000` through "FIN" and
      on (`work/playtest/story-10/finfix`), no assert; smoke 80/80 (`work/r2c7/fin/report.json`).
    - F60, F63, F64, F68 (LMY-168, 171, 172, 176), done on the gaming PC on 2026-12-05
      (`work/gaming-pc-canims/helpers/pcedit.py`, `work/gaming-pc-canims/opiumwalk.py`):
      - F60 and F63, the camera: the objects 40CAM (`scene_040/room_009`) and the scene 51 camera (`scene_051/room_003`)
        are redrawn as a Victorian wooden plate camera with a black focusing cloth on a wooden tripod. The studio grey
        is keyed out inside a widened 1996 outline (`key=True`; the thin new tripod legs do not follow the 1996
        outline), with the grey floor shadow at the feet removed, and the result dimmed to 0.8 for the rooms. The
        painted cine cameras in both backgrounds are removed (`bg40_cam`, box 720,500-890,780 at 2x, chair and
        telescope kept; `bg51_cam`), so no second camera shows. Previews in `work/r2c7/bgfix/<tag>/preview.jpg`.
      - F64, the moved rug 51CARP2 (`scene_051/room_008`): redrawn from the clean background as the rug's end rolled
        back over a small floor plate (`objbg51_rug`); it blends into the floor with no rectangle.
      - F68, the sailor disguise: `opium_vgs` (95 frames) redrawn by the hero walk route (`opiumwalk.py`: references
        per direction from Holmes's refs, VACE walk videos driven by the 1996 frames, segmentation matte). The 1996
        frames are near-black in the room-53 palette (LMY-119), so they are brightened (gamma 0.45) for the drive and
        the result is not colour-matched to them; the costume is described from the brightened sprite and the game
        screenshot (cap, eyepatch on the right eye, beard, almost black pea jacket, striped jersey). The back views
        use a costume text without the jersey (it otherwise showed stripes across the back). Gates: 7 of 10 ranges
        pass; 036, 081 and 088 have crawl 3.1-3.5 (gate 3.0) and look steady. GIFs in `work/gaming-pc-opiumwalk/gifs`.
      - `coat3_vgs` (the same 95-frame gown walk in room 1's palette, identical outlines to `coatwalk_vgs`) now uses
        the redrawn `coatwalk_vgs` frames and sidecar.
      - Backups: `work/r2c7-bgfix-backup/` (objects under `sprites/`, backgrounds),
        `work/r2c7-opium-backup/` (both walk sets).
    - Play-through recheck of the above (commit 6d282f2): F60 and F63 confirmed fixed in game; F64, F68 and a new F75
      still open. Fixed the same day:
      - F68 (LMY-176): the redrawn `opium_vgs` frames were never drawn, because the set had no `frames.json`; with
        palette-safe sprites the engine falls back to the 1996 pixels. Added the sidecar (`graded: true`, origin 0,0).
      - F75 (LMY-183): grey studio backdrop left in gaps between arm or legs and body (frames 0-11, 60-63 most).
        Grey regions (saturation < 22, mid to light) below the cap that touch the outside of the figure are cut out
        of the alpha; 94 frames touched, at most 1658 px; jersey stripes and cap untouched.
      - F64 (LMY-172): the rectangle was the floor safe, not the rug. The three safe states 51SAFEC, 51SAFEO and
        51safee (`scene_051/room_009`, `room_010`, `room_013`) were opaque rectangles from an older pass; each is now
        redrawn over the rolled-back rug (`objbg51_safec/_safeo/_safee`, crops include the rug via `under`, light
        carried over from the crop at coarse scale, `match=True`): a flush iron plate with a keyhole, then a hole in
        the floor with the papers, then the empty hole. The grey plate the rug redraw added beside it is painted
        out (cv2 inpaint; the rolled-back rug is kept).
    - Second recheck (commit 5b6dec6): F68 confirmed fixed in game; F64 and F75 down to leftovers; new F76.
      - F64 (LMY-172): the empty safe 51safee draws together with the open state 51SAFEO, so their two redrawn lids
        both showed. 51safee is now cut from the 51SAFEO frame at its own position (x offset 20 px at 2x) with the
        papers painted dark, so the lids coincide.
      - F75 (LMY-183): enclosed grey between the legs (frame 59) and beside the arm (frame 60) removed (grey
        components of 15 px or more below the waist in 59, below the cap in 60).
      - F76 (LMY-184): the folder 51FOLDER (`scene_051/room_011`), an opaque rectangle from an older pass, redrawn
        as a buff folder lying in the open safe (`objbg51_folder`, crop over rug and open safe, light matched).
    - Third recheck (5d81c2a) confirmed F64, F75, F76; the natural play-through's open-fault table is empty. The audit
      of older Linear art issues against the current pack (c76cec8, `work/playtest/story-17/keep/`) found these
      still visible; fixed the same day:
      - F77 (LMY-185), room 18 rope 18ROPET and 18ROPEU: opaque 1996 boxes of wall. Cut to the rope by saturation
        (the wall is grey; the rope blue or brown). Backup `work/r2c7-overlay-cut-backup/scene_018/`.
      - LMY-132, room 53 lever 53LEVER1 (10 frames): box of 1996 wall; cut to the near-black lever (luminance < 12,
        the box's dark band is 12-20). Room 61 pedals 50PUMP (31 frames, during `50HPUMP`): the redraw moved the
        piano's pedals, so the 1996 pedal frames cannot line up; the object is now fully transparent and the
        redrawn pedals stay. Backups under `work/r2c7-overlay-cut-backup/`.
      - LMY-89, room 53 cots 53COT1/53COT2 and morgue sheets 15SHEET1/15SHEET2: jagged 1996 outlines. Alpha
        smoothed at 2x (Gaussian sigma 3, contrast 3, never growing past the old edge).
      - LMY-137, room 23: the green squares were 1996 felt around the balls in 23BALLTP and 23BALLSH; felt-green
        pixels keyed out of every frame.
      - LMY-85 (b), Diogenes Club before the bomb, scenes 9 and 59: the redraws were twice as bright as 1996
        (luma 53 vs 22, 88 vs 49); `docs/story-guide.md` asks for the original's mood and brightness. The 1996
        lighting is carried over at coarse scale (sigma 24 at 2x, mostly brightness, mild colour cast): luma 21
        and 50; 59's window no longer reads as daylight. Backups `work/r2c7-bgfix-backup/scene_009`, `scene_059`.
      - LMY-130, room 31: the blanket was painted into the redrawn background, so it stayed after **Pick up**.
        Removed from the background on the PC (`bg31_blanket`); the blanket object draws it until it is taken.
      - LMY-81, title screen 91: torn sky bands and a ghost copy of the "Walters & Co" sign. The sky (the light
        region connected to the top edge, roof railing and right-hand building excluded) is replaced by a smooth
        blur of itself; masts, roofline and railing are kept. The edit model reframed the wide crop, so this is
        done on the Mac. Backup `work/r2c7-bgfix-backup/scene_091/`.
      - LMY-82, London map (`sprites/map_vgs`): modern river traffic and a bright blue steel truss bridge. Four
        near-square tiles redrawn on the PC (`map_river1-4`: Victorian paddle steamers, Thames sailing barges,
        rowing boats) and the bridge repainted dark cast iron (`map_bridge`, plus a small recolour of its end).
        Wide crops made the model reframe, so the tiles are about 4:3. Backup
        `work/r2c7-bgfix-backup/sprites/map_vgs/`.
      - LMY-85 (c), red surround of card close-ups 71 and 81: the same without the pack, so it is the 1996 art;
        kept.
    - LMY-186, walk and turn sets: the audit's "boy still low-resolution" was the whole class. 29 sets of seven
      characters (Wiggins, the capman, the NPC sailor, Watson bare-headed, Holmes in evening dress, Holmes's gown
      turns, Mycroft) were never redrawn and had no sidecar, so they drew 1996 pixels. All redrawn with
      `work/gaming-pc-canims/walkset.py` (references per direction from the casting pictures, VACE videos driven by
      the r2c7 frames, segmentation matte, grey-gap cleanup, `frames.json` on apply); `pc_gen.py` now pads walk
      cycles to 4k+1 frames (Wiggins's 10- and 11-frame cycles). Gates: 71 of 74 ranges pass; `ctdownri`,
      `tux` 036 and 060 are at crawl 3.2-3.5 after a second seed and look steady. Stills in
      `work/gaming-pc-walksets/gifs/`; backups in `work/r2c7-walkset-backup/`. Toby gets a sidecar only.
    - Final recheck of the above (commit 62dcfe9) found F78-F83 and four partial leftovers; fixed the same day:
      - F78 (LMY-186): `walkset.py` took its pack from `lib.PACK`, which is r2c6, so the 29 redrawn walk sets went
        into r2c6. r2c6 is restored from those backups (`work/r2c6-walkset-originals/`), the redraws are copied
        into r2c7 with sidecars (r2c7 originals in `work/r2c7-walkset-backup/`), and the script now names r2c7.
      - F79: the grey-gap cleanup also took the boy's grey socks; for the boy it now stops at 60% of the height.
      - F80: the evening dress had a white waistcoat and white patches on the back. Re-cast with a black waistcoat
        and a back-view costume of plain black cloth; all 13 ranges regenerated.
      - F81: Mycroft's red pocket square showed on his back; back views use a costume without it (four ranges).
      - F82: the capman's red jumper showing at the hip is recoloured to the jacket below the waist.
      - F83: Mycroft sitting up in bed (77MTALK) was kept as r2c7 with 1996 pixels for the man; re-run through the
        room-object route with an explicit bed description (the first run had turned the bed into an armchair).
      - LMY-81: the remaining sky strips and the partial sign were the 1996 cloud sprites (`91CLD*`, `91FLCLD*`,
        rooms 003-011) drawn over the smoothed sky; they are now transparent.
      - LMY-82: the light-blue arched bridge, a red and white motor launch and a speedboat on the eastern reach
        (`map_east1`), and modern cars and a railcar (`map_east2`), redrawn as Victorian.
      - LMY-89: the jagged edge under the room 53 cot is in the drugged man's sprite 53DRUG2 (`room_008`, 84
        frames), which carries the cot's lower edge; its alpha is extended to a smoothed bottom line (70th
        percentile over 25 px, at most 12 px, only where the redraw has colour). The morgue sheets get the same on
        their bottom and right edges.
      - LMY-137: the green squares were the whole of 23TABLE (`scene_023/room_014`, an earlier cut had left only
        four felt squares in each frame); the object is now transparent.
    - Recheck after 6cb8fdf (commit 400ee70): F78-F83, LMY-81 and LMY-137 confirmed fixed; new F84-F86, LMY-82 and
      LMY-89 partly open. Fixed the same day:
      - LMY-89: the jagged edges were 1996 pixels, not alpha: these objects' 1996 shapes are drawn into the scene,
        so wherever the override is transparent inside the old outline the 1996 pixels show. 53DRUG2 (84 frames),
        53COT1, 53COT2 and the two morgue sheets are now opaque over the whole 1996 outline (missing colour
        inpainted). Simulated by drawing the 1996 frame under the override; the staircase under the cot is gone.
      - F84: the same mechanism round the redrawn Mycroft in bed (77MTALK): each frame is now the room plate at
        that spot, with the new figure on top (grey studio patches cut left of the head and beside the pillow,
        small holes such as the one in the papers inpainted), opaque over the 1996 outline.
      - F85: 56HBOW (Holmes's bow in evening dress) went grey mid-turn (frames 13-19): face and hands are tinted with
        the skin colour of the good frames, the shirt front lightened and grey gaps cut. Backup
        `work/r2c7-room-people-backup2/scene_056/room_024/`.
      - F86: the evening dress now has a black bow tie (as the scene 56 cutscenes) and no grey-gap cleanup, which
        had cut holes at the white pocket square and collar.
      - LMY-82: the white railcar (`map_rail`) and the motor boats in the small canal (`map_canal`), located by
        template match from the recheck's crops.
    - Recheck after ba039e9 (commit 76a4098): F86 and LMY-82 confirmed; F84, F85, LMY-89 still open; new F87-F89.
      Fixed the same day:
      - LMY-89 and F87: extending the override's own colour over the 1996 outline painted a light floor and a
        scalloped edge into 53DRUG2 and a tan strip on the foreground cot (F87). Redone from the originals with the
        room plate instead: inside the 1996 outline, wherever the override is transparent, the plate pixels are
        drawn (opaque), which looks like transparency but covers the 1996 shape. 53DRUG2, 53COT1, 53COT2 and both
        morgue sheets.
      - F84: Mycroft in bed: the remaining slate patches (dark blue-grey, around RGB 56,68,74) cut above the left
        shoulder and right of the pillow; dotted lines in the papers smoothed.
      - F85: 56HBOW redrawn through the room-object route with the `holmes_evening` costume (the first cast was taken
        from its own grey frames), installed over the plate as above. Gates pass (crawl 1.27).
      - F88: grey slivers in the evening dress removed (below a quarter of the height in back views, below 60% in
        front and side views).
      - F89: the knighting (`scene_056/canim_007`, 56QKNIGT) had been cast as an anonymous man. A rerun as Holmes made
        the Queen a man too, so only the kneeling head (the right 28% of each frame, blended over 6%) is taken from
        the rerun; the Queen stays as before. Backup `work/r2c7-room-people-backup2/scene_056/`.
    - Recheck after 92dfe93 (commit d20f028): F85 and F87 confirmed; F84, F88, F89 partly; new F90; LMY-89 open.
      - F90 and the plate fill in general: the fill is only needed for `active_bg_shape` objects, whose 1996 shape
        the engine draws into the scene. 56HBOW is a hidden (animated) object, so it now uses the plain redraw; the
        fill's slight misregistration had notched the window bars. 15SHEET2 is hidden too.
      - LMY-89: the steps are in the redraws' own pixels. The sheets' alpha is smoothed with an 11 px elliptical
        opening (15SHEET1 then plate-filled, 15SHEET2 not); 53DRUG2's scalloped apron is painted solid in its own
        dark colour down to a smoothed line (the plate holds a different, pale cot there, so plate fill showed it),
        and the pale fringe below is painted as shadow.
      - F84: the cut zone that notched Mycroft's shoulder and holed the paper is dropped; only blue-grey studio
        pixels above the left shoulder and right of the pillow are cut.
      - F88: `tux_vgs` 36 and 88: grey slivers below 38% of the height removed.
      - F89: the new head's colours are matched to the old head region frame by frame (mean and spread, 65%), which
        removes the cream bleach.
    - Recheck after 74aa06a (commit e2ad37a): F88 and F90 confirmed; F84, LMY-89 and small F89 remains open.
      - F84: patching the scenery run kept leaving blue-grey blocks, so 77MTALK was regenerated without scenery
        (`scenery: false`: only the man on studio grey, a red blanket over his legs, pillow, forehead bandage,
        papers); the person matte is clean and the room plate (bed, headboard) and 77BEDEND frame him. Installed
        over the plate inside the 1996 outline. Gates pass (crawl 1.24).
      - LMY-89, sheets: the stair rim was in `Body2` (`scene_015/room_017`, the covered body, an `active_bg_shape`):
        its alpha is smoothed (13 px opening, 2 px erosion to drop the grey fringe) and plate-filled.
      - LMY-89, cot: the lower line of the painted apron band is left slightly ragged (low).
    - Recheck after e294e7a (commit 1cbf835): F84 confirmed; new F91 (holes through Mycroft's papers) and F92 (a
      chair under him, dimmer); low remains of LMY-89 and F89.
      - F91 and F92: in 77MTALK, dark non-red pixels between 60% and 88% of the height (the chair's seat and legs)
        are cut; gaps in the paper zone are closed (61 px) and inpainted, enclosed holes filled; brightness x1.2;
        then installed over the plate as before.
      - LMY-89, sheets: Body1 (`room_018`) and 15SHEET1 smoothed with a 17 px opening and 2 px erosion and
        plate-filled; 15PBUTT (`room_033`, hidden) smoothed only.
      - F89: small separate pieces and dark pixels above the kneeling head removed in 22 frames.
    - Recheck after 00809ed (commit 384095a): F91, F92 and the sheets down to "only when looked for"; new F93; F89's
      dark bar unchanged.
      - F93: the trimmed strip of 15SHEET1 was filled with the bare room plate (dark wall) where the covered bodies
        lie behind it. The fill source is now the plate with Body1 and Body2 drawn on it.
      - F89: the dark bar above the kneeling head is the 1996 frame's hair showing where the override is
        transparent (as for the background shapes). The 40 knighting frames are filled with the plate inside the
        1996 outline (placed at the cAnim position plus each frame's offset); simulated, the bar is gone.
      - Accepted (low, provisional): LMY-89's soft sheet edges and pale ticks under the room 53 cot, F91's smear and
        dotted lines on Mycroft's papers, F92's strands at his trousers and blanket, and F89's lapel patch (reads as
        a buttonhole) and chin strip. The play-through rates each "only when looked for" at play size; removing
        them would mean repainting frames by hand. Listed in LMY-161 for the user's look at the build.
    - Recheck after db16d3f (commit 42b1ed0): F93 confirmed; the low remains recorded as accepted (provisional).
      F89's "dark bar" is the knighting sword itself: the blade of the old r2c7 frames, blocky and black, ending
      above the kneeling head. Redrawing it as a fitted line or recolouring it automatically damaged the head
      and jacket, so it is kept as it is and accepted provisionally (it reads as the sword; a clean blade would
      need hand repainting of 40 frames). It is listed in LMY-161 with the other accepted remains.
    - The user looked at a contact sheet of the accepted remains; the morgue's right-hand body (15PBUTT,
      `scene_015/room_033`, the body with the rose tattoo) was still the flat, overexposed 1996 sprite. It is
      redrawn on the PC (`obj15_body`: the same pose, a textured linen sheet with natural shading, the red rose
      tattoo kept on the shoulder), its colour matched to the left-hand sheets, and its alpha built from the
      smoothed 1996 outline minus only backdrop-coloured regions touching the outside (the first version, keyed,
      left a grey wedge and a shredded lower edge: F94). The hem at the frame's bottom fades over 10 px.
    - The "floating" Holmes in the sickroom still was an artefact of the play-test's post-load scene jump (the hero
      keeps room 53's coordinates, which in room 77 are on the bed head); played naturally he enters on the floor
      at the left, as in 1996, and the bed is where the 1996 bed is.
    - F95: the black stair-stepped diagonal by the morgue table leg was the shadow shape 15TSHDWC
      (`scene_015/room_008`, an `active_bg_shape`) carrying blocky dark pieces; the plate already paints the
      shadow, so the object now shows only the plate inside its 1996 outline.
    - F96: filling the whole 15TSHDWC outline with the plate stepped a floor-tile joint beside the left table leg.
      The shadow frames are back to their redraw, with only the near-black pieces (luminance < 35, grown by 2 px)
      replaced by the plate.
    - The user played and found Watson bare-headed drawn in 1996 pixels in scene 56: `nohat`, `jt*` and `htuprigh`
      are ambiguous VGS names (different bytes in VGS.LIB and WALK.LIB), which the engine only looks up under
      `sprites/<res>/variants/<md5>-s0a0/`. Both variants of each now hold the redraw and a graded sidecar (two
      WALK.LIB variants resized to their slightly different frame sizes). Not yet checked in game.
    - Also from the user: the outro Watson 82WPIPEC is a blocky mix; its redraw was prepared but not run before the
      project was shelved (see `docs/shelved-2026-12.md`).
