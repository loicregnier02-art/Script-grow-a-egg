--!strict
-- VFX.luau (ReplicatedStorage.Shared.VFX) — CLIENT-side anime / battlegrounds effect player.
-- Server never spawns effects: it fires ONE RemoteEvent ("FX", recipe, cframe, extra...) to all clients,
-- each client runs VFX.play(recipe, cf, ...). New abilities = new entries in VFX.RECIPES (game-side module).
--
-- LOOK RULES (why the old effects looked like "weird circles and threads"):
--  * Never a solid Neon sphere/cylinder alone. Every effect = 3-6 LAYERS of TEXTURED sprites:
--    core flash (white, 0.05s) + coloured shape (slash/impact/ring) + secondary (sparks/wind) + residue (smoke/dust/decal).
--  * Flat world sprites (slashes, ground rings, magic circles) = ONE particle with Orientation
--    VelocityPerpendicular (VFX.sprite): additive glow, perfect alpha, no mesh upload needed.
--  * Sparks are STRETCHED (VelocityParallel + Squash), smoke is a FLIPBOOK with LightEmission 0.
--  * Timing: fast in (0.03-0.08s), slow out (0.3-0.8s). Scale overshoots then settles. Everything fades.
-- Textures come from scripts/tools/vfx_textures.py, uploaded, ids in Config.Assets.Images[name].
local TweenService = game:GetService("TweenService")
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Debris = game:GetService("Debris")

local Assets = require(ReplicatedStorage.Shared.Config.Assets) :: any
local VFX = {}
local camera = workspace.CurrentCamera
local folder = Instance.new("Folder")
folder.Name = "ClientVFX"
folder.Parent = workspace

-- texture name ("slash_red") -> asset id; raw "rbxassetid://" strings pass through.
function VFX.tex(name: string): string
	if string.find(name, "://") then
		return name
	end
	local id = Assets.Images and Assets.Images[name]
	if not id then
		warn("[VFX] missing image " .. name)
	end
	return id or ""
end

local function tween(inst: Instance, t: number, props: { [string]: any }, style: Enum.EasingStyle?, dir: Enum.EasingDirection?)
	local tw = TweenService:Create(inst, TweenInfo.new(t, style or Enum.EasingStyle.Quad, dir or Enum.EasingDirection.Out), props)
	tw:Play()
	return tw
end
VFX.tween = tween

-- Sequence sugar: 0.5 -> constant; {{0, 1}, {0.3, 2}, {1, 0}} -> keypoints (time, value).
local function seq(v: any, color: boolean?): any
	if typeof(v) ~= "table" then
		return if color then ColorSequence.new(v) else NumberSequence.new(v)
	end
	local kps = {}
	for _, k in v do
		table.insert(kps, if color then ColorSequenceKeypoint.new(k[1], k[2]) else NumberSequenceKeypoint.new(k[1], k[2]))
	end
	return if color then ColorSequence.new(kps) else NumberSequence.new(kps)
end
local SEQ = { Size = false, Transparency = false, Squash = false, Color = true }
local function range(v: any): any
	return if typeof(v) == "number" then NumberRange.new(v) elseif typeof(v) == "table" then NumberRange.new(v[1], v[2]) else v
end
local RANGES = { Lifetime = true, Speed = true, Rotation = true, RotSpeed = true }

-- Invisible anchored carrier part.
function VFX.carrier(cf: CFrame, size: Vector3?): Part
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.Transparency, p.Size, p.CFrame = 1, size or Vector3.one * 0.2, cf
	p.Parent = folder
	return p
end

-- ParticleEmitter from a plain table. Texture accepts an Images key. Rate 0 (burst) by default.
-- Extra keys: Emit = n (emit now), Flipbook = true (Grid4x4 OneShot).
function VFX.particles(parent: Instance, p: { [string]: any }): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Rate, e.LightEmission, e.LightInfluence, e.EmissionDirection = 0, 1, 0, Enum.NormalId.Top
	for k, v in p do
		if k == "Emit" then
			continue
		elseif k == "Flipbook" then
			e.FlipbookLayout, e.FlipbookMode = Enum.ParticleFlipbookLayout.Grid4x4, Enum.ParticleFlipbookMode.OneShot
		elseif k == "Texture" then
			e.Texture = VFX.tex(v)
		elseif SEQ[k] ~= nil then
			(e :: any)[k] = seq(v, SEQ[k])
		elseif RANGES[k] then
			(e :: any)[k] = range(v)
		else
			(e :: any)[k] = v
		end
	end
	e.Parent = parent
	if p.Emit then
		e:Emit(p.Emit)
	end
	return e
end

