---
tags: [craft, fog, haze, atmosphere]
---
# Fog, Haze and Atmosphere

Two user rules dominate: **"the fog needs to be visible in any lighting… make the fog denser"** (2026-09-25) and **"never make haze like this again its horrible always layer it"** (2026-11-16).

Related: [[Lighting and Blend Modes]] (LE, negative LE, black-bg textures) · [[ZOffset Layering]] · Fog Presets Fog1-5 · [[Readable Composition]] · scientific-game study: [[Fog and Haze]]

## 1. The any-lighting recipe ("I, triple depth", verified with `ServerStorage.LightingTestRig`)
Every fog system:
1. **Body**: LightEmission 0, LightInfluence 0, theme colour at ~45% value (saturated mid-to-dark, 35–60% value), peak transparency **0.55–0.72** (background haze 0.78–0.82), healthy rate → silhouette and volume on bright skies.
2. **Mid**: LightEmission 0.3–0.4, Brightness 1.3–1.6, theme colour, transparency 0.7–0.78.
3. **Glow** (`<Name>Glow` companion): LightEmission 1, Brightness 1.8–2, bright tint, transparency 0.88–0.92, lower rate → glows at night.
- Minimum: an alpha body + an additive glow companion. **LightInfluence 0 on all.**
- Density: peak transparency 0.55–0.8, never the old 0.9–0.93; ~15–40 particles alive per layer; never bury the hero cube (background layers negative ZOffset, outside/around the core).
- Never pure-additive fog (vanishes on bright skies) and never pastel/near-white alpha fog (disappears into a bright sky); near-black additive does nothing.
- **Prewarm every layer** (including glows) with `:Emit()` on load; short fade-in keypoints. The user dislikes fog that fades in slowly.
- Test on a bright and a dark background before finishing.

## 2. Layered haze (2026-11-16, the current standard)
Never make haze as **a few big isolated puffs scattered through a huge volume**, or as **one soft bright glow sprite**. Always LAYER it: many emitters stacked in the same compact volume around the structure (speckle dust cloud, speckle nebula, dark LE<0 smoke, embers, wisps, glints, fog flipbooks), dense enough to read as **one textured cloud**.
- Reference: **Fumarole** (vfx place, `workspace.Lava`) uses the **vulcan `Core.Atmosphere` stack (15 emitters) at ×2.2 size in a 22×26 part** → saved as `ServerStorage.LavaHaze`.
- For big blocks: several **compact layered haze clusters placed on the structure** (around the cube, along a rim, under an island, along a coil) instead of one giant sparse sphere; scale emitter sizes ~2–3× and keep rates high.
- Wyrmcoil: 16 overlapping haze sleeve clusters along the coil + 5 stacked updraft clusters inside the helix. Heartcore: a 16-cluster continuous haze belt at r≈104. Nihilhenge: 12-cluster HazeBelt on a 50 ball between the monolith feet.
- Avoid **soft halo glows (1075864321)** and sun-ray sprites as haze ("the haze is too bright and soft"). Fix vulcan "G;low" 6673021984 `FlipbookLayout → None` (Grid8x8 on a non-flipbook glow draws hard squares when scaled).

## 3. The five classic fog layers (each different texture/size/lifetime/speed/rotation/transparency/rate/colour/depth)
1. **Background haze**: very large, soft, low contrast, slow, low opacity (big Outer part 100+ studs, ZOffset −4…−10).
2. **Midground fog**: smaller, denser, different texture and lifetime, moves independently.
3. **Foreground wisps**: visible curls/streaks, higher contrast, short lifetime, sparing.
4. **Core haze**: concentrated near the block.
5. **Micro-particles**: dust, droplets, sparks, plankton, snow, ash, bubbles.
Avoid every fog emitter sharing texture, size and motion.

## 4. What the pros do
- **Many thin particles, not few thick ones**: rates 20–200, peak transparency 0.87–0.96; density from overlap.
- **Dark "void" fog** = a black-bg texture with **negative LightEmission + high Brightness**: subtracts light, reads as darkness on bright skies:
  - voidrinyx `bg`: 17332847873, LE −2, Br 45, colour 000000→2A00FF, size 8→9, T 1→0.96→0.93→1, life 1, rate 60, Speed −27..−4.5 (pulled inward), Disc, Accel +45 Y.
  - sacrinare `Dark Fog`: 17332831347, LE −5, Br 50, size 10→17, T 0.87–0.92, rate 200, life 0.9–1.5, Speed −300..−200, Disc, Accel −50 Y, Drag 2, Z −5.
  - galactic_rift `bf3`: 7216852031, LE −2, Br 3, size 90 backdrop, T 0.49@0.8, rate 50, Cylinder, Z −221.
  - voidrinyx `core fill`: 11381560992, LE −5, Br 3, size 0→10.7, rate 50 = black core mass.
