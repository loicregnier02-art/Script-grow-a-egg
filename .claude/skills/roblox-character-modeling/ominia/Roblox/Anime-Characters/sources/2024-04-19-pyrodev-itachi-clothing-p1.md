---
title: "Itachi clothing, Part 1 (PyroDev)"
date: 2026-11-22
published: 2024-04-19
author: PyroDev
source: https://www.youtube.com/watch?v=cQlQL9mAWP0
length: 29 min
tags: [source, video, roblox, blender, r6, itachi, clothing]
---

# Itachi clothing, Part 1 (PyroDev)

**Video:** [How to Make Roblox Anime Clothing in Blender | Part 1](https://www.youtube.com/watch?v=cQlQL9mAWP0) by PyroDev, 29 min, 19 Apr 2024. Analysed from the full transcript and chapter list.

Models Itachi's outfit (robe, inner shirt, sleeves, pants, socks, sandals) for R6. Texturing is in a Part 2 not yet in the vault. This is the older of PyroDev's two methods: [cube-wrap Subdivision](../techniques/outfit-cube-wrap-subd.md).

![Finished Itachi outfit from the video thumbnail](../assets/itachi-clothing-p1/cover.jpg)

## Chapters

| Time | Chapter | Frame |
|---|---|---|
| [0:00](https://www.youtube.com/watch?v=cQlQL9mAWP0&t=0s) | Intro | ![](../assets/itachi-clothing-p1/01-00m00s-intro.jpg) |
| [0:29](https://www.youtube.com/watch?v=cQlQL9mAWP0&t=29s) | Getting started | ![](../assets/itachi-clothing-p1/02-00m29s-getting-started.jpg) |
| [1:15](https://www.youtube.com/watch?v=cQlQL9mAWP0&t=75s) | References | ![](../assets/itachi-clothing-p1/03-01m15s-references.jpg) |
| [2:28](https://www.youtube.com/watch?v=cQlQL9mAWP0&t=148s) | Blender | ![](../assets/itachi-clothing-p1/04-02m28s-blender.jpg) |
| [3:00](https://www.youtube.com/watch?v=cQlQL9mAWP0&t=180s) | Geometry (sleeves, robe) | ![](../assets/itachi-clothing-p1/05-03m00s-geometry.jpg) |
| [15:08](https://www.youtube.com/watch?v=cQlQL9mAWP0&t=908s) | Inner shirt | ![](../assets/itachi-clothing-p1/06-15m08s-shirt.jpg) |
| [20:29](https://www.youtube.com/watch?v=cQlQL9mAWP0&t=1229s) | Fixing | ![](../assets/itachi-clothing-p1/07-20m29s-fixing.jpg) |
| [22:36](https://www.youtube.com/watch?v=cQlQL9mAWP0&t=1356s) | Detailing (pants, socks, sandals) | ![](../assets/itachi-clothing-p1/08-22m36s-detailing.jpg) |

Frames are YouTube's chapter stills, taken near the start of each chapter.

## Key points

- **References:** collect several angles. People commissioning anime outfits expect accuracy; missing details mean a redo. He prefers the reference with smoother cloth over the sharp-angled anime one. Collar kept open because Roblox characters have no neck.
- **Setup:** R6 rig imported from Roblox, parts separated, mirrored across the head.
- **Cube-wrap per part:** Origin to Geometry, Shift+S Cursor to Selected, add cube, scale to fit, Ctrl+A, Ctrl+B bevel, Ctrl+1 Subdivision level 1, Shift+E crease ~0.6, scale out past the R6 part, Shade Smooth + Auto Smooth, delete hidden faces. Details: [cube-wrap method](../techniques/outfit-cube-wrap-subd.md).
- **Sleeves** wider than the arm via scaled loop cuts; cuff = E + scale inward, crease max.
- **Robe:** Mirror modifier **above** Subdivision Surface (otherwise the halves pinch). Extrude down for length, GG to round it, crease 1 + Mark Sharp for the lapel edge, knife + J for the red trim line along the collar. Apply the mirror early because the opening is off-centre; left lapel folds out, right stays straight. Lapel thickness: V to split, Ctrl+Numpad+ to grow, move out, delete faces behind, fill with F. A sharp 90° lapel edge is what makes it read as Itachi.
- **Inner shirt** is just a plane with ~5 loop cuts bent with proportional editing; the mesh pattern is textured.
- **Pants/socks/sandals:** same cube-wrap, loop to split pants from socks, Alt+E for hem thickness, small extrusion for sandals, kept flat (toes look odd on R6). No Mirror-above-Subdivision here because the legs are separate meshes.
- **Tips:** the base mesh looks bad until it's textured and flat-shaded; texture details rather than model them; save constantly (Blender crashed and he lost the pants); aim for the look, not his exact vertex moves.

Related: [Cube-wrap method](../techniques/outfit-cube-wrap-subd.md) · [Method comparison](../reference/method-comparison.md) · [Sasuke outfit](2024-11-28-pyrodev-sasuke-outfit-p1.md)