-- ONE flat textured sprite lying in the plane whose normal is cf.UpVector (slash, ring, magic circle,
-- ground wave). size = {{0, s0}, {.15, s1}, {1, s2}}; facing=true -> camera-facing instead (impact stars);
-- flip=true -> 4x4 flipbook texture (fire/smoke/aura/energy_flipbook); light=0 keeps dark ink outlines dark.
function VFX.sprite(cf: CFrame, tex: string, o: { [string]: any }): ParticleEmitter
	local p = VFX.carrier(cf)
	local life = o.life or 0.4
	local e = VFX.particles(p, {
		Texture = tex,
		Lifetime = life,
		Speed = 0.01,
		Orientation = if o.facing then Enum.ParticleOrientation.FacingCamera else Enum.ParticleOrientation.VelocityPerpendicular,
		Size = o.size or { { 0, 2 }, { 0.15, 8 }, { 1, 10 } },
		Transparency = o.alpha or { { 0, 0 }, { 0.6, 0.2 }, { 1, 1 } },
		Color = o.color or Color3.new(1, 1, 1),
		Rotation = o.rot or 0,
		RotSpeed = o.spin or 0,
		LightEmission = o.light or 1,
		Brightness = o.bright or 1,
		ZOffset = o.z or 0,
		Squash = o.squash or 0,
		Flipbook = o.flip or nil,
		Emit = 1,
	})
	Debris:AddItem(p, life + 0.1)
	return e
end

-- Burst of particles from a point (sparks, smoke, blood, dust...). preset = VFX.PRESETS[name] merged with o.
VFX.PRESETS = {
	sparks = { Texture = "spark_gold", Emit = 14, Lifetime = { 0.15, 0.35 }, Speed = { 40, 90 }, Drag = 6,
		SpreadAngle = Vector2.new(180, 180), Orientation = Enum.ParticleOrientation.VelocityParallel,
		Size = { { 0, 0.5 }, { 1, 0 } }, Squash = { { 0, 3 }, { 1, 1 } }, Brightness = 2 },
	smoke = { Texture = "smoke_flipbook", Flipbook = true, Emit = 8, Lifetime = { 0.7, 1.2 }, Speed = { 6, 16 }, Drag = 4,
		SpreadAngle = Vector2.new(180, 30), Size = { { 0, 3 }, { 1, 9 } }, Transparency = { { 0, 0.2 }, { 1, 1 } },
		Color = Color3.fromRGB(120, 116, 124), LightEmission = 0, LightInfluence = 0.6, RotSpeed = { -40, 40 }, Rotation = { 0, 360 } },
	dust = { Texture = "dust", Emit = 10, Lifetime = { 0.5, 0.9 }, Speed = { 15, 30 }, Drag = 5, SpreadAngle = Vector2.new(80, 5),
		Size = { { 0, 2 }, { 1, 6 } }, Transparency = { { 0, 0.3 }, { 1, 1 } }, Color = Color3.fromRGB(200, 190, 170), LightEmission = 0 },
	fire = { Texture = "fire_flipbook_red", Flipbook = true, Emit = 10, Lifetime = { 0.4, 0.7 }, Speed = { 10, 25 }, Drag = 5,
		SpreadAngle = Vector2.new(180, 180), Size = { { 0, 2 }, { 1, 5 } }, Acceleration = Vector3.new(0, 12, 0), Rotation = { 0, 360 } },
	wind = { Texture = "wind", Emit = 2, Lifetime = 0.35, Speed = 0.01, Size = { { 0, 3 }, { 1, 14 } },
		Transparency = { { 0, 0.15 }, { 1, 1 } }, Rotation = { 0, 360 }, RotSpeed = { 200, 400 } },
	blood = { Texture = "blood", Emit = 6, Lifetime = { 0.4, 0.7 }, Speed = { 15, 30 }, SpreadAngle = Vector2.new(40, 40),
		Acceleration = Vector3.new(0, -80, 0), Size = { { 0, 0.8 }, { 1, 0.4 } }, LightEmission = 0, Rotation = { 0, 360 } },
	embers = { Texture = "glow", Emit = 20, Lifetime = { 0.8, 1.6 }, Speed = { 3, 10 }, SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, 8, 0), Size = { { 0, 0.3 }, { 1, 0 } }, Color = Color3.fromRGB(255, 120, 60), Brightness = 3 },
}
function VFX.emit(preset: string, cf: CFrame, o: { [string]: any }?): ParticleEmitter
	local p = VFX.carrier(cf)
	local cfg = table.clone(VFX.PRESETS[preset])
	for k, v in o or {} do
		cfg[k] = v
	end
	local e = VFX.particles(p, cfg)
	Debris:AddItem(p, 3)
	return e
end

-- Translucent ForceField dome (wind dome / shockwave shell). Built-in material looks like swirling energy.
function VFX.dome(cf: CFrame, color: Color3, size: number, t: number, material: Enum.Material?)
	local s = Instance.new("Part")
	s.Shape, s.Anchored, s.CanCollide, s.CanQuery, s.CanTouch, s.CastShadow = Enum.PartType.Ball, true, false, false, false, false
	s.Material, s.Color, s.Size, s.CFrame = material or Enum.Material.ForceField, color, Vector3.one * size * 0.2, cf
	s.Parent = folder
	tween(s, t, { Size = Vector3.one * size, Transparency = 1 }, Enum.EasingStyle.Quint)
	Debris:AddItem(s, t + 0.05)
