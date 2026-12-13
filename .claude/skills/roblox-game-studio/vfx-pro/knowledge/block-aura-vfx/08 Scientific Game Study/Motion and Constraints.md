---
tags: [roblox, blocks, motion]
---

# Motion and Constraints

Back to Block Study

## Scripts are empty stubs
Every Spin, Float, SpawnScript, BlockScript and SpinHandler module inside the blocks is an **empty decompile placeholder**: the source holds only an HTTP 403 error comment, so there is no logic. Motion in this place therefore comes from:
1. **Physics constraints** (these work).
2. Whatever block-spawn system the game applies when it places a block.

Don't copy those scripts. For new blocks, use constraints, or write fresh Spin/Float code.

## Orbit / spin rig (used in 20+ blocks)
- The block's `Base` is anchored. A hub part (invisible, about 1–2.4 studs) is **unanchored** and connected to the base with:
  - **CylindricalConstraint**: AngularActuatorType = Motor, MotorMaxTorque = inf, LimitsEnabled = true, linear actuator None.
    - AngularVelocity sets the speed.
    - InclinationAngle tilts the spin axis (iris ±25; arboric and controller use -20 and 125 for crossed orbits; noise uses 25/145/170).
  - Orbiting parts are **WeldConstraint**-ed to the hub, so they rotate around the base.
- **PrismaticConstraint** (actuator None, no limits, range 0..N studs) plus **AlignPosition** (TwoAttachment, Responsiveness 10, MaxForce scaled to mass) hold an orbiter at a radius, or let it bob softly with lag.
  - Responsiveness 5–20 = floaty; 100–200 = tight.

## AngularVelocity reference (rad/s)
| Feel | Value | Examples |
|---|---|---|
| Glacial drift | 0.05–0.25 | hypergiant 0.05, ethereal 0.08, euphoria ±0.15, gaia 0.2 |
| Calm orbit | 0.3–1.0 | cosana 0.3–0.7, sacrinare 0.35–0.95, relic 0.5–1 |
| Standard | 1.0–2.5 | most "Spin" hubs (-1.5 is the most common value, used 33×) |
| Energetic | 3–7 | atonion, amalgam, noise, missing |
| Frantic | 9–17 | unbinilium ±10, galactic_rift 9, atonion -17 |
- Pair opposite signs (+ and −) on nested rings for a counter-rotation look.
- Apex blocks mix 3–6 different speeds.

## Lights
- Low tiers: one PointLight, br 2, range 8, Shadows off.
- Showcase: PointLight br 5–20, range 30–60, plus colored Spot/Surface lights.
- Extreme brightness tricks (glitch/cave): geode SpotLights br 200–5000 at range 2–10 for hot pinpoint glints; deformity SurfaceLight br 800, range 0.

## Highlights
- Used for outline glow: FillTransparency 0.9–1 with OutlineTransparency 0–0.8, DepthMode Occluded.
- Negative values are overdrive hacks (amalgam fill -10/-15, cosana fill -2, galactic_rift -1); use them sparingly.

## Trails
- Trails sit on orbiting attachments and draw swirl paths as the hub spins:
  - euphoria: life 8, width 0.74
  - galactic_rift: 11 pairs, FaceCamera false
  - atonion: ultra-short lives of 0.03–0.4 for electric flicker
