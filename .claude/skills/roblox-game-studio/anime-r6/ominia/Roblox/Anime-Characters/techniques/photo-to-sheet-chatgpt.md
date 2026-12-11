---
title: Character photo → clothing sheet (ChatGPT) → R6 build
date: 2026-11-24
tags: [technique, workflow, chatgpt, reference-sheet, r6, start-here]
---

# Character photo → clothing sheet (ChatGPT) → R6 build

The user's start for every new character (his instruction, 2026-11-24). When he sends **a character photo and says to make it R6**, don't start modelling from the photo. Run these steps in order.

## 0. Trigger

A character picture plus words like "make this R6", "make this character" or "build this one".

## 1. Start from the standard R6 file

- Always use the user's standard rig: `assets/standard_r6_rigged.glb` (a copy of `Downloads/roblox_r6_rigged (2).glb`, 149,436 bytes). `assets/standard_r6_rigged.blend` is the same rig already imported.
- Both are in this vault's `assets/` and in the `roblox-game-studio` skill's `anime-r6/` `assets/`.
- Rig facts: armature `Object_4`, body `Object_19`, head `Object_18`. Studs, Z up, front −Y, torso z 0–2, head is a round cylinder (radius 0.6, z 1.9–3.1). The GLB imports lying down: rotate `Sketchfab_model` +90° on X.
- Copy it into a new project folder (`Downloads/r6-<character>/`); never edit the original.

## 2. Make the clothing sheet in ChatGPT

