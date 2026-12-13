---
tags: [roblox, beams, vfx]
---

# Beam Work

Back to Block Study. Settings are taken from the apex blocks. See [[Block Anatomy]] for each block in context.

## Universal settings
- TextureMode **Stretch** on about 99% of beams.
- LightInfluence **0** and LightEmission **1**.
- Transparency fades at both ends: `1 > 0.5 > 0.5 > 1` (lucid, primordial) or `1 > 0 > 0 > 1`. Never a flat solid line.
- Segments: 10 for straight beams, 20–50 for curved, 100 for big ribbons.
- Brightness: 4–5 for thin lines, 10 for streaks, 0.4–1.2 for wide sheets (wide plus bright blows out).
- Mostly single-color beams; rainbow and aurora gradients only at the apex.
- FaceCamera ratio (camera-facing vs flat):
  - lucid 324/6 and primordial 244/0: thin camera-facing lines.
  - euphoria 104/288 and borealis 49/204: mostly flat sheets.
  - expanse, entropy, unbinilium, whirlpool: 100% flat (FaceCamera off).

## Attachment structure (how they lay out beams)
- One **Holder/Folder per beam group**, named by role: `Beams1..8`, `Effect1..7`, `Flow1..4`, `Shards`, `Ring`, `Corners`, `core outline`.
- Pairs are named `Start`/`Finish` or `Start`/`End` (euphoria, borealis), or use corner attachments shared by several beams.
- **Nested attachments** (lucid goes 5 levels deep: `Attachment > beam > beam > Attachment x51`) let one sub-tree be rotated or offset as a unit.
- **Per-face groups**: euphoria `Beams/Face1..Face6`, each with 4 attachments × 15 beams (390 descendants) for face patterns.
- Beams sit on the invisible Base, so the whole set moves with the block.

## Recipes

### 1. Edge outline (lucid, primordial, caverna, sacrinare)
- Put attachments on the 8 corners and run beams along all 12 edges, often doubled (24).
- Width 0.35–1, FaceCamera true, Brightness 4–5.
- Texture 446111271 (lucid), 12713360567 / 1134824633 (primordial, doubled with two textures), 117603286277337 (caverna), 12713360851 (sacrinare `core outline`).
- TextureSpeed ±1 makes light flow along the edges.
- Caverna doubles each edge with opposite Width tapers (0.35→0 and 0→0.35) in two colors, so the colors meet mid-edge.

### 2. Face lattice / fractal sub-edges (lucid)
- Run beams between points inset from the corners (on a 4.5 half-size: points at 4.2, 1.5, 0.7) to form a crystal lattice on each face.
- CurveSize ±0.2–1.5 for a slight bend. Uses 32 + 16 + 8 + 8 + 8 beams at Width 0.5, plus 4 at Width 2 and Brightness 2 as soft fill.
- Result: the cube reads as cut crystal, not a box.

### 3. Shard star (primordial)
- `Shards` holds 32 attachments placed out to about 2.3× the core (e.g. (-15,-2.5,5.5) on a 6.5 half).
- 108 beams link them into spiky crystal shards that radiate from the cube; a `Spin` rotates the set.
- `Ring` has another 32 attachments.
- Width 1 (and 0.5 for detail), TextureSpeed -1, Brightness 1, all FaceCamera true.

### 4. Curved rainbow arcs (caverna)
- Texture 8965648552, Width 1.85→0.31 (taper), CurveSize ±10–15 (both ends, opposite signs give an S-curve).
- 7-stop rainbow ColorSequence `FF1BCE > FF468B > FF7773 > FFF68D > 94FFA0 > 81E8FF > FF1BCE` (it loops, so the texture scroll is seamless). Brightness 5, Segments 33.

### 5. Flat ribbons / curtains (euphoria, borealis, gaia, expanse)
- FaceCamera **false**, wide (5–41 studs), low Brightness 0.4–1.2, Segments 100.
- Width0 = 0 → Width1 large gives a fan or curtain.
- Borealis aurora: a 9-stop blue/purple/green gradient, ZOffset 0.5–5, TextureSpeed 0.03–0.1 (very slow drift).
- Gaia: 18-wide sheets with CurveSize 66 and 16, forming leaf/petal planes.

### 6. Light streaks (euphoria)
- 24 × texture 13280050232 plus 24 × 125488210374229: Width 0→2.43 and 0→7.28, Brightness 10, CurveSize -4.9/+4.9, FaceCamera false.
- Pairs with opposite curve form lens-like spindles.

### 7. Electric/arc beams (euphoria `Beams7`)
- From a `Middle` attachment to `Top1`/`Top2`, stack 4–8 beams with different textures (electro_beam, Beamm1, ggggg) for crackling energy.

