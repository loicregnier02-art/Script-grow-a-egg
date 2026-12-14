<!-- frontmatter d'origine (skill autonome) :
name: stylized-buildings
description: Build a stylised Roblox building (house, cottage, shop, stall, tower) by headless Blender script to the polished anime-game tier - roof shapes that read (inset hip with a real ridge, gables as unioned solids, curls that grow out of the eave), modelled detail instead of painted, layered parts that are never buried, budgets and the Roblox export checklist, plus the gates a critic checks. Use for any building, map building kit piece or house fix; if you use a pipeline or rules skill, load it first, since this is a tool inside your build route, never a new route.
-->

# Stylised buildings (by script)

Built from research on Anime Vanguards' buildings (~45 in-game map pictures), similar games and stylised building
assets, stylised house craft and Roblox building tech, plus five critic rounds on a real house build.
Tested helpers: `scripts/house_kit.py` (self-test: `blender -b --factory-startup -P house_kit.py -- --selftest`; measured:
ridge 4.50 = expected, smoothness p95 8.0 / max 14.5 deg, union 0 non-manifold, buried plank 1.00).
Ground rules (your own pipeline's rules win where they differ): a critic review before showing, A/B picks that differ in
one variable, and a yes before anything is paid for, uploaded or installed.

## First, the look decision (ask, don't assume)
"Anime Vanguards tier" for buildings is NOT hand-painted Ghibli: AV's in-game maps are semi-realistic stylised (modelled
gutters, trims, shutters, tiled stone, grime, one colour grade per map, near top-down camera) [~45 map pictures].
A soft hand-painted cottage is a different style. When the AV look is the pick, buildings follow AV's real map look:
plain gable/hip roofs with a straight ridge, every edge and ornament modelled (rim studs, fascia, gutters, shutters,
rafter tails, recessed windows, modelled stone/tiles), paint only for pattern and wear, one colour grade per map,
readable from a near top-down camera. Make the reference image in that look. Still ask which camera the building is
judged from (top-down TD vs eye level).

## Build order (each step a script parameter, checked before the next)
1. **Reference sheet** from an image model (e.g. Gemini): front, 3/4, back AND side + top (the side/top sheet is what
   settled a roof that blind tries kept getting wrong; never make a 4th blind try at a roof). Overlay silhouettes vs the
   reference (IoU, aim >= 0.85, scale by height only).
2. **Massing in plain solids**: walls straight (a polished piece; no random lean/wobble), plinth, roof volume.
   Flat-black silhouette at game distance must read before any detail.
3. **Roof** (the part that failed most):
   - Hip roof = rings **inset by equal distance** (`inset_hip_roof`), never scaled rings. Scaling both axes makes a dome /
     mushroom and kills the ridge (measured: 0.4-stud ridge vs 4.0 from a skeleton). The ridge runs along the long axis by
     itself; length = 2(long - short) + 2 x ridge radius - assert it.
   - Profile: eave flare (flattest right at the eave), straight-ish slopes, slope ~0 at the top; >= 24 rings after
     Catmull-Rom resample; corner radius 0.8 + 0.55 x inset. Gate: adjacent-normal p95 <= 10 deg, max <= 18 deg.
   - Eave: real thickness 0.6-0.9 stud, overhang 1.4-1.9 studs for an 8-11 stud wall; rolled lip or
     fascia.
   - **Raised gable / dormer = its own solid** (`arch_prism`) **unioned in** (`boolean_union`, EXACT; 0 non-manifold),
     then a trim or rolled edge over the seam. NEVER lift eave vertices to fake a gable: it folds into a fin (side view), a
     V apex, or drops over the gable window when smoothed (each seen in a failed critic round).
   - The gable face is a separate wall face with a thick fascia/bargeboard standing off it (Renee's, Cloverfield refs).
   - Rolled ridge = a tube riding the roof surface (ray-cast down), rounded ends, starting at the gable apex, not over it.
4. **Curls / ornament**: grow out of a host member, same section. Centre-line = Euler spiral (`euler_curl`, curvature 0 at
   the join), swept with parallel-transport frames (`sweep`; frame flips made a visible crack), thickness <= 0.6 x coil
   gap, taper to ~40 %. Must read as a spiral from front and both 3/4 views (roll in the plane the player sees).
5. **Modelled detail, painted pattern only**: gutters, shutters, beams, sills, plank doors, stone blocks are geometry that
   casts shadow; trims stand proud by >= their own thickness. Paint adds colour, wear, pattern (tiles, harlequin) only.
6. **Layer stacking (front faces must step outward)**: wall < backing (0.05) < planks (0.30) < straps (0.48) < rivets/knob
   (0.55-0.60) < frame ring (0.55). Frames are rings with real holes (`ring_slab`); glass sits back inside its frame.
   Gate: `buried_fraction` < 0.10 for every visible part (a solid frame plate once buried a whole door).
7. **Smoothing**: smooth only the slope, never a lip; use weighted Laplacian (weight ramps with the deformation), not a
   hard vertex set (a hard set left a dark crease). Big flat walls/gable faces flat-shaded.
8. **Paint by code**: colours sampled from the reference; strokes from 3D position (no UV seams); AO, convexity edges, a
   gradient at the top; matte (roughness 0.8-1, metal 0). Watch: comments in one-line Python statements have
   swallowed code twice (`#` after `;`) - put comments on their own line.
9. **Checks** (in the build script, printed + checks.json): tris per part, inside-out shells, floating shells, flicker,
   ground offset, overlay IoU, smoothness, buried fraction, symmetry score (recorded, not gated: a polished showcase
   building may be symmetric even where your rules otherwise ask for no symmetry).

## Budgets (measured on polished reference assets)
Polished stylised buildings: 6.4k-13.3k tris total (median 8.9k), ~3 textures. Roblox: <= 20k tris per MeshPart, one
material + one UV set per mesh, UVs 0-1, 1024 on hero parts (~51 px/stud), 512 on props. Warn if one part (e.g. a block
chimney) costs > 1/3 of the house.

## Roblox export
FBX: Apply Scalings = FBX Unit Scale, other scales 1.0, Smoothing = Normals Only, no colour attributes unless wanted (a
`cvx` vertex attribute may export as vertex colour and tint the texture). Calibrate once with a 10-stud cube in a test
place before trusting size/facing. Import: Merge Meshes off, Anchored, pivot to scene origin. Per MeshPart:
RenderFidelity Automatic, CollisionFidelity Box/Hull on decor (CanCollide/Query/Touch off), invisible wall-run parts for
collision. Lighting: EnvironmentDiffuse/SpecularScale default 0 - set them (roblox-lighting-pass). Uploads need a yes.

## The critic's recurring findings on houses (pre-empt them)
Dome roof; gable fin/V; stuck-on curls (edge-on hooks, seams); painted stone/cracks; buried layers; white streak on a fold;
A/B card rows that show no difference; no overlay vs reference.
