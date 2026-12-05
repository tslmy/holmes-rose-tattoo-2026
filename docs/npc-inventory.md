# NPC inventory (LMY-33), 2026-12-01

These are the cAnims the 587-entry hero list (`work/gaming-pc-canims/plan.json`, cAnim names with H or W as the third
letter) does not cover. There are 180 of them, 7606 frames. Classified by eye from the 1996 middle frames.

## Character sprite sets (walks and turns)
Corrected 2026-12-05 (LMY-186). Most of these sets were never redrawn and had no `frames.json`, so the
palette-safe engine drew the 1996 pixels; next to the restyled room objects and cAnims they did not match. They are
now redrawn by the hero walk route (`work/gaming-pc-canims/walkset.py`, casting pictures as identity) and carry a
sidecar:
- Wiggins: `wiggins`, `it*` (`cast_boy`); the capman: `green`, `gt*`, `gts*` (`cast_capman`); the NPC sailor:
  `ct*` (`cast_sailor`); Watson bare-headed: `nohat`, `jt*`; Holmes in evening dress: `tux`, `qt*`; Holmes's gown
  turns: `3t*`, `ht*`; Mycroft: `mycroft`.
- Redrawn earlier: Holmes's cape walk and turns (`svgawalk`, `t*`), Watson (`watson`, `tw*`), the gown walk
  (`coatwalk`, and `coat3`, which has the same outlines), the sailor disguise (`opium`).
- Toby (`toby`, the dog) keeps the smooth 2x upscale of the filmed dog (the walk route is built for people); it
  now has a sidecar so the upscale shows instead of the 1996 pixels.

`res*_vgs` are map pictures, not characters.

## Hero cAnims without an H/W name: 36 plus 82WPIPEC (already kept)
Holmes alone: 03REMOVE, 03PINUP, 03MUSIC, 03EXIT, 03CUE1, 03MODEL1, 03MODEL2, 03CHEST, 03CUE2, 03CUE3, 03CUEBK1, 03CUEBK2, 03CUEBK3, 03PHONO, 03DRESS, 03DRESIN, 03MODEL3, 08CHUSE, 10EXAMP, 10SHOKEY, 10SHCARD, 10SHNOTE, 11BIBGET, 12EXIT, 12SHNOTE, 15OPEN4, 15SNIFF, 42SHOW, 52COIN, 52MACHDN, 52MACHUP, 67PACE1, 67VIO, 67DRINK, 73TRING, 73LRING, 82WPIPEC.
These go through the hero pipeline unchanged: holmes_gown for rooms 3 and 67, holmes_cape otherwise.
Batch 15 is `work/gaming-pc-canims/batch15.args`.

## Holmes with an NPC in one cAnim: 4
10CGRAB, 10CSHAKE, 35THRO1, 48PDIE. These need two figures in one video: two references, or keep the NPC from 1996.
Status (2026-12-01): 10CGRAB, 35THRO1 and 48PDIE are video; 10CSHAKE keeps the 1996 sprite (`docs/r2c-review.md` item 25).

## NPC-only cAnims: 41 (2159 frames)
01ISWORD, 01ISWRDB, 01IWAKE, 05SUBC, 37DBUY, 39DCMAKE, 39DFIRE, 39DBUST, 39DCHEEZ, 39DDUMP, 39DPOUR, 39DSEAL, 39DSNUFF, 39DTSEAL, 39DOCAB, 39DCCAB, 39DCUP, 39DEXAM, 42VOPEN, 42VCLOSE, 46NSHOW, 50MEXIT, 50MENTER, 50MDUST, 52SMONEY, 52SMATCH, 52SPASS, 53SPASS, 55MWAKE, 56BIN2C, 56PRISEC, 56QSTAND, 56QTAKE, 56QKNIGT, 56QGIVE, 56QSITC, 58BOTTLE, 58CLOAK, 58OUT, 59CHECK, 59TIME.
Each character needs one casting reference, kept for every scene. Where a photoreal walk exists, use its figure.
- Boy (01I*): `it*`.
- Man in the cap (37D/39D*): `gt*`.
- Sailor-capped man (52S*/53S): `ct*`.
- The others (woman in grey 50M*, veiled woman 56Q*, woman in lace 56PRISEC, 05SUBC, 42V*, 46NSHOW, 55MWAKE, 56BIN2C,
  58*/59*) need a new casting picture made from the 1996 frame.

