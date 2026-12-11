---
title: "Outfit: low-poly Mark Sharp method"
date: 2026-11-22
tags: [technique, blender, r6, clothing, low-poly]
---

# Outfit: low-poly Mark Sharp method

PyroDev's newer method (Sasuke, Nov 2024). Clothes are made by ripping and extruding parts of the R6 mesh, with no Subdivision Surface. Sharp edges come from **Mark Sharp** on a smooth-shaded mesh. Light and clean; the right choice for tower-defense units.

Source: [Sasuke outfit, Part 1](../sources/2024-11-28-pyrodev-sasuke-outfit-p1.md)

![Shirt and sleeves blocked out on the R6 body](../assets/sasuke-outfit-p1/07-26m18s-modeling-the-rope-belt.jpg)

## Setup

1. Blender 4.2 with a clean R6 rig (PyroDev's open-source one is on his Discord). The R6 body stays inside the clothes, so nothing can be thinner than the R6 limbs.
2. Keep one arm and one leg; add a **Mirror** modifier for the other side (merge off on the legs while working).
3. Shade Smooth everything; shape hard edges with **Mark Sharp**.

## Sleeve

1. **Alt+Z** for X-ray.
2. Select the edge loop where the sleeve ends, **Mark Sharp**.
3. **V** to rip, drag up (dragging down rips the other way), **S** to scale out. Either drag the arm up for a tight sleeve or fill faces for a loose one.

## Wristband / cuffs

1. Loop cut where the band goes, **Alt**-click to select the ring of faces.
2. **Ctrl+A** apply scale (object mode), then **Alt+E → Extrude Faces Along Normals**, drag a little for thickness.

## Collar / torso

1. Cut the torso in half at a loop, delete one half, Mirror with **merge + clipping** on.
2. Shape the neckline round the head with the **knife tool**, delete faces inside.
3. Move with **G** then **Shift+Z** to move on every axis except Z, to keep the back straight.
4. Skip Subdivision for optimisation.

## Zipper pull (small 3D detail)

1. Add a plane, rotate it to face you, **Ctrl+A**.
2. **Ctrl+Shift+B** to bevel the vertices, **I** to inset, delete the middle face.
3. Add **Solidify**, rotate so it sticks out from the shirt.

Why: tower-defense games now ask for more depth on characters, and flat painting alone no longer does it.

## Pants

1. Select the loop where the pants end, **V**, drag up, **S** to scale out.
2. Select both edge loops, **F3 → Bridge Edge Loops** to fill the gap.
3. Scale on X so they look puffy from the side.

## Sandals and socks

1. Loop cut + **Ctrl+B** bevel to mark the sandal and heel.
2. Extrude the toe slightly, Mark Sharp on the sandal edge, slope it down.
3. Sole: select the bottom faces, **Alt+E** along normals.
4. Socks: extrude with a little depth so they don't go past the sandal; delete hidden inside faces.
5. Straps that would look odd on an R6 foot are painted later instead.

## Sash with overlapping flaps

1. Cube around the waist, delete inside faces, **Ctrl+A**, **Ctrl+B** bevel the edges.
2. **Ctrl+1** for Subdivision Surface; **Shift+E** edge crease to hold shape.
3. **V** to split where flaps overlap, extrude down, Mark Sharp. Apply the Subdivision before UVs ([UV prep](uv-prep-for-hand-paint.md)).

Related: [Cloth folds](cloth-folds.md) · [Rope belt](rope-array-curve.md) · [Cube-wrap method](outfit-cube-wrap-subd.md) · [Method comparison](../reference/method-comparison.md)
