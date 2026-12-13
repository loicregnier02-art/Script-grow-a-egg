---
tags: [runtime]
---
# Emit Convention and Runtime

← [[00 START HERE]] · code: `03 Runtime/VfxPlayer.lua`, `03 Runtime/FireballPlayer.lua`

## Template shape
- One anchored, invisible `Part` (CanCollide, CanQuery and CanTouch false) is the root.
- `Attachment`s under it, e.g. **Core** at hit height and **Ground** at the floor.
- Emitters, beams and trails under the attachments, or directly on the part when the emission shape should use the part's size (Disc/Box).
- Templates live in `ReplicatedStorage.CombatVfx`. Every emitter has `Enabled = false`.

## Attributes (all packs use these)
| Attribute | On | Meaning |
|---|---|---|
| `EmitCount` | ParticleEmitter | `:Emit(n)` on play |
| `EmitDelay` | any | wait before firing |
| `EmitDuration` | emitter/beam/trail | >0 means `Enabled = true` for that many seconds (streams, beams, trails) |
| `TimeScale_Start/End/Duration` | emitter | tween TimeScale (slow-mo ramp) |
| `FlashBrightness`, `FlashTime` | PointLight | flash, then tween to 0 |
| `Stream` (vault convention) | emitter/trail | continuous layer of a projectile; the player module enables it |

## VfxPlayer API
- `vfxPlayer.play(template, cframe, {scale, parent})` clones, places, scales, emits, and cleans up with Debris after the longest lifetime.
- `vfxPlayer.emit(root)` fires an already placed clone and returns its longest duration.
- `vfxPlayer.scale(root, s)` scales sizes, speeds, accelerations, offsets, beams and light.
- `vfxPlayer.impactFrame(hold)` is a ColorCorrection punch (Saturation −1, Brightness −1, Contrast 6 for ~0.075 s).

## Where to run
Fire VFX on the **client** for each player (send the cframe in a remote). For previews, a server Script loop is fine. In Edit mode, run loops from `execute_luau` with a token attribute ([[Studio Workflow#Edit-mode loop]]).

## Projectiles
See `FireballPlayer.lua`. It clones the projectile, enables its `Stream` layers, moves it along a lerp each frame, disables the streams on arrival, destroys it 1.2 s later, then plays the explosion at the target.
