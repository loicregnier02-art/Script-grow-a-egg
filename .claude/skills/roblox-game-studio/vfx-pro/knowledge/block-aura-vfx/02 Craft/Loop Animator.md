---
tags: [craft, animator, code, luau]
---
# Loop Animator

**VERY IMPORTANT user rule (2026-11-15):** "the blocks script shouldnt be an event, it should be a loop for example spinning and floating, or if it has objects then they orbit around the block." Earlier (2026-11-08): "not every block should have events, some should just be on loop."

Related: [[Block Structure Contract]] · [[Music Rules]] · [[Snippets]] · [[Core Rules]]

## What the loop does
- **Core:** slow spin on 1–2 axes + gentle float/bob (sine on Y, ~1–2 studs, period 3–6 s).
- **Objects around the block** (moons, shards, links, petals, comets, monoliths…): **orbit** the core, each on its own radius, tilt, speed and phase so the motion never looks synced; plus their own slow tumble. Kepler speeds (inner faster) look physical (Event Horizon).
- **Rings / gimbals / halos:** keep rotating on their own axes (gyroscope), optionally with a slow wobble of the axis.
- **Shapes (petals, wings, loops, walls, culms, jaws):** subtle continuous breathing/sway (a few degrees or a few % of radius), never a big open/close.
- **Beams:** TextureSpeed scrolling and small continuous changes are fine.
- Everything is a **continuous function of `now = workspace:GetServerTimeNow()`** (sin/cos/accumulated spin) so every player sees the same pose. Never `% cycle` phase switches.
- **No** timed events, setup → payoff → reset phases, snapping/bursting/closing/opening cycles, camera shake, `fireOnce` beats.

## Contract
- Client `Script` named `<Name>Animator` (or `Motion`), `RunContext = Client`. Create it with `multi_edit` (className "Script", first edit `old_string ""`), then set RunContext via `execute_luau`.
- **Guard first line:** `if not script:IsDescendantOf(workspace) then return end` — RunContext Client scripts run inside ReplicatedStorage templates too (once blasted 34 template sounds + camera shake at every player).
- **Distance cull:** past `cullDistance * scale` skip updates (stop loops).
- **Cleanup** on `Destroying` and on `AncestryChanged` when no longer in workspace: disconnect, unbind, stop music.
- **Prewarm** emitters with `Emit` once on load (only enabled ones).
- **Rest CFrames** stored relative to the root at start (`root.CFrame:ToObjectSpace(part.CFrame)`), so the user can move/resize the block.
- **One `workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)` per frame** on `RenderStepped`. Update every frame — no 30 Hz stepping, no hard fronts; use eased/raised-cosine shapes.
- **Scale-aware:** `scale = root.Size.X / baseSize`; multiply every offset by scale (and on load, if scale ≠ 1: part sizes, emitter Size/Speed, attachment positions, beam widths, light range capped at 60, sound roll-off, trail length).
- Quantize anything that rebuilds sequences (NumberSequence transparency) so it only updates when the value changes.
- Unique `BindToRenderStep` names via `HttpService:GenerateGUID` (`GetDebugId` needs Plugin capability and errors in game scripts).
- The loop does not run in Edit mode → **place every orbiter/mover at its t=0 position when building**, so Edit captures and the index look right.

## Music reactivity
- Loudness may **nudge spin speed / brightness / light / TextureSpeed / TimeScale** — never size, never bursts.
- Simple: `loudness += (math.clamp(music.PlaybackLoudness / 380, 0, 1.4) - loudness) * math.min(dt * 10, 1)`.
- Adaptive (scientific-game blocks): `peak = max(raw, peak − peak·dt·0.07, 5)`; `loudness = raw / peak`, so quiet tracks still drive the full pulse. Smoothed `pulse` (fast) and `energy` (slow). Smoothing for spins: `cur += (target − cur) * 0.07`.
- Aura-style: every emitter's TimeScale, every beam's TextureSpeed and the anim speed follow loudness (clamped 0.11–1.2).

