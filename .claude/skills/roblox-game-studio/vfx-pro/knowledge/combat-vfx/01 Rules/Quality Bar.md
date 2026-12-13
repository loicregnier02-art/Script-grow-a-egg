---
tags: [rules, quality]
---
# Quality Bar: the 100+ Pack formula

These numbers are measured over all **2,073 emitters / 96 effects** of the 100+ Combat VFX Pack, the user's main quality reference. ← [[00 START HERE]] · full study: [[100+ Pack Deep Study]]

## The formula
| # | Rule | Number to hit |
|---|---|---|
| 1 | **Unique texture per layer** | in one effect ~87% of layers use different textures (the pack has 749 unique textures). No dark/mid/hot copies of one texture as the main technique |
| 2 | **Author in white** | 58% of emitters are pure `ffffff`; colour comes from texture art + LightEmission/Brightness, and you tint later. **Fire is the exception** → [[Colour Light and Fire]] |
| 3 | **Snappy** | Lifetime median **0.40 s**, 75% ≤ 0.96 s. Smoke and rings 1–2.5 s |
| 4 | **Smooth curves** | Size = 11-key exponential ease-out (keys at 0, .1 … 1) → [[Curves Timing and Motion]] |
| 5 | **Big envelopes** | envelope 25–50% of the peak size on big layers |
| 6 | **Violent then frozen** | streaks Speed 150–900 (up to 1,689) + Drag 8–16 (up to 55); life 0.03–0.4 |
| 7 | **Hot specks** | sparks 0.5–2 studs, LE 1, Brightness 25–55 |
| 8 | **Flash frames** | Size ~100 for 0.04–0.08 s (×3), or a shrink of 99 → 0 in 0.1–0.17 s |
| 9 | **Rings** | VelocityPerpendicular, several **different** arc textures, random Rotation, RotSpeed ±100–340, ease-out to 24–60 studs |
| 10 | **Slow-mo** | TimeScale 0.6–0.86 on rings and smoke |
| 11 | **Gravity** | debris/rocks Acceleration −25 to −733, embers −25 |
| 12 | **Dense dark** | LE −2 / −3 / −5 with Brightness 15–20 for dark smoke rings |
| 13 | **World light** | LightInfluence 0 on 88%; realistic smoke layers use LI 0.3–1 |
| 14 | **Timing** | 97% EmitDelay 0. Sequence comes from lifetime, TimeScale and curve shape, not delays |
| 15 | **Orientation mix** | VelPerp 46% (rings/discs) · VelPar 27% (streaks/spikes) · FacingCamera 26% (flash/sparks/smoke) |
| 16 | **Flipbooks** | 4×4 OneShot on 41% (playback length = lifetime; framerate is ignored). 8×8 on fluid shocks |
| 17 | **Squash** | used on 25%, mostly streaks and needles |
| 18 | **Layer count** | median 15, q75 27, q90 48 per effect |

## Build checklist (tick every line)
- [ ] One concept, one effect. Pick 15–30 layers from [[Layer Cookbook]]
- [ ] Each layer has a different texture, with its own settings ([[Texture Library]])
- [ ] A mega flash (≤0.08 s) + a shrink flash + a star or lens flash
- [ ] 2–4 ring/arc layers (different textures), at least one in slow-mo
- [ ] Streaks/needles: Speed ≥150, Drag ≥8, VelPar, Squash
- [ ] Hot sparks or embers: tiny, Brightness 25–100, some with gravity
- [ ] Body layer(s): fire / energy / water / ink, depending on the concept
- [ ] Smoke or dust that ages and drifts ([[Smoke and Atmosphere]])
- [ ] Debris with gravity if it touches the ground
- [ ] A PointLight flash (FlashBrightness / FlashTime attributes)
- [ ] Verified with freeze frames at 0.1 / 0.3 / 1.0 s, in daylight **and** a dark scene ([[Verification]])
