---
title: Cloth folds
date: 2026-11-22
tags: [technique, blender, clothing, folds]
---

# Cloth folds

Modelled folds that give flat-shaded anime clothes real depth. Used on Sasuke's pants, sleeves and sash. Painted fold lines go on top later ([hand painting](substance-hand-painting.md)).

Sources: [Sasuke outfit, Part 1](../sources/2024-11-28-pyrodev-sasuke-outfit-p1.md) (18:17 and 32:47), [Itachi clothing, Part 1](../sources/2024-04-19-pyrodev-itachi-clothing-p1.md)

![Chapter frame: adding depth and folds](../assets/sasuke-outfit-p1/06-18m17s-adding-depth-and-folds.jpg)

## Overlapping fold (the core move)

1. Add loop cuts where the fold goes.
2. Select an edge loop, **GG** to edge-slide it close to the next one; **Merge by Distance** (M) where vertices meet.
3. **Mark Sharp** the fold edges (bottom loop of the upper layer).
4. **S** to scale the upper loop out and the lower loop in, so one layer of cloth sits over the next.
5. Do the same on the back.

## Making it read well

- Angle folds **downward**; cloth hangs.
- Make them **asymmetric**: move one side higher than the other.
- Scale pants/sleeves on **X** so they look puffy from the side and not flat.
- On sleeves: select one side and move on X, the other on Y, so the top layer goes over; more slant on the outside than the inside.
- On the sash: **Ctrl+B** one bevel, add an edge, **Shift+E** crease 1, Mark Sharp, scale up and lift the loop.
- Don't overdo the scale; a few bumps are enough for tower-defense units.

## Alternative: Shift+E crease folds

With Subdivision Surface on, **Shift+E** at 1 on an edge gives a crisp fold line, and lower values give softer bends. PyroDev mentions planning a separate video on fold styles.

Related: [Low-poly method](outfit-lowpoly-mark-sharp.md) · [Cube-wrap method](outfit-cube-wrap-subd.md) · [Hand painting](substance-hand-painting.md)
