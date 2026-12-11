---
title: Export to Roblox
date: 2026-11-22
tags: [technique, blender, roblox-studio, export, fbx]
---

# Export to Roblox

Final steps from Blender to Roblox Studio. Source: [Sasuke texturing, Part 3](../sources/2024-12-08-pyrodev-sasuke-texturing-p3.md) (1:04:30 onward).

![Chapter frame: Blender setup and Roblox](../assets/sasuke-texturing-p3/12-83m51s-blender-setup-and-roblox.jpg)

## Blender prep

1. Load the Base Color texture; preview with **Solid → Flat lighting**, cavity off. Don't judge the model in the normal viewport.
2. Add the R6 **torso and head**: Copy Material to Selected, then in UV Editing scale and place their UVs over a skin-coloured area of the texture.
3. Nudge pieces to reduce clipping; delete faces nobody sees if useful.
4. **Apply** every Mirror, Solidify, Array and Curve modifier. Delete the curve objects.
5. **Merge by Distance** (and Merge at Center where needed) so the rope pieces are one piece. Easy to forget.
6. Duplicate back any rope you deleted before texturing; place it.
7. **Join** (Ctrl+J) meshes that share a texture.
8. **Separate by limb:** hover a piece, **L** to select linked, **P → Selection**. One mesh per R6 limb (head, torso, arms, legs).

## FBX export

**File → Export → FBX**:
- Limit to **Selected Objects**, Object Types **Mesh**.
- **Scale 0.01.**

If the R6 rig was used at its imported scale (PyroDev's rig, or one exported from Roblox and not rescaled), this lands at Roblox size, so you never rescale in Studio and distort the textures.

## Roblox Studio

1. Import with the **3D Importer**; textures come with it, and the preview shows the model before it's scaled.
2. **Fix the glossy shine** (bad under tower-defense lighting and point lights):
   - Select all parts, enable **DoubleSided**, set **Material = Fabric**.
   - With **SurfaceAppearance** instead of TextureID: put a **white PNG in the roughness** slot.
3. Black hair: **Material = Neon, colour black** for a flat look (only works for black).

## Triangle budget (Mage d'ombre v10, 2026-12-11)
- Count triangles on the **evaluated** meshes (modifiers applied, as the exporters do): the Cel Paint jacket with
  Subdivision 2 + Solidify gave **33 472** triangles, over the **20 000 per MeshPart** limit. Subdivision 1 on the
  coat brings it near 8k; sleeves at Subdivision 2 are 19.5k each (just under).

Related: [Full pipeline](full-pipeline-checklist.md) · [Hand painting](substance-hand-painting.md) · [Anime hair](anime-hair.md)
