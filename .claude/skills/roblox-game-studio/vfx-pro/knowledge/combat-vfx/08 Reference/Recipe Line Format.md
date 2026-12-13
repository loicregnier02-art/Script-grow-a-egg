---
tags: [combat-vfx, reference]
updated: 2026-11-25
---
# Recipe Line Format

Produced by `Tools/recipe.py`. ← [[00 START HERE]]

`@(x,y,z)` is the parent Attachment's position, and `@part(size)` means the emitter sits directly on a part.
`Name [textureId] …` is a ParticleEmitter. `BEAM`/`TRAIL` lines are beams and trails.

| Key | Property |
|---|---|
| L | Lifetime min-max |
| Sz / T / Sq | Size / Transparency / Squash NumberSequence `(time:value~envelope …)`. A single number means constant |
| C | Color, as hex, or `a>b>c` for a sequence |
| Spd / Spread | Speed range / SpreadAngle x,y |
| Or | Orientation: Cam (default, omitted), CamUp, VelPar, VelPerp |
| Sh | Shape/ShapeInOut/ShapeStyle, e.g. `Box/out/vol`, `Disc/out/vol` |
| Dir | EmissionDirection when not Top |
| Rot / RotSpd | Rotation / RotSpeed |
| Drag, Acc | Drag, Acceleration |
| LE / Br / LI | LightEmission / Brightness / LightInfluence (LI is shown only when ≠0) |
| Z | ZOffset |
| Locked | LockedToPart |
| TS | TimeScale |
| FB | FlipbookLayout/Mode/framerate. With oneshot the framerate is ignored and the sheet plays across the lifetime |
| Rate / off | Rate when enabled / `off` = Enabled false (burst-only) |
| `{Count Delay Duration tsStart tsEnd tsDuration}` | attributes EmitCount, EmitDelay, EmitDuration, TimeScale_* |
| BEAM `W a>b` | Width0>Width1, `Curve` = CurveSize0/1, `A0/A1` attachment positions, `Seg`, `FaceCam` |
| `Tex=mode/L/Spd` | TextureMode / TextureLength / TextureSpeed |
| TRAIL `Life WS MinLen` | Lifetime, WidthScale, MinLength |
