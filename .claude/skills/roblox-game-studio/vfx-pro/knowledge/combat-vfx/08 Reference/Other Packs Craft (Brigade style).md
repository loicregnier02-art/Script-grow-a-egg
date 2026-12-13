---
tags: [combat-vfx, craft]
updated: 2026-11-25
---
# Combat VFX Craft: what makes the pro packs look pro

These are signature techniques measured across about 23,800 emitters. Every claim comes with a real example from the packs. ← [[00 START HERE]]

## 1. Tri-colour stack (the Anime Brigade signature)
Every element is emitted **three times** with identical settings and only colour, LE and Brightness changed:

| Copy | Colour | LightEmission | Brightness | Job |
|---|---|---|---|---|
| dark | near black (`000000` / `19262a`) | 0 | 0–3 | contrast and outline, readable on bright maps |
| mid | deep tint (`193955`, `218cff`) | 0 or −2 | 2–5 | body colour |
| hot | bright tint (`5ef7ff`, `4aa8ff`) | 1, **or −10 with Br 25** | 5–30 | glow |

Getsuga Tenshou Burst (brigade) does this for every layer: FrontLines, Spikes, SparksLinger, Stars, Flow and impact3, all ×3 in `19262a / 218cff / 5ef7ff`. Kick Impact (Cursed Strike) uses `000000 / 193955 / 4aa8ff`.
→ This is why their VFX read on **any** background, the same idea as my alpha body + additive glow rule in [[Colour Light and Fire]].

## 2. Negative LightEmission plus high Brightness = dense neon
Of the emitters with LE < 0, the most common Brightness values are 15, 20 and 25 (combat1) and 15, 25 and 30 (brigade). Examples: `LE=-10 Br=25`, `LE=-19 Br=15`, `LE=-2 Br=25`.
The result is a saturated colour that does not wash out to white like additive LE=1 does. Use it for the "hot" copy when the colour must stay coloured. Smoke also uses it: big dust at `LE=-2 Br=2–4 LI=0.2`.

## 3. LightInfluence 0 almost always
87% of emitters run at LI=0, so the effect looks the same in day, night and fog. The exceptions are a few world-lit dust and debris layers (LI 0.2–0.6).

## 4. Ease-out size curve with an envelope
Nearly every growing layer uses the same 6-key curve: **0 → 0.5 → 0.78 → 0.92 → 0.98 → 1 × max** at times 0, .2, .4, .6, .8, 1. It has an envelope of about 30–50% of the max on every key for variety.
`Sz=(0:0~7.9 0.2:13.1~7.9 0.4:21.4~7.9 0.6:24.8~7.9 0.8:26.1~7.9 1:26.4~7.9)` (BigWindSlash).
Shrinking layers (lines, sparks) **peak early at t≈0.18–0.3**, then fall to 0: `(0:0 0.2:2.45 0.4:1.73 0.6:0.71 0.8:0.17 1:0)`.

## 5. Orientation by role
| Role | Orientation | Why |
|---|---|---|
| rings, shockwaves, wind slashes, impact discs | **VelocityPerpendicular**, Speed ≈0.01, EmissionDirection points along the hit axis | a flat disc facing the hit direction |
| spikes, lines, streaks, specs-as-needles | **VelocityParallel**, Speed 40–170, Drag 4–12 | stretched along travel |
| flashes, glows, sparks, stars, smoke | FacingCamera | round/billboard |

Spikes also use **Rotation −90** (the texture is drawn vertically) and a **Squash curve growing 0→1 or −0.9→1.8**, which makes them thin at birth and long at death. Lines use squash `(0:-0.71 0.22:-0.3 0.42:0.04 1:0)`.

## 6. Flipbooks: 4x4 OneShot, the framerate is irrelevant
About 43% of emitters are flipbooks. **OneShot plays the sheet across the particle's lifetime**, which is why most have `FlipbookFramerate=1`. Change **Lifetime** to change playback speed, and use **TimeScale 0.3–0.85** for slow-mo smoke and rings (combat1 does this a lot). 8x8 sheets are used for fluid shockwaves and big hit frames.

