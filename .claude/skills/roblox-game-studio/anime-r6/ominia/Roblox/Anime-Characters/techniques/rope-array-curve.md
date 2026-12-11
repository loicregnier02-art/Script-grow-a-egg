---
title: Rope belt with Array + Curve
date: 2026-11-22
tags: [technique, blender, rope, modifiers, procedural]
---

# Rope belt with Array + Curve

Build a rope from one repeating segment instead of modelling it by hand. Every segment shares the same UVs, so you texture one and the whole rope gets it.

Sources: [Sasuke outfit, Part 1](../sources/2024-11-28-pyrodev-sasuke-outfit-p1.md) (26:18), texturing in [Part 3](../sources/2024-12-08-pyrodev-sasuke-texturing-p3.md) (51:43)

![Rope belt on the finished model](../assets/sasuke-outfit-p1/cover.jpg)

## Make one segment

1. **Shift+A → Cylinder** with **8** vertices (6 if you need it lighter).
2. Shade Smooth; delete the top and bottom caps; scale it down.
3. Loop cut in the middle and scale it up (the bulge of the twist).
4. Select each end ring and rotate about **20°**, opposite ways, for the twist.
5. No bevels or high-to-low bake needed for anime shading; for non-flat shading you would bevel and bake.

## Repeat along a curve

1. **Shift+A → Curve → Path**.
2. On the segment: **Ctrl+A** all transforms; rotate Y 90° so it faces along the path.
3. Add **Array** (adjust the relative offset), then **Curve** modifier targeting the path.
4. Tune the offset until the segment ends touch, so **Merge by Distance** joins them after you apply. Test-apply on a copy first.
5. Raise the Array count to fill the length.

## Shape it

- Edit the path in Edit Mode; **subdivide** it for more control points and wrap it round the waist.
- Get the shape right **before** duplicating; after that, changes are slow.
- **Duplicate** the curve + rope for the second wrap, the knot loops and the hanging strands (strands and loops can be the same object reused).
- Push curves into the mesh so they look tight; let strand ends fall out of the knot.
- Delete inner faces nobody sees; lower the count where you can.

## Before texturing

- Unwrap the single segment while the modifiers are still live: seam one edge, then Unwrap ([UV prep](uv-prep-for-hand-paint.md)).
- Pieces that need different textures: apply Array + Curve, **Merge by Distance**, unwrap separately.
- Identical ropes: delete the copies, texture one, duplicate it back afterwards.

## Before export

Apply the modifiers, delete the curve objects, **Merge by Distance**, and join ropes that share a texture ([Export](roblox-export-import.md)).

Related: [Low-poly method](outfit-lowpoly-mark-sharp.md) · [UV prep](uv-prep-for-hand-paint.md) · [Hand painting](substance-hand-painting.md)
