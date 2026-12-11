---
title: 3D cloth pieces on the R6 (Blender MCP)
date: 2026-11-22
tags: [technique, blender, blender-mcp, r6, clothing, subdivision, uv, python]
---

# 3D cloth pieces on the R6 (Blender MCP)

Scripted version of the [Chefo 3D Luffy method](../sources/2026-07-31-chefo3d-luffy-clothing-p1.md): every garment is its own loose, subdivided 3D piece over the R6 body, weighted to its bone, UV-unwrapped into one shared layout and left untextured for Substance Painter. Built on 2026-11-22 for the orange-jacket character, replacing the earlier [painted-atlas outfit](r6-painted-atlas-blender-mcp.md) at the user's request. Script: `C:\Users\kx\Downloads\r6-orange-zip-jacket\build_3d_clothing.py` (run inside Blender with `exec(open(path).read())`).

![3D clothing, untextured: front and back](../assets/orange-zip-jacket/3d-clothing-front-back.jpg)

## Pieces

| Object | Bone | Shape |
|---|---|---|
| Cloth_Jacket | Torso | Loose, flared hem that hangs to mid-thigh, uneven hem, zip groove at front centre, sloped shoulders, neck opening |
| Cloth_Collar | Torso | High zipped collar, lip turned out, stops below the mouth |
| Cloth_Sleeve_Left/Right | Arm | Long, loose, bunched folds above the cuff and at the elbow, closed rounded shoulder cap; hand left bare |
| Cloth_Pants_Left/Right | Leg | Puffy, folds gathering into the ankle |
| Cloth_AnkleWrap_Left/Right | Leg | One bandage piece with three ridges |
| Cloth_Shoe_Left/Right | Leg | Rounded box over the foot, toe forward, closed sole |
| Cloth_ThighBand_Right | Right Leg | Strap around the thigh |
| Jacket_ZipPull | Torso | Kept from the earlier build, moved onto the jacket front |

## How each piece is built

- A stack of rings along the limb (rig local: X across, Y up, +Z front). Each ring is a **superellipse** (exponent ~6: a rounded box) with its own half-width, half-depth and optional asymmetric left/right extent.
- **Folds:** per ring, a radial ripple `1 + wave·(0.5 + 0.5·cos(k·angle + phase))` plus a smaller second ripple. Ripples only push **outward**, so a fold never dips into the body. A small vertical ripple (`ywave`) makes hems uneven.
- **Hem thickness:** an extra ring folded inward and up under the open edge (a lip), instead of Solidify.
- **Subdivision Surface level 1** on every piece (as in the video), smooth shading, then an Armature modifier, with one vertex group at weight 1.

## Fit rules learned

- The R6 parts are sharp boxes; a rounded section must still contain their corners. For a superellipse with exponent p and half-size a around a part of half-size h, you need `2·(h/a)^p ≤ 1`. For arms and legs (h = 0.5) with p = 6 that's a ≥ 0.56; the torso needed a wider, squarer jacket.
- Subdivision shrinks everything slightly; flat inner pant sides pulled in and showed skin at the crotch. Let each leg cross the centre line by ~0.05.
- Make the sleeves long enough to cover any old painted cuff on the body.
- Give the hidden body one plain material (skin, unlit like the face), so nothing old shows in gaps; the hands stay that skin.
- **Rounder look:** a lower superellipse exponent (4.5 instead of 6) on sleeves, pants, wraps and shoes, Subdivision level 2, extra shoulder rings so the sleeve tops and jacket shoulders dome, and a vertex-group-limited **Bevel modifier** (width 0.09, 3 segments, placed before Armature) on the visible R6 hands. At p = 4.5 the R6 limb corners need a half-size of at least 0.583. After rounding, a ray-cast check found every body vertex still covered (except head, hands and the hidden crotch line).
- Check with rendered or material shading. In solid view the floor grid at the torso bottom looks like transparency.

## UVs for Substance

- Seams: one vertical seam per tube on a hidden side (jacket back centre, inner side of sleeves and legs), plus the edge of each cap.
- All pieces in one multi-object edit: **Unwrap (Angle Based) → Average Islands Scale → Pack Islands** (rotate on, margin 0.008). One shared material, `Clothing3D_Untextured`, so Substance sees one texture set.
- Exported: `clothing3d_uv_layout.png` (UV guide) and `clothing3d_for_substance.fbx` (clothing only, Subdivision applied).

