---
tags: [craft, particles, emitters]
---
# Particle Craft

How the pros build emitters (4,724 emitters studied) and the user's rules for using them. Particles carry the body of a block; see [[Readable Composition#Particles first, beams as accents]].

Related: [[Lighting and Blend Modes]] · [[Fog Haze and Atmosphere]] · [[ZOffset Layering]] · [[Pro Techniques]] · Textures by Role

## Every texture keeps its own settings
"obscura's fog looked absolutely terrible" (2026-11-07) because I combined pro textures with my own settings.
- Every pro texture has its own tuned settings: size curve, transparency curve, LE, Brightness, rate, lifetime, speed, rotation, shape, **parent part size**, flipbook, ZOffset.
- **Clone the complete pro emitter** (and an equivalent parent part of the same size for shape-based emission). Allowed changes only:
  - **uniform scale**: Size, Speed, Width and the emitter part's size all × the same factor (factor = new size ÷ source size);
  - **a luminance-preserving hue shift**: `new = fromHSV(hue, s, v)`, then RGB × lum(old) ÷ lum(new). Blue→green at the same S/V came out ~1.8× brighter and washed the screen green (kernel).
- Caveat: luminance-preserving shifts go **dim** on warm/green colours (blue has low luminance). If a retinted layer looks washed out, scale RGB so its top channel is 1 (or set the colour by hand), then trim Brightness by eye (chrysalith). Bright greens shifted to orange land near white (seasonheart).
- Retint snippet keeps value and swaps hue; don't desaturate below ~0.6× or nebulae go grey (Armilla).
- Exceptions the user accepts: fading beam ends where pieces connect, dimming Brightness, cutting rates.
- Studio kits clone pro recipes by texture id: `OverworldKit.emitter(id, parent, name, props)` with sizeScale / rateScale / color.

## Orientation by role
| Orientation | Use | Pro count |
|---|---|---|
| FacingCamera | soft fog, glows, puffs, sparks, dust | 2,299 |
| **VelocityPerpendicular** + near-zero speed (0.001–0.03) | world-space discs: shock rings, ground pulses, halos, face layers, sigils, spinning crescents. Emission direction sets the plane; set the attachment rotation | 1,755 |
| VelocityParallel (+ Rotation 90, Squash) | streaks, rain, slashes, grass blades, needles | 656 |
| FacingCameraWorldUp | upright flames, crystals, upright flares (additive LE 1 avoids alpha sort overlap) | — |
VPerp particle Size reads ~2× (ring textures appear twice as wide): halve sizes vs the intended diameter.

## Flipbooks
- `Grid8x8` / `Grid4x4` + `OneShot`: the whole animation plays once per particle lifetime (fire puffs, smoke, sparks, flashes). Framerate ignored. Pros: Grid4x4 on 1,009, Grid8x8 on 609, mostly OneShot.
- `Loop`/`PingPong` with `FlipbookFramerate` 5–50 for ambient motion (gaia leaves 10 fps, grass 50 fps, aurora 10–20 fps), StartRandom; sparkles/comets 12–40 fps.
- `Grid2x2` for 4-frame variation.
- **Always set the layout that matches the texture**: the wrong grid shows 4 or 64 tiny frames. Sprite-sheet textures (11355872735) render as a lattice of blobs without their layout; a non-flipbook glow with Grid8x8 (vulcan "G;low" 6673021984) draws hard squares.

## Curves
- **Transparency: symmetric fade** `[0:1, ~0.5:peak, 1:1]` (standard `0:1 0.5:0 1:1`); peaks 0 (solid bursts) to 0.95 (giant halos).
- **Size curves with envelopes (`~`)**, many jittery keypoints (`0:0 0.2:3.3 0.33:4.5 0.51:4.3 0.72:2.6 0.91:4.4 1:10`) → flames flicker instead of scaling smoothly; per-particle variety. Gaia uses smooth ease-out curves (19 keypoints) for growing halos. 123's rising streaks use ~18 zig-zag keypoints (flicker).
- **Negative Squash** (−1 to −5) stretches particles along their length (flares, shards, streaks); Squash 0.2 on VelocityParallel streaks. Squash −2 on a star = horizontal anamorphic flare.
- **Colour ramps through black** for scriptless pulse.