## Loop skeleton (sibling-block snippets, current template)
Orbiters are BaseParts under a folder `Orbiters` with attributes Radius, Tilt (deg), Speed (rad/s), Phase (rad), Height; ring parts under `Rings`.
```lua
local runService = game:GetService("RunService")

local model = script.Parent
if not model:IsDescendantOf(workspace) then return end

local root = model:WaitForChild("Base")
local core = root:WaitForChild("Core")
local music = root:FindFirstChild("Music")
local orbitFolder = root:FindFirstChild("Orbiters")
local ringFolder = root:FindFirstChild("Rings")

local baseSize = 20
local cullDistance = 900
local floatHeight = 1.5
local floatSpeed = 0.9
local coreSpin = 0.35

local connections = {}
local alive = true
local loudness = 0
local spin = 0

local function scale()
	return root.Size.X / baseSize
end

local function collect(container, className)
	local list = {}
	for _, item in container:GetDescendants() do
		if item:IsA(className) then
			table.insert(list, item)
		end
	end
	return list
end

local coreRest = root.CFrame:ToObjectSpace(core.CFrame)

local orbiters = {}
if orbitFolder then
	for _, part in orbitFolder:GetChildren() do
		if part:IsA("BasePart") then
			table.insert(orbiters, {
				part = part,
				radius = part:GetAttribute("Radius") or 40,
				tilt = math.rad(part:GetAttribute("Tilt") or 0),
				speed = part:GetAttribute("Speed") or 0.3,
				phase = part:GetAttribute("Phase") or 0,
				height = part:GetAttribute("Height") or 0,
			})
		end
	end
end

local rings = {}
if ringFolder then
	for index, part in ringFolder:GetChildren() do
		if part:IsA("BasePart") then
			table.insert(rings, {part = part, rest = root.CFrame:ToObjectSpace(part.CFrame), speed = (index % 2 == 0 and -1 or 1) * (0.15 + index * 0.07)})
		end
	end
end

local function prewarm()
	for _, emitter in collect(model, "ParticleEmitter") do
		if emitter.Enabled and emitter.Rate > 0 then
			emitter:Emit(math.clamp(math.floor(emitter.Rate * emitter.Lifetime.Max * 0.5), 1, 15))
		end
	end
end

local function orbitFrame(rootCFrame, entry, now, s)
	local angle = entry.phase + now * entry.speed
	local plane = CFrame.Angles(0, entry.phase, 0) * CFrame.Angles(entry.tilt, 0, 0)
	local offset = plane * CFrame.Angles(0, angle, 0) * CFrame.new(entry.radius * s, entry.height * s + math.sin(now * 0.8 + entry.phase) * s, 0)
	local tumble = CFrame.Angles(now * 0.6 + entry.phase, now * 0.4, now * 0.3)
	return rootCFrame * offset * tumble
end

local function onFrame(dt)
	if not alive then return end
	local camera = workspace.CurrentCamera
	if (camera.CFrame.Position - root.Position).Magnitude > cullDistance * scale() then return end
	local now = workspace:GetServerTimeNow()
	local s = scale()
	local rootCFrame = root.CFrame
	if music then
		loudness += (math.clamp(music.PlaybackLoudness / 380, 0, 1.4) - loudness) * math.min(dt * 10, 1)
	end
	spin += dt * coreSpin * (1 + loudness * 0.4)

	local parts = {core}
	local frames = {rootCFrame * CFrame.new(0, math.sin(now * floatSpeed) * floatHeight * s, 0) * coreRest * CFrame.Angles(now * 0.12, spin, now * 0.07)}
	for _, entry in orbiters do
		table.insert(parts, entry.part)
		table.insert(frames, orbitFrame(rootCFrame, entry, now, s))
	end
	for _, entry in rings do
		table.insert(parts, entry.part)
		table.insert(frames, rootCFrame * entry.rest * CFrame.Angles(0, now * entry.speed, 0))
	end
	workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
end

local function cleanup()
	if not alive then return end
	alive = false
	for _, connection in connections do
		connection:Disconnect()
	end
end

if music then
	if not music.IsLoaded then
		music.Loaded:Wait()
	end
	music:Play()
end
prewarm()

table.insert(connections, runService.RenderStepped:Connect(onFrame))
table.insert(connections, model.Destroying:Connect(cleanup))
table.insert(connections, model.AncestryChanged:Connect(function()
	if not model:IsDescendantOf(workspace) then
		cleanup()
	end
end))
```
Parts that move with the core (detail meshes, overlays) go in `parts` with `coreFrame * rest`. Attachments parented to a moved part follow it automatically.

## OverworldAnimator
Generic, attribute-driven loop animator, `ServerStorage.OverworldAnimator` in the vfx place. Clone it per block (RunContext Client). Used by all Overworld, Lava and void henge blocks.
- **Base attributes:** `BaseSize`, `FloatHeight`, `FloatSpeed`, `CoreSpin`, `Yaw` (slow turn about root Y).
- Parts in `Base.Movers` carry `Mode`:
  - `"orbit"`: `Radius`, `Tilt`, `Speed`, `Phase`, `Height`, `Bob`, `Tumble`
  - `"spin"`: `Speed`, `Sway`, `Bob` (Speed 0 + Phase k·π/3 = hex columns that only bob)
  - `"hinge"`: rotation about local X with `Sway` in radians (jaws, wings, culms, stem, tree)
- Child parts of a mover follow it; every Core descendant part follows the core.
- Spin mover Speed can match the grove `Yaw` (0.025, Phase 0) so root networks stay aligned (Culmora).

## Rigid groups and hinges
- One invisible hinge part per rigid shape (petal, wing, plate, jaw) carrying all its attachments + beams; move only the hinge (no per-frame attachment math). Fill parts store `Rest`/`Hinge` attributes and move with the hinge.
- Shared `Rig` ModuleScript inside the model (aphelion, VantaRig, PharosRig, TesseractMath) used by both the template builder and the motion script, so Edit and Play match.
- Paths: resample a closed curve to even arc length so nodes stay evenly spaced (aphelion dragon: 48 nodes, 7 attachments per node, Axis = tangent, CurveSize = segment ÷ 3).

## Old event skeleton (historical, do not use for blocks)
The September blocks used `cycleIndex = floor(now / cycleLength)`, `cycleTime = now % cycleLength`, `fireOnce(key, cycleIndex, fn)` for one-shots, camera shake bound at `Camera.Value + 1`, debug hooks like `<Name>DebugTime` workspace attributes, and `TestClimax`/`Align` attributes. Remove debug hooks before porting.
