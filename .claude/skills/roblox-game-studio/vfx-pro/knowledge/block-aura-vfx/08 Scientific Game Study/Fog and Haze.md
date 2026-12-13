---
tags: [roblox, vfx, fog]
---

# Fog and Haze: how the pros build it

Back to Block Study · Build Checklist

## Black-background textures → LightEmission 1 (user rule)
Most fog/glow textures here have a **black background**. At LightEmission 0 the black square shows (I got hard grey squares with 1084999891). Rule: **black-bg textures need LightEmission 1**, or a negative LightEmission for darkening (below). Only true alpha textures (e.g. 11355872735, 13712000437) work at LE 0.

## Core findings
1. **Many thin particles, not few thick ones.** Rates of 20–200, peak transparency 0.87–0.96. Density comes from overlap.
2. **Dark "void" fog = a black-bg texture with negative LightEmission plus high Brightness.** It subtracts light, so it reads as darkness even on a bright sky.
   - voidrinyx `bg`: tex 17332847873, LE -2, Br 45, color 000000→2A00FF, size 8→9, T 1→0.96→0.93→1, life 1, rate 60, Speed -27..-4.5 (pulled inward), Disc, Accel +45 Y.
   - sacrinare `Dark Fog`: 17332831347, LE -5, Br 50, size 10→17, T 0.87–0.92, rate 200, life 0.9–1.5, Speed -300..-200, Disc, Accel -50 Y, Drag 2, Z -5.
   - galactic_rift `bf3`: 7216852031, LE -2, Br 3, size 90 (huge backdrop), T 0.49@0.8, rate 50, Cylinder, Z -221.
   - voidrinyx `core fill`: 11381560992, LE -5, Br 3, size 0→10.7, T 0 at mid, rate 50 = a black core mass.
3. **Glow fog** is the same kind of texture at LE 1, low Brightness (0.1–1), T 0.82–0.96, big and slow.
   - destiny `Aura`: 12713360200, size 20, T 0.96, life 10, rate 10.
   - glacier `FloorFog`: 7216852031, LE 1, Br 0.1, size 24, T 0.49, rate 11, Cylinder.
4. **Contrast layers** (give the block a body against the sky): LE 0–0.2, Brightness 0.05–1.8, big, far negative ZOffset.
   - borealis `Contrast`: 11355872735, LE 0, Br 1.82, 3-color navy/purple/green, size 14, T 0.79, life 1–2, rate 80, Speed 7, Disc, Accel -12 Y, Z -16.
   - euphoria `Contrast1/2`: LE 0.2, Br 0.05–0.5, size 42→315, T 0.26–0.51, Box/Sphere, Z -58 to -61.
   - cyberspace `fog`: 3 textures stacked (104123573384505, 12656840930, 13927257008), size 28–56, T 0.67–0.91, Disc, Z -8.
5. **Shape Disc/Cylinder** emitted from the block part, often with a **negative Speed (inward pull)** plus a slight vertical acceleration, which gives fog motion and a sense of suction.
6. Several textures per fog stack (cyberspace uses 3, borealis 4). Each layer has a different texture, size and ZOffset.

## Fog texture ids (all black-bg unless noted)
| ID | Character / used in |
|---|---|
| 17332847873 | soft wispy fog: sacrinare, voidrinyx, caverna, ignityx, arboric |
| 17332831347 | dark fog: sacrinare Dark Fog, crystalline ChromaFog |
| 7216852031 | smooth fog: FogBacking, Blackfog, FloorFog |
| 11355872735 | soft cloud (works at LE 0): borealis, euphoria Contrast |
| 12713360200 | haze: destiny Aura, blaze |
| 11163763158 | Classic Smoke, size 36, T 0.94 |
| 11414312820 | blackfog / fog: cyberspace, peace |
| 8890667599 | haze / Aura: temporal, sovereign |
| 104123573384505 / 12656840930 / 13927257008 | cyberspace fog stack |


## Learned on noctiflora (2026-11-08)
- **Build the atmosphere early.** A block with no haze reads as empty however good the rig is (user: "its missing smth it feels too empty").
- **Black fog needs colour with it.** Negative-LE clouds alone gave a heavy black blob with a blotchy edge. Add a coloured body on top: quantumyx `Emitter2` f1 + f2 at scale 0.72 made the violet nebula that sold it.
- **Rates scale down with the host.** When a host shrinks to scale k, area drops by about k², so lower the rate too. Expanse dark layers went from 75/35 to 12/6.
- **Keep dark fog off the floor and off the hero.** Raise the dark hosts above the block's base, and give any negative-LE emitter that overlaps the core a negative ZOffset (about -9) so it doesn't dim the cube.
- **Check texture names for rings before using an emitter.** Skipped on purpose: 8315463235, 8315450991, 1084975295, 109181841056394, 124243121513617, 127747259338164, 12318427672, 18542385559, 112099679770009, 15232756680, 12878479033, 14242386178, 16039823176, 83822956631622, 15502000285, 836060185.