## 7. Drag does the "explode then hang" feel
Bursts launch fast (Speed 40–170) and **Drag 4–8** stops them, so you get a punchy pop and then lingering. Sparks: `Spd=24–73 Drag=5 L=0.6–2 RotSpd ±200`. Debris adds gravity `Acc=0,-6.6,0`.

## 8. Flash = huge, 2–5 frames, squashed
`Flash [9710916533] L=0.08 Sz≈32 T=0 LE=1 Br=30 Or=VelPar Sq=(0:-2.33 1:3) Z=1–9`. Pair it with a core light such as `ParticleLight [1075864321] L=0.4 Sz 0→22 ease-out T=(0:.6 .2:.63 .4:.88 1:1) LE=1 Br=5 VelPerp`.

## 9. Transparency shapes
- Spikes, lines, sparks, specs: **T=0** the whole life. They vanish by size→0, not by fading.
- Rings and impacts: `T=(0:1 0.5:0 1:1)` fade in then out, or `T=(0:.5 .2:.52 .4:.63 .6:.85 .8:.97 1:1)` ease-in fade.
- Big smoke: `T=(0:1 0.06:0.5 0.23:0.55 1:1)`, a quick fade-in that holds semi-transparent.

## 10. Beams in combat (combat1)
- **Doubled slash fan**: each curved beam exists twice, with `LE=0 W 1→20` (alpha body) and `LE=1 W 1→40` (glow). Br 15, TextureMode Stretch, TextureLength .25, TextureSpeed .5, CurveSize0=5. It runs from the hand to 11–17 studs forward in a fan of 8 directions and is toggled on for 0.15–0.2 s.
- **Spinning ring**: 4 beams between attachments at radius r, each `CurveSize = ±r` (quarter circles), W 6.4, **TextureSpeed −6**, T `(0:1 .06:.38 .17:0 .76:0 .9:.69 1:1)`. This is the [[Beams Trails and Procedural]] 4-tangent-beam ring.
- **Slash streak**: `W 0→1.9 Curve 1.92/-0.64`, a static texture over a stretch twin, T window `(0:1 .45:.25 1:1)` so both ends fade.

## 11. Trails
FaceCamera, Lifetime 0.1–0.5, WidthScale taper `(0:0 .12:.12 .35:.28 .75:.12 1:0)`. They come as a **pair**: a white LE0 trail (Br 0) plus a coloured LE1 trail with Br 5–100. A third trail with Lifetime .04–.06 gives a hard core line.

## 12. Choreography (scripts)
- **Impact frame**: a `ColorCorrectionEffect` tweened in 0.05 s to Saturation −1, Brightness −1, Contrast 6, then reverted at 0.075 s. Brigade also does a sequenced Highlight/CC flash with 0.07 s per frame, which can be turned off in settings.
- **Camera shake** (CameraShaker module): `StartShake(1, 2, 0.1, Vector3(1.5,.25,.5))` while charging, then a stronger shake on release.
- **Charge**: multiply every emitter's Size sequence by a ramping scale while `Enabled=true`. On release, multiply ground wind ×3 and switch from the charge set to the blast set.
- **Ground**: raycast down and set the dust/smoke colour to the floor's colour (Brigade `SetSmokeColor`).
- **Scaling**: one `scale` multiplies Size, Speed and Acceleration of every emitter **and** the attachment positions and part size.
- **Cleanup**: Debris after `max(Lifetime.Max + EmitDelay/TimeScale)`, and lights fade out by tween.

## 13. Layer stack of a top-tier hit (Getsuga Burst, 41 emitters, all delay 0)
1. ParticleLight core ×1, plus a VelPar stretched core
2. Energy disc ×3 (VelPerp, 0→25, L .4–.8)
3. Flow / impact3 flipbook rings ×3 (VelPerp, 4x4 oneshot)
4. BigWindSlash / WindSlashes (VelPerp, L 1–3, T .7→1 faint)
5. Spikes + FrontSpikes ×3 (VelPar, spd 40–120, squash grow)
6. Lines / FrontLines / SlashLines ×3 (VelPar, spd 40–120)
7. SparksLinger ×3 (spd 10–100, drag 4–5, L .6–2)
8. Stars ×3 (spd 30–100, L .4–3)

Front* variants use `Spread 60` + Dir Front (directional). Plain variants use `Spread 20,360` (all-around).
