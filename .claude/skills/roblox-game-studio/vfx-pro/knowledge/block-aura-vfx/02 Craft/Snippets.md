---
tags: [craft, code, luau, snippets]
---
# Snippets (execute_luau, datamodel_type "Edit")

Structure-only Luau for the Studio MCP. Script **source** is never set from Luau — use `multi_edit`. Replace names as needed. Loop animator template: [[Loop Animator]].

Related: [[Beam Craft]] · [[Sibling and Merge Workflow]] · [[Particle Craft]]

## studyBlock — counts, hierarchy, beam + emitter recipes
```lua
local m = workspace.iris
local out = {}
local cf, size = m:GetBoundingBox()
table.insert(out, "bbox " .. tostring(size) .. " at " .. tostring(cf.Position))
local function dump(inst, depth)
	if depth > 3 then return end
	for _, c in inst:GetChildren() do
		if not (c:IsA("ParticleEmitter") or c:IsA("Beam") or c:IsA("Attachment") or c:IsA("WeldConstraint") or c:IsA("Constraint")) then
			local extra = ""
			if c:IsA("BasePart") then extra = " size " .. tostring(c.Size) .. " " .. c.Material.Name .. " t" .. c.Transparency .. (c:IsA("MeshPart") and (" mesh " .. (c.MeshId:match("%d+") or "")) or "") end
			local e, b = 0, 0
			for _, x in c:GetDescendants() do if x:IsA("ParticleEmitter") then e += 1 elseif x:IsA("Beam") then b += 1 end end
			table.insert(out, string.rep("  ", depth) .. c.Name .. " [" .. c.ClassName .. "]" .. extra .. " E" .. e .. " B" .. b)
			if #c:GetChildren() < 30 then dump(c, depth + 1) end
		end
	end
end
dump(m, 0)
local groups = {}
for _, b in m:GetDescendants() do
	if b:IsA("Beam") then
		local key = b.Parent.Name .. " | " .. (b.Texture:match("%d+") or "") .. " fc" .. tostring(b.FaceCamera) .. " w" .. math.floor(b.Width0) .. "/" .. math.floor(b.Width1) .. " le" .. b.LightEmission .. " br" .. b.Brightness
		groups[key] = (groups[key] or 0) + 1
	end
end
for k, v in groups do table.insert(out, "B " .. k .. " x" .. v) end
for _, e in m:GetDescendants() do
	if e:IsA("ParticleEmitter") then
		table.insert(out, "P " .. e.Parent.Name .. "/" .. e.Name .. " " .. e.Texture:match("%d+") .. " le" .. e.LightEmission .. " br" .. e.Brightness .. " " .. e.Orientation.Name .. " rate " .. e.Rate)
	end
end
return table.concat(out, "\n")
```
`string.gsub` returns two values — wrap in parentheses before `table.insert`.

## cloneAndStrip
```lua
local m = workspace.desolate:Clone()
m.Name = "NewName"
m.Parent = workspace
m:PivotTo(CFrame.new(3000, 200, -2000))
for _, d in m:GetDescendants() do
	if d:IsA("WeldConstraint") or d:IsA("Weld") or d:IsA("Constraint") or d:IsA("LuaSourceContainer") or d:IsA("Sound") then d:Destroy() end
end
for _, d in m:GetDescendants() do
	if d:IsA("BasePart") then
		d.Anchored = true
		d.CanCollide = false
		d.CanTouch = false
		d.CastShadow = false
		d.CanQuery = d == m.Base
	end
end
m.PrimaryPart = m.Base
m.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
```

