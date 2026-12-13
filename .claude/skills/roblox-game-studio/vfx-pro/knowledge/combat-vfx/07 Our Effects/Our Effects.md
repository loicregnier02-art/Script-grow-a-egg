---
tags: [effects, approved]
---
# Our Effects (approved by the user)

Exact data files are in `data/`. Rebuild them with [[Studio Workflow#Rebuild an effect from data]] and play them with `VfxPlayer`. ← [[00 START HERE]]

## EmberBurst (fire explosion), `data/EmberBurst.lua`
The 100+ pack rules applied to fire: **21 layers, 21 unique textures**. The root part is 4×0.2×4 at ground level, with Core at +3 and Ground at +0.15.
- **Flash:** MegaFlash 70 for 0.04–0.08 s · FlashShrink 45 → 0 · StarFlash · horizontal LensStreak
- **Fire:** FireBall ×14 (13765238618, `b42400`, Br 25, LE .7) · FireCore · FireTongues (VelPar) · BlastMask
- **Fast:** Streaks at speed 300–700, Drag 15 · Needles at 120–320 · Embers ×35 (Br 100, LE 0, gravity) · SparkStars Br 60
- **Shock:** ArcRingA/B/C (3 arc textures, TS .65–.75, `9a2400` → white) · ShockDisc · GroundRing (slow-mo)
- **Aftermath:** DarkSmoke (LE −2 Br 15) · SoftSmoke (LI .5) · Rocks (Acc −120) · FireLight

Reads as: 0.3 s = a dense flame mass with dark pockets, rocks and arcs; 1.0 s = a dark smoke plume.

**Play:** `vfxPlayer.play(CombatVfx.EmberBurst, CFrame.new(groundPosition))`.

## TestHit (violet anime punch impact), `data/TestHit.lua`
30 emitters + 4 ring beams + a light. Brigade-style dark/mid/hot colour copies (`0d0a1c` / `5b2bff` / `c9a6ff`):
- Flash · CoreLight · Impact ×3 · WindSlash ×3
- FrontSpikes ×3 · Spikes ×3 · LightSpike · Lines ×3 · Sparks ×3
- Stars · Dots ×2 · Burst ×2 · AfterWind
- Ground dust ×2 + debris · a spinning 4-beam ring (EmitDuration .15)

The hit direction is the part's **LookVector** (EmissionDirection Front = 5). Orient it with `CFrame.lookAt(hitPoint, hitPoint + direction)`.

## Fireball + FireballExplosion, `data/Fireball.lua`, `data/FireballExplosion.lua`
- **Projectile:** continuous layers marked with the `Stream` attribute (CoreGlow, FireHot, FireDark, Swirl, Streaks, Mist, Embers, SmokeTrail) plus a FireTrail and a Glow light. Use `03 Runtime/FireballPlayer.lua`, which enables the streams, flies, then explodes.
- **Explosion:** Flare · Glow · Impact · Burst · FireHot (fire → black over life) · FireCore · Mist (TS .5) · Whirls (Br 100) · Crescents · Shockwave · Shards · Spread · Embers · Smoke (black, delay .05) · Rocks (Acc −50) + a Ground attachment at −2 with GroundWave, GroundRing, Scorch and ScorchGlow.

**Play:** `fireballPlayer.shoot(origin, target, {speed = 70})`. Install `Fireball`, `FireballExplosion`, `VfxPlayer` and `FireballPlayer` together in `CombatVfx`.

## Techniques from effects the user didn't keep (still useful)
See [[Beams Trails and Procedural]] (crescent sweep, procedural lightning, RGB bolts, thread strands) and [[Smoke and Atmosphere]] (the six-layer realistic smoke from the "Chromatic Opus" recreation). The water geyser beat structure is in [[Curves Timing and Motion]].
