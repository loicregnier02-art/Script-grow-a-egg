---
title: Outfit method comparison
date: 2026-11-22
tags: [reference, blender, clothing, comparison]
---

# Outfit method comparison

PyroDev's two ways to model clothes over an R6 body.

| | Cube-wrap Subdivision (Itachi, Apr 2024) | Low-poly Mark Sharp (Sasuke, Nov 2024) |
|---|---|---|
| Starting shape | Bevelled cube scaled around each R6 part | Ripping (V) and extruding the R6 mesh |
| Smoothing | Ctrl+1 Subdivision Surface, level 1 | None |
| Hard edges | Shift+E edge crease (0.6, 1.0 for hard) | Mark Sharp |
| Look | Softer, rounder | Crisper, can be more detailed with modelled folds |
| Polygons | More | Fewer |
| Speed | Fast block-out | Slower, more manual |
| Best for | Robes, coats, cloaks; when poly count matters less | Tower-defense units; anything optimised |
| Watch out | Mirror must sit above Subdivision | Clothes can't be thinner than the R6 limbs |

| Itachi (cube-wrap) | Sasuke (low-poly) |
|---|---|
| ![](../assets/itachi-clothing-p1/cover.jpg) | ![](../assets/sasuke-outfit-p1/cover.jpg) |

**Mixing them:** block out with cube-wrap, then apply the Subdivision and dissolve extra edges. PyroDev does this for the Sasuke sash.

Related: [Cube-wrap method](../techniques/outfit-cube-wrap-subd.md) · [Low-poly method](../techniques/outfit-lowpoly-mark-sharp.md)
