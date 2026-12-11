---
title: Long open coat and full plate armour from a clothing sheet
date: 2026-12-11
tags: [technique, roblox, blender, r6, sheet-projection, armour, coat]
---

# Long open coat and full plate armour from a clothing sheet

Learned building a shadow mage (knee-length open coat, tee, slim trousers, high-tops) and a crimson knight
(full plate, helmet, plume, cape) with the sheet-projection method. Scripts: `crimson-knight/v8/mage/build_mage.py`,
`crimson-knight/v8/knight/build_knight.py` in the user's repo.

## Long open coat (Luffy open front, lengthened)
- Stretch Cloth_Jacket below z 0.45 down to the calf: `z' = 0.45 + (z - 0.45) * (0.45 - HEM) / 0.87`, then flare x/y by up to ~20% toward the hem.
- Open the front below the waist by deleting front faces whose centre is under the waist with |x| < OPEN.
  Then **snap the remaining open-front vertices under the waist up to a straight hem**. The stretched faces are long,
  and one of them otherwise hangs a white "tab" of tee over the trousers.
- Map the tee part of the front with v starting at ~0.16. The drawn tee on the sheet has a rounded hem, and padding below it is grey.
- Solidify (0.035, material_offset) gives the coat a dark lining seen through the open front and from below.
- Trousers: the two Cel Paint legs leave a gap at the fly where the torso shows. Add a small dark gusset box.

## Full plate armour
- The same Cel Paint shapes work as armour shells: jacket → cuirass (shortened to the hip), collar → gorget,
  full sleeves → vambraces (v starts at ~0.17 so the drawn gauntlet sits at the wrist), trousers stretched to z -1.9 → greaves.
- The belt must sit **outside** the cuirass (radius ≥ cuirass + 0.05, slightly below its hem) or it vanishes.
  Map its front face to the whole belt strip so the sheet's buckle lands centred; don't add a separate buckle mesh.
- **pad_sheet fills enclosed black areas** (a cape drawn as an outline comes out solid red). Use a flat material for a black cape,
  and an alpha copy of the sheet (filled panel mask of the unpadded sheet) with alpha-clip for ragged pieces:
  torn cowl, cape hem, pauldron tops.
- Helmet: per-angle radius rings around the head cylinder (r ~0.66, keel at the front), planar-mapped from a centre-ridge area
  of the breastplate. The chevrons read as a helmet face. Emissive white slits on a dark visor band for the eyes.
- Plume: strand locks (V along length) with UVs remapped into a plain red panel. Start the locks *inside* the helmet top,
  or the root floats.

## Pitfalls
- In a scripted build, never append statements after an `if` on the same line with `;`: they run only when the condition is true.
  A `bm.to_mesh(); bm.free()` caught that way segfaulted Blender silently (exit 139, no traceback). Always check the build's exit code
  and the .blend timestamp before trusting a render.
