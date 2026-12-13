---
tags: [workflow, gotchas]
---
# Gotchas (learned the hard way)

Related: [[Capture and Verification]] · [[Beam Craft]] · [[Lighting and Blend Modes]] · [[Block Structure Contract]]

## Engine
- **StreamingEnabled:** far parts never reach the client → `WaitForChild` hangs. ModelStreamingMode Atomic, park hidden parts near the core.
- **Beam Segments = 1** samples transparency only at the ends; an envelope {1 … 1} is invisible. Use ≥ 10.
- **Beam has no TextureOffset**; `TextureSpeed` defaults to 1; changing speed keeps the offset.
- **`Texture = ""`** beams render nothing.
- **Glass** doesn't render transparent objects behind it (a glass stag inside glass panels vanished).
- **Lit-only materials** (Slate, Marble, Basalt) go black at night.
- **Hidden SelectionBox** still draws unless `SurfaceTransparency = 1`.
- Changing an emitter's `Texture` changes particles already alive.
- `:Emit()` ignores `Enabled`.
- **Stock trail 14191603094** on a ParticleEmitter renders as striped grey squares → streakp 86585352541843.
- **Smoke 12713360200** (and every black-bg texture) needs LightEmission 1.
- **VelocityPerpendicular Size reads ~2×**.
- A wrong flipbook layout shows 4 or 64 tiny frames; a Grid8x8 on a non-flipbook glow draws squares.
- Particles fade-out doesn't fully respect ZOffset.
- `rbxasset://textures/particles/fire_main.dds` doesn't render; use an uploaded flame.
- Attachment `WorldPosition` set **before** parenting = relative to parent → doubled offsets.
- WedgePart is full height at +Z, tapering to −Z; CornerWedgePart peaks need a 180° Y rotation to form a pyramid.
- A Part with a SpecialMesh Sphere follows Part.Size non-uniformly.
- A ForceField MeshPart with TextureID doesn't show the texture as glowing veins.
- `GetDebugId` needs Plugin capability → errors in game scripts; use `HttpService:GenerateGUID` for BindToRenderStep names.
- `MarketplaceService.ProcessReceipt` is set-only (game side).
- Beams depth-test against map geometry; cliffs clip distant effects.
- Sun shadows under a coloured PointLight read as a splotch → CastShadow off.

## Scripts and MCP
- **Never set `.Source` via `execute_luau`** (desyncs the editor). Create/edit scripts with `multi_edit` (className "Script", first edit `old_string ""`), then set `RunContext` with `execute_luau`.
- **RunContext Client scripts run in templates** (ReplicatedStorage) → guard with `IsDescendantOf(workspace)`. Sounds outside workspace play globally.
- **Edit-mode `require` caches modules**: to refresh a kit, `require(kit:Clone())` (build-time kits), or clone/destroy/reparent.
- `execute_luau` needs `datamodel_type` ("Edit" for building); it resets `CameraType` when it returns.
- Edits during Play don't apply to running scripts.
- Client `execute_luau` waits > ~6–8 s kill the play session.
- HttpService to localhost is blocked in some places; big exports (60 KB) → compress (strip defaults, short keys, de-duplicate per-face copies) and store as a ModuleScript via `multi_edit`.
- `string.gsub` returns two values; wrap in parentheses before `table.insert`.
- The user may open menus, press Play or send feedback mid-build — check messages between steps.
- `GetService`/`GetController` fail inside `execute_luau` (fresh framework VM); test via remotes or a direct require.

## Cloning pro blocks
- Pro scripts are empty saveinstance stubs (HTTP 403 comment). Write your own motion.
- Cloned pro emitters keep huge pro sizes → set sizes on big fog layers explicitly.
- A rotated pro Base tilts everything you build on it → `base.CFrame = CFrame.new(base.Position)`.
- Box-shaped pro emitters (ignityx Big FF Cube) make square clouds → Sphere.
- Some pro stacks are explosions, not ambience (eruption Haze, mercury Em3/Bubble, thermos hazeA–F ring sheets) → drop them.
- Texture 100300862060592 fails to load outside the original game.
- 11355872735 is a sprite grid → use with its flipbook layout.

## Composition traps
- Neon spheres = flat toy balls; big Neon balls read solid.
- Opaque flat panels on organic shapes look like paper (wings, petals) → translucent layered membranes.
- Creature heads from blobs are "ewww"; avoid designs that depend on detailed faces unless asked.
- Hex shell "seams" larger than the column cover it completely.
- Thin 1–6 stud quads vanish at distance.
- Spinning long beam spans close into hoops.
- Big ZOffset on edges = floating outlines.
