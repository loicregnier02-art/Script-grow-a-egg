---
title: Hand painting in Substance Painter
date: 2026-11-22
tags: [technique, substance-painter, texturing, anime-shading]
---

# Hand painting in Substance Painter

PyroDev's stylised anime texturing: base colour, a painted shadow colour, a soft gradient, black line art and optional highlights. Source: [Sasuke texturing, Part 3](../sources/2024-12-08-pyrodev-sasuke-texturing-p3.md) (13:24–1:04:30).

![Textured Sasuke](../assets/sasuke-texturing-p3/cover.jpg)

## Bake

Bake only **Position**; it drives the gradients. All other shading is painted by hand.

## Layer stack per part (shirt, pants, socks...)

Make a folder/mask per part, then inside it:

1. **Base fill:** fill layer, colour-picked from the reference. Add a fill with only roughness on and raise roughness.
2. **Shadow:** duplicate, darker colour, **black mask**, add a paint layer. Brush: Basic Hard. Turn on **Lazy Mouse**.
   - Block in by filling whole faces/UV islands first, then refine.
   - **Shift**-click to draw straight lines; **X** swaps paint/erase (or the eraser tool).
   - Use the eraser to sharpen corners.
3. **Gradient:** duplicate with a slightly darker colour, black mask, **Generator → 3D Linear**, flip so it's **dark at the bottom, light at the top**. Keep it subtle.
4. **Line art:** black paint layer.
   - Clothing outlines ~**0.1** brush size; fine details ~**0.04**; rope ~**1–1.5**.
   - Too thick looks cartoony, too thin disappears.
   - Leave small **gaps** in lines for a more stylised look.
   - Outline every separate shape so pieces don't blend together.
5. **Highlights** (optional): lighter colour, thin lines on edges like shoulders.

Check often in **Base Color** view, which is effectively the flat-shaded look.

## What to paint instead of model

Zipper line, sandal straps, wristband details, fold lines (start thick, taper), drop shadows between overlapping parts, small cuts on cloth edges.

## Folds and shadows

- Folds come from shadow, highlight and base colour placed the way real folds fall.
- Add folds where cloth bunches (armpits, pant legs).
- Drop shadows: where one part covers another (robe over pants, pants over socks, sock under sandal). Substance can't move or hide meshes, so paint these by hand.
- Optional: bake an **ambient occlusion / dirt** generator just to see where shadows would fall, then paint your own.

## Rope

1. Fill colour for the rope set, line art at ~0.2 in **Material** view so you can see creases. Because segments share UVs, one segment paints all.
2. Duplicate the line layer, add **Blur + Levels** for soft contact shadows at the ends and knots.
3. Paint round shadow shapes for volume; leave a lighter strip for a natural highlight.
4. Optional highlight: brighter duplicate, invert in Levels, Blur, blend **Soft Light**.
5. Draw shadows where strands cross; fill hidden insides via the UV view.

## Where to spend time

Tower-defense units are small on screen: focus on hair, chest and rope; skip sandal soles and insides. Playable characters seen up close need everything.

## Export

**File → Export Textures**, only the **Base Color** map. Blender viewport preview: raise roughness, Solid + Flat lighting, cavity off.

Related: [UV prep](uv-prep-for-hand-paint.md) · [Cloth folds](cloth-folds.md) · [Rope belt](rope-array-curve.md) · [Export to Roblox](roblox-export-import.md) · [Same layers drawn by script](r6-3d-cloth-pieces-blender-mcp.md)
