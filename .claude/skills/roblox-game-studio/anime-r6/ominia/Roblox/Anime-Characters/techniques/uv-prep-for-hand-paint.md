---
title: UV prep for hand painting
date: 2026-11-22
tags: [technique, blender, uv, texturing]
---

# UV prep for hand painting

Getting a finished outfit ready for Substance Painter. Source: [Sasuke texturing, Part 3](../sources/2024-12-08-pyrodev-sasuke-texturing-p3.md) (0:00–13:24).

![UV mapping chapter](../assets/sasuke-texturing-p3/01-00m00s-uv-mapping-and-preparation.jpg)

## Texture sets (materials)

- At most **two** texture sets: e.g. **Main** (shirt, pants, sleeves, arms, sandals, zipper) and **Secondary** (rope pieces).
- Assign by selecting the pieces, then the object that already has the material **last**, then **Copy Material to Selected**.
- Every object must have a material, or it won't get a texture set.

## Clean up first

- **Apply** any Subdivision Surface (e.g. on the sash), then **Dissolve Edges** you don't need.
- Turn off or apply Mirror as needed; the mirrored half shares UVs with the original until applied.

## Unwrap

1. Mark seams (sleeve: one seam is enough; shirt: a seam to the bottom).
2. **U → Unwrap**.
3. **Select → Select Overlap** to find stacked islands; fix them (e.g. socks inside other parts).
4. Size islands by how much detail they need: shirt biggest, arms and zipper small.
5. **Pack Islands** (PyroDev uses a paid Pack Master add-on; the built-in Pack works).
6. Prefer **one island per part**. Splitting every side into its own island was a bad habit he dropped; whole-island fills are much faster in Substance.

## Ropes and repeated parts

- Unwrap **one segment** with Array/Curve still live: seam one edge, unwrap. Every segment then shares the UV.
- Parts that need their own texture: apply Array + Curve, **Merge by Distance**, seam the inside, cut in half if it saves space.
- Identical copies (top and bottom rope): delete one, texture the other, duplicate back later.
- Don't forget small pieces (zipper pull); tuck them into free space.

## Export to Substance

Select everything except curve objects, **File → Export → FBX**, open in Substance Painter, and check there are only the expected texture sets.

Related: [Hand painting](substance-hand-painting.md) · [Rope belt](rope-array-curve.md) · [Export to Roblox](roblox-export-import.md)
