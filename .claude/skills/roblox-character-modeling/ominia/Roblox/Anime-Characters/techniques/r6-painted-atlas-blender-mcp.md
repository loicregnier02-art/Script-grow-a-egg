---
title: Painted atlas + rigged add-ons on the R6 base (Blender MCP)
date: 2026-11-22
tags: [technique, blender, blender-mcp, r6, texturing, clothing, python]
---

# Painted atlas + rigged add-ons on the R6 base (Blender MCP)

A scripted way to dress the plain R6 rig without Substance Painter: paint a clothing atlas in Python (Pillow) in PyroDev's flat anime style, box-project it onto the R6 body by face normal, then add a few modelled pieces (collar, cuffs, hem, zipper pull) weighted to the R6 bones. Worked out in this vault's own build of an original orange-and-black zip jacket (2026-11-22), applying the PyroDev notes; not from a video.

![Orange-and-black zip jacket on the R6 base: front, back, side, three-quarter](../assets/orange-zip-jacket/cover.jpg)

## Base used

- `roblox-r6-rigged.zip`: `source/r6_rigged.fbx` + `textures/Head1_diff.png`. Imports as armature `r6Rig` (bones Torso, Head, Left/Right Arm, Left/Right Leg) and one mesh `rig` (545 verts, 561 faces, groups per body part).
- Mesh local axes: X across (Right Arm at −X), **Y up**, **+Z front**. Torso 2×2×1, limbs 1×2×1.
- The FBX's head texture path does not resolve after import (magenta head): point both `Head1_diff.png` image nodes at the extracted file and pack them.

## 1. Paint the atlas (Pillow)

Layout: 256 px per stud, 2048² atlas, one rectangle per visible face (torso front/back/left/right, arm and leg front/back/outer/inner, caps for torso top, arm top, hand bottom, sole). Each panel is drawn **as seen from outside that face**, with u left→right and v bottom→top.

Per panel, in the order from [hand painting](substance-hand-painting.md):

1. Base fill (orange body, black yoke/cuffs/hem, charcoal pants).
2. Hard shadow shapes: under the yoke, flanks, inner arms, inner legs.
3. Subtle vertical gradient, darker at the bottom (~10–18 %).
4. Black line art ~2.5–3 px at final size; outline every separate shape.
5. Tapered fold lines angled down and asymmetric ([cloth folds](cloth-folds.md)): elbows, knees, above cuffs and hem.
6. Highlights: thin lighter strokes on shoulders and zipper edge.
7. Painted, not modelled: zipper teeth, ribbing, pockets, piping, track stripe, laces, drop shadow where the jacket covers the pants.

Draw at 2× and downsample with Lanczos for clean edges. Fill unused atlas space with a dark colour, not magenta, so mip-maps don't bleed.

![The painted atlas](../assets/orange-zip-jacket/atlas.jpg)

## 2. Project onto the R6 body

For each non-head face: pick its body part by majority vertex group, its side by normal (|n.y| > 0.9 top/bottom, else larger of z or x), then normalise the vertex inside that part's bounding box and map into the rectangle:

| Side | u | v |
| --- | --- | --- |
| front (+Z) | x | y |
| back (−Z) | 1 − x | y |
| right (−X) | **z** | y |
| left (+X) | **1 − z** | y |
| top | x | 1 − z |

Limb side = "outer" when it faces away from the body (Right part + right side, Left part + left side).

Put it in a **new UV layer** and a new material slot; keep the original UV map and materials so the base can be restored. Check vertex/face counts are unchanged.

**Watch out:** the cached `blender-r6-clothing` skill script maps the right side as `1 − z` and the left as `z`, which mirrors side panels. Its symmetric blue robe hides this; anything with text or a one-sided stripe would show it backwards. Verified here with a side view.

## 3. Modelled add-ons (low-poly method)

From [low-poly Mark Sharp](outfit-lowpoly-mark-sharp.md), built with bmesh as separate objects that share the `rig` object's parent and transform, each with one vertex group named after its bone at weight 1 plus an Armature modifier:

- **Stand-up collar**: hollow box ring round the head base, open at the front (no neck on R6), thin orange lip on top.
- **Hem band**: ring just outside the torso bottom, overlapping the pants.
- **Cuffs**: rings round each wrist at the painted cuff height, weighted to the arm bone.
- **Zipper pull**: rounded-rectangle ring (bevelled-plate-with-hole, as in PyroDev's plane → bevel → inset → delete), Solidify 0.02, tilted ~25° out from the chest.

![Zipper pull with Solidify](../assets/orange-zip-jacket/zipper-pull.jpg)

Gotcha: `bmesh.ops.inset_region` followed by deleting "the faces not in the result" removed everything; building the outer and inner loops by hand and bridging them is reliable.

Test by rotating an arm and a leg bone: the add-ons must follow. Reset the pose before saving.

## 4. Supplied face art on the head

The user's face art was a flat 1536×1024 image on an opaque skin background (232, 184, 148), not a transparent decal.

1. Sample the background colour and use it as the skin everywhere: repaint the hand panels in the atlas (`SKIN`, shadow (196, 146, 112)) so the hands match the face.
2. New material `R6Face_Supplied` and UV layer `Face_UV` with an explicit UV Map node; texture extension **Extend**. Keep the clothing UV as the active/render UV.
3. Every head face gets the face material. Faces with local normal.z > 0.15 (125 on this head) get a front planar projection: u = (x + 0.6) / 1.2, v = (y − Y0) / 0.8 (keeps the image's 1.5:1 aspect at 1280 px per stud). Side, back and top faces all point at one skin pixel, so the whole head is one skin colour.
4. Place Y0 with the headband in mind: brows have to sit under the plate and the mouth above the collar. Y0 = 1.14 worked, after lowering the stand-up collar top from 1.24 to 1.20.

![Supplied face with the uploaded hair and headband](../assets/orange-zip-jacket/head-face-hair.jpg)

## 5. Hair exported from Roblox Studio (OBJ)

- Studio's OBJ export (`hair.obj` + `hair.mtl` + `Handle1_diff.png`) keeps **stud units** (1 stud = 1 Blender unit on this rig, so no scaling) and the hair's **world position in the place** (around x 95, z 10 here). Front was already −Y after import.
- It renders almost black in Blender: the hair has an **inverted-hull outline shell** (a slightly larger copy with inward normals, UV'd onto black). Roblox culls back faces; Blender doesn't by default. Fix: material **Backface Culling** on. Find this by sampling the texture at each face's UV: if many faces land on black next to the hair colour, it's an outline shell.
- Seat it by measuring a known part: the headband plate's back surface goes just in front of the head's front face (y −0.61), centred on x, at the forehead height chosen above. Apply the import rotation into the mesh first, then translate.
- Rig it like the add-ons: one `Head` vertex group at weight 1 plus an Armature modifier. Check it by turning the Head bone.
- Some back hair dips into the collar and torso; the vault's hair note says that's normal.
- **Check the back.** This hair was fitted to a shallower head, so the back of this R6 head poked through as skin patches (only visible with the body shown). To measure it, sample points on the back-facing head faces, ray-cast from behind and take the first hair face pointing at the ray (skipping the culled outline shell). Then scale the hair's depth about the headband plate so the front stays put. Here, 1.10 on depth cleared every point.

![Full character with face and hair](../assets/orange-zip-jacket/full-with-hair.jpg)

## 6. Classic Shirt/Pants templates on shaped shells, unlit

The user then swapped the painted outfit for their own Roblox classic **Shirt + Pants** template images, and asked for a better body shape and no shading.

![Template outfit on shaped shells, unlit: front and back](../assets/orange-zip-jacket/template-outfit-unlit.jpg)

**Reading the templates** (`build_from_templates.py`):
- Standard Roblox template is 585×559. Torso: Up (231,8,128×64), R (165,74), F (231,74), L (361,74), B (427,74), Down (231,204). Right limb strip L,B,R,F at x 19/85/151/217, y 355, 64×128; Left limb F,L,B,R at 308/374/440/506; limb Up at y 289, Down at y 485 (above/below F).
- Every panel is drawn as seen from outside. **Right limb: L = inner, R = outer. Left limb: L = outer, R = inner.** Torso L = the character's left side.
- Screenshots are rarely the exact template: find the offset by detecting non-black content runs. The shirt here was the standard layout shifted by (+117, +33). The pants screenshot had irregular panel widths and a stretched leg strip, so its panels were taken from the measured runs, trimmed 3 px to drop black gaps.
- Paste each panel, upscaled with Lanczos, into a 2048 atlas with one rectangle per face, including separate top/bottom caps per limb.

**Shaping (cube-wrap idea, built in bmesh):**
- One shell per body part, weighted 1.0 to its bone. Cross-section is a rounded rectangle (radius 0.10, 3 segments per corner), stacked as rings along the part with a width/depth profile. Torso is a little fuller at the chest; sleeves puff to 1.07 mid-arm and tuck at the cuff; pants puff in **depth** up to 1.12 and tuck above the ankle.
- Pants: keep the **inner side flat** on the crotch line and puff only outward and in depth. Puffing both sides overlaps the legs into a skirt, and narrowing them lets the old body poke through.
- UVs: same normal-based side projection as section 2, normalised to the shell's own extents.
- Check coverage with a ray test: from every body vertex, cast ±X and ±Z; a miss means that point is outside its shell. Only the hidden crotch-line corners missed.
- Earlier add-ons the template now paints (hem band, cuffs, collar trim) were hidden, not deleted. The collar stays, and the zipper pull moved out onto the puffier chest.

**Unlit:** for every material in use, connect an Emission node (strength 1) fed by whatever drove Base Color, and leave the Principled node disconnected so it can be reverted. Also turn off shadow casting per object and use the **Standard** view transform, so colours render exactly as painted. Unlit loses the shading that shows rounded shapes, so the shaping only shows in the silhouette.

## Output of the build

`C:\Users\kx\Downloads\r6-orange-zip-jacket\`: `r6_orange_zip_jacket.blend` (textures packed, with face and hair), `r6_base_backup.blend`, `r6_before_face_hair_backup.blend`, `r6_before_template_outfit_backup.blend`, `face.png`, `template-outfit/` (templates, atlas, manifest, `build_from_templates.py`), `texture.png`, `manifest.json` (panel rectangles + hash), `paint_jacket.py` (re-run to repaint), `preview.jpg`.

Not done yet: Roblox export ([export to Roblox](roblox-export-import.md)) and an in-Studio check.

Related: [Hand painting](substance-hand-painting.md) · [Low-poly method](outfit-lowpoly-mark-sharp.md) · [Cloth folds](cloth-folds.md) · [UV prep](uv-prep-for-hand-paint.md) · [Full pipeline checklist](full-pipeline-checklist.md)
