---
title: "Sasuke texturing and export, Part 3 (PyroDev)"
date: 2026-11-22
published: 2024-12-08
author: PyroDev
source: https://www.youtube.com/watch?v=gOvm7XuI9Qo
length: 1 h 33 min
tags: [source, video, roblox, blender, substance-painter, r6, sasuke, texturing, uv, export]
---

# Sasuke texturing and export, Part 3 (PyroDev)

**Video:** [Handpainting Anime Character Texture Tutorial | Roblox, Blender, & Substance Painter](https://www.youtube.com/watch?v=gOvm7XuI9Qo) by PyroDev, 1 h 33 min, 8 Dec 2024. Analysed from the full transcript and chapter list.

Final part: UVs in Blender, hand-painted texture in Substance Painter, export to Roblox. Distilled into [UV prep](../techniques/uv-prep-for-hand-paint.md), [Substance hand painting](../techniques/substance-hand-painting.md) and [Export to Roblox](../techniques/roblox-export-import.md).

![Finished, textured Sasuke front and back](../assets/sasuke-texturing-p3/cover.jpg)

## Chapters

| Time | Chapter | Frame |
|---|---|---|
| [0:00](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=0s) | UV mapping and preparation | ![](../assets/sasuke-texturing-p3/01-00m00s-uv-mapping-and-preparation.jpg) |
| [13:24](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=804s) | Initial texturing steps | ![](../assets/sasuke-texturing-p3/02-13m24s-initial-texturing-steps.jpg) |
| [20:00](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=1200s) | Clothing details | ![](../assets/sasuke-texturing-p3/03-20m00s-clothing-details.jpg) |
| [26:59](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=1619s) | Sleeve and accessory | ![](../assets/sasuke-texturing-p3/04-26m59s-sleeve-and-accessory-design.jpg) |
| [29:56](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=1796s) | Armband | ![](../assets/sasuke-texturing-p3/05-29m56s-armband-texturing.jpg) |
| [33:50](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=2030s) | Pants and folds | ![](../assets/sasuke-texturing-p3/06-33m50s-pants-and-fold-detailing.jpg) |
| [39:56](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=2396s) | Footwear and socks | ![](../assets/sasuke-texturing-p3/07-39m56s-footwear-and-socks.jpg) |
| [43:48](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=2628s) | Finalizing base clothing | ![](../assets/sasuke-texturing-p3/08-43m48s-finalizing-base-clothing.jpg) |
| [51:43](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=3103s) | Rope texturing | ![](../assets/sasuke-texturing-p3/09-51m43s-rope-texturing.jpg) |
| [56:41](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=3401s) | Detailed rope shading | ![](../assets/sasuke-texturing-p3/10-56m41s-detailed-rope-shading.jpg) |
| [1:04:30](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=3870s) | Final polish and export | ![](../assets/sasuke-texturing-p3/11-64m30s-final-polish-and-export.jpg) |
| [1:23:51](https://www.youtube.com/watch?v=gOvm7XuI9Qo&t=5031s) | Blender setup and Roblox | ![](../assets/sasuke-texturing-p3/12-83m51s-blender-setup-and-roblox.jpg) |

Frames are YouTube's chapter stills, taken near the start of each chapter.

## Key points

- **Two texture sets:** Main (shirt, pants, sleeves, arms, sandals, zipper) and Secondary (rope). Copy Material to Selected to assign.
- **UVs:** apply the sash's Subdivision and dissolve extra edges; seams + Unwrap; Select Overlap; big islands for detail areas; Pack Islands (his Pack Master is a paid add-on). Rope: unwrap one segment before applying Array/Curve; delete duplicate ropes and re-duplicate after texturing.
- **Substance:** bake only Position. Per part: base fill → shadow (black mask, hard brush, Lazy Mouse, fill faces then refine, Shift for lines, X to swap) → 3D Linear gradient (dark bottom) → black line art (~0.1 clothes, 1–1.5 rope, with gaps) → optional highlights. Rope shadows: line layer duplicate + Blur + Levels. Painted details: zipper line, straps, fold lines, drop shadows, sash cuts.
- **Back in Blender:** export only Base Color; Solid + Flat lighting + cavity off to preview; R6 torso/head UVs placed on skin colour; apply mirror, delete curves, Merge by Distance; join by texture; split by limb (L, P → Selection); FBX Selected + Mesh, **scale 0.01**.
- **Roblox:** 3D Importer; DoubleSided + Material **Fabric** to kill the shine (or a white roughness PNG in SurfaceAppearance); hair Neon black.
- **Takeaway:** balance 2D and 3D detail; the process is the same for every character.

Related: [UV prep](../techniques/uv-prep-for-hand-paint.md) · [Substance hand painting](../techniques/substance-hand-painting.md) · [Export to Roblox](../techniques/roblox-export-import.md) · [Sasuke hair](2024-11-29-pyrodev-sasuke-hair-p2.md)