![Packed UV layout](../assets/orange-zip-jacket/3d-clothing-uv-layout.jpg)

## Hand-painted texture, drawn by script (no Substance)

Added later the same day. The user asked for the clothing to be textured like PyroDev's [Sasuke Part 3](../sources/2024-12-08-pyrodev-sasuke-texturing-p3.md) and to look like their reference sheet. They explicitly wanted it **drawn, not copied** from the sheet, so the sheet was used only for colours and layout.

![Painted clothing, unlit: front and back](../assets/orange-zip-jacket/3d-clothing-painted-front-back.jpg)

**Two steps:**
1. `texpaint/bake_maps.py` (inside Blender) rasterises every UV triangle of the evaluated, subdivided meshes. For each texel of the 2048 layout it stores which piece it's on and its rig-local **position and normal** (`bake_maps.npz`). This plays the part of Substance's "bake Position".
2. `texpaint/paint_clothing.py` (plain Python, numpy + Pillow) paints every texel from its 3D position, so bands, borders and folds line up across UV seams. Per piece, in the video's layer order:
   - **Base fill** by zone: the jacket's black yoke line sits lower at the sides than at the front (raglan look), with a black front placket and a black ribbed hem. The pants are orange; the sleeves, collar and wraps are black.
   - **Hard shadow shapes:** side form shadows with one smooth wavy edge, and **crescent** drape swoops (thickest in the middle, tapering to points). The geometry's folds get shadow only where the normal points well down (ny < −0.42).
   - **Gradient**, dark at the bottom, 10–16 %.
   - **Line art:** at zone borders, the hem, the zipper tape and the top edge of each swoop, with small noise gaps. Lines are about 0.01–0.02 world units wide.
   - **Details:** zipper teeth, a red spiral crest on the back across the yoke line, a metal plate with rivets and straps on the outer left sleeve, collar and cuff ribbing, a white thigh bandage, a holster flap and snap, diagonal wrap lines.
   - **Interiors** (normals facing into the tube, i.e. hem lips) darkened to about 28 %.
   - **Padding:** each island is dilated 10 px so mip-maps don't bleed at seams.

**What went wrong first:**
- Wobble made from high-frequency noise broke every shadow edge into speckle and dashes. Use only a low-frequency wobble for shape edges, and keep the noise for line gaps.
- Thin shadow bands read as dashed lines; the crescents had to be 0.15–0.20 thick to read as drapes.
- Full-contrast X creases on black sleeves looked like straps. A shade just darker than the cloth (33 vs 42) reads as fabric.

Two 3D pieces were added for the reference: a taller thigh band (bandage) and a holster pouch on the right thigh. Rebuilding the clothing changes the UVs, so after any rebuild re-run the bake, then the painter.

![Painted clothing from four angles](../assets/orange-zip-jacket/3d-clothing-painted-angles.jpg)

## Later fixes (same day)

- **Straight waist:** the jacket's hem rings no longer flare or wave, and the pants' top rings were narrowed (half-depth ~0.555) so they tuck inside the jacket instead of covering its hem band.
- **Sandals instead of closed shoes:** a sole slab, an open-toe upper around the heel and sides, and a strap across the toes, both made with Solidify. The ankle wraps and pant cuffs moved up so the toes show. Thin open pieces need paired edge rings, or Subdivision collapses them. Solidify gives both sides the same UVs, so don't darken "interior" texels on those pieces.

![Straight hem and sandals](../assets/orange-zip-jacket/straight-hem-sandals.jpg)

## Second build: open coat, spikes, orbs and staff (Ten-Tails Obito style)

Built 2026-11-22 from the user's four reference images (character sheet, colour render, two manga/anime panels) on `C:\Users\kx\Downloads\roblox_r6_rigged.glb`. Script: `C:\Users\kx\Downloads\r6-obito-ten-tails\build_obito.py`; outputs `.blend`, `.fbx` and `.glb` in the same folder. 46 pieces, flat colour materials, no texture yet.

![Obito outfit: front, back, three-quarter, side](../assets/obito-ten-tails/preview.png)

