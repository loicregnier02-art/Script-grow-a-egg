---
title: "Outfit: cube-wrap Subdivision method"
date: 2026-11-22
tags: [technique, blender, r6, clothing, subdivision]
---

# Outfit: cube-wrap Subdivision method

PyroDev's older method (Itachi, Apr 2024). Each piece of clothing starts as a bevelled cube wrapped around an R6 part, smoothed with **Subdivision Surface** and held with **edge creases**. Faster to block out, softer and rounder results, more polygons.

Source: [Itachi clothing, Part 1](../sources/2024-04-19-pyrodev-itachi-clothing-p1.md)

![Finished Itachi outfit](../assets/itachi-clothing-p1/cover.jpg)

## The cube-wrap (repeat for every part)

1. Select the R6 part: **Origin to Geometry**, then **Shift+S → Cursor to Selected**.
2. **Shift+A** add a cube; scale it to just fit the part (scale Z separately).
3. **Ctrl+A** apply scale, so the bevel is even.
4. **Ctrl+B** one-segment bevel.
5. **Ctrl+1** Subdivision Surface, level 1.
6. Select all, **Shift+E** edge crease about **0.6** (1.0 for hard edges).
7. **S** to scale up until it sits just outside the R6 part.
8. Shade Smooth + Auto Smooth.
9. Delete hidden faces (the sleeve bottom, the robe bottom).

## Sleeves

- Loop cuts, scale the end outward so the sleeve is wider than the arm.
- Cuff: **E** then scale inward, **Shift+E** crease at maximum.
- A loop cut down the centre makes it rounder.

## Robe / coat

1. Cube around the torso, bottom face deleted, same bevel/Subdivision/crease steps.
2. Loop cut down the centre, add **Mirror**. **Keep Mirror above Subdivision Surface** in the stack, or the halves pinch at the centre.
3. Extrude down for the length, leaving room for the shoes; extra loop cuts, scale X for room.
4. Round it with **GG** edge slide.
5. Lapel edge: crease 1 + Mark Sharp. Trim lines: **knife tool** + **J** to join vertices so the trim follows the collar.
6. Collar: delete faces, extrude up to about nose height.
7. **Apply the mirror early** if the opening is off-centre, then make the sides different.
8. Lapel thickness: **V** to split, **Ctrl+Numpad+** to grow the selection, move out, delete faces behind, **F** to fill.
9. Scale the centre loops on X so the coat looks puffy, not flat.

## Inner layer

A **plane** inside the coat with about 5 loop cuts, bent into shape with **proportional editing**. Patterns are textured, not modelled.

## Legs and feet

- Same cube-wrap on the leg; a loop separates pants from socks.
- **Alt+E** gives the pants hem thickness.
- Sandals: a slight extrusion and creased edges; keep them flat (toes look odd on R6).
- Legs are separate meshes, so Mirror order doesn't matter there.

## Notes

- The mesh looks bad until it's textured and flat-shaded.
- You can mix methods: block out with cube-wrap, then apply Subdivision and dissolve extra edges (PyroDev does this for the Sasuke sash).

Related: [Low-poly method](outfit-lowpoly-mark-sharp.md) · [Cloth folds](cloth-folds.md) · [Method comparison](../reference/method-comparison.md) · [Chefo 3D loose-cloth variant](../sources/2026-07-31-chefo3d-luffy-clothing-p1.md)