### Status (2026-12-01): done
In the r2c7 manifest layer `npc_canims` (sprites in `work/gaming-pc-canims/sprites`): 38 of the 41 are video, made
from 12 casting pictures (`work/gaming-pc-canims/npc_cast.py`, `refs/cast_*.png`; the sheet comparing them with 1996
is `work/gaming-pc-canims/npc_casting_sheet.png`). Three keep the 1996 sprite (`kept_r2c6`):
- 42VOPEN: the man is seen only through the door's glass panes.
- 42VCLOSE: in two tries the panes turn white or show a pink blob as the door closes.
- 52SPASS: in two tries the sailor turns to face the camera, or white patches flicker beside his arm.
See `docs/r2c-review.md` item 24.

## Objects and hands: 98 (3902 frames), not NPCs
- The chemistry close-ups in scenes 92-98 (81).
- Card-dealing hands (71/81, 15).
- 01OPEN (a door) and 57WINDC (fire, already kept).

Route policy: objects go the 3D route (`docs/orchestration.md` "Route policy for sprites"), so they are out of the
NPC scope.

## Gap found 2026-12-02: people drawn as room objects
The 180 cAnims above are not the only NPC art. Some characters stand, sit or talk as **room objects**. In the
engine check of lab 16 (`work/r2c7/lab16-after-cloudfix.png`), Dewar at the microscope (16DSCOPE, `room_017`) and
the sitting, spring and biscuit poses (16DSIT, 16DSPRNG, 16DBISCT) are smooth 2x upscales of the 1996 actor (the
coat a flat blown-out white), not restyled to the video look. The same is likely in other rooms (talk objects such as `16TALK`).

To do:
- list the room objects that show a person (by eye from `work/extract/room-sprites`, names with a character
  letter);
- route them like the NPC cAnims (casting picture, then video or stills);
- re-check rooms in the engine with `tools/playtest_story.py ... --env SCUMMVM_SHERLOCK_TATTOO_POSTLOAD_SCENE=N`.

