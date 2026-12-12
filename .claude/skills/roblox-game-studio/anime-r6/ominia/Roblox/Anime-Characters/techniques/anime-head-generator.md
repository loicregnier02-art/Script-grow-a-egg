---
title: Anime head generator (modelled hair + painted face, no catalog)
date: 2026-12-12
tags: [technique, hair, face, blender, r6, script]
---

# Anime head generator (modelled hair + painted face, no catalog)

Why this exists: on the female knight build (2026-12-11), the outfit and armour from the sheet projection were right.
The head was not:
- small doll eyes on a bare block head;
- hair that read as a flat yellow helmet;
- no fringe shape, no layers, no shading.

The catalog route ([Hair and face from Studio](hair-face-from-studio-tabby.md)) depends on the Studio MCP and on an item
existing that looks like the reference. When it can't run, or the result misses the reference, build the head with
the generator instead. It follows the style guide (`FICHE.md`, sections 04-05) and keeps Ominia's unlit look.

**Default style = RELL Seas** (round 12, 2026-12-12). The first version (`style: "cel"` / `--style anime`) gave
TV-anime cel hair: a smooth helmet with blotchy flat shadows, and thin pale eyes. The user asked for RELL Seas
instead. Matched on the RELL catalog hair and the RELL movie / in-game face close-ups (see the roblox-game-studio
skill, `references/images/face_rell_v9.jpg` and `ref_rell_ingame_sheet.jpg`, when that skill is installed):
- **Eyes:** big and tall (each about a quarter of the face), deep iris (dark upper half, light crescent at the
  bottom, radial strokes, dark rim), a THICK dark lash band heaviest on the outer third with a wing, a strong
  double-lid crease, a cool lid shadow on the white, thick brows in the darkened hair colour, painted skin shading
  (eye sockets, jaw sides, nose, under the lip).
- **Hair:** many chunky locks in layers instead of a few wide ones: each preset lock is narrowed and thinned, its
  length jittered, and most get a thinner stray lock beside them (ragged, forked tips). The crown hugs the head.
  Fringe and face-framing locks never grow past the preset (eyes, chest); the framing locks get no stray (thin
  strands there read as antennae). Top locks run on down over the back layer (tips at phi 82), because tips that end
  flat on the crown read as light scales.
  Painted, not cel: every lock is a clump (dark edges, lit middle), dark roots, 2-3 broad strand bands, soft light,
  deep occlusion where locks overlap (the under-layer reads dark between the locks), a soft broken sheen. No hard
  shadow shapes (on blonde they read as stains).

![Knight: reference, round 11 render, RELL style front and 3/4](../assets/anime-head-generator/knight-rell-before-after.jpg)

![Six presets on the R6 head](../assets/anime-head-generator/presets.jpg)

## Tools (in this skill's `tools/`)

| Tool | What it does |
|---|---|
| `anime_face.py` | `--style rell` (default) or `--style anime`. Transparent 1024 face decal for the R6 head front: big anime eyes (upper lash silhouette, white, tall iris with gradient, pupil, 2 glints, crease, lower lash), brows in the hair colour, small nose and mouth. Options: `--eyes soft/round/sharp/narrow/tired/closed`, `--lashes female/male`, `--lid` (lid over the iris), `--brows calm/stern/raised/angry`, `--mouth line/smile/frown/smirk/open/grin`, `--gaze`, `--pupil round/slit`, `--blush`, `--mole x,y`, `--eye-y`, `--eye-x`. |
| `anime_head.py` | On the project `.blend`, builds the **Hair** mesh and the **Head_Face** shell (the decal on a thin copy of the head front), both rigged to `Head_01`. Reads `head.json`. |
| `head_check.py` | Renders front, both 3/4, profile, back, above, below and the full figure (front + 3/4). `--magenta` paints the R6 head magenta and hides the face (exposed scalp check). Then `join_sweep_sheet.py` makes the contact sheet. |

## How the hair is built

1. **Head surface.** A superellipsoid is fitted to the R6 head mesh and grown until it encloses every vertex, so the
   hair is never pierced by the head. Positions are given as `theta` / `phi`:
   - `theta 0` = front, `+90` = the character's left (screen right in the front view), `180` = back;
   - `phi 0` = crown top, `90` = side equator (z 2.5);
   - `phi > 90` hangs straight down (it never wraps under the chin): `140` is about the chin, `200` the shoulders.
2. **Crown.** One continuous cap covers the head down to the preset's hairline: high at the forehead, above the
   temples, low at the nape.
3. **Locks** are lofted on that surface (lens cross-section, 16 rings):
   - the root is buried at the crown;
   - the middle swells (`vol`);
   - the tip tapers to a sharp point (`tipw`), with jitter so the tips vary.
   - Optional:
     - `curl` tucks the tip toward the head axis (bob);
     - `sway` bends the lock sideways;
     - `lift` grows it outward (spikes);
     - `layer` stacks it over earlier locks.
