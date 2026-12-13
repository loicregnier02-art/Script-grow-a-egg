---
tags: [reference, pro, techniques]
---
# Pro Techniques (cross-map study, 2026-09-29)

I studied every block in `ReplicatedStorage.{arctic,cave,glitch,lava,ocean,overworld,void,Everywhere}` of the vfx test place, ignoring "altered". Made by pro VFX artists. Per-block recipes: Pro Block Index. Tier targets: Tier Style Guide. Textures: Texture Index.

## The rule when making a new block
1. Pick the block's **map**; pull textures from its catalog first, then Everywhere Texture Catalog, then Texture Index.
2. Pick the **tier** and replicate that pro block's technique stack and density.
3. Copy the pro settings exactly (size/transparency curves, Brightness, LE, orientation, flipbook, ZOffset), then retint.

## Global stats (4,724 emitters, 4,312 beams)
**Emitters**
- LightEmission 1 on 83%; **negative LE on 471** (−0.5, −1, −2, −3, −10, −100) for darkening/contrast; LightInfluence 0 on 97%.
- Brightness median 1, 90th percentile 40; sparks/embers up to 250; huge fog **0.001–0.25**.
- Orientation: FacingCamera 2,299; **VelocityPerpendicular 1,755** (discs, rings, face layers); VelocityParallel 656 (streaks, rot 90 + squash).
- Flipbooks: Grid4x4 1,009, Grid8x8 609, mostly OneShot; Loop for sparkles/comets (12–40 fps, StartRandom).
- **LockedToPart on 3,572 (76%)**; Squash on 433; TimeScale 0.4–0.5 on ~360.
- ZOffset mostly 0 with tiny steps (0.001, 0.01, 0.02) between stacked layers; background nebula −4…−10; foreground stars +1…+4.
- Size curves carry envelopes; standard transparency `0:1 0.5:0 1:1`.

**Beams**
- FaceCamera true on 61%: wireframes, outlines, veins, glitter strands, filigree — many thin FC beams, Stretch, TextureLength 0.1–2, Brightness 1–10 (median 4), seg 10–50, TextureSpeed 0.02–1.
- 3D beams (FC false) for ribbons, tornado walls, curved sheets, with CurveSize.
- 2–3 beams stacked on the same path (thin core + wider soft glow + sometimes an LE 0.4 shadow twin).

**Parts and materials:** invisible Plastic anchors (majority), Neon 470, Granite 209, Leather 157, **ForceField 146** (glow shells; negative transparency like −2 or −55).

**Scripts:** lost on save (empty sources). Names suggest Spin, Float, SpawnStar, rotation. Write our own animator.

## Signature techniques (with the block to study)
| Technique | How | Study |
|---|---|---|
| Molten or smoky cube faces | 4–6 VPerp disc emitters LockedToPart on each face, same curves, mixed LE (−2, −0.5, 0, 1) and textures, ZOffsets 0.001–0.02 | scorched (lava), magma (lava), vulcan (lava), entropy (overworld) |
| Embedded rocks | ~100 small Granite MeshParts half-sunk into the cube | scorched (lava) |
| Toon rock rims | Highlight: dark fill + coloured outline on rock MeshParts | ignityx (lava), voidrinyx (void), quantumyx (void) |
| Beam wireframe / filigree | hundreds of thin FC beams, LE 1, B ~4, Stretch; curved beams for filigree and bowed edges | lucid (arctic), primordial (arctic), ignityx (lava), relic (ocean) |
| Glow shell | ForceField sphere/MeshPart, transparency ≤ 0 | mercury (lava), controller (Everywhere), euphoria (Everywhere) |
| Tornado / vortex | stacked VPerp rings (rotSpd 600–1600, size from 0) + a ring of 3D beams, CurveSize ±14, negative TextureSpeed | whirlpool (ocean), controller (Everywhere) |
| Radial streak burst | VPar needles, speed 36–97, drag 5, squash | whirlpool (ocean), galactic_rift (void) |
| Constellations | star-flare particles linked by thin beams; giant cross flares on a hairline spine | nova (void) |
| Creature silhouette | particles shaped as a bell dome + beam tentacles | jellyfish (ocean), luminescent (ocean) |
| Wings | beam outlines + radial vein beams + long-life dust filling the area | iris (overworld) |
| Colour-banded fog | fog layers stacked vertically in different hues | geode (cave) |
| Soft huge nebula | big discs/clouds at B 0.001–0.1 + LE −3 dark puffs at z −10 | crystalline (cave), beyond (overworld) |
| Rune glyphs | hand-drawn rune textures burst on faces | relic (ocean), entropy (overworld) |
| Diagonal spine with ring halos | one long light beam through the cube; VPerp ring halos stacked along it | euphoria (Everywhere) |
| Split-element duel | two opposite palettes (ice/fire) exploding from one core | zenith (Everywhere) |
| Ultra-subtle giant halo | halos 67–450 studs at B 0.001–0.1, T 0.84–0.96; scale by subtlety | beyond (overworld) |
| Accretion disc + lensing | horizontal + vertical VPerp disc stacks, radial beams, dark horizontal streaks | desolate (void) |
| Aurora curtains | 3 stacked textures per curtain, FC false, 100 segments, slow scroll | borealis (workspace) |
| Beam-outlined core + petals | per edge two tapered FC beams + corner petal wisps | caverna (cave) |
| Galaxy fog disc | blue fog 14124153904, black LE −5 fog, golden core 11389369395, star dust 14590086212 | andromeda (void) |

