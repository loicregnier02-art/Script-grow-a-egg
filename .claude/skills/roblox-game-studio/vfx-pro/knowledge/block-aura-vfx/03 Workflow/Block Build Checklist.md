---
tags: [workflow, checklist]
---
# Block Build Checklist

Use this for every new block. Each step links to the note with the details.

## Before building
- [ ] Read the current rules: [[Core Rules]] (and the timeline at the bottom).
- [ ] Check existing blocks so the new one doesn't collide in concept, position, palette or music: Case Studies Index.
- [ ] Find the **tier**: [[Rarity Tiers and Size]] + open its reference image and pro screenshot in Tier Style Guide. The result must look at least as full and finished as the reference.
- [ ] Find the **map**: Map Fit. Concept and palette must belong to that map only.
- [ ] If it's "like X" or "X + Y": follow [[Sibling and Merge Workflow]].
- [ ] Write the **one-sentence concept** + signature loop mechanic + how the cube participates; check the silhouette sentence shares no noun with any parent/recent block ([[Concept and Originality]]). Offer 2–3 concepts unless the user gave one.
- [ ] Pick pro recipes from the map catalog first ([[Texture Pipeline and Rules]]); list which pro block each layer comes from.
- [ ] Pick ONE instrumental music track, unique in the place ([[Music Rules]]).

## Build order (saves rounds of feedback)
1. [ ] **Hero cube first**, readable on its own ([[Core Style]]): dark coloured inner + ForceField shell + crossed edges exactly on the corners + face plates with pro face stacks + corner flares + small glow + PointLight.
2. [ ] **Structure around it**, leaving the cube's top half clear. Own geometry, pro textures with pro settings ([[Beam Craft]], [[Particle Craft]]). Particles carry bodies; beams are accents.
3. [ ] **Atmosphere before showing anything**: far ambient volume (2–3× the block), mid layer, near-core fog; layered haze clusters ([[Fog Haze and Atmosphere]]).
4. [ ] **Loop animator** ([[Loop Animator]]): guard, cull, cleanup, prewarm, BulkMoveTo, server clock, scale-aware; orbiters pre-placed at t=0.
5. [ ] **Music** under the root, played by the animator.

## Passes before calling it done
- [ ] **Readability pass:** list every system and the layer it serves; cut "extra sparkle"; one focal point; ≤ a few ring families ([[Readable Composition]]).
- [ ] **Any-lighting pass:** fog peak transparency ≤ 0.8; every fog layer = alpha body + additive glow; LightInfluence 0 everywhere; nothing important relies on pure additive; black-bg textures at LE 1 or negative ([[Lighting and Blend Modes]]).
- [ ] **ZOffset pass:** every overlapping alpha emitter/beam has a distinct role-based ZOffset; edges 0.02–0.05 ([[ZOffset Layering]]).
- [ ] **Beam pass:** every FaceCamera=true beam justified as a hairline; chains Stretch + TL 1 or single beziers; no hard joints; fades where pieces connect; copied pro transparency curves ([[Beam Craft]]).
- [ ] **Brightness pass:** core not blown out, not "just black"; no white additive blobs; void blocks dim.
- [ ] **Density pass:** within ±30% of the reference's emitter/beam counts for siblings; no empty bottom/inside/top; atmosphere grows with height.
- [ ] **Tier pass:** compare side by side with the tier reference / bar-to-beat block from the same distance. Size matches the tier.
- [ ] **Distance pass:** silhouette reads at ~250 and ~600 studs.
- [ ] **Map-fit pass:** "could this sit on another map?" → no.
- [ ] **Recolor pass:** "could someone call this a recolor of X?" → no.
- [ ] **Sound pass:** exactly one Sound, unique id, instrumental, `Playing = false` in the template.
- [ ] **Structure pass:** unique sibling names; PrimaryPart = root; pivot identity; ModelStreamingMode Atomic; all parts anchored, no collide/touch/query/shadow; no stray scripts/welds/sounds from a cloned parent.
- [ ] **Console:** `get_console_output` shows no new errors (ignore the Mega Pack Animate/"Chatted" errors, FreeCam, asset permission noise).
- [ ] **Capture** front, high-angle and far after letting VFX load (Edit mode, never Play-test) ([[Capture and Verification]]).
- [ ] Resize the root to 1.5×: everything still lines up (scale-aware animator).
- [ ] Nothing added to or changed in `Lighting`.
- [ ] Record the block: name, position, concept, recipe sources, music id, user feedback, lessons → Case Studies Index and the relevant case-study note; update memory / sibling case studies.

## Scientific-game checklist (original, still useful)
See Build Checklist (copied study): concept fits the map; size by tier; invisible `Base` PrimaryPart + visible core; one dominant hue + 2–3 close shades + contrast dark; named role groups; beams (edge outline → face lattice → silhouette element → accents); particles (haze → contrast fog → mid body → sparkles per corner → streaks); ZOffset per role; light; quality pass on bright and dark maps; hero check; fullness check.