end

-- Ground crater: ring of tilted rocks (ground material/colour) that pop up then sink, + flying debris.
local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.FilterDescendantsInstances = { folder }
function VFX.crater(pos: Vector3, radius: number, count: number?, debris: number?)
	local hit = workspace:Raycast(pos + Vector3.new(0, 4, 0), Vector3.new(0, -12, 0), rayParams)
	if not hit then
		return
	end
	local mat, col = hit.Material, (hit.Instance :: BasePart).Color
	local n = count or 12
	for i = 1, n do
		local a = (i / n) * math.pi * 2 + math.random() * 0.3
		local s = radius * (0.25 + math.random() * 0.2)
		local r = Instance.new("Part")
		r.Anchored, r.CanCollide, r.CanQuery, r.CanTouch, r.Material, r.Color = true, false, false, false, mat, col
		r.Size = Vector3.new(s * 1.4, s * 0.8, s)
		local base = CFrame.new(hit.Position + Vector3.new(math.cos(a), 0, math.sin(a)) * radius)
			* CFrame.Angles(0, -a, 0) * CFrame.Angles(0, 0, math.rad(25 + math.random() * 25))
		r.CFrame = base * CFrame.new(0, -s, 0)
		r.Parent = folder
		tween(r, 0.08, { CFrame = base }, Enum.EasingStyle.Back)
		task.delay(1.6 + math.random() * 0.6, function()
			tween(r, 0.6, { CFrame = base * CFrame.new(0, -s * 1.2, 0), Size = r.Size * 0.6 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		end)
		Debris:AddItem(r, 2.6)
	end
	for _ = 1, debris or 8 do
		local d = Instance.new("Part")
		d.CanCollide, d.CanQuery, d.CanTouch, d.Material, d.Color = false, false, false, mat, col
		d.Size = Vector3.one * (0.4 + math.random() * 0.8)
		d.CFrame = CFrame.new(hit.Position + Vector3.new(0, 1, 0)) * CFrame.Angles(math.random() * 6, math.random() * 6, 0)
		d.AssemblyLinearVelocity = Vector3.new(math.random(-30, 30), math.random(35, 60), math.random(-30, 30))
		d.AssemblyAngularVelocity = Vector3.new(math.random(-10, 10), math.random(-10, 10), 0)
		d.Parent = folder
		Debris:AddItem(d, 1.5)
	end
	VFX.sprite(CFrame.new(hit.Position + Vector3.new(0, 0.05, 0)), "cracks", { life = 2.5, light = 0,
		size = { { 0, radius * 2.4 }, { 1, radius * 2.6 } }, alpha = { { 0, 0 }, { 0.7, 0.1 }, { 1, 1 } }, rot = { 0, 360 } })
end

-- Continuous aura around a part (shadow/energy). Returns stop().
function VFX.aura(part: BasePart, tex: string?, color: Color3?, dark: boolean?): () -> ()
	local e = VFX.particles(part, {
		Texture = tex or "aura_flipbook_dark", Flipbook = true, Rate = 28, Lifetime = { 0.5, 0.8 }, Speed = { 2, 5 },
		SpreadAngle = Vector2.new(20, 20), Size = { { 0, 3 }, { 0.5, 4.5 }, { 1, 2 } }, Transparency = { { 0, 1 }, { 0.2, 0.2 }, { 1, 1 } },
		Color = color or Color3.new(1, 1, 1), LightEmission = if dark then 0 else 1, Acceleration = Vector3.new(0, 10, 0),
		ZOffset = -0.5, LockedToPart = false,
	})
	return function()
		e.Enabled = false
		Debris:AddItem(e, 1)
	end
end

-- Energy wrapped around a fist/foot/weapon ("Black Flash" style: coloured wisps with a BLACK ink outline).
-- part = limb (Right Arm...), palette = "red" | "blue" | "purple" | "gold". Returns stop(). Bottom of the limb = hand.
function VFX.energyFist(part: BasePart, palette: string?): () -> ()
	local pal = palette or "red"
	local att = Instance.new("Attachment")
	att.Position = Vector3.new(0, -part.Size.Y / 2 + 0.2, 0)
	att.Parent = part
	local e = VFX.particles(att, {
		Texture = "energy_flipbook_" .. pal, Flipbook = true, Rate = 45, Lifetime = { 0.18, 0.3 }, Speed = { 0.5, 2 },
		SpreadAngle = Vector2.new(180, 180), Size = { { 0, 1.2 }, { 0.4, 2.6 }, { 1, 2.2 } }, Transparency = { { 0, 0 }, { 0.8, 0 }, { 1, 1 } },
		Rotation = { 0, 360 }, RotSpeed = { -400, 400 }, LightEmission = 0, ZOffset = 0.6, LockedToPart = true,
	})
	return function()
		e.Enabled = false
		Debris:AddItem(att, 0.5)
	end
end

-- Camera shake (decaying random rotation). One RenderStepped binding.
local shakeAmp, shakeEnd = 0, 0
RunService:BindToRenderStep("VFXShake", Enum.RenderPriority.Camera.Value + 1, function()
	local now = os.clock()
	if now < shakeEnd then
		local a = shakeAmp * (shakeEnd - now)
		camera.CFrame *= CFrame.Angles(math.rad((math.random() - 0.5) * a), math.rad((math.random() - 0.5) * a), 0)
	end
end)
function VFX.shake(amp: number, dur: number)
	shakeAmp, shakeEnd = math.max(shakeAmp, amp / dur), os.clock() + dur
end

-- Colour grading (ColorCorrection "VFXCC"). grade() holds a look; flash() pops and returns to neutral.
local cc = (Lighting:FindFirstChild("VFXCC") or Instance.new("ColorCorrectionEffect")) :: ColorCorrectionEffect
cc.Name = "VFXCC"
cc.Parent = Lighting
function VFX.grade(sat: number, tint: Color3, contrast: number, t: number)
	tween(cc, t, { Saturation = sat, TintColor = tint, Contrast = contrast })
end
function VFX.flash(tint: Color3, brightness: number, t: number)
	cc.TintColor, cc.Brightness = tint, brightness
	tween(cc, t, { TintColor = Color3.new(1, 1, 1), Brightness = 0 })
end
function VFX.resetGrade(t: number?)
	tween(cc, t or 0.4, { Saturation = 0, TintColor = Color3.new(1, 1, 1), Contrast = 0, Brightness = 0 })
end

-- Anime IMPACT FRAME: 2 frames of black/white silhouettes + blown-out scene, then snap back.
function VFX.impactFrame(chars: { Model }, dur: number?)
	local d = dur or 0.06
	local hl: { Highlight } = {}
	for _, m in chars do
		local h = Instance.new("Highlight")
		h.FillColor, h.FillTransparency, h.OutlineColor, h.OutlineTransparency = Color3.new(0, 0, 0), 0, Color3.new(1, 1, 1), 0
		h.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
		h.Parent = m
		table.insert(hl, h)
	end
	local sat, con, bri = cc.Saturation, cc.Contrast, cc.Brightness
	cc.Contrast, cc.Saturation, cc.Brightness = 3, -1, 0.7
	task.delay(d, function()
		for _, h in hl do
			h.FillColor, h.OutlineColor = Color3.new(1, 1, 1), Color3.new(0, 0, 0)
		end
		cc.Brightness = -0.7
		task.wait(d)
		for _, h in hl do
			h:Destroy()
		end
		cc.Contrast, cc.Saturation, cc.Brightness = con, sat, bri
	end)
end

-- Screen overlays live in one ScreenGui created on demand.
local function gui(): ScreenGui
	local pg = Players.LocalPlayer:WaitForChild("PlayerGui")
	local g = pg:FindFirstChild("VFXGui") :: ScreenGui?
	if not g then
		local ng = Instance.new("ScreenGui")
		ng.Name, ng.IgnoreGuiInset, ng.ResetOnSpawn, ng.DisplayOrder = "VFXGui", true, false, 50
		ng.Parent = pg
		g = ng
	end
	return g :: ScreenGui
end
function VFX.speedLines(t: number, color: Color3?)
	local img = Instance.new("ImageLabel")
	img.BackgroundTransparency, img.Image, img.ImageColor3 = 1, VFX.tex("speedlines"), color or Color3.new(1, 1, 1)
	img.AnchorPoint, img.Position, img.Size, img.Rotation = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), UDim2.fromScale(1.3, 1.3), math.random(0, 360)
	img.Parent = gui()
	tween(img, t, { ImageTransparency = 1, Size = UDim2.fromScale(1.7, 1.7) })
	Debris:AddItem(img, t)
end
-- Big title card (ability name / kanji) with black bars: slams in, holds, fades.
function VFX.titleCard(text: string, sub: string?, color: Color3?, hold: number?)
	local g = gui()
	local frame = Instance.new("Frame")
	frame.BackgroundTransparency, frame.Size = 1, UDim2.fromScale(1, 1)
	frame.Parent = g
	for i, y in { 0, 0.88 } do
		local bar = Instance.new("Frame")
		bar.BackgroundColor3, bar.BorderSizePixel, bar.Size = Color3.new(0, 0, 0), 0, UDim2.fromScale(1, 0.12)
		bar.Position = UDim2.fromScale(0, if i == 1 then -0.12 else 1)
		bar.Parent = frame
		tween(bar, 0.15, { Position = UDim2.fromScale(0, y) })
	end
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency, t.Text, t.Font, t.TextScaled = 1, text, Enum.Font.GothamBlack, true
	t.TextColor3, t.TextStrokeTransparency, t.TextStrokeColor3 = color or Color3.new(1, 1, 1), 0, Color3.new(0, 0, 0)
	t.AnchorPoint, t.Position, t.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.45), UDim2.fromScale(1.2, 0.4)
	t.Parent = frame
	tween(t, 0.12, { Size = UDim2.fromScale(0.7, 0.18) }, Enum.EasingStyle.Back)
	if sub then
		local s = t:Clone()
		s.Text, s.Font, s.Position, s.Size = sub, Enum.Font.GothamBold, UDim2.fromScale(0.5, 0.58), UDim2.fromScale(0.5, 0.05)
		s.Parent = frame
	end
	task.delay(hold or 1.2, function()
		for _, d in frame:GetDescendants() do
			if d:IsA("TextLabel") then
				tween(d, 0.3, { TextTransparency = 1, TextStrokeTransparency = 1 })
			elseif d:IsA("Frame") then
				tween(d, 0.3, { BackgroundTransparency = 1 })
			end
		end
		Debris:AddItem(frame, 0.35)
	end)