### 8. Constellation lines (nova)
- 21 beams (texture 446111271) between off-cube points form a star shape; Spin and Float animate it.

### 9. Arm/rope beams (sacrinare)
- Attachments on the hand MeshParts ("arm beams locked on to me") with beams reaching back to the core, so the floating hands look tethered.

## Beam texture library (reuse only)
| ID | Look / used in |
|---|---|
| 446111271 | soft glow line: lucid (322), nova, entropy, ignityx |
| 117603286277337 | gradient line: caverna edges (432), iris |
| 8965648552 | arc line: caverna rainbow arcs |
| 12713360567 / 1134824633 | primordial shards (paired) |
| 12713360851 | sacrinare outline |
| 13280050232 / 125488210374229 / 130168789772049 | euphoria streaks and sheets |
| 14191603094 / 11829306338 / 17671381935 | gaia, evergreen, jellyfish, luminescent |
| 106644698471013 / 72550815923180 / 78483540207499 / 88864937187428 | borealis aurora |
| 14545014898 | crystalline, ignityx |
| 11624551967 | cosana, glacier |
| 17561811734 / 13712010449 | mercury, galactic_rift, sovereign |
| 14952985177 / 10472974536 | relic, thermos |
| 18454669652 / 18454568370 | iris, geode |
| 12781765651 / 12781750620 | quantumyx |
| 15781441958 / 15318023961 | viridian |
| 76597795513833 / 105620597187485 / 15253421443 | expanse |

## Rules of thumb
- Give overlapping beams and emitters distinct ZOffsets by role.
- Counts per tier: High 20–70, Showcase 100–260, Apex 250–630.
- Thin lines carry the brightness; wide sheets stay dim.
- Every beam fades at both ends; hard-cut ends look cheap.

## User rule: fade out where beams connect (2026-11-08)
- When beams **connect pieces** (petal edges meeting a stem, a branch leaving a trunk, a tether reaching a core, an edge meeting a corner), give each end that touches another piece a **transparency fade to 1**, for example `0:1 → 0.15:0 → 0.85:0 → 1:1`. Otherwise the beam's flat end **cuts off hard** and looks broken.
- This applies even when the pro recipe is opaque end to end (life `13712010449` / `15811402156` use `0:0 → 1:0`). Overriding the transparency at connection points is an allowed exception to "keep the pro settings".
- For a **continuous chain** (a smooth trunk made of several segments), fade only the chain's free ends and its junctions with other pieces. Keep the internal joints between segments opaque, or gaps appear.


## Learned on noctiflora (2026-11-08)

### Cube edges must sit on the cube (user: "the outlines dont sit at the cube and they like clip")
- **Never use a big ZOffset on cube edges.** ZOffset really moves the beam toward the camera, so at 6 the outline visibly floats off the cube. Keep edge beams at 0.02–0.05.
- **A translucent core makes edges pop.** Transparent objects sort per object by centre distance, so as the cube spins an edge flips between in front of and behind the core. On a solid core the depth test handles it: near edges draw clean and far edges hide.
- **Put corner attachments exactly on the core's corners** (half of Core.Size). A slightly larger shell with the edges on the wrong one looks like a doubled outline.
- **A ForceField shell around the edges fights them.** Drop it if the edges flicker.
- FaceCamera edges on a solid convex cube don't cut into it, since the faces slope away from the edge.
- Anything that must show over a solid core, like a centre star, needs ZOffset past the nearest corner (about 9 on a 10-stud cube). This applies to flares only, never edges.

### Making the centre pop
Bright Neon body in the theme colour, clear space around its top half, thicker hot edges, a large focal star. Move surrounding structure away instead of adding more glow.

### Rigid pieces on hinges
For anything that opens, closes or swings (petals, wings, plates), put all attachments and beams on one invisible hinge part and move only the hinge with `BulkMoveTo`. 24 petals and 540+ beams ran at 139 FPS with no per-frame attachment work.

### Exact bézier from control points
`A0.Axis = (P1 − P0).Unit`, `CurveSize0 = |P1 − P0|`, `A1.Axis = (P3 − P2).Unit`, `CurveSize1 = |P3 − P2|`. Any cubic can be drawn this way with one smooth beam. Split with de Casteljau at t = 0.5 when width has to bulge, and share the mid attachment with Axis on the tangent.

### Filling a shape
- Width is linear, so one beam can only taper. A leaf or petal needs 2 beams joined at the widest point, with no fade at that joint.
- Use 3 side-by-side strips to fill a lens shape. One diamond leaves hollow corners.
- Outlines alone read as a thin wireframe. Soft fill that works: galactic_rift glow tile 1512913149 (dark colour, Br 10). Add an alpha body (LE 0) such as 18450523933 for bright backgrounds.
- Many crossing FaceCamera lines at one point blow out to white. Taper their base width and fade them where they converge.
