---
title: "Sasuke outfit, Part 1 (PyroDev)"
date: 2026-11-22
published: 2024-11-28
author: PyroDev
source: https://www.youtube.com/watch?v=eGcDXeACMls
length: 55 min
tags: [source, video, roblox, blender, r6, sasuke, clothing, folds, rope]
---

# Sasuke outfit, Part 1 (PyroDev)

**Video:** [Anime Character Modeling Tutorial Part 1 | Blender & Roblox](https://www.youtube.com/watch?v=eGcDXeACMls) by PyroDev, 55 min, 28 Nov 2024. Analysed from the full transcript and chapter list.

First of three parts (outfit → [hair](2024-11-29-pyrodev-sasuke-hair-p2.md) → [texturing and export](2024-12-08-pyrodev-sasuke-texturing-p3.md)). Sasuke's Shippuden outfit with the rope belt, built for tower-defense units. Uses the [low-poly Mark Sharp method](../techniques/outfit-lowpoly-mark-sharp.md).

![Finished Sasuke from the video thumbnail](../assets/sasuke-outfit-p1/cover.jpg)

## Chapters

| Time | Chapter | Frame |
|---|---|---|
| [0:00](https://www.youtube.com/watch?v=eGcDXeACMls&t=0s) | Introduction and project scope | ![](../assets/sasuke-outfit-p1/01-00m00s-introduction-and-project-scope.jpg) |
| [0:48](https://www.youtube.com/watch?v=eGcDXeACMls&t=48s) | Gathering references | ![](../assets/sasuke-outfit-p1/02-00m48s-gathering-character-references.jpg) |
| [1:44](https://www.youtube.com/watch?v=eGcDXeACMls&t=104s) | Shirt and torso | ![](../assets/sasuke-outfit-p1/03-01m44s-modeling-the-shirt-and-torso.jpg) |
| [9:19](https://www.youtube.com/watch?v=eGcDXeACMls&t=559s) | Zipper detail | ![](../assets/sasuke-outfit-p1/04-09m19s-creating-the-zipper-detail.jpg) |
| [10:58](https://www.youtube.com/watch?v=eGcDXeACMls&t=658s) | Pants and sandals | ![](../assets/sasuke-outfit-p1/05-10m58s-modeling-pants-and-sandals.jpg) |
| [18:17](https://www.youtube.com/watch?v=eGcDXeACMls&t=1097s) | Depth and folds | ![](../assets/sasuke-outfit-p1/06-18m17s-adding-depth-and-folds.jpg) |
| [26:18](https://www.youtube.com/watch?v=eGcDXeACMls&t=1578s) | Rope belt | ![](../assets/sasuke-outfit-p1/07-26m18s-modeling-the-rope-belt.jpg) |
| [32:47](https://www.youtube.com/watch?v=eGcDXeACMls&t=1967s) | Refining folds, conclusion | ![](../assets/sasuke-outfit-p1/08-32m47s-refining-folds-and-conclusion.jpg) |

Frames are YouTube's chapter stills, taken near the start of each chapter.

## Key points

- **References:** front, back and close-ups of folds; his set is on his Discord.
- **Base:** Blender 4.2, his open-source R6 rig (clean mesh, no odd shading). One arm and one leg with a Mirror modifier. The R6 body stays inside, so clothes can't be thinner than the limbs.
- **Shirt/sleeves:** Alt+Z X-ray, select the loop, V to rip, drag up, scale out. Wristband: loop cut, Alt-select ring, Ctrl+A, Alt+E along normals. Collar: half the torso, Mirror with merge + clipping, knife tool around the head. No Subdivision for optimisation.
- **Zipper pull:** plane, Ctrl+Shift+B vertex bevel, I inset, delete face, Solidify, tilt out. Tower-defense games now want real depth; painted folds alone look flat.
- **Pants/sandals:** V rip + scale, F3 Bridge Edge Loops; sandals from loop cuts, Ctrl+B, extruded toe, Alt+E sole; straps textured; hidden inner faces deleted.
- **Folds:** loop cuts, GG, Merge by Distance, Mark Sharp, scale loops in and out so cloth overlaps; downward slope; asymmetric. See [cloth folds](../techniques/cloth-folds.md).
- **Mirrored sleeve texture:** delete one side + Mirror so painting one sleeve paints both (only for symmetrical designs).
- **Sash:** cube, Ctrl+1 Subdivision, Ctrl+B, Shift+E creases, V to split overlapping flaps.
- **Rope belt:** 8-sided cylinder segment → Array → Curve along a Path; shared UVs. See [rope belt](../techniques/rope-array-curve.md).
- He spent about 45 min on the modelling and calls the rope the unusually long part; most outfits don't need it.

Related: [Low-poly method](../techniques/outfit-lowpoly-mark-sharp.md) · [Cloth folds](../techniques/cloth-folds.md) · [Rope belt](../techniques/rope-array-curve.md) · [Itachi clothing](2024-04-19-pyrodev-itachi-clothing-p1.md)