## Emission shapes
- `Disc` Volume/Surface Inward: aurora and ring spawns (borealis, prismatic).
- `Cylinder` Surface Inward + high Speed + high Drag (12–36): converging shock rings (prismatic Disc).
- `Sphere` Volume: bursts, atmosphere; `ShapePartial` + `EmissionDirection` Top for hemispheres/caps (moss mound 0.42, canopy dome 0.45, half-shells 0.5).
- `Box` on flat invisible parts: fill a shape (iris em1 wing fill, feather volumes). Box-shaped Big FF Cube emitters make a square cloud → switch to Sphere.
- Cylinder Surface + LockedToPart on a spinning part gives a full ring (Pyrocyclone flame rings, rates ∝ circumference); port emitters on spinning parts only show 3 clumps in Edit.
- Negative Speed (−40 to −300) pulls inward; Acceleration (0, 0.75, 0) + Drag 2 makes floor discs rise and spread like spilled ink (Origin).

## LockedToPart, TimeScale, motion
- **LockedToPart on 76% of pro emitters**: effects ride on the block; nothing trails off unless meant to (sparks/embers trailing behind = false). **Auras: every emitter LockedToPart = true** (very important).
- TimeScale 0.4–0.5 on ~360 pro emitters (slow-motion embers and fog). Emitter TimeScale 0 / beam TextureSpeed 0 freezes time (Aeonglass, Vestige — old event trick).
- Changing an emitter's `Texture` also changes particles already alive.
- `:Emit()` ignores `Enabled`: never prewarm a disabled emitter.
- Spinning VPerp rings: rotSpd 600–1600 + size growing from 0 = tornado / flickering web (whirlpool, controller ±1600 life 0.2 rate 120).
- Shimmering sigil stack: ~20 VPerp emitters, lifetime 1, symmetric fade, **Rotation −1000..1000** (random angle each), rate 2–25; plus a "ghost" copy emitted at Speed 6 upward with slightly growing size → volumetric sigil (Defiance).

## Particle texture by effect
Soft glow → soft radial; smoke → irregular cloud; spark → tiny sharp streak; dust → soft irregular speck; shockwave → radial ring; energy burst → radial rays; falling debris → directional streak; bubble → circular highlight; mote → small soft glow with a defined centre. Fast particles → streak texture or velocity-aligned, not round. Don't use one generic glow for everything.
- Stock trail **14191603094 is for Trails and Beams only**: on a ParticleEmitter it renders as striped grey squares. For particle streaks use streakp **86585352541843** (fades on all four sides).
- Soft blob: use custom fog 119520414084907 or 14124153904; stock softGlow 7216854921 shows square edges when alpha-blended.
- Avoid grass-tuft sprites (109845035152958): read as stickers. Leaf sprites at scale 2.2 show as pale squares.

## Layering pattern (pro particle stack)
1. Huge soft haze behind the block (size 25–200, T 0.85–0.97, Br 0.1–0.5, negative ZOffset, LockedToPart).
2. Contrast/dark fog (LE 0, dark colours) for bright skies.
3. Mid body shapes: VPerp flat flares, size 5–40, Br 1–2.
4. Sparkles/stars: size 0.1–1, rate 20–80, often 24 copies (one per edge/corner).
5. Speed streaks: VelocityParallel, Speed 50–500, short life.
6. Small detail everywhere: sparkles, specks, shard motes, embers at B 10–250 with short lives.
Layer for important VF<your path>**silhouette → broad volume → medium detail → focal detail → micro-detail → light/afterglow**. A high rarity block is impressive because particles have different roles, distances, shapes and motions — not because there are more.

## Face stacks (molten / smoky cube faces)
4–6 VPerp disc emitters **LockedToPart on each face part**, all with the same size/transparency/lifetime curves (scorched: life 4–5, rate 3, spd 0.01, rotSpd ±4), mixing textures and blend modes (LE −2, −0.5, 0, 1) with tiny ZOffsets (0, 0.001, 0.01, 0.02). That alpha + negative + additive stack on the same disc makes a face look molten instead of flat. Sources: scorched `em1top`, magma, vulcan `Face1`, entropy, mercury `Face.Center`, expanse Face stack, Fog3 Big FF Cube. Put them on face plates **outside** the shell.

## Practical lessons
- Prewarm: `emitter:Emit(math.clamp(math.floor(rate * lifetime.Max * 0.5), 1, 15))` on load.
- Long-life low-rate dust accumulates (iris: rate 0.5–1.4, life 7–15 s).
- Overlapping additive clusters make white hot spots (Willowfall) → LE 0.5, Br 0.55.
- Foliage bulk must be mid-green LE 0.3 or it reads as black smoke (Yggdrel).
- Big fill-rate layers cost FP<your path>cut the biggest layers' rates first.
- Many particles of one emitter at one point pop between each other — vary sizes/lifetimes per layer.
