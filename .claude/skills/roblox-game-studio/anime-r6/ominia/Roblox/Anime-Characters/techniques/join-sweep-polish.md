---
title: Join sweep and polish (before anything is shown)
date: 2026-11-24
tags: [technique, polish, qa, r6, blender, start-here]
---

# Join sweep and polish (before anything is shown)

**The user's rule (2026-11-24):** sweep every corner and join before showing him anything: where the neck connects, the shoulders, the sleeves, the cuffs, the belt, the ankles, and the view from below. "Stuff just doesn't look like it connects at all" kept coming back. This step comes after texturing and before any preview goes to him. No preview goes out until the sweep sheet is clean.

## Run it

```
blender -b --factory-startup --python ~/.claude/skills/roblox-game-studio/anime-r6/tools/join_sweep.py -- <character.blend> <out_dir>
python -I ~/.claude/skills/roblox-game-studio/anime-r6/tools/join_sweep_sheet.py <out_dir>
```

This gives 25 close-ups (orthographic, flat EEVEE) and one labelled `sweep_sheet.png`:
- neck front, side, back and from above;
- both shoulder tops;
- sleeve-to-torso joins, front, side and back;
- underarm;
- both cuffs and gloves, and a hand from below;
- belt front, end and back;
- hip-leg front and side, and the crotch;
- ankle-shoe front, side and back;
- the whole body from below;
- hair nape and the top of the head.

The spots are in the standard rig's raw space. +X is the character's **left**.

Look at every tile. Fix, rebuild, re-run, until no tile shows a fault. Then render the full turnaround.

## Faults it catches, with the fix that worked (Izuku, 2026-11-24)

| Fault seen | Cause | Fix |
|---|---|---|
| Dark seam line where two pieces meet | each sheet panel's edge is the drawing's dark outline | inset every panel lookup: u = 0.03 + 0.94u, v = 0.02 + 0.96v |
| Smeared streak across shoulder tops | top faces sampled one row of the sheet | give tops a 2D strip (top 12% of the panel, mapped by depth) |
| Skin showing from below at the hands | open sleeve bottom shows the R6 arm, and the body Bevel's corner strips copy the skin side faces | arm faces → glove-white material; body Bevel `material` → the same index |
| Skin sliver under the jacket hem | torso bottom | torso and leg faces → dark inner-cloth colour |
| Belt pouches poking out past the arms in side view | belt ring deeper (0.82) than the jacket hem (0.71) | scale the belt depth to hem depth + 0.025. Not to the sleeve depth: that hid the buckle inside the jacket |
| Black background on the shoe | a side-view drawing projected onto a box | model the shoes (next row) |
| Shoes "too thick and high", "no split between them" | a tall box boot that met its neighbour | low sneaker like the Cel Paint shoes (sole 0.06, upper to just inside the pant hem), each shoe moved out 0.03, plus a recessed dark strip in the gap so the bare leg doesn't show |
| Mouth hidden | collar top above the mouth | squash the collar to z 2.08 |
| Hair or face on backwards | Studio exports differ per item | measure the front from eye-texel normals; never judge it from a render |
| Black sheet background on sleeve/short edges (Luffy, 2026-11-24) | panel drawings aren't rectangles, so edge lookups land on black | pad the sheet once: background (black connected to the border) → nearest drawn pixel (`Downloads/r6-luffy/pad_sheet.py`), build from `clothing-sheet-padded.png` |
| Catalog hat renders solid black in Blender (Luffy) | the item has an inverted-hull outline shell on the black UV island; Roblox culls backfaces, Blender doesn't | `material.use_backface_culling = True` on every Studio-exported hair/hat/face material |
| Hair spikes through the hat band and crown (Luffy) | hair cards cross the hat surface; the crown is off the head axis | clamp hair verts from just under the brim (z 2.66) to the crown's measured inner radius around the hat's own bbox centre |
| Sash, shirt hem and shorts waist cut into the arms (Luffy) | ring pieces built on Cel Paint radii reach x ±1.2–1.34; arms start at x 1.0 | squeeze x past 0.85 so the widest point is ~1.02–1.06 below z 0.7. A small overlap with the hanging hands stays: the R6 arms touch the torso |

## Shoes: model them, don't project an image

From the user's friend: "make the shoes not as an image but designed into the model". Build the shoes from parts, each on one flat colour patch of the sheet's own sneaker drawing, so it stays one texture:
- sole and tread;
- upper, lofted low at the toe and up to the hem at the ankle;
- mudguard band and strap;
- crossed laces on the instep under the hem;
- side stripe.

Script: `Downloads/r6-izuku/add_shoes.py`.

## Where the fixes live

`Downloads/r6-izuku/polish.py` (arms, torso, bevel, belt) runs last. Build order: `build_izuku.py` → `add_shoes.py` → `add_hair_face.py` → `polish.py` → sweep → `render_eevee.py` → `export.py`.

Luffy (2026-11-24) put the fixes inside the build, so a rebuild can't lose them. The arm pull-in is `pull_in()` in `build_luffy.py`; the hair clamp and culling are in `add_head.py`. Four sweep rounds: hat outline shell → hair through the band (twice: off-centre crown, then cards from under the brim) → sash/hem/waist into the arms.

**What a sweep can't fix on R6:** with the arms hanging, the hands still touch the sash and hem a little, because R6 arms sit flush against the torso (x 1.0). Squeeze the cloth to about x 1.02–1.06. Going narrower puts it inside the torso.

## Limb test fault (Mage d'ombre v10, 2026-12-11)
- A dark gap-shade block between the two sneakers was weighted to the Torso: with a leg swung forward it stayed on
  the ground between the feet. Split such fillers into one half per leg, each weighted to its own leg bone.

Related: [Full pipeline checklist](full-pipeline-checklist.md) · [Photo → sheet](photo-to-sheet-chatgpt.md) · [Hair and face from Studio](hair-face-from-studio-tabby.md)
