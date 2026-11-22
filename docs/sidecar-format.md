# Override-pack sidecar format (v1)

Status: **agreed v1** between Phase 3 (writes) and Phase 4 (owns the format and the engine reader),
2026-11-22. Engine reader: fork branch `claude/sherlock-engine-phase4`. Reference validator:
`uv run python -m remaster.sidecars <pack>` (from `tools/`). Changes bump `version` (see Versioning).

This adds three kinds of JSON sidecar to an override pack such as
`generated/playable-overrides-2x-remaster-it9/`. A pack without any sidecar renders exactly as today.

## Common rules

- **Encoding:** UTF-8 JSON objects, read with ScummVM's `Common::JSON`. Numbers may be integers or
  decimals; no NaN/Infinity. Unknown keys are ignored (so writers may add `"_note"` or provenance keys).
- **Versioning:** every sidecar has `"version": <int>`. The engine reads versions `<= 1`. A higher
  version, a parse error or a value out of range makes the engine **ignore that one sidecar** (log one
  `warning()`, render that resource or room as if the sidecar were absent). It never errors out.
  Additive, ignorable fields do not bump the version; anything that changes how an existing field is
  read does.
- **Coordinates and units:** positions and offsets are in **native pixels** (the game's 640x480 logic
  space; room space for scrolling rooms), decimals allowed. Image sizes are in **asset pixels** and are
  never written: they come from the PNG. Asset scale comes from the filename suffix `@<n>x`.
- **Resource names** are the existing pack keys (`htright_vgs`, palette-qualified person keys, the
  `variants/<md5>-sXaY` keys). A sidecar sits in the same directory as the frames it describes.
- **Colour** values are sRGB-encoded floats in 0..1 unless stated.

## 1. Frame geometry: `sprites/<resource>/frames.json`

One file per resource (not per frame: one open per resource load). Describes how each override frame
sits relative to the native frame it replaces, and which alpha to trust.

```json
{
  "version": 1,
  "resource": "htright_vgs",
  "defaults": { "origin": [0, 0], "alpha": "native", "graded": false },
  "frames": {
    "0":  { "origin": [-3.5, -6], "alpha": "own" },
    "12": { "origin": [-2, -5.5], "alpha": "own", "graded": true }
  }
}
```

Fields (per frame, falling back to `defaults`, then to the built-in defaults shown):