On a closer look (contact sheets below), these room-object people in r2c7 are smooth 2x upscales of the 1996
filmed actors: photographic, and the same actors as the walk sprites, but softer than the video cutscenes. Whether
that counts as "restyled to match" is a style decision put to the user in **LMY-148** (Needs approval). Provisional
default: keep them, and fix clear faults found in play (e.g. Dewar's blown-out coat).

Groundwork for the room-object people (2026-12-02):
- Candidates: 655 tall room objects (`work/r2c7/person-object-candidates.txt`).
- Contact sheets: 11 sheets, each object shown as 1996 at 2x beside r2c7 (`work/r2c7/person-sheets/sheet_*.jpg`).
- Next: mark which are people and which character (hero or NPC), then route them as above.

### LMY-148 answered: restyle (2026-12-02)
The user compared Keep and Restyle (sheet `work/r2c7/lmy148/lmy148-options.jpg`: Mrs Hudson, a constable and
Watson, with 1996, r2c7 and a video cutscene) and chose **restyle**. The walk sprites stay as they are.

Classification (by eye from numbered sheets `work/r2c7/roomppl/idx_*.jpg`; list `work/r2c7/roomppl/people.json`):
- 366 of the 655 candidates show a person: 18,456 frames, 22 of them single stills.
- 15 also contain scenery, such as a doorway or bookcase around the person. They need a separate route, still open.
- Plan: `work/gaming-pc-canims/room_plan.json` (object -> costume).
  - 79 are heroes on their video costumes: watson_street 46, holmes_cape 21, watson_indoor 9, holmes_gown 7, and
    the back views.
  - 34 are NPCs that already have a cAnim cast: boy, clerk, capman, sitter46, greywoman, baldman, lacewoman, widow,
    waiter, bowler, bowler10.
  - The rest come under 94 new casts, one per character group (scene plus name letter, merged where it is the same
    person, such as Forbes in scenes 6-8 or Mrs Hudson in scenes 2 and 67): `room_groups.json`.

Route: `work/gaming-pc-canims/roomobj.py` (prepare, cast, refs, gen, post) reuses the cutscene refs and video
steps.
- The canvas is the union of the object's frames at their extract offsets.
- Output frames use own alpha with 8 native px of margin, plus `frames.json`.
- The figure is clipped to the 1996 outline grown by 4 px, so no drawn chairs or invented props.
- Accept with `helpers/accept_room.py`, which writes manifest layer `room_people` and backs up the old frames to
  `work/r2c7-room-people-backup/`.

Pilot (seed 7):
- 02HUDSON, 02WCOFF and 04CPASS all pass the gates (flicker 0.88-1.12, crawl 1.2-2.2, IoU about 0.9).
- Fixes found:
  - Watson's ref needed a seated and hair note.
  - The video drew a chair under seated Watson; fixed with a no-chair line and the outline clip.
  - The constable's helmet came out as a bowler; fixed with a helmet note.
  - Mrs Hudson's white apron reads cream after the room grade.

### Full run (2026-12-03): 345 of 351 in the pack
- Batch: refs with the cast picture first plus a per-object pose sentence (`POSE` in `roomobj.py`); video at seed 7
  in chunks of 8 (about 15 hours on the PC).
- Gates: 345 of 348 passed first time. On retry at seed 19, 53CGTALK passed.
- Contact sheets (1996 | new) are in:
  - `work/r2c7/roomppl/all/s*.jpg`: as generated;
  - `work/r2c7/roomppl/chroma/c*.jpg`: after the colour fix below;
  - `work/r2c7/roomppl/hero/h*.jpg`: hero and named-NPC objects.

Colour fix, `helpers/roomchroma.py`:
- **Problem.** The video drifts colours, and differently for each object of the same person. Examples: a white shirt
  came out pink or blue, a patterned wing chair came out cream, the grey woman's dress came out olive or brown, and
  the man in 37S got four different outfits.
- **Method.** In Lab, inside the 1996 outline:
  - chroma comes from the 1996 frame at 2x (smoothed);
  - lightness is the new frame's detail over a mostly 1996 base;
  - just outside the outline, only the chroma is spread.
  - The 1996 frame is the reference, not r2c7: r2c7 drifted too (50MSTART's skirt).
  - The uncorrected frames are kept as `*.orig.png` in the work tree. `accept_room.py` does not copy them into the pack.
- **Applied to all `room_*` costumes.**
- **Heroes and named NPCs** (`holmes_*`, `watson_*`, `npc_*`, 124 objects) keep the restyled colours of their walk
  sprites and cutscenes. An engine shot of scene 45 showed that a 1996-coloured Watson loses his striped scarf next
  to his walk sprite.
  - The exceptions were corrected with `--keep-scarf`, which keeps saturated orange and blue:
    - Watson's red coat and the cream chair in 45W* (also `KEEP_RED=1`, for the scarf's red stripes);
    - the pale chair in 27W*;
    - Holmes's brown cape in 20HANOTE;
    - 21WBOTT.
  - Plain chroma was used for 50M* (the grey woman), 37S*, 56PCHAT, 82HPACE (blue violin) and 82HPTALK (the newspaper
    came out as a dark folder).

Regenerated for content faults (refs at seed 41, video at seed 23, notes in `ROOM_NOTES`):
- 29TEXIT2: the matte picked a stray foot, so every frame was empty;
- 05PRIS: the face was lost under a smear;
- 82HVTALK: the revolver became a book (a clue object);
- 35BATHS: two men became one;
- 28LADYF: she turns towards the camera where the 1996 art turns away; it narrowly fails flicker, 1.72 at two seeds.
  Retried with a turn-away line in `ROOM_EXTRA`.

Result of the regens: 82HVTALK (revolver) and 05PRIS are accepted. The 05PRIS middle frames follow the 1996 head-shake
smear.

28LADYF, retried with the turn-away line at seed 29: the turn now matches the 1996 art. Flicker is 1.60, just over
the 1.5 gate across three seeds; a slow 125-frame turn in a sequinned dress. Accepted by eye.

**In the pack: 348 of 351.**

Kept as r2c7, with reasons:
- 29TEXIT2: a boy walking out. Frame 0 sits apart from the rest, and the matte still loses frames 1-15 at a second
  seed. A short exit at the room edge.
- 35BATHS: two men in towels. The restyle merges them into one at two seeds; keeping two people matters more than
  the style.
- 30HODXHT: a seated man seen from behind. Crawl is about 13 at two seeds because the restyle drops the debris on the
  floor. The r2c7 frames keep it, and the figure is a dark back view, so a viewer would not notice a style difference.

Known minor issues:
- 10TBSMK wears a dark boater where the 1996 art has a bowler (the colour is fixed).
- 45FREED's chair is a swivel office chair; so is the 1996 one.

Smoke test after the room people went in (2026-12-03): 80 of 80 scenes render (`work/r2c7/smoke-roompeople/`).
The sidecar check passes. The manifest layer `room_people` holds 348 objects.

### Scenery-plus-person objects (15), 2026-12-04
These objects draw a rectangle of 1996 scenery (door, piano, desk, bead curtain) around the person. Played, they
would show as a hard-edged old patch on the new background (compare F25, F50).
- **Two routes were tried:**
  - `helpers/roomcut.py` cuts the person out where the object sits at one place on the 1996 background, so the new
    background shows around them. It is clean for 05SUB2 and 06DALEY (the latter with `THR=8`). roomobj.py prepares
    from `cut/` when the folder exists.
  - For the other 13: a whole-object restyle with a scenery line (`SCENERY`) in place of the no-furniture line.
    All 15 pass the gates (refs at seed 31, video at seed 7).
- **Accepted (4):**
  - 06DALEY (cut; matches the restyled 06GUARD constable);
  - 10CDOOR, 60FOPEN3 (match their restyled neighbours 10CSTOP and 60FOPEN1/60FOK);
  - 82WPIPE.
  - The pack now holds 352 room people.
- **Kept as r2c7 (11):**
  - The video invents or drops the scenery:
    - 22JENTER and 22JEXIT: the piano became a chest of drawers;
    - 13MCASH: the hospital desk and its sign are lost;
    - 25WBEADS: the bead curtain is lost;
    - 43MILL2: the woman is lost behind the door;
    - 42CCLOSE: the woman's face blurs;
    - 06FPASS and 20PFIREX: smudged.
  - Kept so their sequences stay in one style:
    - 42CDOOR2 plays into 42CCLOSE;
    - 05SUB2 (a good cut) plays next to 05SUB1 (the bookcase does not match the background).
  - None of these were flagged in play-through passes 1-16. They play briefly, and the r2c7 frames are the 1996
    pictures upscaled.
  - A proper route would redraw the scenery from the new background and restyle only the person. That is open as a
    follow-up.
Smoke test of scenes 6, 10, 60 and 82 after these four went in: 4 of 4 render (`work/r2c7/smoke-scenery/`).

48PDIE reverted to r2c7 (2026-12-04). The restyle drew the standing figure, who is Holmes in his grey cape, as a
young man in an embroidered cape. It is a two-person object (the colonel dying and Holmes), so it is kept as r2c7,
like 35BATHS. The pack now holds 351 room people.

### People the first room-object pass missed (LMY-164), 2026-12-04
The play-through found people still drawn in the 1996 style (the bather, F57/LMY-163). A sweep of the room objects
found 112 people objects outside the first list (LMY-164). All of them went through the same route (`roomobj.py` prepare, cast,
refs, gen, post; then `helpers/roomchroma.py` and `helpers/accept_room.py`). Plan entries can now carry an `extra`
line, which adds object-specific scenery text to the prompt (`room_plan.json`).
- **Batch a (91):** 90 passed the gates and 85 went in after a check by eye.
- **Batch b (23):** the PC's ComfyUI ran out of virtual memory after about 8 hours (python at 48 GB), so 15 objects
  produced nothing. 6 went in: 01NEWSMN, 13NURSE, 17SHERM, 17SNAP, 34BATH1 (the bather, F57) and 36MUD2. The run
  script (`gen.sh`, using `helpers/comfy_restart.py`) now restarts ComfyUI before each chunk of 8.
- **Rerun (23, seed 101):** the 15 lost to the crash, the 6 held back from batch a with an `extra` scenery line,
  and the two Mycroft objects that failed the gates. 20 passed; 14 went in: 36MUD3, 36GRIND, 53DRUG1, 53DRUG2,
  67FCOAT, 05LTALK1, 05LNOTE, 05LEST, 05LREAD, 34REXIT, 34RPUMP, 34RTALK, 49REXIT and 26BDARTS.
  - The Turkish-bath attendant (34R) was recast in plain white shirt and trousers; r2c7 had drawn the trousers
    with a black spotted pattern.
  - The 05L clerks come out of the generator in cream shirts. `roomchroma.py` restores the 1996 white.
- **Kept as r2c7 (9):**
  - Failed the gates twice: 14MRING and 14MYCRO (crawl 3.8-6.9), and 45CEXIT (crawl 3.0).
  - Scenery wrong or broken:
    - 74FIREBO: the shed's stencil letters become nonsense (the pack background carries the correct lettering);
    - 77MTALK: the bed becomes an armchair;
    - 36BULLYA: frame 0 is a fragmented dark slab where the door opens.
  - 35WSWEAT: Watson loses his white bath robe and is drawn bare-chested. Kept so the hero's costume stays as it is
    in the rest of the baths.
  - 42CSIT and 42CSTAND play in the same interview booth. One came out with an orange wooden frame and blue
    curtains, the other with red-black curtains and no frame. Both are kept as r2c7 so the booth does not change
    between them.
- **Leftovers:** in the engine (save `p16_nev.000`, scene 34) the bather now draws whole. The end of his restyled
  couch shows faintly as a slab at the left of the bench. This is minor.
- **Pack and checks:** the pack now holds 454 room people. The sidecar check passes.
- **Smoke test:** 80 of 80 scenes render (`work/r2c7/missed_d/report.json`).
