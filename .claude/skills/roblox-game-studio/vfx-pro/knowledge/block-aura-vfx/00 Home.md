---
tags: [home, moc]
---
# Showcase block and aura VFX: Home

How to build **looping showcase VFX**: rare-item displays, rarity blocks, auras, pedestals and idle effects that spin, float and orbit. These notes came from building showcase blocks for a block-rarity game, so they talk about "blocks", "tiers" and "maps". The craft (beams, fog, ZOffset, particles, loop animators, verification) works for any looping display effect.

> [!important] Start here for a new piece
> 1. [[Block Build Checklist]]
> 2. [[Core Rules]] (with the rule timeline)
> 3. Tier and size: [[Rarity Tiers and Size]]
> 4. Composition: [[Readable Composition]] → [[Core Style]]
> 5. "Like X" / "X + Y": [[Sibling and Merge Workflow]]

## The rules
- [[Core Rules]]: the non-negotiables and what superseded what
- [[Rarity Tiers and Size]]: size, ambition, density per tier
- [[Readable Composition]]: overview first, balance, particles first, 3 depth layers
- [[Core Style]]: the hero cube recipe
- [[Concept and Originality]]: concept first, never a recolour
- [[Music Rules]]: one instrumental track, unique, music drives light, not size

## Craft
- [[Beam Craft]]: FaceCamera=false rigs, rings, columns, ribbons, UV mapping, smooth joints, pro beam settings
- [[Fog Haze and Atmosphere]]: triple-depth fog, layered haze, nebula recipes, rejected haze
- [[Lighting and Blend Modes]]: LightEmission / LightInfluence / HDR Brightness, negative LE, black-background textures
- [[ZOffset Layering]]: role table and pitfalls
- [[Particle Craft]]: orientation by role, flipbooks, curves, shapes, face stacks
- [[Texture Pipeline and Rules]]: which textures, quality, mesh tricks
- [[Loop Animator]]: the loop-only rule + a full Luau template
- [[Block Structure Contract]]: hierarchy, flags, pivots, streaming
- [[Snippets]]: study, clone/strip, retint, copyBeamSettings, ring/column/bezier rigs, capture camera

## Workflow
- [[Block Build Checklist]]
- [[Capture and Verification]]
- [[Sibling and Merge Workflow]]
- [[Gotchas]]

## Reference
- [[Pro Techniques]]: stats measured over 70 pro-made blocks and their signature techniques
- [[Auras (Related)]]: an aura study, aura checklist and lessons
- Study notes: [[Block Anatomy]] · [[Beam Work]] · [[Fog and Haze]] · [[Motion and Constraints]] · [[How to Create Auras]]

## The ten things that matter most
1. Rarer = bigger and better; the stated rarity is a floor.
2. Loop only: spin, float, orbit. No events.
3. One instrumental track, unique; the music drives light and spin, never size.
4. Belongs to its theme only; never a recolour of another piece.
5. Overview first: a few strong readable layers, one focal point.
6. Particles carry the body; beams are smooth 3D accents.
7. Every texture keeps its own tuned settings.
8. Fog = layered, dense, alpha body + glow, LightInfluence 0, readable in any lighting.
9. Core = dark coloured cube + ForceField shell + crossed edges + face stacks. Not textured, not black, not blown out.
10. Let VFX load before every capture.