- **That GLB imports lying down** (Sketchfab FBX wrapper): rotate the `Sketchfab_model` empty +90° on X. Armature `Object_4`, body `Object_19`, head `Object_18`, bones named `Torso_00`, `Left Arm_02`, `Right Arm_03`, `Left Leg_04`, `Right Leg_05`. Armature space is in studs, Z up, **front −Y**, torso 0..2. The importer also leaves a 2 m `Icosphere` (bone shape) in `glTF_not_exported`; hide it.
- Pieces are written in the old "outfit space" (X across, Y up, +Z front, torso −1..1) and converted with `(x, y, z) → (x, −z, y + 1)`. That is a proper rotation, so normals stay correct. Parent with the body's `matrix_parent_inverse` and `matrix_basis`.
- **Open coat:** one tube down to the ankles, then delete faces where `z > 0 and |x| < gap(y)` (gap widens downward) and Solidify (0.035, offset −1). Thin face-column cuts below the hip (sides and back) split the skirt into tails. **Torn hem:** a per-vertex sawtooth on the bottom ring, each tooth a different length; Subdivision level 1 keeps the points.
- **Spikes:** lens-section cones along a direction, width axis = `dir × radial`, bent outward by `t²`.
- **Magatama ('9' marks):** a 2D outline (circle arc 0–262° plus two quadratic curves to the tail tip) extruded 0.025; on the back, mirror X so it still reads as '9' from behind. 6 on the chest, 3×3 on the coat back.
- **Truth-seeking orbs:** 9 spheres, r 0.3, on a 2.05-stud arc behind the back, 36° apart, open at the bottom; weighted to Torso.
- **Shakujō staff:** rod in front of the right hand (z +0.66, so it doesn't pass through the arm), a torus ring on top and 7 small elongated tori hanging inside it; weighted to Right Arm.
- Not done: hair, face paint, Roblox import test.

### Torn sleeves and a drawn texture (same day)

The user asked for ripped sleeves and a "drawn" texture. Scripts: `texpaint/bake_obito.py` (in Blender) and `texpaint/paint_obito.py` (plain Python, numpy + Pillow); output `texpaint/obito_texture.png` (2048), packed into the `.blend` and embedded in the FBX.

![Painted outfit from four angles](../assets/obito-ten-tails/painted-preview.png)

- **Torn sleeves:** loose white tubes over each arm with a domed shoulder cap. The hem stops around the forearm with 9 uneven teeth, a slit up the back of the sleeve and two round holes, all made by deleting faces, then Solidify 0.03.
- **One atlas for everything, body included:** a new `PaintUV` layer on every piece and on the body (the GLB body's own UVs lie outside 0–1). Smart UV Project, Average Islands Scale and Pack Islands all run in one multi-object edit.
- **Turn on `use_uv_select_sync` before packing.** Otherwise Average and Pack only see UV-selected faces and the islands of different pieces overlap.
- **Check the evaluated axes; don't assume them.** This rig's pose turns the evaluated mesh into `(x, −z_raw, y_raw)`. The bake has to map evaluated `(x, y, z)` to outfit space `(x, −y − 1, −z)`. A wrong mapping still paints, just in the wrong places. Check by printing a known piece's baked centre (e.g. an orb should be at y 2.8, z −1.15).
- **Bake with Solidify off**, so each texel gets the outer surface. Inside, `material_offset = 1` gives the Solidify shell a second material that multiplies the same texture by 0.55, which makes the coat's inside read darker.
- The bake also stores an **open-edge flag**: boundary vertices of the evaluated mesh, interpolated per texel. A threshold of 0.82 or more gives line art along torn hems, holes and the open lapel.
- **Painting layers:** cel shadow from a front key light plus a mirrored back key (`max(n·L, n·L_back)`, otherwise the whole back is in shade). Then long drape folds (tapered shadows that widen toward the hem, starting below the waist so they don't fan out from one point), a gradient, tear scratches rising from the hems and edge lines. On top of that: hakama pleats with a thin lit ridge, orbs with a violet bounce light below and highlight dots for the front and back views, and on the body, abs, pecs and collarbone lines plus **Voronoi cracks** (F2 − F1 < 0.018 over 420 random 3D seeds) that fade from the character's right side.
- **What went wrong:** a "contour" pass that darkened side-facing texels (|nz| < 0.12) painted a patterned stripe down the coat's sides. Fold shadows broken up with noise read as dashed stripes; one smooth crescent per fold, tapering at both ends, reads as cloth. Black at (42, 40, 50) looked lavender under the preview's studio light, so it went down to (30, 28, 37) with specular lowered to 0.15.

![Texture atlas](../assets/obito-ten-tails/texture-atlas.png)

### User's hair and face (2026-11-23)

The user supplied a Studio-exported hair (`ssss.obj` + `.mtl` + `Handle1_diff.png`; spiky white hair with one horn) and a face decal. Same method as the [painted-atlas build's face and hair](r6-painted-atlas-blender-mcp.md), with these differences:

- **Hair:** apply the OBJ import rotation into the mesh, then translate it into the armature's raw space (studs, Z up, −Y front, head z 1.9–3.1). Centre it on x. Its depth centre goes 0.08 behind the head centre. Its bottom goes at z 1.92 (first try 2.1). Ray-cast from the head centre to measure the gap: a 0.3-stud gap above the head meant it floated, so it went down 0.18. Parent it to `Object_4` like the clothing, with a `Head_01` group and an Armature modifier. Turn **Backface Culling** on for its material (outline shell). **This OBJ came in turned 90°:** its horns pointed out of the character's left side. The user said the horns should face the viewer. A −90° turn about Z (`(x, y) → (y, −x)`) put both horns at the front, with the big one over the character's right brow as in the art. Then re-centre x and depth. Find the horns by looking for the hair's extreme points (the tip was the x max, at (0.89, −0.48, 3.4)). Don't trust that a Studio OBJ's "front" is the hair's front.

![Hair turned so the horns face front](../assets/obito-ten-tails/hair-horns-front.png)

- **"The hair is floating":** one ray up from the head centre isn't enough to judge the fit. `fit_hair.py` (in the project folder) casts a ray outward along the normal of every head vertex on the top, sides and back. It counts *miss* (no hair above, so bare head shows), *inside* (hair surface just under the head surface, so the head pokes through) and the median *gap*. It skips the neck rim. This hair covered only the top: the lower back and sides of the head were bare, which reads as floating. Moving it down alone made the head poke through before those spots were covered. A grid search over scale (pivot at the head top), x/y/z offset and score `miss + 3·inside + 300·median gap` chose **uniform scale 1.16 about (0, 0.08, 3.1) and −0.04 on x**: 0 poke-throughs, misses 200 → 160. The rest are the ear area and the lower back, where short hair is normally open. The hair now reaches the collar at the back.

![Fitted hair from four sides](../assets/obito-ten-tails/hair-fitted.png)

- **Still floating, seen from below:** scaling the hair up left its inner surface 0.1–0.28 studs off the head. That's invisible from the front, but a gap shows from a low viewpoint (the user's viewport). Fix with `snug_hair.py`: cast rays from the head centre on a 36×16 azimuth/elevation grid. At each direction, gap = first hair hit − head surface. Every hair vertex moves inward along its own direction by (gap − clearance), interpolated from the grid. Vertices on one direction move together, so the spikes keep their shape. **Use the minimum over each grid cell's neighbours, not the median, and a clearance of 0.05.** The median with 0.03 let the head poke through at 172 points. Two passes took the median gap from 0.098 to 0.066 (worst 10%: 0.169 → 0.098) with 0 poke-throughs. Always **check from below**, not just front and back. A copy of the mesh is kept as `Obito_Hair_before_snug`.

![Hair hugging the head, seen from below](../assets/obito-ten-tails/hair-snug-below.png)
- **The face image looked opaque but was a transparent RGBA decal** (91% alpha 0). Converting to RGB turned the background black. Composite it over the body skin colour (228, 226, 232) instead, so the head matches the painted body.
- **Projection:** measure the ink's bounding box (x 204–1326, y 48–949 of 1536×1024). Scale it so the ink is 1.08 studs wide on the 1.2-stud head, with the eyes (42% down) at z 2.55. That gives u = (x + 0.7395) / 1.479 and v = (z − 1.977) / 0.986 in raw head space. Faces with raw normal.y < −0.15 (254 of 846 on this rounded head) get the projection. Every other face points at one skin pixel (texture extension Extend), in a new `Face_UV` layer with an `Obito_Face` material. The original `Head1Mtl` is kept in its slot.
- **Magatama that read as teardrops:** a near-straight tail looks like a drop from a distance. Curl the tail (tip (−0.85R, −1.95R), outer control (1.3R, −2.25R)) so it reads as "9". The chest row has to sit inside the lapel opening (|x| ≤ 0.40 at y 0.7), or the coat hides the outer marks.

![Face close-up](../assets/obito-ten-tails/face-closeup.png)

![Full character with hair and face](../assets/obito-ten-tails/full-with-hair-face.png)

## Third build: orange/black ninja outfit, new crescent emblem (2026-11-23)

Built from the user's flat clothing sheet (orange-and-black zip jacket, ribbed turtleneck, ribbed cuffs, banded thigh holster, headband plate, pouch) on `roblox_r6_rigged (2).glb`, with the sheet's spiral and leaf marks swapped for an original **crescent moon + four-point star**. No hair or face (plain skin head). Folder `Downloads/r6-ninja-outfit/`: `build_outfit.py`, `texpaint/bake_maps.py`, `texpaint/paint_outfit.py`, `texpaint/apply_texture.py`, `export.py`; outputs `.blend`, `.glb`, `.fbx`, `texpaint/outfit_texture.png`.

![Reference sheet](../assets/ninja-moon-outfit/reference-sheet.jpg)
![Painted outfit: front, back, three-quarter, side](../assets/ninja-moon-outfit/painted-four-views.jpg)

- **19 pieces**: jacket, collar, sleeves, pants, ankle wraps, shoes, thigh band + holster (character's right), arm band + metal plate (left upper arm), headband + plate + two ribbon tails, back pouch, zipper pull. Same superellipse ring stacks as above, built straight in the armature's raw space (studs, Z up, front −Y) and parented to `Object_4` with an identity parent inverse.
- **The R6 head is a rounded cylinder, radius 0.6.** Its vertices sit on only 10 heights (z 1.9 r .30, 1.92 .41, 1.99 .51, 2.08 .58, 2.2–2.8 .60, mirrored up to 3.1), so a "vertices near this height" search finds nothing between them. Collar and headband rings use that profile plus a clearance.
- **Bake without Python rasterising:** a Cycles `EMIT` bake of three passes into one float image with all pieces selected: Texture Coordinate *Object* (position, encoded ×0.2+0.5), *Normal* (×0.5+0.5), and a constant per-piece id (id/32). Armature set to `REST` for the bake, Solidify off, margin 12 Extend. About 85 s at 2048 on CPU. Then numpy + Pillow paint as in the earlier builds.
- **Emblem painted from 3D position:** red disc, ink outline, cel-shaded lower-left third, crescent (circle minus an offset circle) and an astroid star (√|u| + √|v| < 1). The same function engraves it on the headband plate and the arm plate.
- **What went wrong:** (1) `bmesh.ops.create_cube(size=1)` then scaling by "size" gives **full** widths, not half; the plates came out half size and clipped the emblem. (2) Pants tops as wide as the jacket poked through its hem band at the sides; narrow the top rings (0.56 outer) so they tuck in. (3) A 2-vertex-wide ribbon with Subdivision collapsed into a stick; no Subdivision on the tails. (4) The Blender MCP's `execute_blender_code_for_cli` timed out and the live MCP needs Blender open, so the build ran headless (`blender.exe -b`).
- Not done: Roblox Studio import test, limb split per [export to Roblox](roblox-export-import.md), hair, face.

![Headband plate, arm plate and thigh band close-up](../assets/ninja-moon-outfit/headband-plate-closeup.jpg)

## Not done here

Roblox export ([export to Roblox](roblox-export-import.md)). Folds are generated, not hand-sculpted; for more drape, hand-edit the hems after running the script (then re-bake and repaint).

Related: [R6 animations](r6-animation-blender-mcp.md) · [Chefo 3D Luffy clothing](../sources/2026-07-31-chefo3d-luffy-clothing-p1.md) · [Cube-wrap method](outfit-cube-wrap-subd.md) · [Cloth folds](cloth-folds.md) · [UV prep](uv-prep-for-hand-paint.md) · [Hand painting in Substance](substance-hand-painting.md) · [Painted atlas build](r6-painted-atlas-blender-mcp.md)