4. **Preset order = the Mastermind sequence:**
   - back layer to the nape;
   - sides over the temples;
   - a face-framing lock at each front corner (it stays outside the eyes);
   - the fringe: swept from the parting, or two curtains for a centre part;
   - top locks radiating from the parting.
5. **Texture.** `style: "rell"` (default) paints as described at the top. `style: "cel"` is the older cel look below.
   A smart-UV atlas, then three bakes:
   - Cycles diffuse from a key light at the upper front, screen left, plus a soft sky;
   - ambient occlusion;
   - the lock coordinates.

   Numpy then paints, in order:
   - base and shadow (one soft cel step);
   - crisp overlap shadows from the AO;
   - faint strands;
   - darker lock edges;
   - lighter tips;
   - a broken highlight band: 1-2 pointed streaks per lock in its upper third, only where lit.

   The palette is derived from one colour. Light hair gets warm tan shadows (never olive); dark hair gets cooler
   shadows.
6. **Materials.** An emission preview (Ominia's flat look) with a Principled wired for `export.py`. Only `UVMap` is
   kept, because Roblox reads the first UV only. `outline` (studs) adds an inverted-hull outline shell. It is off by
   default: at the tips it made black specks.

Presets: `bob`, `parted`, `short`, `long`, `ponytail`, `spiky`.
- `style`: `rell` (default, chunky painted RELL Seas hair) or `cel` (smooth anime cel hair).
- `part`: `left`, `right` or `center`, as seen from the front view.
- `length` scales the hang (1 = the preset's length).
- `bangs` scales the fringe (1 = brow line).
- `volume` scales the stand-off.
- `drop` removes groups (`bangs`, `frame`, `side`, `back`, `top`).
- `locks` adds hand-placed locks with the same keys.

## Steps

```
python -I <skill>/tools/anime_face.py <proj>/face.png --iris "#9a6ad8" --hair "#e9c977" --eyes sharp --lashes female --lid .3 --brows stern --skin "#f6d3b8"
"<blender>" -b --factory-startup --python <skill>/tools/anime_head.py -- <proj>/r6_<name>.blend <proj>/head.json
"<blender>" -b --factory-startup --python <skill>/tools/head_check.py -- <proj>/r6_<name>.blend <proj>/headcheck
python -I <skill>/tools/join_sweep_sheet.py <proj>/headcheck
"<blender>" -b --factory-startup --python <skill>/tools/head_check.py -- <proj>/r6_<name>.blend <proj>/headcheck_mag --magenta
```

`head.json` for the knight (blonde chin bob, swept fringe parted on the screen right):

```json
{"hair": {"preset": "bob", "color": "#ecc977", "part": "right", "length": 1.0, "seed": 3}, "face": "face.png"}
```

**Read the reference before choosing:**
- the cut (where the tips end: brow, chin, shoulders);
- which side the parting is on;
- whether the fringe is swept or split;
- the hair colour at its mid-tone (not the highlight);
- the iris colour;
- the eye shape: sharp for stern female knights, soft or round for gentle faces.

Re-run `anime_head.py` on the same `.blend`: it replaces the previous Hair / Head_Face.

**What to fix after the head check (one change at a time, same views):**
- **Eyes hidden by the fringe:** lower `bangs` (0.8), or move `--eye-y` down a little (0.54).
- **Hair too wide (helmet):** set `volume` to 0.7.
- **Bob not tucking in:** raise `curl` on the `back` / `side` locks through `locks`, or set `length` to 0.9.
- **Magenta showing:** add a lock over the hole, or `drop` nothing.
- **Skin band under spikes:** the `spiky` preset has a lower ring for this; add more `locks` with phi 100-125.

- **Chevron / zigzag pattern on the locks:** painted detail finer than ~3 bands per lock aliases (a lock is only about
  30 texels wide in the 1024 atlas). Keep strand detail broad.
- **Thin light line across each eye (fixed in round 12):** the R6 head mesh has split vertices (1654 for 425
  positions). Offsetting the face shell along their normals opened slits. `build_face` now merges them first.

Run time on CPU: about 1 min for the hair bake and about 35 s per head-check view (Eevee).

## Export

`export.py` exports every visible mesh: the generator's objects are included.
- **Hair:** about 5-6k faces, one 1024 texture.
- **Head_Face:** transparent texture. In Studio, use alpha on the MeshPart's texture, or put `face.png` on the
  head as a Decal (Face = Front) and skip `Head_Face`.

The original R6 head stays untouched under both.

Related: [Hair and face from Studio](hair-face-from-studio-tabby.md) · [Anime hair](anime-hair.md) · [Join sweep and polish](join-sweep-polish.md) · [Full pipeline checklist](full-pipeline-checklist.md)
