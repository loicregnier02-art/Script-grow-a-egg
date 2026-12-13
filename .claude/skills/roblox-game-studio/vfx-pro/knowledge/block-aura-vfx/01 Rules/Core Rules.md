---
tags: [rules, core]
updated: 2026-11-24
---
# Core Rules (the user's non-negotiables)

The rules every showcase block in the block-showcase game must follow, merged from the block-builder skill, the sibling-block skill, memory feedback and the scientific-game study. Where rules changed over time, the **current** rule is stated first and the history is at the bottom.

Related: [[Rarity Tiers and Size]] · [[Readable Composition]] · [[Core Style]] · Map Fit · [[Music Rules]] · [[Block Build Checklist]]

## The current rules (2026-11-24)
1. **Rarer = bigger AND better.** Size is the first rarity signal a player reads ("the bigger the block is the more of a rare feeling it gives off"). Every tier must clearly beat the tier below. The stated rarity is a **floor**, not a ceiling. → [[Rarity Tiers and Size]]
2. **It must read as a BLOCK.** The hero is always a cube or cube-derived core. Scenery goes *around* it, never instead of it (Winterhorn v1 iceberg island: "I asked for a block, not a whole island"). Huge is fine ("expand it like crazy"), but block-centric, not a landscape.
3. **Loop only, no events (VERY IMPORTANT, 2026-11-15).** "the blocks script shouldnt be an event, it should be a loop for example spinning and floating, or if it has objects then they orbit around the block." Core spins + floats, objects orbit with their own radius/tilt/speed/phase, rings rotate, shapes sway gently. No charge/snap/bloom/burst cycles, no camera shake, no `fireOnce`. → [[Loop Animator]]
4. **One music track per block, no SFX, no vocals.** Unique SoundId in the whole place. The block is built around the music (light, flow, rotation), never size. → [[Music Rules]]
5. **Fit the map, and ONLY that map.** "dont make blocks that could fit other maps only overworld stuff so plants and green themed yk". → Map Fit
6. **Not a recolor.** "you shouldnt be able to tell its the same block just recolored." Reuse craft (recipes, texture settings, fill methods), never a parent's silhouette or hero mesh. → [[Concept and Originality]], [[Sibling and Merge Workflow]]
7. **Structure over clutter / Übersicht.** "I like a lot going on, but I like it organised." Few strong readable layers, one focal point, symmetry/hierarchy. → [[Readable Composition]]
8. **Particles carry the body, beams are accents.** "i dont like when the block is beam dominating." → [[Readable Composition#Particles first, beams as accents]]
9. **Pro textures with their own pro settings.** Every texture keeps its tuned settings; clone whole pro emitters/beams, then only retint (luminance-preserving) and uniform-scale. → [[Particle Craft#Every texture keeps its own settings]]
10. **Use the map's textures first** (then Everywhere, then the full index). → [[Texture Pipeline and Rules]], Texture Index
11. **3D beams.** `FaceCamera = false` for anything with a body; `FaceCamera = true` only for hairline streaks / thin outlines. Beams must look like ONE smooth piece, never segmented, never hard joints. → [[Beam Craft]]
12. **Haze is layered, dense, and reads in any lighting.** Alpha body + mid + additive glow, LightInfluence 0, peak transparency ≤ 0.8. Never sparse isolated puffs, never a soft bright glow sprite as "haze". → [[Fog Haze and Atmosphere]], [[Lighting and Blend Modes]]
13. **ZOffset pass on every block.** No two overlapping alpha layers share a ZOffset. → [[ZOffset Layering]]
14. **Core style:** dark coloured inner cube + ForceField shell + crossed 3D edge beams + face emitter stacks + corner flares. Never a textured (SurfaceGui) core, never "just black", never blown-out white. → [[Core Style]]
15. **The idle must look complete.** The block has to look finished and beautiful in Edit mode / the index, with nothing animating. Pre-place orbiters at their t=0 positions. → [[Block Structure Contract]]
16. **Don't touch Lighting.** No Sky swaps, Atmosphere, ColorCorrection, Blur. The spectacle comes from the block itself.
17. **Fog is there immediately.** Prewarm every emitter (`:Emit()`) on load; short fade-ins.
18. **No magic rings** (runic/glyph circles, sigils, magic circles), and never base a design on a ring. Normal rings (corona, halo, smoky rings, shock rings, accretion disc) are allowed. If a request says "DO NOT USE RINGS", then none at all, including expanding VPerp discs. Mix ring families sparingly (camera-facing circles + tilted ellipses read as a tangle).
19. **Quality over quantity.** Fewer systems, each polished; "too much" is a real failure ("its too much bro you really need to learn balance like in the glacier").
20. **Never play-test blocks** (2026-11-15: "never test the blocks in game just move on to the next one"). Verify with Edit-mode captures after letting VFX load. → [[Capture and Verification]]
21. **Code style:** camelCase (vfx place) / the project's own style, **no comments**, early returns, small focused functions. Script source only via `multi_edit`, never `.Source` from `execute_luau`.
22. **Never upload gore/blood images.** Roblox moderates them and the uploading account can get a warning or a ban.

## Design rules from the original skill (still valid)
- **Depth and density.** The user likes fog, layered particles, lots going on, and elements at several distances from the core, as long as it is organised.
- **VFX over parts.** For 1/1M+ build the spectacle mostly from VFX (beams, particles, flipbooks, lights), not piles of parts. Parts are for the hero cube, a few anchors and real set pieces (rocks, monoliths, culms).
- **Physical beams never face the camera** (waterfalls, curtains, ribbons, tethers, drips).
- **Every element has a role and a layer:** silhouette → broad volume → medium detail → focal detail → micro-detail → light/afterglow.
- **Quality hierarchy** when forced to choose: 1 texture/art quality, 2 silhouette and readability, 3 layering and depth, 4 animation, 5 emission balance, 6 particle density, 7 performance.
- **Brightness does not equal quality.** Don't fix weak art by making it brighter; never let the core blow out into a white blob.

## Rule timeline (what superseded what)
| Date | Old rule | New rule |
|---|---|---|
| 2026-09-24 | Small 1/1M blocks OK | Riptide (1/1M) "would fit 1/100K": aim one tier above the size table |
| 2026-09-25 | FaceCamera beams everywhere | FaceCamera=false 3D rigs (Tesseract standard) |
| 2026-09-25 | Additive (LE 1) fog | Triple-depth alpha body + mid + glow, LightInfluence 0 |
| 2026-09-25 | 1/100M+ per size table | 1/100M+ must reach **Equinox** level; 1B+ beyond it |
| 2026-09-25 | Lighting changes allowed | Never touch Lighting (Andromeda) |
| 2026-09-27/29 | My own settings | Pro block textures + settings are the default; map textures first |
| 2026-09-28 | Textured cores, same fire puff on every core | Outline the core with beams; original particles per theme; idle must look complete |
| 2026-09-29 | Self-lit SurfaceGui face art on cores | **No textured cores** (Wishcrown style) |
| 2026-11-07 | Custom textures generated per block | Scientific-game rule: **reuse existing texture ids**, no generated textures (vfx place work since then is pro-texture only) |
| 2026-11-07 | Mixing pro textures with my settings | Each texture keeps its own pro settings |
| 2026-11-07 | Elements shrinking/growing with music | Music drives light/flow/rotation, never size |
| 2026-11-08 | Every block has a timed event | "not every block should have events" |
| 2026-11-15 | Events allowed | **Loop only**, very important |
| 2026-11-15 | Beam-built shells | Particles first, beams as accents |
| 2026-11-15 | Any concept per map | Concept must belong to that map only |
| 2026-11-15 | Play-test blocks | Never play-test; Edit captures only |
| 2026-11-16 | Haze as scattered puffs / soft glows | Always layered haze clusters (Fumarole / vulcan stack) |
| 2026-11-23 | More systems = better | Übersicht: 4 readable layers (Event Horizon declutter) |

The older skill text still says "every block has a timed signature event" and "≥3 event sounds + ambient loop": both are **obsolete**. The event-design thinking (unique phenomenon, cube participates, asymmetry) still applies to the *loop* and the *silhouette*. See [[Concept and Originality]].