## retint (keep value, swap hue, scale saturation)
```lua
local targetHue, satScale = 0.585, 1
local function shift(c)
	local h, s, v = c:ToHSV()
	if s < 0.05 then return c end
	return Color3.fromHSV(targetHue, math.min(s * satScale, 1), v)
end
for _, d in m:GetDescendants() do
	if d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Trail") then
		local pts = {}
		for _, k in d.Color.Keypoints do table.insert(pts, ColorSequenceKeypoint.new(k.Time, shift(k.Value))) end
		d.Color = ColorSequence.new(pts)
	elseif d:IsA("BasePart") or d:IsA("Light") then
		d.Color = shift(d.Color)
	elseif d:IsA("Texture") or d:IsA("Decal") then
		d.Color3 = shift(d.Color3)
	end
end
```
For luminance preservation, additionally scale RGB by lum(old) ÷ lum(new) (lum = 0.2126R + 0.7152G + 0.0722B), and fix warm/green results by hand (see [[Particle Craft#Every texture keeps its own settings]]).

## copyBeamSettings — give new beams the pro curve of the same texture
```lua
local ref = {}
for _, b in workspace.iris:GetDescendants() do
	if b:IsA("Beam") then
		local id = b.Texture:match("%d+")
		if id and not ref[id] then ref[id] = b end
	end
end
local function styleLike(beam)
	local r = ref[beam.Texture:match("%d+")]
	if not r then return end
	beam.Transparency = r.Transparency
	beam.TextureMode = r.TextureMode
	beam.TextureLength = r.TextureLength
	beam.TextureSpeed = r.TextureSpeed
	beam.LightEmission = r.LightEmission
end
```

## ringRig — hoop of shared-attachment beams on an anchor part
```lua
local function buildRing(anchor, radius, segments, texture, width)
	local dTheta = math.pi * 2 / segments
	local curve = 4 / 3 * math.tan(dTheta / 4) * radius
	local atts = {}
	for k = 0, segments - 1 do
		local th = k * dTheta
		local radial = Vector3.new(math.cos(th), 0, math.sin(th))
		local tangent = Vector3.new(-math.sin(th), 0, math.cos(th))
		local a = Instance.new("Attachment")
		a.CFrame = CFrame.fromMatrix(radial * radius, tangent, Vector3.yAxis)
		a.Parent = anchor
		atts[k] = a
	end
	for k = 0, segments - 1 do
		local b = Instance.new("Beam")
		b.Attachment0, b.Attachment1 = atts[k], atts[(k + 1) % segments]
		b.Texture = "rbxassetid://" .. texture
		b.FaceCamera = false
		b.LightInfluence = 0
		b.LightEmission = 1
		b.Width0, b.Width1 = width, width
		b.CurveSize0, b.CurveSize1 = curve, curve
		b.Segments = 6
		b.Parent = anchor
	end
end
```
For a crossed ring (visible from every angle) build a second set with `fromMatrix(pos, tangent, radial)`. Use 4 segments per circle for smooth joints.

## columnRig — twisting funnel / jet
```lua
local function ringFrame(theta, radius, height)
	local radial = Vector3.new(math.cos(theta), 0, math.sin(theta))
	local tangent = Vector3.new(-math.sin(theta), 0, math.cos(theta))
	return CFrame.fromMatrix(radial * radius + Vector3.new(0, height, 0), radial, tangent)
end
for k = 1, count do
	local th = (k - 1) / count * math.pi * 2
	local a0 = Instance.new("Attachment")
	a0.CFrame = ringFrame(th, r0, y0)
	a0.Parent = anchor
	local a1 = Instance.new("Attachment")
	a1.CFrame = ringFrame(th + twist, r1, y1)
	a1.Parent = anchor
	local b = Instance.new("Beam")
	b.Attachment0, b.Attachment1 = a0, a1
	b.FaceCamera = false
	b.Width0 = math.pi * 2 * r0 / count * 1.2
	b.Width1 = math.pi * 2 * r1 / count * 1.2
	b.Parent = anchor
end
```

## bezierLoop — one-piece field line between two poles
```lua
local outward = Vector3.new(math.cos(phi), 0, math.sin(phi))
local side = Vector3.new(-math.sin(phi), 0, math.cos(phi))
local top = Instance.new("Attachment")
top.CFrame = CFrame.fromMatrix(Vector3.new(0, 10, 0), (outward + Vector3.yAxis * lift).Unit, side)
top.Parent = anchor
local bottom = Instance.new("Attachment")
bottom.CFrame = CFrame.fromMatrix(Vector3.new(0, -10, 0), (-outward + Vector3.yAxis * lift).Unit, side)
bottom.Parent = anchor
local b = Instance.new("Beam")
b.Attachment0, b.Attachment1 = top, bottom
b.CurveSize0, b.CurveSize1 = reach, reach
b.Segments = 40
b.FaceCamera = true
b.Parent = anchor
```

## exactBezier — any cubic as one beam
```lua
local function bezierBeam(parent, p0, p1, p2, p3, widthDir)
	local a0 = Instance.new("Attachment")
	a0.Parent = parent
	a0.WorldCFrame = CFrame.fromMatrix(p0, (p1 - p0).Unit, widthDir)
	local a1 = Instance.new("Attachment")
	a1.Parent = parent
	a1.WorldCFrame = CFrame.fromMatrix(p3, (p3 - p2).Unit, widthDir)
	local b = Instance.new("Beam")
	b.Attachment0, b.Attachment1 = a0, a1
	b.CurveSize0 = (p1 - p0).Magnitude
	b.CurveSize1 = (p3 - p2).Magnitude
	b.FaceCamera = false
	b.Segments = 30
	b.Parent = parent
	return b
end
```
(`widthDir` must be perpendicular to the tangent; parent first, then set world frames.)

## musicUniqueCheck
```lua
local id = "1840932200"
for _, d in game:GetDescendants() do
	if d:IsA("Sound") and d.SoundId:find(id, 1, true) then return "USED " .. d:GetFullName() end
end
```

## captureCamera (Edit)
```lua
game.Selection:Set({})
local model = workspace.Void.EventHorizon
game:GetService("ContentProvider"):PreloadAsync({model})
for _, e in model:GetDescendants() do
	if e:IsA("ParticleEmitter") and e.Enabled then e:Emit(math.clamp(math.floor(e.Rate * e.Lifetime.Max * 0.5), 1, 15)) end
end
local cam = workspace.CurrentCamera
cam.CameraType = Enum.CameraType.Scriptable
local cf = CFrame.lookAt(model:GetPivot().Position + Vector3.new(180, 70, 180), model:GetPivot().Position)
for _ = 1, 30 do
	cam.CFrame = cf
	task.wait(0.15)
end
```
Then call `screen_capture` **without camera params**. See [[Capture and Verification]].

## playCapture (only if the user isn't driving Play)
Server: `player.ReplicationFocus = model.Base`, anchor HRP, `character:PivotTo(near)`. Client: `RunService:BindToRenderStep("CaptureHold", Enum.RenderPriority.Camera.Value + 5, function() camera.CFrame = target end)` (some places need `RenderPriority.Last`), `task.wait(15)`, then `screen_capture` without camera params. Unbind afterwards. Keep Client `execute_luau` waits ≤ ~6–8 s or the play session dies.
