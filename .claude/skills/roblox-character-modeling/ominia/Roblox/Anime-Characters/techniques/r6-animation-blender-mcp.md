---
title: R6 animations by script (Blender MCP)
date: 2026-11-22
tags: [technique, blender, blender-mcp, r6, animation, rigging, python]
---

# R6 animations by script (Blender MCP)

Keyframing an R6 rig's idle, run, jump and walk from Python. Worked out on 2026-11-22 for the orange-jacket character. Not from a video; the vault has no animation source yet. Script: `C:\Users\kx\Downloads\r6-orange-zip-jacket\build_animations.py` (run in Blender with `exec(open(path).read())`).

![Naruto-style run, side view: frames 1, 5, 9, 13](../assets/orange-zip-jacket/anim-naruto-run.jpg)

## The rig

`r6Rig` from `roblox-r6-rigged.zip`:
- **Torso** is the root, at the waist (0, 0, 0).
- **Head** pivots at (0, 0, 2).
- **Arms** pivot at the shoulder top corner (±1, 0, 2).
- **Legs** pivot at the hip (±0.5, 0, 0).
- Everything is parented to Torso. Character's left is +X, forward is **−Y**, up is +Z.

Clothing, hair and add-ons each follow one bone through a vertex group and an Armature modifier, so they animate with no extra work.

## Posing in plain terms

Write each pose in armature space, then convert it to the bone's local rotation: `q_local = R⁻¹ · q_armature · R`, where R is the bone's rest rotation (`bone.matrix_local`). Signs on this rig:

| Motion | Rotation |
|---|---|
| Arm or leg swings forward | about X, negative |
| Arm or leg swings back | about X, positive |
| Torso leans forward | about X, positive |
| Arm out to the side | about Y: left arm negative, right arm positive |

Torso bob and jump height are keyed on the Torso bone's location (converted with the inverse rest rotation, because the bone's local Y points up).

**Legs are children of the torso.** A 32° forward lean also tips both legs 32° back, which floats the feet behind the body. Offset every leg key by −lean. Arm angles add to the lean the same way: on a 32° lean, 50° of arm-back already reads as arms trailing horizontally; 78° pointed them up.

## The four actions (24 fps, in place)

| Action | Frames | Key idea |
|---|---|---|
| Idle | 72, loop | breathing bob 0.03, torso ±1.5°, arms drift a few degrees out, slight head turn |
| NarutoRun | 16, loop | torso leaned 32°, head up −24°, **arms straight back ~50° and slightly out, barely moving**, legs ±55° (offset by the lean), bob and hip twist |
| Jump | 36, one shot | anticipation crouch with arms back (6) → take-off with arms up (10) → apex at +2.4 (16) → falling with arms out (23) → landing squash (28) → settle |
| SlowWalk | 48, loop | legs ±22°, arms ±16° opposite, 4° hip twist, small bob |

Cycles are built from four keys of a two-step cycle (contact, pass, contact, pass) plus a closing key equal to the first; Bezier keys, with a Cycles F-curve modifier on the loops. Each action has a fake user and its own muted NLA track, and Idle is the active action. Switch by setting `r6Rig.animation_data.action`.

![Jump keys](../assets/orange-zip-jacket/anim-jump.jpg)

![Slow walk](../assets/orange-zip-jacket/anim-slow-walk.jpg)

## Not done here

Export to Roblox (the Animation Editor import for each action), and hand-polishing the arcs in the Graph Editor.

Related: [3D cloth pieces](r6-3d-cloth-pieces-blender-mcp.md) · [Export to Roblox](roblox-export-import.md) · [Full pipeline checklist](full-pipeline-checklist.md)
