---
title: "Luffy clothing, Part 1 (Chefo 3D)"
date: 2026-11-22
published: 2026-07-31
author: Chefo 3D
source: https://www.youtube.com/watch?v=WnyVAbAkmqk
length: 34 min
tags: [source, video, roblox, blender, substance-painter, r6, luffy, clothing, subdivision]
---

# Luffy clothing, Part 1 (Chefo 3D)

**Video:** [How To 3D model Any Roblox Character (Monkey D. Luffy) - Part1](https://www.youtube.com/watch?v=WnyVAbAkmqk) by Chefo 3D, 34 min, 31 Jul 2026. The video has no captions or narration (music only), so this was analysed from the chapter list and frames sampled across every chapter. Exact operations between frames are inferred and marked as such.

Models Luffy's clothes as real 3D cloth over a plain R6 body in Blender, then textures them in Substance Painter. Part 2 (hair) was announced for the following week. The author says the R6 base is a free model from asset stores such as CGTrader.

![Finished untextured outfit on the R6 base, with the UV editor open](../assets/chefo-luffy-clothing-p1/cover.jpg)

## Chapters

| Time | Chapter | Frame |
|---|---|---|
| [0:00](https://www.youtube.com/watch?v=WnyVAbAkmqk&t=0s) | Introduction | |
| [1:05](https://www.youtube.com/watch?v=WnyVAbAkmqk&t=65s) | Jacket | ![](../assets/chefo-luffy-clothing-p1/01-01m50s-jacket-cube-mirror.jpg) ![](../assets/chefo-luffy-clothing-p1/02-03m40s-jacket-blockout.jpg) ![](../assets/chefo-luffy-clothing-p1/03-04m30s-jacket-loop-cuts.jpg) |
| [5:10](https://www.youtube.com/watch?v=WnyVAbAkmqk&t=310s) | Buttons | ![](../assets/chefo-luffy-clothing-p1/04-05m40s-buttons-cylinders.jpg) |
| [6:10](https://www.youtube.com/watch?v=WnyVAbAkmqk&t=370s) | Sleeves | ![](../assets/chefo-luffy-clothing-p1/05-06m40s-sleeve-box.jpg) ![](../assets/chefo-luffy-clothing-p1/06-10m20s-cuff-fold.jpg) |
| [11:25](https://www.youtube.com/watch?v=WnyVAbAkmqk&t=685s) | Pants | ![](../assets/chefo-luffy-clothing-p1/07-13m20s-pants-mirror.jpg) |
| [16:05](https://www.youtube.com/watch?v=WnyVAbAkmqk&t=965s) | UV | ![](../assets/chefo-luffy-clothing-p1/08-15m50s-full-outfit-uv.jpg) ![](../assets/chefo-luffy-clothing-p1/09-17m40s-outfit-on-r6.jpg) |
| [18:35](https://www.youtube.com/watch?v=WnyVAbAkmqk&t=1115s) | Texturing | ![](../assets/chefo-luffy-clothing-p1/10-33m50s-substance-texturing.jpg) |

Frames were sampled from the video at the times in their file names.

## What the frames show

- **Base:** a plain R6 body with differently coloured parts (pink torso, purple legs), so you can see which part each piece covers.
- **Jacket (open vest):** starts as a cube cut in half with a **Mirror** modifier (Clipping on), its two halves coloured to tell them apart. It's blocked out around the torso, then given many loop cuts and shaped into cloth that sits loose and hangs off the body. The front is open with V-shaped lapels; the hem is wavy, uneven and hangs below the torso. A **Subdivision Surface** modifier sits after Mirror in the stack (seen at 15:00).
- **Buttons:** cylinders, placed down the front edge.
- **Sleeves:** a box around the upper arm, flared at the bottom into a wide, short sleeve, with an edge loop slid to form a fold, plus a separate folded cuff band.
- **Pants:** boxes per leg (Mirror again), loose, with a rolled cuff at the bottom and folds; a sash hangs from the waist.
- **Result:** every piece is a separate object, untextured, clearly bigger than the R6 body, with soft subdivided folds. Unwrapped in the UV Editing workspace (16:05), then exported.
- **Texturing (18:35 on):** Substance Painter, hand-painted: flat base colours, painted shading and line work, buttons as painted gold gems with highlights.

Inferred, not shown step by step: the exact extrude and loop-cut sequence, and the seam placement.

## Compared with PyroDev's methods

Closest to PyroDev's [cube-wrap Subdivision method](../techniques/outfit-cube-wrap-subd.md): bevelled cubes, Mirror, then Subdivision. The difference is in the result: Chefo lets the cloth hang well away from the body (open jacket, flared sleeves, draped hem) instead of wrapping it tightly.

Related: [3D cloth on the R6 (Blender MCP build)](../techniques/r6-3d-cloth-pieces-blender-mcp.md) · [Cube-wrap method](../techniques/outfit-cube-wrap-subd.md) · [Cloth folds](../techniques/cloth-folds.md) · [Hand painting](../techniques/substance-hand-painting.md)
