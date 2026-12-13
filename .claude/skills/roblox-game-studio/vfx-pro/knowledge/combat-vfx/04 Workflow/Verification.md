---
tags: [workflow, verification]
---
# Verification: seeing the effect

← [[00 START HERE]]

## Freeze-frame posing (the core technique)
`screen_capture` runs 1–5 s after your code returns, so a playing effect is gone or cleaned up by then. **Pose it** instead:
1. Clone the template into a temporary folder (Archivable false). Don't use `VfxPlayer.play`, because its Debris cleanup removes it.
2. `task.wait(0.3–0.5)` so textures load, then call `vfxPlayer.emit(clone)`.
3. `task.wait(t)` for the moment you want (0.1 burst · 0.3 development · 1.0 aftermath).
4. Set every emitter's `TimeScale = 0`, `Enabled = false`, and clear the `EmitCount` / `EmitDuration` attributes, so delayed layers don't fire later.
5. `screen_capture` from a fixed camera. Then destroy the folder.

Beams animated by code keep moving while frozen. For blade sweeps, add a `speed` option (e.g. 0.02) to slow the module down, or pose the beam statically by setting its transparency yourself.

## Camera
- 3/4 view, 25–40 studs away, slightly above the hit height.
- Watch out for flat VelocityPerpendicular rings: they're invisible edge-on from a low camera.
- Make sure the camera isn't inside a part (big walls), and keep the effect above the baseplate. Its top is often y = 8.

## Lighting check
Check daylight **and** a dark scene. For a dark preview, back up the Lighting values (Brightness, ClockTime, Ambient, OutdoorAmbient, ExposureCompensation, Atmosphere Density/Color/Decay/Offset) as attributes on a Configuration in ServerStorage. Set ClockTime 0, Brightness 1, ambient ~70 grey, Atmosphere Density .45 with dark colours. Capture, then **restore it exactly**. Never leave the user's lighting changed.

## Looking at many effects (gallery)
`Tools/PackGalleryTool.lua` `.page(folder, {indices}, freezeAt, spacing)` lays out three clones in a row at (700, 30, 400) with spacing ~46, fires them and freezes them. Put a mid-grey backdrop part behind. Tag the source templates with a `StudyIndex` attribute first.

## Texture boards
To *see* textures before choosing: a 60×50 part with a SurfaceGui (CanvasSize 1200×1000, `Face` = the side facing the camera; Back when the camera is at +Z), a UIGridLayout of 190 px cells, an ImageLabel per id plus a label. Wait about 3 s, then capture from about 38 studs.

## What to look for
- **White blob in the centre**: overexposure. See [[Colour Light and Fire]].
- **Layer invisible**: wrong orientation/direction, too small, or a failed texture (check the console for "not approved").
- **Square/blocky artifacts**: a texture with hard edges (e.g. `18456951207` wisp), or beam segment joints.
- **Cartoony smoke**: swap to a realistic texture ([[Smoke and Atmosphere]]).
- **Water/debris floating at the apex**: gravity too weak for the launch speed, or lifetime too short.
- **Lens streak pointing up**: FacingCameraWorldUp makes it vertical; use FacingCamera with Rotation 0.
