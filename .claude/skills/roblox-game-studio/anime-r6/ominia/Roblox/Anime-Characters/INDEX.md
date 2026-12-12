---
title: Anime characters (R6)
date: 2026-11-22
tags: [index, roblox, blender, substance-painter, anime, r6]
---

# Anime characters (R6)

How to build anime-style Roblox R6 characters: clothes modelled over the R6 body in Blender, hair, hand-painted textures in Substance Painter, then export to Roblox Studio. Knowledge comes from PyroDev's tutorial series (Itachi and Sasuke builds) and Chefo 3D's Luffy series.

![Finished Sasuke, front and back](assets/sasuke-texturing-p3/cover.jpg)

## Start here

- [Photo → clothing sheet (ChatGPT) → R6 build](techniques/photo-to-sheet-chatgpt.md): what to do the moment the user sends a character photo and says to make it R6: standard R6 file, ChatGPT sheet from the saved templates, then the build.
- [Full pipeline checklist](techniques/full-pipeline-checklist.md): the whole job from references to Roblox, step by step. Read this first when building a character.
- [Which modelling method](reference/method-comparison.md): low-poly Mark Sharp vs cube-wrap Subdivision, and when to use each.

## Techniques

- [Outfit: low-poly Mark Sharp method](techniques/outfit-lowpoly-mark-sharp.md): clothes ripped and extruded from the R6 mesh; light, for tower-defense units.
- [Outfit: cube-wrap Subdivision method](techniques/outfit-cube-wrap-subd.md): bevelled cubes with Subdivision Surface and creases; softer, rounder clothes.
- [Cloth folds](techniques/cloth-folds.md): modelled folds with loop cuts, edge slide and Mark Sharp.
- [Rope belt with Array + Curve](techniques/rope-array-curve.md): one segment repeated along a curve, textured once.
- [Anime hair](techniques/anime-hair.md): tube and triangle strands, crown, bangs first, connected mesh.
- [UV prep for hand painting](techniques/uv-prep-for-hand-paint.md): texture sets, seams, island sizing, shared UVs.
- [Hand painting in Substance Painter](techniques/substance-hand-painting.md): fill, shadow, gradient and line-art layers.
- [Export to Roblox](techniques/roblox-export-import.md): FBX at scale 0.01, limb split, Fabric material fix.
- [Painted atlas + rigged add-ons (Blender MCP)](techniques/r6-painted-atlas-blender-mcp.md): scripted alternative to Substance; Python-painted atlas on the plain R6 rig plus collar, cuffs and zipper pull; supplied face art and Studio-exported hair (outline-shell fix); classic Shirt/Pants templates on shaped shells, unlit. Read when dressing an R6 through Blender MCP.
- [3D cloth pieces on the R6 (Blender MCP)](techniques/r6-3d-cloth-pieces-blender-mcp.md): loose subdivided jacket, collar, sleeves, pants, wraps and shoes built by script, UV-packed, plus a script-drawn hand-painted texture (bake position/normal per texel, paint in layers). Read when the user wants real 3D clothing or a painted texture without Substance. Also covers the open coat, collar spikes, magatama, truth-seeking orbs and staff build (Ten-Tails Obito style).
- [Anime head generator (modelled hair + painted face)](techniques/anime-head-generator.md): build the hair (crown + layered locks, cel-painted texture, presets bob/parted/short/long/ponytail/spiky) and the face decal on the R6 head without the catalog, then the head-check views. Read when the Studio step can't run or the catalog hair/face misses the reference (the knight build, 2026-12-11).
- [Hair and face from Roblox Studio (Tabby plugin → OBJ)](techniques/hair-face-from-studio-tabby.md): the user's way to get hair and face: pick one in Studio with Tabby, Save/Export as OBJ, then fit it on the R6 (front check, head swap, collar vs mouth, emblem swap). Read before any hair or face work.
- [Join sweep and polish](techniques/join-sweep-polish.md): required before anything is shown: 25 close-ups of every join (neck, shoulders, sleeves, cuffs, belt, ankles, below), the faults found and their fixes, shoes as modelled parts.
- [R6 animations by script (Blender MCP)](techniques/r6-animation-blender-mcp.md): idle, Naruto run with arms back, jump and slow walk keyed from Python; bone axes, lean compensation for legs. Read before animating an R6 rig.

## Reference

- [Blender hotkeys used](reference/blender-hotkeys.md): every shortcut that appears in the series.
- [Method comparison](reference/method-comparison.md): side-by-side of the two outfit methods.

## Sources

- [Itachi clothing, Part 1 (Apr 2024)](sources/2024-04-19-pyrodev-itachi-clothing-p1.md): cube-wrap Subdivision method; robe, sleeves, sandals.
- [Sasuke outfit, Part 1 (Nov 2024)](sources/2024-11-28-pyrodev-sasuke-outfit-p1.md): low-poly method, folds, rope belt.
- [Sasuke hair, Part 2 (Nov 2024)](sources/2024-11-29-pyrodev-sasuke-hair-p2.md): full anime hair build.
- [Sasuke texturing and export, Part 3 (Dec 2024)](sources/2024-12-08-pyrodev-sasuke-texturing-p3.md): UVs, Substance Painter, Roblox import.
- [Luffy clothing, Part 1 (Chefo 3D, Jul 2026)](sources/2026-07-31-chefo3d-luffy-clothing-p1.md): loose 3D cloth with Mirror + Subdivision, buttons, flared sleeves, pants, UV, Substance. No narration; analysed from frames.

## Not covered yet

- Itachi Part 2 (texturing the robe and clouds).
- Rigging the rope or cloth, capes, other hair styles (PyroDev mentions these as future videos).
- An animation tutorial source (the animation note is from the vault's own build).

Up: [Roblox](../INDEX.md)
