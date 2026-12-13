---
tags: [roblox, blocks, anatomy]
---

# Block Anatomy: apex deep dives

Back to Block Study · [[Beam Work]] · [[Motion and Constraints]]

## caverna (cave, 29 studs, 629 beams, 139 PE)
- **Core**: a ForceField Part, #9EA5AE, visible (T0).
- `Holder` attachment → 8 corner attachments → edge beams (types `1` and `Beam`) plus sub-attachments.
- **Scene**:
  - `Mine Entrance`: 12 WoodPlanks parts.
  - 55 Slate `untitled` rock MeshParts (up to 25 studs) forming a floating island.
  - `Crystal`: 9 clusters, each 2 invisible parts with 16 attachments, beam-drawn crystals.
  - `Flower`: beam-drawn flowers.
  - `Spiral`: beam spirals.
- `Outer` (117×125×100, invisible) carries the far haze: sigma2, sigma3 and star emitters (×10).
- **Lights**: 2 PointLights (br 2, range 22, #FFECFA) plus small ones (br 2–4, range 7–8).
- **Takeaway**: the crystals and flowers are drawn with beams, not meshes. Rocks are meshes for mass, and beams add all the magic.

## lucid (arctic, 9 studs, 330 beams, 184 PE)
- **Core**: an invisible ForceField, #0D1615.
- Two root `Attachment`s, each with 4 `beam` groups; nesting goes 5 deep (`beam > beam > Attachment ×51`).
  - Other groups: `diamond`, `particles`, `tree` ×2 (beam-drawn trees), `misc`, `crystal` ×2.
- `core.Explode` = spawn burst; `wormhole` = one big VelocityPerpendicular emitter.
- **Palette**: a single icy blue, 69A5FF / 7CBAFF / 6EA8FF (only ±10 shade variation).
- **Takeaway**: one color, hundreds of hair-thin beams. The quality comes from density and fractal geometry, not color variety.

## primordial (arctic, 13 studs, 244 beams, 66 PE)
- **Core**: Neon #111111 at T0.5 (dark glass).
- Groups:
  - `Shards`: 32 attachments, with a Spin script and a Glare emitter.
  - `Ring`: 32 attachments with Spin.
  - `Corners` ×8: 3 emitters each.
  - `Pulsar` ×2 / `PulsarEnd`: beams shooting out along an axis, like a pulsar jet.
  - `Debris`: Lines, Flipbook and Debris emitters.
  - `Core`: Glow, Aura, Noise, DarkMist, Shine, SpawnStar, Spawn and Symbol emitters.
  - `Surface` / `Surface2`: 6 each, one per face.
- **Palette**: 4274FF dominant, with 183BFF / 346AFF accents.
- **Takeaway**: a clear named hierarchy, one role per group. Each corner and each face has its own emitters.

## sacrinare (lava, 9 studs, 78 beams, 45 PE + sound)
- `Base` is invisible; the `Core` is a ForceField #D52F2F at T-3 with a SpecialMesh.
- **Sounds**: Fire Ambient, Spawn, Dripping, and Plasma with a Chorus effect.
- `models`:
  - 3 Hand MeshParts with SurfaceAppearance.
  - A `fork` (116 long, Neon) with Tornado and Shockwave ForceField meshes (T-1.5 / 0.7).
  - `grabby handys`, and a `Cross` with its own VFX parts.
- `Spinners` folder: RopeComplex models that orbit, using constraints.
- `Inner VFX (dark)`: a black Neon part with darkness and sparks emitters.
- `Rising Outer Aura`: 122×62×62, with debris, fog, Dark Fog, BLACK and sharp emitters.
- **Glow**: PointLight br 9, range 40, #FF2C2C. Highlight fill 0.9, outline 0.6.
- **Takeaway**: a themed narrative (sacrifice: hands, fork, cross). Darkness emitters (LE ≤ 0) are as important as the glow.

## euphoria (shared, 29 studs, 392 beams, 180 PE)
- `Block1` (21.8, ForceField pink, T0) sits inside `Block2` (46.1, T0.5); `Block3` and `Block4` are invisible 46-stud carriers.
  - Nested cubes are the core idea.
- Each block has `BlockDetailing`: 12 Neon edge MeshParts with 3 emitters each (glowing edges with sparkle).
- `Block2` beam folders:
  - `Beams` (per face, 6 × 64)
  - `Beams2` (per face, Top/Bottom)
  - `Beams3–8` (Start/Finish pairs)
  - `Beams7` (electric arcs)
- Trails on attachments `1`/`2` (Beamm1, Beamuu textures, 8-second life) leave swirl paths as the block spins.
- `Spinny`: 3 CylindricalConstraint hubs (±0.15) with "Affected" plates.
- `VFX1–4`: huge ForceField MeshParts (133–205 studs) carrying ContrastFog, glare, rings, debris and lightning; a Sound on VFX1.
- `Stars` / `Things1-2`: flat 4-point star MeshParts (ForceField #FF5ECF).
- **Takeaway**: a cube inside a cube, edges outlined with mesh plus emitters, and 205-stud atmosphere shells.

## borealis (arctic, 3.5 studs core, 253 beams, 158 PE)
- `Block1`: Neon #182F43, 4.2 studs, the visible core.
  - Beams1/Beams2 `Flow1-4` (Start/End).
  - `Effect1`: 32 attachments with Flow sub-folders.
  - `Effect2-7`: 3 beams plus 1 Texture beam each.
  - Lens-flare and star emitters.
- `Block2`: an invisible Cobblestone twin.
- `Atmosphere`:
  - `Aurora's`: 6 folders of 4 attachments, the aurora curtains.
  - `ContrastFog1/2`: dark fog.
  - `VFX4-6`: light emitters.
- `BlockVFX`:
  - `VFX1` beams.
  - `VFX3`: 5 emitters per face (Front/Back/Left/Right/Top/Bottom).
  - `VFX2`: shards and debris.
- **Palette**: deep navy (#0B1124 family) as the body, with aurora green/purple/blue gradients.
- **Takeaway**: a small block with a huge sky of aurora above it. Contrast fog keeps it readable in daylight.

## corruptdrive (glitch, 6 studs, 467 PE, 140 beams, 428 parts)
- The PE king. 25 Cylindrical motors plus 18 Align/Prismatic rigs drive many debris parts. Single color #5352D0.
- **Takeaway**: chaos built from many small moving parts.
