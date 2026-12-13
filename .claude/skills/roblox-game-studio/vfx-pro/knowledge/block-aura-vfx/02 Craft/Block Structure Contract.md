---
tags: [craft, structure, hierarchy]
---
# Block Structure Contract

Related: [[Loop Animator]] · Porting to the Game · [[Core Style]] · [[Gotchas]]

## Hierarchy
```
workspace.<Map folder>.<Name>   (Model, ModelStreamingMode = Atomic, PrimaryPart = root)
├─ Base / <Name>   (Part: root, invisible, anchored, cube of BaseSize 8/10/14/20/26/30; its size defines scale; the ONLY CanQuery part)
│  ├─ Center / Core          hero cube: inner part + ForceField shell, edge attachments + beams, face plates
│  ├─ Orbiters / Movers      orbiting parts with motion attributes
│  ├─ Rings / Gimbals        rotating anchor parts with shared-attachment beam rings
│  ├─ Atmosphere             invisible emitter volume 2–3× the block (far ambient layer)
│  ├─ Haze clusters          compact layered haze parts on the structure
│  └─ Music (Sound)          the one track
└─ <Name>Animator  (Script, RunContext = Client, guarded)
```
- Name groups by role (Core, Corners ×8, Surface ×6, Shards, Ring, Atmosphere, Outer, Spinners). Pros nest attachments (lucid 5 levels deep) so a sub-tree moves as a unit; one Holder/Folder per beam group (`Beams1..8`, `Effect1..7`, `Flow1..4`), pairs named `Start`/`Finish`.
- All parts: `Anchored`, `CanCollide = false`, `CanTouch = false`, `CanQuery = false`, `CastShadow = false` (only the root may be queryable). Massless doesn't matter for anchored blocks.
- Store per-part motion data as **attributes** (Radius, Speed, Phase, Tilt, Mode…) so the animator is data-driven.
- **Sibling names must be unique.** A Sound "Collision" next to a Folder "Collision" made `WaitForChild` return the wrong one and froze the animator.
- **Always set `PrimaryPart = root`** and `root.PivotOffset = identity`; check `m:GetPivot():ToObjectSpace(root.CFrame)` is identity. (Hollowheart's WorldPivot was 1,782 studs off so it never appeared in the index; Echolith/Dripstone were tipped over.)
- If a cloned pro Base is rotated, set `base.CFrame = CFrame.new(base.Position)` before building (Snapjaw came out tilted).
- `ModelStreamingMode = Atomic`, and park hidden parts near the core: StreamingEnabled never sends far parts, so `WaitForChild` hangs.
- Anchor beam ends on root attachments: invisible helper parts inflate `GetExtentsSize`.
- Templates (meshes, haze stacks) live in `ServerStorage` (e.g. `VinculumLinkPair`, `ObsidianShard`, `LavaHaze`, `DiamondTemplate`).
- Backups: `ServerStorage.BlockBackups["<Name> (old)"]` / `"(v1)"` before big reworks; disable rather than delete when decluttering (keep a `V4Enabled`/`BrV4` attribute with the old value).

## Pro block anatomy patterns (for structure ideas)
- caverna: ForceField core; `Holder` → 8 corner attachments → edge beams; scene of Slate rock MeshParts + mine entrance + beam-drawn crystals and flowers; `Outer` (117×125×100) carries far haze.
- primordial: Neon #111111 T0.5; `Shards` (32 atts, spin), `Ring` (32), `Corners` ×8 (3 emitters each), `Pulsar` jets, `Debris`, `Core` (Glow/Aura/Noise/DarkMist/Shine/Symbol), `Surface`/`Surface2` per face. One role per group.
- euphoria: Block1 inside tilted Block2; `BlockDetailing` 12 Neon edge MeshParts × 3 emitters; per-face beam folders; trails on attachments draw swirls as it spins; VFX1–4 = 133–205-stud ForceField atmosphere shells.
- Full deep dives: [[Block Anatomy]].

## Constraint motion (pro blocks; scripts were empty stubs)
- An unanchored hub welded orbiters + **CylindricalConstraint** (AngularActuatorType Motor, MotorMaxTorque inf, LimitsEnabled, AngularVelocity = speed, InclinationAngle tilts the axis). PrismaticConstraint + AlignPosition (Responsiveness 5–20 floaty, 100–200 tight) hold orbiters at a radius with lag.
- AngularVelocity feel (rad/s): glacial 0.05–0.25, calm 0.3–1.0, standard 1.0–2.5 (−1.5 most common), energetic 3–7, frantic 9–17. Pair opposite signs on nested rings; apex blocks mix 3–6 speeds.
- **For our blocks use the anchored BulkMoveTo animator instead** (constraints get deleted in the strip step). See [[Motion and Constraints]].