| Field | Type | Meaning |
|---|---|---|
| `origin` | `[x, y]` native px | Position of the override image's top-left **relative to the native frame's top-left** (the point the engine already draws the native frame at, after the frame's own `_offset`). Negative = the redraw extends left/up. Default `[0, 0]`. With a horizontally flipped draw the engine mirrors it: `x' = nativeW - (x + assetW/scale)`. |
| `alpha` | `"native"` or `"own"` | `"native"` (default, today's behaviour): the override is clipped to the pixels the native sprite owns in the native framebuffer. `"own"`: the PNG's alpha is the shape; the engine composites the frame in true colour in draw order, and foreground occlusion comes from the hires layers drawn later, not from the native mask. |
| `graded` | bool | `true`: the frame is a neutral-lit master; the engine applies the current room's grade (section 3). Default `false` (frame is already in final colours). Graded person frames **bypass the palette-qualified variant matcher** (`palette.bin`), so they are drawn in every room, with or without a projection. |
| `pivot` | `[x, y]` native px, optional | Foot/contact point inside the override image's native-px frame, for Phase 5 interpolation and the debug overlay. Not used for drawing. |

The PNG may be **any size** when a `frames.json` entry exists for that frame (today's loader rejects a
size that is not exactly `native x scale`; that check stays for frames without an entry).

**Caps (engine-enforced, reject the frame entry and fall back to native-size rules if exceeded):**
`origin` within `[-64, 64]` native px on each axis, and the override's extent (`assetW/scale`,
`assetH/scale`) at most `nativeW + 128` by `nativeH + 128`. Phase 3's QA gate uses its own, tighter
caps (LMY-61); the engine caps only stop a broken file from covering the screen.

Gameplay is unaffected by `origin`, size or alpha: hotspots and hit tests stay on the native frame
rectangle (see the plan's "facts that shape the design").

## 2. Mixed scale

A frame may exist at several scales: `frame_012@2x.png`, `frame_012@4x.png`. The engine uses, in order:
the file at the output scale; else the largest file below it, upsampled with the sprite filter; else
the smallest above it, downsampled. `frames.json` is shared across scales (it is in native px). A
resource may mix scales between frames. Backgrounds follow the same rule (`background@4x.png`).

## 3. Per-room sprite grade: `scene_NNN/grade.json`

Turns a neutral master (`"graded": true`) into the room's light. Derived by Phase 3 from the room's
palette projection (LMY-62).

```json
{
  "version": 1,
  "scene": 7,
  "grades": {
    "*":           { "matrix": [[1.02, 0.01, 0, -0.01], [0, 0.97, 0.02, 0], [0, 0, 0.9, 0.03]] },
    "htright_vgs": { "matrix": [[...], [...], [...]], "lut": "grade_htright.png", "strength": 1.0 }
  }
}
```

- Key: a resource name, or `"*"` for every graded resource without its own entry. A graded frame in a
  room with no `grade.json` (or no matching key) is drawn ungraded.
- `matrix`: 3 rows x 4 columns, `out_c = m[c][0]*R + m[c][1]*G + m[c][2]*B + m[c][3]` on sRGB-encoded
  0..1 values, clamped to 0..1. Applied to straight (not premultiplied) RGB; alpha untouched.
- Keys are per resource on purpose: Holmes and Watson use different palette index ranges and get
  different grades in the same room.
- `lut` (optional, applied after `matrix`, trilinear, on straight (un-premultiplied) sRGB): path relative to `scene_NNN/` of a **16x16x16** 3D LUT as a
  256x16 RGB PNG: blue picks the 16-px-wide tile (`x / 16`), red is `x % 16`, green is `y`. Trilinear.
- `strength` (optional, 0..1, default 1): blend between ungraded and graded.
- Grades apply to sprites only, never the background. Palette fades (Phase 4) are applied after the
  grade, to the composite.

## 4. Room geometry: `scene_NNN/geometry.json`

The per-room warp (plan, design decision 1) and its inverse. Optional; absent = identity.

```json
{
  "version": 1,
  "scene": 7,
  "room_size": [640, 480],
  "warp": {
    "grid_step": 16,
    "cols": 41, "rows": 31,
    "points": [[0, 0], [16.4, -0.2], "... cols*rows entries, row-major ..."]
  },
  "max_stretch": 1.35
}
```

- `warp.points[r * cols + c]` is where native point `(c * grid_step, r * grid_step)` lands in the
  redrawn picture, in native px of the picture (the background PNG divided by its scale). `cols =
  ceil(room_w / step) + 1`, `rows = ceil(room_h / step) + 1`; the last row/column may lie past the room
  edge. Bilinear inside each cell. The mapping must be invertible (no folded cells); the engine checks
  every cell's orientation on load and drops the whole warp if any cell folds.
- The engine computes the inverse itself (for the mouse) by searching the grid; no inverse is stored.
- Sprites are drawn at the warped position of their native anchor (frame top-left + `pivot` if given,
  else the frame's bottom centre) and scaled by the warp's local scale at that point.
- `max_stretch` is informational (the gate value the writer measured).

Writer: `assemble` / the `geometry` stage, once backgrounds ship in picture space (LMY-72); the engine
reader landed with LMY-28. Debug overlay: `SCUMMVM_SHERLOCK_TATTOO_WARP_OVERLAY=1`. Phase 3 does not
write this file.

## Writers' checklist

- Write `frames.json` only for resources whose frames differ from `native x scale` or use own alpha or
  grading; leave everything else as today.
- `pack/manifest.json` gains `"sidecar_format": 1` once any sidecar is present (informational).
- Test files that do not come from the game (synthetic squares) are fine to commit; real frames are not.
