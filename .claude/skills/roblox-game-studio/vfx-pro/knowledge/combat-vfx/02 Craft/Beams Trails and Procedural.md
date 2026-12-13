---
tags: [craft, beams]
---
# Beams, Trails and Procedural Tricks

← [[00 START HERE]]

## Beam rules
- **ZOffset on beams shifts the beam toward the camera.** Different ZOffsets on stacked beams make them visibly drift apart in perspective. Keep stacked beam layers at ZOffset 0 / 0.01 / 0.02.
- Ring from beams: 4 attachments on a circle with **tangent-aligned axes** (`CFrame.fromMatrix(pos, tangent, up)`), each beam `CurveSize0 = CurveSize1 = 0.552·r` → a smooth circle. A negative TextureSpeed spins it. The ring texture is `17572157737`.
- A semicircle in one beam: endpoints at ±r with axes ±Y and CurveSize `4/3·r`.
- Beams have no fade by default. Either animate Width0/Width1 with TweenService (grow in, hold, shrink out) or rebuild the Transparency NumberSequence every frame.
- 100+ pack slash fans: the same curved beam twice, LE 0 at width W and LE 1 at width 2W, Brightness 15, TextureMode Stretch, length .25, Speed .5, from the hand to 11–17 studs forward, lit for 0.15–0.2 s.

## Smooth crescent sweep (technique)
- **One** bezier beam per layer.
- Rebuild its Transparency each Heartbeat from a moving window: `opacity = headMask · tailMask`, where `headMask = clamp((head + .05 − u)/.1)` and `tailMask = clamp((u − tail)/.35)`. Use 18 samples.
- Timing: the head eases out over 0.13 s; the tail dissolves over 0.4 s while the radius grows ×1.12 and the width shrinks ×0.6.
- Good crescent textures: `12557408701` (solid crescent with glow), `6091329339` (fine streak lines).
- Fire a dense particle burst where the head passes mid-arc. A blade alone looks too plain.

## Trails
- Pair them: a white LE 0 trail plus a coloured LE 1 trail (Brightness 5–100). FaceCamera on; Lifetime 0.1–0.5; WidthScale tapers `(0:1 .43:.84 .77:.73 1:.54)`.
- Width comes from the attachment spacing.
- **Trail UV (measured 2026-12-01):** the texture's X runs across the width (U=0 at Attachment0) and its Y along the length, with the image top at the newest point. Turn a horizontally painted streak 90 degrees clockwise, head at the top. A Beam runs X along its length (Attachment0 → Attachment1), so beams need a separate horizontal copy.
- **A fast object at a low frame rate turns its trail into giant fans (measured 2026-12-05, Bat For Animals).**
  - A Trail adds one point per rendered frame. At 15–30 fps a ball moving 150 studs/s leaves points 5–11 studs apart.
  - Where its path bends hard (a landing), the camera-facing ribbon swung far past its own points. The result was white
    fans across a quarter of the screen, and `MaxLength` didn't stop it.
  - If the path is known (a simulated shot), draw the streak yourself: a chain of straight FaceCamera beams
    (`Segments = 1`) between attachments on one anchored holder part. Put the points on the path every 1/30 s, and give
    each beam its slice of the width, fade and colour.
  - Code: `Snipe Game/src/StarterPlayerScripts/Batter/Fx.luau`, `Fx.streak` / `Fx.streakDraw`.
  - Test low frame rates in an unfocused Studio window, which draws about 15 fps.
- **TextureLength:** in Stretch mode it is the number of repeats (a leftover 5 gave 5 repeats); in Wrap mode it is studs per repeat.
- **Daylight:** LE 1 ribbons over a bright sky wash to pale pink/white. Coloured ribbons: LE 0.2-0.45 with Brightness 1.6-3; keep LE 1 for thin white-hot cores, halos, sparkles and rings.
- Full set, values and the check method: Ball trails (a football game launch set).

## Procedural lightning bolt
- Zigzag points from top to bottom: lerp, plus an offset perpendicular to the path scaled by `sin(πt) · amplitude`. Use 22 points and amplitude 4.5.
- Add 2–3 branches from random mid points.
- For each segment use two beams: a white core (width .28, LE 1, Br 10) and a glow beam (width 3.2, texture `1075864321` Stretch, which makes the joints blend smoothly).
- Re-jitter the points 3× at 0.05 s intervals, then fade the transparency over 0.22 s.
- Pair it with the textured column beams `5511893461` (FaceCamera, W .8 → 5, TextureSpeed −1).

## Chromatic (RGB-split) bolts
Draw the same jagged path three times with a small world offset (±0.18) in `ff2b4a` / `3cff6a` / `3a6bff`. Width .3, LE 1, Brightness ~1 (higher clips to white). Flicker 8 × 0.05 s.

## Thread strands
A small part with two attachments (±0.18) carrying two Trails (wisp `74505180922435` + streak `6091329339`, Lifetime .7–.95). Move it along a random cubic bezier with high control points (eased) on Heartbeat. A sparkle emitter sits on the head.
