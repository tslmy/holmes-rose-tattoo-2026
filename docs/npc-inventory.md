# NPC inventory (LMY-33), 2026-12-01

These are the cAnims the 587-entry hero list (`work/gaming-pc-canims/plan.json`, cAnim names with H or W as the third
letter) does not cover. There are 180 of them, 7606 frames. Classified by eye from the 1996 middle frames.

## Character sprite sets: already photoreal
The walk and talk sets in the r2c7 pack (`sprites/*_vgs`) already show the photoreal actors:
- Holmes (cape, gown, coat), Watson, Mycroft, Wiggins, Toby;
- the man in the cap and brown jacket (`gt*`, `gts*`), the sailor-capped man (`ct*`), the boy (`it*`), `jt*`, `qt*`,
  `tux`, `green`.

`res*_vgs` are map pictures, not characters. The `coat3` and `opium` middle frames are black silhouettes; check them
in the engine.
So the walks need no new casting. Their figures can serve as the casting reference (`who_pic`) for the same
person's cAnims.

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
