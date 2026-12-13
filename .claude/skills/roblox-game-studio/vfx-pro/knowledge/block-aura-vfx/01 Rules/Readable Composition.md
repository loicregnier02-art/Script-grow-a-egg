---
tags: [rules, composition]
---
# Readable Composition (Übersicht, structure over clutter, balance)

"it looks really good but something is missing: Übersicht. Too much is going on… I like a lot going on, but I like it organised." — Event Horizon, 2026-11-23

Related: [[Core Rules]] · [[Rarity Tiers and Size]] · [[Fog Haze and Atmosphere]] · Case Studies - Void Top Tier

## The rule
- A block has a **real, readable structure**: clear composition, symmetry or hierarchy, **one focal point**, a few strong shapes. Not a mess of many elements.
- **Dense but organised.** The user likes lots going on, fog, depth, elements at several distances — but every element must serve a layer.
- **Balance like glacier.** "its too much bro you really need to learn balance like in the glacier." Whiteout v1 at 160 beams (4 walls + 16 icicles + 14 cloud stations + 3 bolts) was cut to ~76 beams / 74 emitters (3 walls, 7 clouds, 2 bolts).
- Don't overdo element counts (40+ crystals). Lithoryn v3 "doesnt have a real structure it looks like a big mess, i dont like the crystals shrinking, you overdid it with the crystals".

## The Event Horizon declutter (the method)
Kept **4 readable layers**: core + photon ring, disc, jets, soft nebula. Disabled (not deleted; v1 backup `ServerStorage.BlockBackups['EventHorizon (v1)']`) ~99 emitters/beams:
- random debris, petal and shard sprites, diagonal streaks and lens flares (Fog2 VFX2/VFX3/VFX4 extras);
- jet black blobs and sparkle flares;
- the corona burst and the face sparks;
- extra concentric rings: camera-facing circles mixed with tilted ellipses read as a tangle → kept 1 photon ring + 1 band + 3 disc rings, dropped the Einstein ring;
- 2 of 6 orbiters.

How to apply:
1. Before calling a big block done, **list every system and name the layer it serves**. Cut anything that is only "extra sparkle".
2. Mix ring families sparingly.
3. When cloning a pro haze preset, keep its soft bodies and **drop its debris and streak emitters**.
4. A huge low-res alpha disc (Fog2 ContrastFog/Contrast1, 425 studs) shows a hard stepped rim → disable or shrink it.

## Hierarchy that the pro blocks follow
- Every apex block has **one focal point**: lucid's core flare, primordial's Ω, caverna's crystal flower, sacrinare's lightning column.
- The hero cube must read first from normal distance, with its **top half clear of structure** (noctiflora: "the center doesnt pop up its barely visible" → lift the flower so the cube's top half is clear, bright body, thicker edges, bigger centre star; move structure away instead of adding glow).
- Big silhouettes break the cube outline (sacrinare's arms, primordial's shards, caverna's rocks), but stay readable.
- Ensnare (Sol's RNG, the user's balance reference for auras): big solid saturated shapes, a thick dark haze mass behind, **one white focal point**, few glowing lines.

## Particles first, beams as accents
"i dont like when the block is beam dominating" (Geodessa v2, 96 dome beams).
- The body of a block (shells, clouds, crusts, discs, foliage) is built from **particles**. Beams are accents: core edges, a few lines, small rigs.
- Particle shapes: invisible parts as emitter volumes, Shape Sphere/Box/Cylinder, ShapeStyle Surface or Volume, `ShapePartial` + `EmissionDirection` for hemispheres/caps, `LockedToPart` so the shape follows the part.
- Heartcore: "i really dont like how the beams look on" it → molten strands, bridges and jet beams removed; keep big blocks particle-driven.
- Long crossing beams read as lasers. Long spinning spans close into hoops: keep spans under ~70–90°.
- (Exception: Equinox-era beam showcases like Tesseract/Umbra were approved — beam craft still matters, it just shouldn't be the body.)

## "Incomplete" = missing depth layers
Every block needs **three depth layers**:
1. **Far ambient**: sparkle/haze volume around everything (an `Atmosphere` part 2–3× the block).
2. **Mid**: orbiters, crusts, rings of emitters, structure.
3. **Near core**: fog, glints, soft glow, face stacks.
Missing layers read as "incomplete" or "empty" (Geodessa v3, chrysalith "it also looks empty" twice, noctiflora "too empty", Wyrmcoil "empty"). The reference images fill the frame with fog and motes out to about **2–3× the cube's size**.
- Fill the **inside and around big set pieces** with contiguous layered haze plus an updraft and a base (Wyrmcoil lesson).
- Grow the atmosphere whenever the block gets taller, or the top half reads empty (Culmora).
- "bottom too empty" (Snapjaw) → a mossy bog mound; "bottom jaws too empty" → veins, fill plates, inner glow.

## Readability at distance
- From ~600 studs the silhouette must still read: wide beams or FaceCamera hairline streaks with high Brightness carry distance (glacier's spire = 209-stud-wide beams + Br 12 FC wisps). Thin 1–6 stud quads vanish.
- Judge big blocks from ~250 studs; Edit captures at 400 studs under-render particles.
- A few big leaf clusters look like beads on a string; many small overlapping clusters read as a vine (Ivyheart).
- From the front, overlapping shapes can merge into a ball (Snapjaw jaws) — check the front view.

## Brightness discipline
- "too bright" is one of the most frequent complaints (Penumbra ×2, Snapjaw "zu hell", chrysalith, Pharos core). Keep void/space blocks DI<your path>core glows Br ≤ 0.5, big soft halos Br ≤ 0.1; desaturated nebula emitters blow out white.
- Snapjaw v5 ("zu hell, struktur gefällt mir nicht, übersichtlich aber krass"): dimmed everything (old Brightness stored in a `BrV4` attribute), disabled duplicate core emitters, stronger negative-LE darkening, rims kept bright.
- Overlapping additive petals/leaves go white → dim rims (~Br 1), narrow veins, LE 0.5 + Br 0.55 on leaf clusters.
- What works: **dark solid silhouette + bright coloured rim lines + a rich coloured nebula + stars** (aphelion). Thin translucent ribbons alone read as empty.
