---
tags: [workflow, sibling, merge]
---
# Sibling and Merge Workflow

SIBLING = "make a block like X but not 1/1". MERGE = "X + Y = a block for <world>". The user's words: "make a similar block make it majestic not 1/1 tho but it should be the same size and as majestic as glacier is", "now iris but not 1/1 it shouldnt be too similar so you cant say oh its the same block but recolored or smth", "its too much bro you really need to learn balance like in the glacier".

The job: **reuse the reference's craft (emitter + beam recipes, texture settings, layering, density, size) but give the new block its own silhouette, concept, palette and motion.**

Related: [[Concept and Originality]] · [[Snippets]] · Case Studies - Siblings and Merges (Nov 14-16) · Pro Block Index

## Sibling steps
1. **Locate and measure** the reference (names are lowercase/suffixed, e.g. `sacrinare_chromatic`): bbox + pivot, root part, emitter/beam/trail counts (**density budget ±30%**), hierarchy, how it moves (CylindricalConstraint spinners, AlignPosition, script, static), every Beam grouped by texture + FaceCamera + widths + LE + Brightness, every emitter (`studyBlock`).
2. **Look at it** from ~150–250 studs, slightly above, plus its pro screenshot. Write its **signature** in one line: sacrinare = red arcs converging to a top flare + grabbing hands + vertical fork; iris = butterfly wings drawn with outline + vein beams; desolate = black-hole accretion disc + lensing ring + dark horizontal streaks; euphoria = wire cube inside a tilted cube + diagonal spine + star halos; glacier = wide ice lake bowl with a huge floor VPerp sigil stack and a tall spire.
3. **Split craft vs signature.** Craft (keep): emitter recipes (fog bodies, glows, LE<0 darkness puffs, dust, sparks), texture choices + settings, density, scale, core treatment, fill method (iris Box emitters on flat parts). Signature (must go): silhouette-defining pieces, signature meshes (hands, fork, star halos, tilted outer cube, lens ring), signature beam arrangements, the palette.
4. **Pick ONE new concept with a new silhouette.** Offer 2–3 (AskUserQuestion, recommended first). Each must differ in shape language, not colour. Pick a hue no recent sibling used and different from the reference; keep it **monochrome HDR**.
5. **Build: clone → strip signature → retint → add new silhouette** (fast path: Vinculum, Pulsar, Armilla):
   1. `ref:Clone()` → new name → `PivotTo` an empty spot (nothing within ~300 studs).
   2. Destroy signature parts/folders, all Welds/Constraints, all old Scripts and Sounds.
   3. Anchor every BasePart, CanCollide/CanTouch false, CastShadow false, CanQuery only on the root.
   4. Retint every ColorSequence, BasePart, Light, Texture/Decal with an HSV hue swap that keeps value (`retint`), saturation ≥ 0.6×.
   5. Add new silhouette elements; for beams using a reference texture, copy that reference beam's Transparency/TextureMode/TextureLength/TextureSpeed/LightEmission (`copyBeamSettings`).
   - Alternative path (Solace, Whiteout, Culmora): fresh root, clone only the reference's core + aura/fog parts + selected emitter sets into new geometry.
6. **Silhouette recipes that worked**: beam ring/hoop (Armilla gimbals), twisting column/funnel/jet (Whiteout walls, Pulsar jets), bezier field loop (Pulsar), shape drawn in beams + dust fill (Solace petals from iris wings), mesh set piece (Vinculum chains, store mesh + ForceField ×1.06 glow), particle hemispheres on invisible Ball parts (Geodessa v3), hinge movers (Culmora culms, Snapjaw jaws). Details: [[Beam Craft]].
7. **Balance check** before showing: counts within ±30% (remove filler first: extra wall layers, icicles, duplicate cloud stations, decorative bolts); bbox within ~15%; silhouette reads from ~600 studs (wide beams / bright FC hairlines carry distance; thin 1–6 stud quads vanish); no overlapping coplanar meshes; capture front, high and far, compare with the reference: "could someone call this a recolor?"
8. **Animator: loop only** ([[Loop Animator]]).
9. **Music**: one track (user-given id, else APM ≥ 60 s matching the concept), unique, under the root, InverseTapered 50/400, Volume 0.8.
10. **Verify in Edit only** ([[Capture and Verification]]).
11. **Record** it in the case studies.

## Merge steps
1. Study **both parents** (steps 1–3) and make a two-column table: each parent's **craft** contribution (fill technique, fog stack, core treatment, beam rig style, motion style) and **signature** (stays out unless transformed).
2. **Read the world first**: its texture catalog (Map Fit) and tier style. The world decides palette, mood, textures; the parents' palettes are discarded.
3. **Fuse into one concept**: a *structural* idea from parent A + a *behavioural/visual* idea from parent B, expressed through the world. One sentence before building. Examples:
   - iris (shape by outline+vein beams + dust fill) + desolate (accretion disc of VPerp stacks + dark core) → Overworld: a giant dandelion seed-head whose seeds are drawn like iris veins, orbiting in a pollen disc built with desolate's disc stack.
   - sacrinare (vertical arcs converging to a flare) + euphoria (nested structure + nebula) → Ocean: a kelp cathedral of curved arcs converging on a pearl inside a nested shell, deep-sea nebula.
   - glacier (floor sigil + spire) + Pulsar (field loops + jets) → Arctic: aurora field lines arcing over a frozen floor sigil, polar jet as an ice spire.
4. **Size and density**: size ≈ the larger parent, counts ≈ the average ±30%. Merging must not mean "everything from both".
5. **Build path**: fresh root, *selectively* clone emitter sets/parts from each parent (never both whole models); copy beam settings from whichever parent owns each texture; retint to the world; prefer the world's map textures for new layers.
6. **Motion**: one continuous loop fitting the world. **Music**: fits the WORLD mood, unique, no SFX.
7. **Record** under "Merges".

## Merge lessons
- Never carry over a parent's hero mesh/object, even recoloured (Penumbra's hypergiant star: "just recolored and doesnt fit").
- Keep merged void blocks DI<your path>glows Br ≤ 0.5, big soft halos Br ≤ 0.1; desaturated nebula emitters must be dimmed too.
- The core is never a plain black cube.
- Rotating/recolouring a parent's silhouette doesn't count as new (Medulith).
- A floor recipe can carry a parent's signature (prismatic disc) — drop it.

## Things the user explicitly disliked (sibling/merge era)
Beam-dominated blocks (Geodessa v2 96 dome beams) · "incomplete" single-layer blocks · Medulith ("jellyfish recolored") · core "too bright" and core "just black" · timed events in block scripts · 1:1 structure or recolor · "too much" (Whiteout v1) · dark empty pits / flat lake bowls as the main read (Rimecrown v1: "change it completely") · VFX that disappear at distance compared with the reference · opaque wide FaceCamera ribbons.