## Visual notes per block (quick)
- glacier (323 studs): huge icy crown ring of ice MeshParts over a lightning star-sigil, debris, lightning arcs below. Scene-scale.
- primordial: black cube + cage of FC lightning beams forming tetrahedra/star spikes, blue glow.
- lucid: glass cube whose faces carry ornate swirl filigree drawn by 330 curved FC lightning beams + side flares.
- caverna: floating dark rocks with colourful crystal shards and flower sigils, prism wire cube, rainbow orbit ribbons, confetti, ground rings, soft coloured fog.
- geode: dark cube with blue neon edges, 8 crystal petals, colour-banded fog, triangle shard motes, feathered curved tendrils.
- crystalline: glass star cube, white ribbon loop, 3 beam-outline crystal spires with halos, falling streaks, starry nebula.
- corruptdrive: dark arena of glowing pillars, catenary cables, light pillar streaks, floor grid, ring pulses.
- cyberspace: wireframe grid cube inside a big blue fog cloud, accretion disc of VPerp fog, data bits, light columns.
- sacrinare: red/black beam arch cage meeting at the top, inverted-cross sigil, red crack lightning, black alpha smoke (dark contrast).
- mercury: orange ForceField sphere shell around a neon-edged cube with a diamond core, dark plates studded on the sphere.
- ignityx: cube of curved inward-bowed glowing beam edges filled with flipbook fire; obsidian rocks with orange Highlight outlines.
- unbinilium: sphere of ~12 neon-outlined star cubes around a sparkling core, cyan dash streaks, wispy ring beams.
- jellyfish: bell dome of VPerp radial streaks, wavy beam tentacles, dark cube inside.
- relic: blue cube + 3 pillars edged with blue-flame beams, rune glyph, rising fog.
- gaia: green glass cube with curved blade ribbons rising like a sprout, root tendrils, leaf ring, god rays.
- iris: emerald cube, crystal wings (outline + veins + dust), god-ray spikes, stem ribbon.
- beyond: 266-stud ultra-subtle white halo, concentric ring haze, god-ray lines, tiny bright core.
- arboric: dark green shard cluster, white scribble ribbons, big green light-ray fan sheet behind. Asymmetric.
- galactic_rift: purple crystal cube in a radial violet/pink VPar sunburst.
- missing: dark blue cube with violet lightning crackle beams, two black alpha orbs flanking.
- quantumyx: black diamond crystals with thin violet outline + violet wireframe icosahedron; rising dark-violet nebula (`Emitter2`).
- voidrinyx: dark rocks with blue Highlight outline + black curled tendrils.
- euphoria: magenta wire cube in a tilted cube, diagonal spine, ring halos, ribbons, petal flakes, dense nebula.
- zenith: dark rock platform with a glowing vent erupting a tall white plume; ice-blue vs fire-orange split; 294 Textures as rock detail.
- controller: green geodesic sphere of shard-web particles in nested shells.
- magma / vulcan / scorched: LockedToPart flipbook fire faces, gold neon edges, smoke halo, embers; vulcan adds tilted translucent panels; scorched adds embedded rocks.
- nova: constellation cube, beam wireframe, star particles, giant cross flares on a vertical hairline, violet haze. VERY polished.
- luminescent: green glass cube with aurora interior, tentacle wisps, caustic rays, teal motes, dark teal fog.
- entropy: green smoke-filled cube (flipbook smoke on faces), edge beams, crown of curved electric blades, root lightning, rune particles, dense haze. VERY polished.
- whirlpool: dark nebula core, fast VPerp swirl rings as a tornado, spiral disc, radial streaks, bokeh.
- expanse: black-hole ring nebula with a cosmic interior and a flare cube.
- atonion: white-hot cube with atom orbit ellipse beams, red/violet nebula smoke, glitch pixel blocks.
- Small ones (destiny, snowstorm, ice, frostbite): mostly driven by lost scripts; static = cube + few emitters.

## Scientific-game observations (same library, other copy)
- The particle layer is where most of the wow comes from; beams give structure (edges, shards, constellations), particles give life.
- Every apex block has one focal point; dark contrast fog keeps blocks readable on the day sky; big silhouettes break the cube outline.
- Altered variants: `_inverted` = hue rotation toward red/pink keeping value/saturation; `_chromatic` = identical copy recoloured at runtime (Altered Variants).
- Full catalog of every pro block with core, palette, counts and texture ids: Block Catalog.