Upload to ChatGPT (the user's account, in the browser where he is signed in):
1. the user's **character photo**;
2. the **three template sheets** in `assets/sheet-templates/`: `template-orange-black-jacket.png`, `template-black-shirt-white-pants.png` and `template-shirtless-green-pants.png`;
3. the **finished example** `example-finished-character.png`, to show what the sheet is for.

Prompt (fill in the brackets):

> I'm making a Roblox R6 anime character with 3D clothing and hand-painted textures. The first image is the character: [name / short description]. The next three images are templates showing exactly the kind of sheet I need. The last image shows a finished Roblox character built from a sheet like this.
>
> Make one new sheet in the same layout and style for this character's outfit:
> - Flat, front-facing pieces on a solid black background, nothing overlapping, the same arrangement as the templates: top row shirt/jacket front, back and the sleeves or arm panels (bare skin with muscle lines if the arms are bare); bottom row pants front, back and the side leg panels; small separate pieces on the right (belt, sash, headband, shoes and soles, cuffs, wraps, pouch: only what this character wears).
> - Anime cel-painted look like the templates: soft painted folds and creases, clean edges, colours matched to the character photo. No lighting from one side, no cast shadows, no 3D render look.
> - No hair, no face, no head, no text, no labels, no watermark.
> - No face masks, helmets or anything worn on the head (those come from the Studio hair/face export). No hoods.
> - Important: don't use any real logos, emblems, franchise symbols, brand marks or names. Replace every logo or symbol on the outfit with an original design of your own that fits the character, and leave no readable text anywhere. The replacement should keep the same feel, colours and shape language as the original so it still reads as this character, but it must clearly be a different design, not the real one.
> - Landscape, about 1536 × 1024.

Then:
- Save the result into the project folder as `references/clothing-sheet.png`, and save the photo as `references/character-photo.*`.
- Take one result plus at most one corrected version (same rule as the user's `codex-ui-image` workflow). Show him the sheet before building.
- If ChatGPT isn't available, say so and offer the Codex image tool (`codex-ui-image` skill) with the same prompt and images.
- **Permissions:** uploading his photo to ChatGPT, sending the prompt and downloading the result are actions Claude must confirm. Ask once in one line ("Send the photo + 4 templates to ChatGPT and save the sheet?"), then do all of them.

The user may also make the sheet himself and send it. Then skip to step 3.

**Logos (the user's rule, 2026-11-24):** never use real logos. Every symbol gets swapped for one that "looks like it, but it's not it": same feel, clearly different. This also applies to anything Claude paints later (for example, the headband leaf became a crescent).

**First run (2026-11-24, Izuku Midoriya, picked at random; no photo, so the name and a description replaced it):**
- Claude in Chrome, the user's signed-in ChatGPT.
- The 4 pictures went to the hidden `Attach photos` file input with `file_upload`. Typed the prompt, then Send.
- Took **1 min 14 s**. The result was 1536 × 1024 PNG, 1.7 MB.
- The hover download button didn't fire. What worked: in the page, fetch the generated image's `blob:` URL and click a temporary `<a download>` link; the file landed in Downloads and was moved to `Downloads/r6-izuku/references/clothing-sheet.png`.
- Result: correct layout and an original emblem (star/arrow), no text. It added a face-mask piece and a hood, so the no-masks/no-hoods line was added to the prompt above.

![First run: Izuku sheet](../../../../examples/izuku/references/clothing-sheet.png)

## 2b. Building straight from the sheet (sheet-panel projection, first build 2026-11-24)

This is the fast path that worked for Izuku. It needs no hand painting: the sheet itself is the texture. The script is `Downloads/r6-izuku/build_izuku.py`.

1. **Cut the panels.** Measure each panel's pixel box on the sheet (non-black bounding boxes). Where pieces touch, as when the sleeve fronts were joined to the jacket front, split them at the visible border. Keep the boxes in one dict: `name: (x0, y0, x1, y1)`.
2. **Shapes:** append the cloth objects from the Cel Paint .blend (jacket, collar, sleeves, pants, ankle wraps, shoes) onto the standard rig. Fixes needed:
   - Squash the jacket below z 0.45 so its hem sits at the belt.
   - Stretch the sleeves down over the hands. White glove-cuffs at the sleeve bottom then read as gloves. A glove material on the arm doesn't work, because the R6 arm is one tall face.
   - Build the belt as a ring that follows the jacket hem radius.
3. **UV = projection.** Each face picks a panel by its normal (front, back or sides). Its position inside the piece's bounding box is normalised and mapped into that panel's pixel box (`uv_in`). One emission material uses the sheet with EXTEND.
4. **Shoes:** the sheet draws the sneaker from the side only. The sides use the side drawing. The front and back faces sample columns inside the drawing (mid-shoe and heel), with height scaled under that column's top edge. Otherwise they pick up black background.
5. **Export:** the emission texture is fed into Principled Base Color, only `SheetUV` is kept, and the GLB and FBX are written (`export.py`).

What the sheet lacked: no pants back panel, so the back reuses the front. The sneaker has no front or back view.

![First build from the sheet](../assets/sheet-templates/first-run-izuku-build.png)

## 2c. Second run: Luffy, from a real photo (2026-11-24)

The user sent two photos of a straw-hat pirate (open red shirt, yellow sash, blue shorts with fur cuffs, sandals) and said "make this character R6". Folder: `Downloads/r6-luffy/`. Build order: `pad_sheet.py` → `build_luffy.py` → `add_head.py` → join sweep → `render_eevee.py` → `export.py`.

**The sheet (ChatGPT):**
- One photo + the 3 templates + the example, uploaded together to the `Attach photos` file input. It took **2 min 24 s**, the first result was used, 1536 × 1024.
- Name the outfit's parts in the prompt (open shirt with chest between the halves, flared short sleeves, bare forearms, sash with tail, fur cuffs, sandal top + sole). Every part came back as its own panel.
- It came back with: the X scar painted on the chest panel, separate shirt halves and chest, no hat or head.
- It added things the photo doesn't have: belt loops and back pockets on the shorts. The sandals only came top-down and from below, with no side view.
- **Typing trap:** clicking the composer can land on an attached thumbnail and open the image viewer. The typed text still went in, but check with a page read (`[contenteditable]` length) before Send.

**What worked in the build (all headless Blender):**
1. **Pad the sheet first** (`pad_sheet.py`). Black that touches the image border is the background, and each such pixel takes the nearest drawn colour (scipy `distance_transform_edt` indices, 2 px dilation). Closed dark details (straps, outlines) are kept. The first render had black streaks down every sleeve edge and the side of the shorts; after padding, none.
2. **Open shirt = recessed front, not a separate chest piece.** On the Cel Paint jacket, front verts with |x| < 0.47 are pulled back to y −0.53 (just in front of the torso), easing to 0 over 0.12 studs, so the lapels stand out. Front faces choose a panel by face centre: shirt half, chest, other half.
3. **Re-shaping the Cel Paint pieces by remapping z:**
   - shirt hem to 0.08, so the sash covers it;
   - sleeves end at the elbow (z 1.0) and flare up to 1.3× below 1.45;
   - shorts end at the knee (z −1.12).
4. **Ring pieces from the measured cloth radius.** The fur cuffs and sash are lofted rings on the per-angle max radius of the piece underneath (48 bins), with u = angle and v = height.
   - Fur cuffs close onto the square leg box at the bottom (box radius per angle + 0.01), so nothing shows from below.
   - The fur strip repeats 3× around the leg.
5. **Knot and tail as separate meshes** at the photo's position (40° from front toward his left): a squashed UV-sphere knot, and a 4 × 8 tail that widens and drifts outward so it clears the thigh (Solidify 0.03).
6. **Sandals modelled:**
   - sole box, with only the bottom face mapped to the sole drawing; the rest uses a tan patch;
   - thong post plus straps up the front and sides of the leg box, on a black patch.

**Mistakes to avoid next time:**
- `bpy.data.libraries.load` fills the list you assign to `dst.objects` **in place**, so `TAKE` became a list of objects. Pass a copy: `dst.objects = list(TAKE)`.
- Ring pieces built on Cel Paint radii reach x ±1.2–1.34 and cut into the arms. See the join-sweep table.

![Second run: Luffy sheet](../../../../examples/luffy/references/clothing-sheet.png)
![Second run: Luffy build after the join sweep](../assets/sheet-templates/second-run-luffy-build.png)

Open after this run: not imported into Studio (untested in Studio); the front sandal straps read as a thin zigzag; arms and lower legs are flat skin; the forearm panels on the sheet are unused.

## 3. Build with the rest of the pipeline

1. Hair and face: Claude does the Studio export itself ([Hair and face from Studio](hair-face-from-studio-tabby.md), section 5).
2. Outfit pieces, UVs, painting and the unlit look: [Full pipeline checklist](full-pipeline-checklist.md) from step 2, using [3D cloth pieces](r6-3d-cloth-pieces-blender-mcp.md). For the flat, bright look, the Design Lab note "Unlit Cel Paint Look for R6 Outfits" has the emission set-up and the per-piece wrap UV (u = angle, v = height) that lets one painted texture per piece drop on.
3. Export: [Export to Roblox](roblox-export-import.md).

![Template: orange and black jacket](../../../../assets/sheet-templates/template-orange-black-jacket.png)
![Template: black shirt, white pants](../../../../assets/sheet-templates/template-black-shirt-white-pants.png)
![Template: bare torso, green pants](../../../../assets/sheet-templates/template-shirtless-green-pants.png)
![Finished example](../../../../assets/sheet-templates/example-finished-character.png)

Related: [Full pipeline checklist](full-pipeline-checklist.md) · [Hair and face from Studio](hair-face-from-studio-tabby.md) · [3D cloth pieces](r6-3d-cloth-pieces-blender-mcp.md)
