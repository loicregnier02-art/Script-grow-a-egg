---
title: Anime hair
date: 2026-11-22
tags: [technique, blender, hair, anime, low-poly]
---

# Anime hair

How PyroDev models anime and stylised hair for R6 heads. He says this approach covers about 80% of hairstyles. Hair is the hardest part of a character: plan for 2–3 hours, and don't start with it if you're new to modelling.

Source: [Sasuke hair, Part 2](../sources/2024-11-29-pyrodev-sasuke-hair-p2.md)

![Workflow and shapes chapter](../assets/sasuke-hair-p2/02-01m54s-workflow-and-shapes.jpg)

## The two strand shapes

| Shape | Cross-section | Use |
|---|---|---|
| **Tube** | 5 vertices | Puffy, rounded strands |
| **Triangle** | 3 vertices | Most spiky strands |

Extrude strands up toward the top, join them, then shape the top.

## Shape rules

- **Round overall form.** Never a flat top sitting on the head.
- **Slope the side bangs** down, then turn them toward the back; never straight back.
- **The middle line of a strand sets its flow.**
- **Crown:** all strands grow from one point near the top-back; gravity pulls them down.
- **Bangs first.** The front view carries most of the look; the back goes faster after.
- **Base shape before polish.** It looks ugly until about 90% done. Don't sharpen or smooth until the block-out is right.
- **Don't trace the 2D reference.** Roblox heads are wider than anime faces; adapt proportions (e.g. exaggerate a forehead bulge).
- **Keep gaps between bang strands**; that separation makes it readable.
- Check every view constantly (front, side, top) instead of fixing everything at the end.

## Technique

- Plain low-poly modelling, **no Subdivision Surface**: full control of every vertex and a light mesh.
- **Mirror** while blocking out. Before applying, save a backup. After applying, move strands so the two sides differ.
- Connect strands into **one mesh**: extrude, **GG** edge slide, **Merge at Center** / **Merge by Distance**, vertex snapping ("magnet") to line vertices up. He says connected hair is the industry standard for anime and stylised hair.
- Triangles are fine where they don't break the flow; subdivide stretched areas so topology stays even.
- Give strands thickness (extrude, scale X, slide back, merge) so the side view has depth.
- Work aids: a coloured viewport material, wireframe on, **/** to isolate.

## Back spikes

1. Model a clean base surface over the back of the head.
2. Extrude spikes out of it.
3. Grade them: pointing up at the top → straighter → bending down lower.
4. Connect lower strands to each other; leave some hanging on their own path.

## Finishing

- Apply mirror, **Merge by Distance** everything, check for unmerged vertices.
- Some clipping with the outfit is normal; hair often has to bend to fit.
- Preview in flat shading from every side.
- Hair exported from Roblox Studio as OBJ looks black in Blender when it has an outline shell: turn on Backface Culling ([details](r6-painted-atlas-blender-mcp.md)).
- Black hair can skip texturing: **Neon material, black** in Roblox gives a flat look. Other colours need a real texture (same method as [hand painting](substance-hand-painting.md)).

Related: [Full pipeline](full-pipeline-checklist.md) · [Export to Roblox](roblox-export-import.md)
