---
tags: [reference, auras]
---
# Auras (Related)

An aura is like a block or ore, but **the player is the core**: a custom idle animation, **one music track** (no SFX), built with the same VFX craft as blocks. Kept here because aura lessons feed back into blocks (dark twins, HDR palettes, layered fog, readable focal points). Full aura guide from the user's vault: [[How to Create Auras]].

Related: [[Lighting and Blend Modes]] · [[Fog Haze and Atmosphere]] · [[Readable Composition]]

## The bar: "the cooler defiance" (Vfx place 112780256749534)



Anatomy (1,284 instances: 111 emitters, 98 beams, 18 trails, 24 Motor6Ds):
1. **One dominant hero silhouette above the player**: a 13-stud black Neon crystal MeshPart (13643719926) 15 studs above the HRP, bobbing/drifting/spinning with music loudness; 8 navy Neon blade unions (4 long at 135° pointing at the sigil edge, 4 short as a crown) with star inlays. The aura dwarfs the character (~36 wide × 30 tall).
2. **Glowing wireframe on a black body**: 50 beams of 96719058831183 along the crystal edges (width 3.2, B 30, LE 1, mostly FC, T 0.5).
3. **Monochrome palette**: saturated royal/navy blue (#2641cd, #344dcd, #142fcd, #3953ff, #1035cd), white (#dcdccd) only on tiny accents.
4. **HDR on dark saturated colours**: ground sigils B 50–60, beams/trails B 30–50, star specks B 45, big fog B 1–6.
5. **Dark contrast everywhere**: underlay fogs LE −5 (B 5–6, ZOffset −6/−12, sizes 12–25), orb back halos LE −10, "bg1−" LE −2, a "foreground" sigil at LE −0.3 B 0 drawing dark ink lines.
6. **Ground sigil = VPerp particle stack** (~20 emitters at y −3.6…−4.0): 4×4 swirl flipbooks 87418254231660 + 100300862060592, sigils 71930220744957 (B 50), 14250267593, 16511732405, 16511734784, slash ring 17218042034, spinning rings 16434901408 + 18450708444 (rotSpd 95–160), vortex 18453513096, underlay 258126401 (LE −5). Lifetime 1, symmetric fade, **Rotation −1000..1000**, rate 2–25 → shimmering live energy. **Sigil1glow**: same texture at Speed 6 upward with growing size → volumetric ghost layers.
7. **Light shaft**: 3 FC beams crystal → sigil (14191603094 w 3→50 B 5; 15022676703 LE 0 shadow twin; 18837316844 w 5→27 B 40).
8. **Fan beams**: 3D beams w 0→25–27 (15325756429, 18664241750, B 15); each blade + two 0→6 beams (15325756429 + 13135259077, B 20).
9. **Orbs/planets** (2, r 16.5), 14 stacked emitters each: planet discs 6835970470, bubble 7185003058, 16877947889; black disc (LE 0 B 0) + LE −10 back halo; bg1 LE ±2 pairs; squashed star (Squash −2) = horizontal anamorphic flare; glare 115641361349144 (size 11); rainbow lens 85664013418740; trails 6091329339 + 115544666170781 (B 12).
10. **Atmosphere** (40×16×40, Disc): stars VPerp flipbook B 45, rising dots, long-star sparkles 14590086212, star sparkle flipbook 6909741538, 4 kinds of rising VPar streaks (rate 12–25), flipbook fog B 20, square/triangle debris (9499725747, 13973317169), bubbles, a diamond spec rising at acc 15, "Lines - Up" 12800315509 (Squash −5, life 0.1–0.3, rate 50 = flickering vertical needles).
11. **Character dressing**: shirt/pants, sword prop on the Right Arm (KFS "Handle" pose), scarf beam (w 0→5, CurveSize 5/5, 4 stacked textures), one blue PointLight (B 1, R 15).
12. **Music-reactive**: `TimescaleVisualizer` sets every emitter's TimeScale, every beam's TextureSpeed and the idle speed from `Song.PlaybackLoudness` (clamped 0.11–1.2); spins smoothed `cur += (target − cur) * 0.07`; pulse to 1.15× every 6.5 s.
13. **Idle**: short 1.67 s energetic loop at Action priority, torso lean 19–33° with −23…−36° roll, sword arm at 130°, head tilt 20°, dynamic stance.
14. **Title**: Accanthis Bold Italic, spaced caps "D E F I A N C E", subtitle "「 THE RULER 」", rarity line, divider; chrome-stripe gradient (dcdccd/363655 at rotation 90) + 3 px blue UIStroke; BillboardGui 12.5 studs, Brightness 4, LightInfluence 0.

Format (saythrt's Mega Pack `BaseRig`): R6 rig, anchored HRP, massless custom parts with collisions off joined by **Motor6Ds with MaxVelocity 0.1**, music as `HumanoidRootPart.Song`/`Music` looped, title BillboardGui on a Head/Torso "Title" attachment, client scripts. The pack's ~7,200-texture library: "Light Emission 1" textures have black backgrounds.

## Aura checklist (10 points)
1. One giant dark hero object with glowing edge beams, ~2–3× the player's height, above/behind the player (or a tilted VPerp ring stack on the HRP for compact tiers).
2. One hue family, saturated dark colours, HDR B 20–60 on small elements.
3. Negative-LE underlays (−2 to −10) behind or under bright layers.
4. Ground sigil = VPerp particle stack (15–20 emitters, random rotation, life ≈ 1, symmetric fade + rising Speed-6 ghost).
5. Light shafts or fans connect the hero to the player and ground.
6. 1–2 textured orbs with a black core, LE-negative halo, anamorphic flare.
7. Dense atmosphere: rising streaks, needles, debris, stars at B 45.
8. Expressive short idle (1.5–3 s) with a prop if the theme allows (KFS → CreateAssetAsync; the id must be owned by the user).
9. Music-reactive TimeScale / TextureSpeed / anim speed / spin.
10. Chrome/metallic gradient title with stroke, spaced caps, subtitle, rarity line.

## Compact 1/5M tier ("123" and "origin", vfx place)
- **Origin** (1 in 6M, 14 emitters): tilted `Ring` attachment (−15, 0, −10) with 7 VPerp emitters (size 6.2→7.5, life 0.8–1, speed 0.25–1, rotSpd 100–200, T 1→0@0.3→1); bright LE 1 B 50 (116034446628706, 93198909125945), LE 0 B 50 (110436169012312), LE 0 B 5 (81109401459631); dark at ZOffset −0.1, B 0.1: LE −2 108489783716276, LE 0 107454770902100, LE −1 124362203952449 → a spinning galaxy disc through the body. Floor: 3 LE −5 lightning-crack discs (111316114010196, 88839336131279, 100709953009519) B 5 size 5→15 rate 4 **Acceleration (0,0.75,0) + Drag 2** (rise and spread like ink); 3 ray discs. Debris 133304323099083 VPar B 25 rate 25 acc 6. Title in scale size, Fondamento, chrome stripe gradient.
- **123** (water aura, 73 emitters, 62 beams): each limb's front face carries 6 stacked non-FC beams (base 72238695362864 LE 1 B 1 w 2.5; fine lines 110625983839725 B 50 w 1.3 TL 0.1; flow 124659518485894 B 5 TextureSpeed 2; faint 14919848175 B 0.11; dark LE 0 twins 12251461261 (speed −0.2) and 16578879561 coloured 37,45,88) → the body becomes flowing water-light. Floor 7 VPerp emitters incl. hot core 90754863053021 at B 100 and dark 243660373. Cloud halo of 4 FC beams 108229560232125 CurveSize ±3.83. 8 spinners emit rising streaks with ~18 zig-zag size keypoints and dark LE 0 twins at rate 20.
- Takeaways: **pair every bright layer with a dark twin**; tilted VPerp ring stack as the hero when there's no giant object; turn the body into an effect; floor discs rise and spread with upward Acceleration + Drag 2.

## Aura rules from feedback
- **Every aura emitter LockedToPart = true** ("very important").
- Astraea (thin gold rings, flat SurfaceGui sigil, mixed gold/lilac palette, timid 8 s idle, 26 studs) = "trash".
- **Not every aura needs a statue** ("bro wtf is that aura… some should just be vfx"): default to pure VFX.
- **Auras must differ**: no shared base stack (haze + star sprinkles + chest glow recoloured = "why does every aura look the same literally?"). Build one at a time, with love.
- **Tier scale**: 1/5M ≈ 25 studs (Verdant), 1/50M ≈ 45 studs, **1/500M ≈ 100 studs, a whole world** (Sol's RNG "Necromancy": giant sky orb, hanging light cages, floating islands with figures, frame-crossing streaks, dense haze, huge title, player tiny), 1,000+ beams. Keep set pieces out of the front sector.
- **Majestic at the top** (Panoptes eye deleted: "the auras need to be more majestic"): a composed themed scene with real meshes, one colour mood, one white-hot flare focal point, bespoke title (refs Alchemia, Pump: Festival, Transmission, Death).
- Balanced like Ensnare: big solid saturated shapes, thick dark haze mass behind, one white focal point, few glowing lines; smooth idle (no beat jolts, no Emit bursts on beats).
- Red at Defiance's brightness clips to pink: G = 0, B ≤ 30, ~1/3 brightness; deep/crimson/pale hierarchy (Sanguine).
- True eclipse: corona emitters physically behind the opaque disc; dark curl-smoke backing (106880439890999 LE −3 + LE 1 glow), not a soft-blob vignette.

## Sanguine (first aura to the standard, Vfx place)



Reaper sovereign under a crimson black sun: black Neon eclipse disc crowned by 12 obsidian wedge blades with crimson edge beams and pale spines, corona behind, two blood-moon orbs (Defiance planet recipe), shafts to a 36-stud ground stack on a thorn rose-window sigil 74715102805452, curl-smoke backdrop, rose petals 117536658728180, embers, needles; scythe with a white-hot edge, red eye glows; title "S A N G U I N E / 「 THE CRIMSON ECLIPSE 」". Idle 114867630601062, music 120574837232242. ~790 instances (309 beams, 103 emitters, 118 wedges), 51 FPS. Builder `ServerStorage.SanguineKit`.

## Other auras built (for lessons)
Cinder 1/10K (ember keeper), Umbra 1/15K (singularity), Verdant 1/5M (world-tree: solid wood tube chains + glowing sap veins at ZOffset = radius; flattened nebula host), Segfault 1/500M (4D tesseract world, ~274 emitters / 1,407 beams after "would fit 1/50M"), Ossuary (dead-god ribcage; "the vfx just looks poor" → world-scale pro stacks), Hadal 1/5M (teal diver, planned), map auras (firefly…abaddon), Anthesis (80-stud all-VFX flower, 940 beams), Ambrosia (beam honeycomb; iris face 16511790647 VPerp Grid8x8 = molten cell fill), Cryolith (glass spires + borealis aurora). Lessons: black-bg at LE −10 draws a black star; 11355872735 is a sprite grid; obscura dark nebula layers go blotchy at aura scale; additive glow vanishes on white floors (LE 0 pool 18450523933); overlapping additive petals go white; sphere hosts read as glass orbs; long spinning spans close into hoops (keep under 70–90°).