end

-- Hit-stop: freeze the given tracks a few frames on heavy hits (sells the impact).
function VFX.hitStop(tracks: { AnimationTrack }, dur: number)
	for _, tr in tracks do
		tr:AdjustSpeed(0.02)
	end
	task.delay(dur, function()
		for _, tr in tracks do
			tr:AdjustSpeed(1)
		end
	end)
end

-- Slash: crescent sprite in the swing plane. cf = blade centre, cf.UpVector = plane normal,
-- angle = rotation in that plane. Two layers: coloured crescent + thinner white core, then sparks.
function VFX.slash(cf: CFrame, palette: string, size: number, angle: number?)
	local rot = angle or math.random(-30, 30)
	VFX.sprite(cf, "slash_" .. palette, { life = 0.28, rot = rot, spin = 260,
		size = { { 0, size * 0.6 }, { 0.2, size * 1.05 }, { 1, size * 1.15 } }, alpha = { { 0, 0 }, { 0.5, 0.1 }, { 1, 1 } } })
	VFX.sprite(cf, "slash_white", { life = 0.16, rot = rot + 8, spin = 300, bright = 2,
		size = { { 0, size * 0.5 }, { 1, size * 0.95 } }, alpha = { { 0, 0 }, { 1, 1 } } })
end

-- ================================================================ SHADOW / INK (Solo-Leveling "Arise", dark fruits)
-- Shadows are BLACK INK with a thin cold rim, rising and tearing like flames. NOT a glowing purple circle, NOT thin
-- lightning lines, NOT a white flash. Ink layers use LightEmission 0 (black stays black); one dim additive rim layer.
-- Textures (vfx_textures.py --palette dark|blue|purple): ink_pool_*, shadow_flame_flipbook_*, shadow_wisp_*,
-- tendril_strip_*, shadow_cracks_*, eye_glow_*. Optional meshes (vfx_meshes.py): vfx_tendrils, vfx_ink_pillar in Assets.Meshes.
local INK_RIM = Color3.fromRGB(120, 90, 255)

