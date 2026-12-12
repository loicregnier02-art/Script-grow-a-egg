---
title: Full pipeline checklist
date: 2026-11-22
tags: [technique, checklist, roblox, blender, substance-painter, r6]
---

# Full pipeline checklist

The whole job of building one anime R6 character, in order. Each step links to the technique note with the details. Based on PyroDev's Sasuke series, with the Itachi video as the alternative outfit method.

![Finished Sasuke, front and back](../assets/sasuke-texturing-p3/cover.jpg)

## 0. Plan

- [ ] Decide the use: **tower-defense unit** (small on screen, optimise, detail the top) or **playable morph** (seen up close, detail everything).
- [ ] Decide what gets **modelled** (big forms, folds, rope, zipper pull) and what gets **painted** (straps, zipper line, patterns, small cuts).
- [ ] Pick the outfit method: [low-poly Mark Sharp](outfit-lowpoly-mark-sharp.md) or [cube-wrap Subdivision](outfit-cube-wrap-subd.md). See [comparison](../reference/method-comparison.md).

## 1. References

- [ ] **Start here when the user sends a character photo:** standard R6 file, then a clothing sheet from ChatGPT using the saved templates: [Photo → sheet → R6](photo-to-sheet-chatgpt.md).
- [ ] Front, back, side and close-ups of folds; several sources, since colours differ between pictures.
- [ ] Note what Roblox can't show (no neck: open collars work better).

## 2. Outfit (Blender)

- [ ] R6 rig in Blender (PyroDev's open-source rig, or one exported from Roblox at its original scale).
- [ ] Model one arm and one leg; Mirror the rest.
- [ ] Shirt, sleeves, wristbands, collar.
- [ ] Pants, socks, shoes; delete hidden inner faces.
- [ ] Small 3D details (zipper pull with Solidify).
- [ ] [Folds](cloth-folds.md): loop cuts, edge slide, Mark Sharp, overlapping layers, asymmetric.
- [ ] Belts/ropes: [Array + Curve](rope-array-curve.md).
- [ ] Save often (Ctrl+S).

## 3. Hair (Blender)

- [ ] **First choice:** the user picks a ready-made hair/face in Roblox Studio with the Tabby plugin and exports it as OBJ: [Hair and face from Studio](hair-face-from-studio-tabby.md). Claude does this Studio step itself (catalog search and Export as Obj; section 5 of that note). Don't ask the user for the export.
- [ ] No export possible, or the catalog item misses the reference: [Anime head generator](anime-head-generator.md) (`tools/anime_face.py` + `tools/anime_head.py`), then `tools/head_check.py` (and `--magenta`) before showing anything.
- [ ] Modelling by hand in Blender instead: [Anime hair](anime-hair.md): block out bangs first, crown, back spikes, connect everything, apply mirror and break symmetry.

## 4. UVs (Blender)

- [ ] [UV prep](uv-prep-for-hand-paint.md): two texture sets max, seams, Select Overlap, size islands by detail, pack.
- [ ] Ropes: unwrap one segment before applying modifiers.
- [ ] Export FBX to Substance Painter (no curve objects).

## 5. Texture (Substance Painter)

- [ ] [Hand painting](substance-hand-painting.md): bake Position only; per part fill → shadow → gradient → line art → highlights.
- [ ] Rope: line art once, blur/levels shadow, round shadow shapes.
- [ ] Export Base Color only.
- [ ] No Substance, working through Blender MCP? Paint the atlas in Python instead: [painted atlas + rigged add-ons](r6-painted-atlas-blender-mcp.md).

## 5b. Join sweep and polish (required, before anything is shown to the user)

- [ ] Run [Join sweep](join-sweep-polish.md) (`tools/join_sweep.py` + `join_sweep_sheet.py`). Fix every tile that shows a gap, seam, skin, black background, poking piece or a join that doesn't connect. Re-run until the sheet is clean.
- [ ] Only then render the turnaround and show it.

## 6. Export (Blender → Roblox)

- [ ] [Export to Roblox](roblox-export-import.md): preview flat-shaded, add R6 torso/head, apply mirrors, merge, join by texture, split by limb, FBX at scale 0.01.
- [ ] 3D Importer; DoubleSided + Fabric material; hair Neon if it's black.

## Time budget (PyroDev's estimate)

About 3–4 hours per character: ~1 h outfit modelling, 2–3 h hair, 1 h+ texturing.

Related: [Outfit low-poly](outfit-lowpoly-mark-sharp.md) · [Anime hair](anime-hair.md) · [Hand painting](substance-hand-painting.md) · [Export](roblox-export-import.md)