- **Glow fog**: same textures at LE 1, low Brightness 0.1–1, T 0.82–0.96, big and slow (destiny `Aura` 12713360200 size 20 T 0.96 life 10 rate 10; glacier `FloorFog` 7216852031 LE 1 Br 0.1 size 24 T 0.49 rate 11 Cylinder).
- **Contrast layers** (a body against the sky): LE 0–0.2, Br 0.05–1.8, big, far negative ZOffset — borealis `Contrast` 11355872735 LE 0 Br 1.82 3-colour size 14 T 0.79 life 1–2 rate 80 Speed 7 Disc Accel −12 Y Z −16; euphoria `Contrast1/2` LE 0.2 Br 0.05–0.5 size 42→315 T 0.26–0.51 Z −58…−61; cyberspace `fog` 3 textures 104123573384505 / 12656840930 / 13927257008 size 28–56 T 0.67–0.91 Disc Z −8.
- Shape Disc/Cylinder from the block part, often negative Speed (inward suction) + slight vertical acceleration.
- **Soft huge nebula**: big discs/clouds at **B 0.001–0.1** + LE −3 dark puffs at z −10 (crystalline, beyond). Very low Brightness on huge additive fog keeps it soft instead of blown out. Crystalline: darkening puffs 17332831347 (8×8, LE −3, z −10), iridescent blob 126300425138523 (LE 1, B 0.05, z −10), cloud balls 123745944369120 (B 0.001–0.1, sphere volume).
- **Colour-banded fog**: stack fog layers vertically in different hues (cave/geode: teal top, orange middle, violet bottom).

## 5. Nebula recipe that worked (after Pharos)
- A few very large, low-Brightness additive layers: iridescent blob 126300425138523 at B ~0.08–0.16; cloud balls 123745944369120 at B ~0.05–0.09; smoke plume 13280050232 at B ~0.75; a saturated LE 0.3 dusty body (131197606107666); LE −3 dark puffs.
- **Black fog needs colour with it**: negative-LE clouds alone gave a heavy black blob with a blotchy edge. Add a coloured body on top: quantumyx `Emitter2` f1 + f2 (×0.72) made the violet nebula.
- Overworld is mid-brightness: low-Brightness additive fog disappears; use visible coloured nebula (quantumyx neb1/neb2) + a mid-value alpha body (#1f8a55 emerald).
- Rising cylinder emitters (quantumyx `Emitter2`) plume upward → lower the host, add non-rising sphere layers for an even cloud.
- Sphere hosts read as glass orbs → flatten into ellipsoids (Verdant canopy nebula).

## 6. Haze must fit the block
Void → nebula or dark suction (quantumyx), not soft glow fog. Ice → light frost mist (ice's fog stack, sinking Accel −0.2). Matrix → data fog (cyberspace `box` stack). Cave → cavern haze (caverna `Outer`) + mist floor (glacier floor stack). Heaven → cloud sea (glacier floor-disc stack) + god rays. Lava → layered ash/smoke (vulcan Atmosphere / `LavaHaze`), never soft halos. Ocean → jellyfish `fog` stack (deep blue). Overworld → coloured nebula + mossy mist.

## 7. Rejected haze (don't repeat)
- **Leopard print**: flame wisps 13762623803 at many mid-size particles (Pharos).
- **Grey smoke on void**: LE 0 cumulus 1525327413 on dark maps.
- **Hard grey squares**: black-bg textures at LE 0 (obscura v1, 1084999891).
- **Black blobs**: big negative-LE clouds alone (rejected three times: chrysalith, aphelion `nebDarkB`, noctiflora `DarkCloud`/`DarkDisc` on the floor). Keep dark fog off the floor and off the hero (raise hosts; negative ZOffset ~−9 on negative-LE emitters overlapping the core).
- **Blotchy round puffs at scale**: obscura bf1/bf2/bf3 and voidrinyx pull fog at aura scale → use a curl-smoke backdrop (106880439890999 at LE −3 + LE 1 glow companion). A single soft-blob LE −6 vignette reads as a hard dark sphere.
- **Too bright and soft**: 1075864321 halos + sun-ray sprites (lava top trio).
- **Isolated ash puffs in a big sphere** (Caldera, Emberwing) — banned.
- **fbm-holey dark smoke** reads as blotches; use a smooth veil texture.
- **Explosion-sized pro stacks** (eruption Haze: fog out 77, Glow 91, haze2 51; swirl sprayers at speed 47) wash the frame orange — drop them.
- **Fog that pops in late** — prewarm.
- **Huge low-res alpha disc** with a stepped rim (Fog2 ContrastFog/Contrast1 at 425 studs).
- Mercury's Em3 and Bubble sphere stacks are not ambient (Em3 explodes with streaks; Bubble's LE −10 layer draws a dark sphere shell).
- Thermos hazeA–F VPerp sheets draw a ring on the floor.
- Negative-LE fog leaves reddish smudges on violet skies.

## 8. Practical
- Build the atmosphere **early**, before showing the user anything ("its missing smth it feels too empty").
- **Rates scale with host area**: shrink a host by k → rates × ~k² (expanse dark layers 75/35 → 12/6).
- Cloned pro emitters keep huge pro sizes (iris dust, sovereign billow 60): set explicit sizes on big fog/cloud layers.
- Rate multipliers above ~1.5 on stacked corona rings blow out white.
- Big volumetric helper parts inflate `GetExtentsSize` → spawnheight compensation (Porting to the Game).
- Edit captures: call `emitter:Emit()` on everything before capturing or face stacks and pools look empty.
