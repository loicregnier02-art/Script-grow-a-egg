---
tags: [craft, lighting, blend]
---
# Lighting and Blend Modes

How LightEmission, LightInfluence and Brightness behave, verified in Studio with `ServerStorage.LightingTestRig` (vfx test: self-lit SurfaceGui bright-sky panel + night panel; Lighting untouched). Maps range from bright blue sky (Overworld, CandyLand, Heaven, bright pink map) to black night and void.

Related: [[Fog Haze and Atmosphere]] · [[Particle Craft]] · [[Core Rules]] (rule: don't touch Lighting)

## Blending facts
- **`LightInfluence = 0` on every block VFX** (emitters, beams, trails): keeps colour and brightness day and night. At 1 it goes black at night. Exception: smoke meant to be lit. Pros: LightInfluence 0 on 97%.
- **`LightEmission = 1` is additive**: only adds light; vanishes against a bright sky; dim at night unless dense. Never rely on pure additive for anything that must read in daylight. Pros use LE 1 on 83% of emitters (but pair it with alpha and dark layers).
- **`LightEmission = 0` is alpha-blended**: a real body with its own colour, reads over any background.
- **`Brightness`** (particles and beams) is an HDR multiplier: 1.5–2 on glow layers so they pop on bright maps and bloom.
- Pastel/near-white alpha fog disappears into bright sky; near-black additive does nothing. Bodies = **saturated mid-to-dark tones** (35–60% value).
- Big sigils and discs at LE 1 vanish on a light-blue sky → LightEmission ≈ 0.5 with deeper colours. Structural beams: LE 0.4–0.6 with Brightness 1.5–2, or a bright additive line with an **alpha "shadow" twin** underneath (LE 0 / 0.4).
- **Additive glow vanishes on white floors** → add an LE 0 alpha pool (18450523933).
- Big additive white (rays, wings) + bloom washes out bright maps: keep huge beams at 0.9+ transparency; use LE 0 with some LightInfluence for "solid" white shapes.
- Additive (LE 1) beams nearly vanish on the bright pink map.

## HDR brightness on dark saturated colours (pro trick)
- Pros run Brightness **25–5000** while keeping the Color dark (e.g. 180,28,28 → 0,0,0 → 70,2,2): bloom and punch without washing to white. Tiny sparkle/flash particles use 1000–5000; broad glows 1–10; huge fog 0.001–0.25. Median 1, 90th percentile 40; sparks/embers up to 250.
- Deep blue at high brightness glows without washing out. **Red at Defiance's HDR brightness clips to hot pink**: keep G = 0 and B ≤ 30, use ~1/3 of the brightness on big layers.
- Three-level colour hierarchy (Sanguine): deep (165,0,12) for fog/rings/shafts, crimson (225,0,30) for lines/edges, pale (255,205,210) for sparks/glints. A single flat red reads as a flood.
- **Colour ramps through black** `[0: bright, 0.43: black, 1: mid]`: each particle flashes, goes dark, glows again — a flicker without scripts.
- One colour family per block (monochrome with light/dark variation), except rainbow-themed blocks (caverna 7-stop, borealis 9-stop). Pro example: iris three-stop #bbfcff > #78ffc6 > #c7ffef on everything.

## Negative LightEmission (darkening)
- `LightEmission = −0.5 / −1 / −2 / −3 / −5 / −10 / −15 / −100` makes a particle **darken** what's behind it (471 pro emitters). Paired with a bright colour ramp it gives dark smoky cores with hot edges that read on bright AND dark maps (sacrinare core, hands, rising aura). Use it for smoke, dark energy, the underside of fire, contrast underlays.
- Every layer mixes three blend modes in pro blocks: **additive glow + alpha body (LE 0) + dark contrast layer (LE −0.5…−10)**. Scorched faces: wisp cluster LE −0.5, faint layer LE −2, dust LE 1 B 20, fire-smoke LE 0 B 3 — on the same disc.
- Defiance: underlay fogs at LE −5 (B 5–6, ZOffset −6/−12), orb back halos at LE −10, "bg1" layers at LE −2, a "foreground" sigil at LE −0.3 with B 0 that draws dark ink lines.
- Pair every bright layer with a dark twin of the same texture or motion (123/Origin auras).
- **Never** a black-bg texture at LE −10: draws a hard black star. Use an underlay texture at −5.
- Negative-LE clouds alone = black blob; add a coloured body.

## Black-background textures
- Most fog/glow textures have a **black background**. At LE 0 the black square shows (obscura haze → hard grey squares; smoke 12713360200 renders as dark squares). **Black-bg textures need LightEmission 1** (additive) — or a **negative** LE (−1 to −5) with high Brightness (3–50) for dark/void fog.
- Only true alpha textures (e.g. 11355872735, 13712000437) work at LE 0.
- To **dim** a black-bg emitter (blaze flame flicks 12807576476, smoke puff 12656840930), lower Brightness/size/rate — **never LightEmission**: LE 0.65 on the Emberwing phoenix showed dark square tiles ("pheonix looks weird now").
- saythrt Mega Pack "Light Emission 1" textures have black backgrounds: only on LE 1 particles/beams, never in ImageLabels.
- Bulk LE edits must preserve each element's role: setting every Geodessa shell beam to LE 1 turned it into a blown-out plasma ball.

## Lights, materials and highlights
- One PointLight in the core colour: low tiers B 2 R 8–9; showcase B 5–20 R 30–60; iris B 15 R 60; Culmora core R 95 B 3.2 lights the glass culms from inside; Nihilhenge R 110 B 3.2. Range capped at 60 when scaling (animator rule).
- Extreme pinpoints: geode SpotLights B 200–5000 at range 2–10; deformity SurfaceLight B 800 range 0.
- **Lit-only materials** (Slate, Marble, Basalt) go black at night → self-lit parts, or a `Highlight` (FillTransparency ~0.7). A coloured PointLight turns dark Slate into that colour (#161c18 near-black stays dark).
- **Highlight outlines**: FillTransparency 0.9–1, OutlineTransparency 0–0.8, DepthMode Occluded (toon rock rims: ignityx dark fill + orange outline; voidrinyx blue; quantumyx violet). Negative values are overdrive hacks (amalgam −10/−15). A Highlight on a rig outlines every bone part.
- **ForceField material with negative Transparency** (−1.5, −3, −4, up to −55): overbright shimmering shell. Pair a dark ForceField shell (25,2,2) with a bright one (255,52,52, T 0.7) (sacrinare). A ForceField MeshPart with TextureID does NOT show the texture as glowing veins.
- **Glass** doesn't render transparent objects behind it → use SmoothPlastic or Ice for enclosures. But Glass in black/dark is great for creature segments (smooth with glossy streaks; SmoothPlastic looked ribbed) and for culms/shards.
- Neon spheres read as flat toy balls → CrackedLava material or hide them under rocks; a big Neon magma ball reads solid → keep it dim and behind rocks.
- Self-lit art (old rule, now only for non-core art): SurfaceGui + ImageLabel, `LightInfluence = 0`, Brightness > 1, never Decals.

## Don't touch Lighting
No Sky swaps, Atmosphere, ColorCorrection, Blur, DOF on blocks. (Andromeda had them removed.) When you need to *judge* a block under a map's look, copy the map's Lighting preset temporarily in Play and restore it (see Map Fit).
