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

## Scripted version of this method (Mage d'ombre v10, 2026-12-11)

No Studio catalog hair was available, so the PyroDev method was scripted (`crimson-knight/v9/mage/jinwoo_hair.py` in the
user's repo, painted atlas `make_hair_atlas.py`). It replaced a dense `rbx_hair.hairdo` mop (38k tris, many thin strands,
user verdict: "les cheveux sont mal faits") with ~60 big locks (5.5k tris) that read like the fiche's Mastermind hair.
- **Cap first:** a continuous shell ray-cast onto the real R6 head, thin at the hairline (front hairline high, behind
  the bangs), thicker on top/back/sides. Its paint matches the locks, so tiny gaps read as the under-layer.
- **Locks = triangle cross-section** (left edge, ridge, right edge), flat shading, root buried in the cap, width
  swelling then tapering to one sharp point; UV U across (edges dark, ridge light), V root→tip.
- **Order:** bangs (5 broad locks + 2 shorter on top, gaps showing forehead, one lock between the eyes, tips at
  brow/upper-lid height) → side bangs that slope down then turn back (+ a 2nd offset layer filling the gaps) →
  crown locks all from ONE point at the top-back flowing over the top → back middle layer + graded nape points.
- **Faults met and fixes:**
  - Ray-casting the *evaluated* head gave a rotated frame (the posed rig): use the rest mesh `HEAD.data` with
    `ARM.matrix_world⁻¹ @ HEAD.matrix_world`, the same frame every attached part is modelled in.
  - Interpolating (azimuth, elevation) linearly sent one crown lock from the back THROUGH the face: interpolate the
    control points as 3D directions (normalised Bezier of unit vectors) instead.
  - Crown point at the very top made a visible "bun"; at the top-back (elevation ~60°) it disappears.
  - Back crown locks with a high middle control looped over the top and left the upper back bare: give back
    locks a lower middle control (~64°).
  - One sheen streak at the same V on every lock read as rows of blue dashes: keep the streak only on the crown
    locks (they cross the top together → one broken "angel ring"); other locks only get the ridge light.
  - Upward spikes at the back + a tall cowlick read as a crown of triangles / an antenna (forbidden by the RELL
    direction): back layers obey gravity, only a small cowlick curling back.
- Magenta check after each pass (cap in magenta, locks normal): 7 passes from "big bare patches" to a few pixels.

Related: [Full pipeline](full-pipeline-checklist.md) · [Export to Roblox](roblox-export-import.md)