-- Spreading pool of ink on the ground (decal-like flat sprite). radius in studs, life in seconds.
function VFX.inkPool(pos: Vector3, radius: number, life: number, palette: string?)
	return VFX.sprite(CFrame.new(pos + Vector3.new(0, 0.06, 0)), "ink_pool_" .. (palette or "dark"), {
		life = life, light = 0, rot = { 0, 360 }, spin = 6,
		size = { { 0, radius * 0.3 }, { 0.12, radius * 2 }, { 0.8, radius * 2.25 }, { 1, radius * 1.6 } },
		alpha = { { 0, 0 }, { 0.85, 0.05 }, { 1, 1 } },
	})
end

-- Animated tentacles of shadow: Beams (no mesh upload needed) that shoot up from the pool, curl, hold, retract.
-- n tendrils, height in studs, t total life. Beam curves follow Attachment.Axis (base up, tip outward).
function VFX.tendrils(pos: Vector3, n: number, height: number, t: number, palette: string?)
	local holder = VFX.carrier(CFrame.new(pos))
	Debris:AddItem(holder, t + 0.2)
	for i = 1, n do
		local a = (i / n) * math.pi * 2 + math.random() * 0.5
		local out = Vector3.new(math.cos(a), 0, math.sin(a))
		local h = height * (0.6 + math.random() * 0.5)
		local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
		a0.Position = out * (0.5 + math.random() * 1.2)
		a0.Axis, a0.SecondaryAxis = Vector3.yAxis, out
		a1.Position = a0.Position
		a1.Axis, a1.SecondaryAxis = -out, Vector3.yAxis
		a0.Parent, a1.Parent = holder, holder
		local b = Instance.new("Beam")
		b.Attachment0, b.Attachment1, b.Texture = a0, a1, VFX.tex("tendril_strip_" .. (palette or "dark"))
		b.TextureMode, b.LightEmission, b.LightInfluence, b.FaceCamera, b.Segments = Enum.TextureMode.Stretch, 0, 0, true, 24
		b.Width0, b.Width1, b.CurveSize0, b.CurveSize1 = 0.2, 0.05, 0, 0
		b.Parent = holder
		local tip = a0.Position + out * h * (0.35 + math.random() * 0.3) + Vector3.new(0, h, 0)
		local up = 0.18 + math.random() * 0.1
		task.delay((i % 3) * 0.04, function()
			tween(a1, up, { Position = tip }, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
			local s0 = os.clock()
			local conn
			conn = RunService.RenderStepped:Connect(function()
				local k = math.clamp((os.clock() - s0) / up, 0, 1)
				local fade = math.clamp((os.clock() - s0 - (t - 0.45)) / 0.4, 0, 1)
				b.Width0, b.CurveSize0, b.CurveSize1 = 0.2 + 1.5 * k * (1 - fade), h * 0.55 * k, -h * 0.35 * k
				b.Transparency = NumberSequence.new(fade)
				if fade >= 1 or not b.Parent then
					conn:Disconnect()
				end
			end)
			task.delay(t - 0.45, function()
				tween(a1, 0.4, { Position = a0.Position + Vector3.new(0, h * 0.2, 0) }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
			end)
		end)
	end
	-- optional solid claw mesh (more volume): Assets.Meshes.vfx_tendrils
	local mid = Assets.Meshes and Assets.Meshes.vfx_tendrils
	if mid then
		local m = Instance.new("MeshPart")
		m.MeshId, m.Anchored, m.CanCollide, m.CanQuery, m.CanTouch, m.CastShadow = mid, true, false, false, false, false
		m.Material, m.Color = Enum.Material.SmoothPlastic, Color3.fromRGB(6, 4, 10)
		local full = Vector3.new(height * 1.1, height, height * 1.1)
		m.Size, m.CFrame = Vector3.new(full.X * 0.4, 0.1, full.Z * 0.4), CFrame.new(pos)
		m.Parent = folder
		tween(m, 0.22, { Size = full, CFrame = CFrame.new(pos + Vector3.new(0, full.Y / 2, 0)) }, Enum.EasingStyle.Back)
		task.delay(t - 0.4, function()
			tween(m, 0.4, { Size = Vector3.new(full.X, 0.1, full.Z), CFrame = CFrame.new(pos), Transparency = 1 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		end)
		Debris:AddItem(m, t + 0.1)
	end
	return holder
end

-- Black flames + wisps rising off a part (soldier emerging, dark aura, shadow fruit). Returns stop().
function VFX.shadowFlames(part: BasePart, scale: number?, palette: string?): () -> ()
	local s, pal = scale or 1, palette or "dark"
	local ink = VFX.particles(part, {
		Texture = "shadow_flame_flipbook_" .. pal, Flipbook = true, Rate = 34, Lifetime = { 0.45, 0.8 }, Speed = { 2, 6 },
		SpreadAngle = Vector2.new(25, 25), Size = { { 0, 2.5 * s }, { 0.4, 4.5 * s }, { 1, 3 * s } },
		Transparency = { { 0, 1 }, { 0.12, 0.05 }, { 0.8, 0.2 }, { 1, 1 } }, LightEmission = 0, LightInfluence = 0,
		Acceleration = Vector3.new(0, 14, 0), Rotation = { -15, 15 }, ZOffset = 0.3,
	})
	local wisp = VFX.particles(part, {
		Texture = "shadow_wisp_" .. pal, Rate = 14, Lifetime = { 0.6, 1.1 }, Speed = { 6, 12 }, SpreadAngle = Vector2.new(35, 35),
		Orientation = Enum.ParticleOrientation.VelocityParallel, Size = { { 0, 1.2 * s }, { 1, 0.3 } },
		Squash = { { 0, 1.5 }, { 1, 2.5 } }, Transparency = { { 0, 0.1 }, { 1, 1 } }, LightEmission = 0, LightInfluence = 0,
		Acceleration = Vector3.new(0, 10, 0),
	})
	local rim = VFX.particles(part, { -- dim cold rim light behind the ink
		Texture = "glow", Rate = 10, Lifetime = 0.5, Speed = 0.5, Size = { { 0, 4 * s }, { 1, 6 * s } },
		Transparency = { { 0, 1 }, { 0.3, 0.75 }, { 1, 1 } }, Color = INK_RIM, LightEmission = 1, ZOffset = -1,
	})
	return function()
		for _, e in { ink, wisp, rim } do
			e.Enabled = false
			Debris:AddItem(e, 1.2)
		end
	end
end

-- Glowing eyes on a head (summoned soldier). color: blue/purple for Solo-Leveling shadows. Returns stop().
function VFX.eyes(head: BasePart, palette: string?, color: Color3?): () -> ()
	local pal = palette or "blue"
	local parts = {}
	for _, x in { -0.22, 0.22 } do
		local att = Instance.new("Attachment")
		att.Position = Vector3.new(x * head.Size.X / 1.2, 0.08 * head.Size.Y, -head.Size.Z / 2 - 0.02)
		att.Parent = head
		VFX.particles(att, {
			Texture = "eye_glow_" .. pal, Rate = 30, Lifetime = 0.12, Speed = 0, LockedToPart = true,
			Size = { { 0, 0.55 }, { 1, 0.5 } }, Transparency = { { 0, 0 }, { 1, 0.3 } }, Brightness = 3, ZOffset = 0.5,
			Rotation = if x < 0 then 10 else -10,
		})
		table.insert(parts, att)
	end
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness = color or Color3.fromRGB(90, 150, 255), 6, 0
	light.Parent = head
	tween(light, 0.15, { Brightness = 2.5 })
	VFX.sprite(head.CFrame * CFrame.new(0, 0.1, -head.Size.Z / 2), "eye_glow_" .. pal, { facing = true, life = 0.25,
		size = { { 0, 1 }, { 0.3, 5 }, { 1, 0.5 } }, alpha = { { 0, 0 }, { 1, 1 } }, bright = 3 })
	return function()
		for _, a in parts do
			a:Destroy()
		end
		light:Destroy()
	end
end

-- RECIPES: compose primitives. A recipe = timeline of layers. Keep each short; add your own game-side.
local WHITE = Color3.new(1, 1, 1)
VFX.RECIPES = {
	-- cf = contact point, cf.LookVector = hit direction.
	HitLight = function(cf: CFrame)
		VFX.sprite(cf, "impact_white", { facing = true, life = 0.12, rot = { 0, 360 }, size = { { 0, 2 }, { 0.3, 5 }, { 1, 5.5 } } })
		VFX.sprite(cf * CFrame.Angles(math.rad(90), 0, 0), "wind_ring", { life = 0.25, size = { { 0, 1 }, { 1, 7 } } })
		VFX.emit("sparks", cf, { Emit = 8, Texture = "spark_gold" })
		VFX.shake(1, 0.12)
	end,
	HitHeavy = function(cf: CFrame, chars: { Model }?)
		if chars then
			VFX.impactFrame(chars)
		end
		VFX.sprite(cf, "impact_red", { facing = true, life = 0.18, rot = { 0, 360 }, size = { { 0, 3 }, { 0.25, 11 }, { 1, 12 } } })
		VFX.sprite(cf * CFrame.Angles(math.rad(90), 0, 0), "wind", { life = 0.4, spin = 360, size = { { 0, 3 }, { 1, 18 } } })
		VFX.dome(cf, WHITE, 12, 0.3)
		VFX.emit("sparks", cf, { Emit = 18, Speed = { 60, 120 } })
		VFX.emit("blood", cf, { Emit = 5 })
		task.delay(0.05, VFX.emit, "smoke", cf, { Emit = 6 })
		VFX.speedLines(0.35)
		VFX.shake(3, 0.3)
	end,
	-- "Black Flash"-style hit: black/red lightning + inverted impact frame + energy burst. cf = contact point.
	BlackFlash = function(cf: CFrame, chars: { Model }?, palette: string?)
		local pal = palette or "red"
		if chars then
			VFX.impactFrame(chars, 0.12)
		end
		VFX.flash(Color3.fromRGB(255, 90, 90), -0.25, 0.15)
		for k = 1, 3 do
			VFX.sprite(cf, "lightning_" .. pal, { facing = true, life = 0.14 + k * 0.03, rot = { 0, 360 }, size = 9 + k * 4 })
		end
		VFX.sprite(cf, "energy_flipbook_" .. pal, { facing = true, life = 0.35, rot = { 0, 360 }, flip = true, light = 0,
			size = { { 0, 4 }, { 0.3, 12 }, { 1, 14 } } })
		VFX.sprite(cf, "impact_white", { facing = true, life = 0.1, rot = { 0, 360 }, size = { { 0, 3 }, { 1, 10 } } })
		VFX.sprite(cf * CFrame.Angles(math.rad(90), 0, 0), "wind", { life = 0.4, spin = 400, size = { { 0, 4 }, { 1, 22 } } })
		VFX.emit("sparks", cf, { Emit = 24, Texture = "spark_" .. pal, Speed = { 70, 140 } })
		VFX.speedLines(0.3)
		VFX.shake(4, 0.35)
	end,
	GroundSlam = function(cf: CFrame)
		VFX.crater(cf.Position, 7, 14, 10)
		VFX.sprite(CFrame.new(cf.Position + Vector3.new(0, 0.3, 0)), "wind_ring", { life = 0.5, size = { { 0, 4 }, { 1, 30 } } })
		VFX.sprite(CFrame.new(cf.Position + Vector3.new(0, 0.2, 0)), "shock_soft", { life = 0.35, size = { { 0, 2 }, { 1, 22 } } })
		VFX.emit("dust", cf, { Emit = 16, SpreadAngle = Vector2.new(85, 5) })
		VFX.emit("smoke", cf, { Emit = 10, Speed = { 15, 30 } })
		VFX.shake(4, 0.45)
	end,
	-- ===== Shadow summon, split on the ANIMATION MARKERS (summon_caster/soldier.json) =====
	-- caster track:GetMarkerReachedSignal("Gather") -> ShadowGather ; ("Arise") -> ShadowArise ;
	-- soldier ("Emerge") -> ShadowEmerge(soldier) ; ("EyesGlow") -> ShadowEyes(soldier.Head). cf = ground point.
	ShadowGather = function(cf: CFrame)
		local pos = cf.Position
		VFX.grade(-0.4, Color3.fromRGB(238, 240, 255), 0.3, 0.8) -- desaturate + CONTRAST (no purple tint: it washed eveil_v7)
		VFX.inkPool(pos, 7, 4.2)
		for i = 1, 8 do -- ink crawling IN toward the point from all around
			local a = i / 8 * math.pi * 2
			local from = pos + Vector3.new(math.cos(a), 0.4, math.sin(a)) * 11
			local c = VFX.carrier(CFrame.lookAt(from, pos + Vector3.new(0, 0.4, 0)))
			VFX.particles(c, { Texture = "shadow_wisp_dark", Rate = 6, Lifetime = 0.9, Speed = { 9, 12 },
				EmissionDirection = Enum.NormalId.Front, Orientation = Enum.ParticleOrientation.VelocityParallel,
				Size = { { 0, 1.4 }, { 1, 0.4 } }, Squash = 2, Transparency = { { 0, 0.3 }, { 1, 1 } }, LightEmission = 0 })
			Debris:AddItem(c, 1.6)
			task.delay(1.4, function()
				for _, e in c:GetChildren() do
					(e :: ParticleEmitter).Enabled = false
				end
			end)
		end
	end,
	ShadowArise = function(cf: CFrame, caster: Model?)
		local pos = cf.Position
		VFX.flash(Color3.fromRGB(120, 110, 200), -0.35, 0.35) -- a DARK pulse, not a white flash
		VFX.sprite(CFrame.new(pos + Vector3.new(0, 0.08, 0)), "shadow_cracks_purple", { life = 2.4, rot = { 0, 360 },
			size = { { 0, 4 }, { 0.06, 18 }, { 1, 19 } }, alpha = { { 0, 0 }, { 0.6, 0.15 }, { 1, 1 } }, bright = 1.5 })
		VFX.tendrils(pos, 7, 9, 1.6)
		local burst = VFX.carrier(CFrame.new(pos + Vector3.new(0, 1, 0)))
		VFX.particles(burst, { Texture = "shadow_flame_flipbook_dark", Flipbook = true, Emit = 26, Lifetime = { 0.6, 1.0 },
			Speed = { 8, 22 }, SpreadAngle = Vector2.new(20, 20), Size = { { 0, 4 }, { 0.4, 9 }, { 1, 6 } }, LightEmission = 0,
			LightInfluence = 0, Acceleration = Vector3.new(0, 18, 0), Drag = 2, Rotation = { -20, 20 } })
		VFX.particles(burst, { Texture = "shadow_wisp_dark", Emit = 40, Lifetime = { 0.8, 1.4 }, Speed = { 25, 45 },
			SpreadAngle = Vector2.new(35, 35), Orientation = Enum.ParticleOrientation.VelocityParallel, Drag = 3,
			Size = { { 0, 2 }, { 1, 0.5 } }, Squash = 2.5, LightEmission = 0, Transparency = { { 0, 0 }, { 1, 1 } } })
		Debris:AddItem(burst, 2.5)
		VFX.sprite(CFrame.new(pos + Vector3.new(0, 0.3, 0)), "wind_ring", { life = 0.55, light = 0, color = Color3.new(0, 0, 0),
			size = { { 0, 5 }, { 1, 40 } }, alpha = { { 0, 0.2 }, { 1, 1 } } })
		if caster then
			VFX.impactFrame({ caster }, 0.08)
		end
		VFX.shake(5, 0.6)
		task.delay(3.4, VFX.resetGrade, 1.2)
	end,
	ShadowEmerge = function(_cf: CFrame, soldier: Model)
		local root = soldier:FindFirstChild("Torso") or soldier:FindFirstChild("HumanoidRootPart")
		if not root then
			return
		end
		local stop = VFX.shadowFlames(root :: BasePart, 1.2)
		task.delay(1.3, stop) -- the ink keeps tearing off for ~1 s after he is out
	end,
	ShadowEyes = function(_cf: CFrame, head: BasePart, palette: string?)
		VFX.eyes(head, palette or "blue")
	end,
	-- One-call version when you do NOT drive it from markers (timings = summon_caster/soldier.json).
	Summon = function(cf: CFrame, caster: Model?, soldier: Model?)
		VFX.play("ShadowGather", cf)
		task.delay(1.72, VFX.play, "ShadowArise", cf, caster)
		if soldier then
			task.delay(1.72, VFX.play, "ShadowEmerge", cf, soldier)
			local head = soldier:FindFirstChild("Head")
			if head then
				task.delay(4.1, VFX.play, "ShadowEyes", cf, head)
			end
		end
	end,
}
function VFX.play(name: string, cf: CFrame, ...: any)
	local r = VFX.RECIPES[name]
	if r then
		task.spawn(r, cf, ...)
	else
		warn("[VFX] unknown recipe " .. name)
	end
end

return VFX
