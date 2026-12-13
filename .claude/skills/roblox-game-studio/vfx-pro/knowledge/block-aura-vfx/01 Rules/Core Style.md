---
tags: [rules, core]
---
# Core Style (the hero cube)

"i dont want a textured core i dont like these i like cores more like you did for the 1/100m overworld block" (Wishcrown, 2026-09-29). And later: "i dont like the core its just black" (Penumbra) and "core too bright" (Snapjaw, Penumbra, Pharos).

Related: [[Beam Craft#Cube edges]] · [[Readable Composition#Hierarchy that the pro blocks follow]] · [[Particle Craft]]

## The recipe (current standard)
1. **Plain inner part**: a dark *coloured* theme tone (navy #031618-style for teal, wine for rose, #0f6a49 jade, #2a1dff electric violet), Neon or SmoothPlastic, **no texture**.
2. **ForceField-material shell**, slightly larger (negative Transparency = overbright shimmer; −0.5 to −1 at 8 studs, −10 blows out into a flat white slab).
3. **Crossed-pair 3D edge beams**: a thin hot core plus a wider glitter/caustic glow, attachments **exactly on the core's corners**.
4. **6 face plates** just outside the shell with **LockedToPart VPerp emitter stacks** cloned from pro blocks (entropy swirl/puff, magma fire, scorched shade, vulcan Face1, mercury Face.Center, expanse Face stack, Fog3 Big FF Cube).
5. **Corner star flares** (lucid glint 8030760338, nova stars 15501867037).
6. A soft, small glow (14124153904, t ~0.9) and a PointLight in the theme colour — never a big 1075864321 halo.

Kit version: `OverworldKit.core(size)` = dark Neon cube + ForceField shell + 12 edges × [line 15781441958 + flame 13712010449]; `kit.faces(core, templatePart, hue, sat, brightCap)` places 6 face plates outside the shell.

## Alternatives the pros use
| Style | Examples | Use |
|---|---|---|
| ForceField shell | caverna #9EA5AE, crystalline #D9E2FF, tesseract #111111 T−5, glacier T−12, ice T−10 | crystalline/energy look |
| Invisible core | euphoria, borealis, sacrinare, relic, quantumyx, corruptdrive | the cube is drawn by beams/edge meshes |
| Dark Neon glass (T0–0.5) | primordial/destiny #111111 T0.5, nova #0A0B3B, life #0C2A03 | dark glass that lets beams pop |
| Edge meshes | euphoria: 12 Neon edge MeshParts (0.4 wide, T0.5) | solid outline |
| **Beam-outlined ForceField cube** (caverna, the user's preferred) | per edge two FC beams 14878902953 w 9→0 (cube 29), T [0:1 0.5:0 1:0], TL 2, spd 1, Br 1 + ~20 petal wisps per corner (8965648552, FC false, w 0→22, CurveSize1 ~3, TL 0.4, spd 0.1, T [0:0 0.57:0.89 0.85:0.98 1:1]) + hairlines 117603286277337 (w 0→0.39, Br 4) | Underworld set cores |
| OutlineBlock | `workspace.OutlineBlock` in vfx test: a crossed Chamfer + Fin beam pair per edge | "don't texture every core, sometimes just outline it with beams" |
| Black Neon mesh cube in a ForceField shell | gaia (`cube` Neon 0,0,0 + `Base` ForceField T0.1) | — |

## Don'ts (all user-rejected)
- **Textured cores**: SurfaceGui/ImageLabel face art, engraved sigils, crack art (Infernum-style tiles), a Neon cube covered in crack SurfaceGuis. Reads as flat printed art.
- **Plain black/solid cube** ("just black", Penumbra).
- **Blown-out core**: big additive core glows stacked into a white blob with square particle borders (Pharos: 1075864321 + 7216979420 god rays + iridescent blob). Dim cloned core emitters (Snapjaw: Br ≥ 10 → ×0.22, Br 2–10 → ×0.45, halve sizes over 60).
- **The same fire particle on every core** (pro flipbook 11458438415 on a CoreFX box). Pick particles that *mean* something for the theme (Pele's hair for lava).
- **Box Surface emitter on the core**: it sits under the shell and shows as a black face. Use face plates outside the shell.
- **Bright Neon scorched colour** (#bf5e3e) blew out into a flat slab → dark Neon #4a1608 so molten face stacks read (pyroclast).

## Making the centre pop (noctiflora)
Bright Neon body in the theme colour, clear space around its top half, thicker hot edges, a large focal star (ZOffset past the nearest corner, ~9 on a 10-stud cube — flares only, never edges). Move surrounding structure away instead of adding more glow.

## Translucent vs opaque
- An opaque Neon core hides inner emitters; make it translucent (T ~0.45) when the heart matters (lastlight's nova star).
- But a translucent core makes edges pop/flicker (per-object sorting) — on a solid core the depth test handles near/far edges cleanly. See [[Beam Craft#Cube edges]].
- Lit-only materials (Slate, Marble, Basalt) go black at night; a green PointLight turns dark Slate lime → use near-black #161c18.
