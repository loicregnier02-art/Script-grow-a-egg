---
tags: [rules, design, concept]
---
# Concept and Originality

**THE MAIN RULE** (2026-11-15, repeated after every near-copy): "you shouldnt be able to tell its the same block just recolored."

Related: [[Sibling and Merge Workflow]] · Map Fit · [[Readable Composition]] · [[Core Rules]]

## Concept-first workflow (every block)
1. Write a **one-sentence description of the unique phenomenon** ("What interesting thing would this object actually do if its theme were real?").
2. Identify the block's **signature mechanic** (for loops: the one motion/shape that becomes its identity).
3. Decide **how the cube itself participates** (spins in a vortex, sits in a flower, is the pupil of an eye, is bound by chains, is lit from inside a grove…).
4. Decide **how the surrounding objects relate** (orbit, sway, counter-rotate, breathe).
5. Choose the motion language, then the textures and VFX primitives (map textures first).
6. Build.
7. Compare against recent blocks. If it feels like a recolor of an existing block, redesign.

Do NOT start building until the concept is distinct. Offer the user 2–3 concepts (one line each, recommended first) unless they gave a theme — each must differ in **shape language**, not colour.

## The silhouette test
Write the parent's silhouette in one line, then make sure the new block's silhouette sentence shares **no noun** with it (bell/tentacles, wings, disc + lens ring, nested cubes, arcs + hands, star sphere…). Recolouring, rotating, flipping upright or re-scaling a parent's silhouette is still a copy.
- **Medulith** = jellyfish's bell + tentacles set upright and tinted rose → "jellyfish recolored".
- **Vinculum v1** (only retinted, arcs kept) → "too similar but i like the way its going"; removing the arcs/tornado and making chains the silhouette fixed it.
- **Penumbra**: an orbiting black star (hypergiant sphere mesh recoloured) → "just recolored and doesnt fit". **Never reuse a parent's hero mesh**; transfer its technique (corona puffs, surface layers) to the new hero.
- Culmora: prismatic's floor swirl wisps + ring stack made the floor read as prismatic's disc → removed.

## Original geometry, reused craft
"try making different stuff with beam work not just copy from other blocks" (lithoryn). Design your own rigs (polyhedra, grids, bipyramids, petals, wings, chains, helices, henges). Reuse pro **textures with their tuned settings**, never another block's **geometry**.

## Proven sibling pairs (shape language changed)
| Reference | Sibling | Why it read as different |
|---|---|---|
| glacier (ice lake, floor sigil, spire) | Whiteout: blizzard eye, twisting beam-wall vortex around a calm cube | vertical funnel instead of flat lake |
| sacrinare (red arcs, hands, fork) | Vinculum: violet void chains in an X binding the cube | horizontal X of chains instead of converging arcs |
| iris (butterfly wings) | Solace: gold lotus, two petal rings | radial flower instead of bilateral wings |
| desolate (black-hole disc) | Pulsar: magnetosphere, polar jets + dipole loops | vertical axis + loops instead of flat disc |
| euphoria (nested cubes) | Armilla: armillary sphere, 4 gimbal rings + moons | rings/gyroscope instead of nested cubes |

## Phenomenon categories (for shapes and loops)
Transformation, growth, swarming, gravitational distortion, time distortion, orbit rearrangement, crystallization, fracturing, phase shifting, dimensional opening, creature emergence, spiral formation, tidal movement, weather, reality/glitch distortion, a miniature environment, interior larger than exterior, impossible geometry (Tesseract 4D), lensing, magnetic fields, auroras, eclipses, Rayleigh–Plateau droplet pinch, Chladni figures, phyllotaxis, Kepler orbits, Laplace resonance…

Inspiration sources: fluid sims, underwater currents, smoke, crystal growth, lightning branching, magnetic fields, orbital mechanics, eclipses, auroras, volcanoes, biological growth, swarms, gravitational lensing, wave interference, weather, microscopic processes. Translate the motion, don't copy another creator.

## Use the cube's geometry
Can the cube split? Faces rotate? Corners detach? Become liquid or transparent? Be inside something (flower heart, eye pupil, grove lantern, henge altar)? Have things grow from it or orbit it? The cube must stay recognizable as the hero.

## Asymmetry
Controlled asymmetry makes big VFX alive: one-sided elements (Nihilhenge broken stump + floating fragment, one drifted lintel), uneven orbiters, different phases and speeds so motion never looks synced, irregular particle motion.

## Signature mechanic examples (high rarity, loop-friendly)
- Grows geometry / a miniature environment (Culmora grove, Yggdrel world tree).
- Orbit system with Kepler speeds (Event Horizon dark cubes), Laplace 1:2:4 moons (Pyrorrery).
- Endless gyroscope (Armilla), precessing axis (Pulsar).
- Links crawling inward continuously along chains (Vinculum loop).
- Petals breathing on their own phases (Solace).
- A helix of a dragon body sliding along a path (aphelion, Wyrmcoil).
- Light from the cube lighting glass set pieces from inside (Culmora PointLight R95).

## Rarity increases originality, not just intensity
Higher rarity = more conceptual complexity, more interacting systems, more environmental interaction, more visual storytelling. A 1/1B block should make the player wonder "how is that even happening?".

## Historical: the event design rules (pre-2026-11-15)
Kept for reference only — blocks are now loops. Events used to follow "tension → release → afterglow → reset" with staggered impact waves (0, 0.3, 0.65, 1.1, 1.7 s), easing (easeOutBack for bursts open, `^1.8` for gravitational infall, easeInOut for reassembly), and were required to avoid the "charge → glow → shake → shockwave → reset" formula, be recognisable muted, and interact with the cube. Spawn cutscenes (separate system, not the block script) still use events: see Places and Tooling.
