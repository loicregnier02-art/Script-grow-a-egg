--!strict
-- VFX.luau (ReplicatedStorage.Shared.VFX) — CLIENT-side effect player for anime/battlegrounds VFX.
-- Server never spawns effects: it fires one RemoteEvent ("FX", name, cframe, extra) to all clients,
-- each client calls VFX.play(name, cf, ...). Add effects as entries in VFX.TEMPLATES (how it looks)
-- and VFX.RECIPES (timing/composition) from one game-side module, not as new effect scripts.
local TweenService = game:GetService("TweenService")
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Debris = game:GetService("Debris")

local VFX = {}
-- Templates: either Studio-made (ReplicatedStorage.Assets.VFX, optional) or code-defined in
-- VFX.TEMPLATES (built once, cached). Code-defined keeps everything in Rojo/git.
local Templates = ReplicatedStorage:FindFirstChild("Assets") and ReplicatedStorage.Assets:FindFirstChild("VFX")
local built: { [string]: Instance } = {}
VFX.TEMPLATES = {} :: { [string]: () -> Instance }
local camera = workspace.CurrentCamera
local folder = Instance.new("Folder")
folder.Name = "ClientVFX"
folder.Parent = workspace

local function tween(inst: Instance, t: number, props: { [string]: any }, style: Enum.EasingStyle?, dir: Enum.EasingDirection?)
	local tw = TweenService:Create(inst, TweenInfo.new(t, style or Enum.EasingStyle.Quad, dir or Enum.EasingDirection.Out), props)
	tw:Play()
	return tw
end
VFX.tween = tween

-- Emit every ParticleEmitter under `root` (attribute EmitCount on the emitter, default 10).
function VFX.emit(root: Instance)
	for _, d in root:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			d:Emit((d:GetAttribute("EmitCount") :: number?) or 10)
		end
	end
end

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

-- Build a ParticleEmitter from a plain table. Defaults suit burst VFX (Rate 0, Emit on spawn).
function VFX.particles(parent: Instance, p: { [string]: any }): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Rate, e.LightEmission, e.LightInfluence, e.EmissionDirection = 0, 1, 0, Enum.NormalId.Top
	for k, v in p do
		if k == "EmitCount" then
			e:SetAttribute("EmitCount", v)
		elseif SEQ[k] ~= nil then
			(e :: any)[k] = seq(v, SEQ[k])
		else
			(e :: any)[k] = v
		end
	end
	e.Parent = parent
	return e
end

-- Invisible anchored carrier part (Attachment-like) for emitters/meshes.
function VFX.carrier(size: Vector3?): Part
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.Transparency, p.Size = 1, size or Vector3.one
	return p
end

local function template(name: string): Instance
	if built[name] then
		return built[name]
	end
	local obj = Templates and Templates:FindFirstChild(name)
	if not obj and VFX.TEMPLATES[name] then
		obj = VFX.TEMPLATES[name]()
		built[name] = obj :: Instance
	end
	assert(obj, "missing VFX template " .. name)
	return obj
end

-- Clone a template at cf, emit its particles, clean up after `life` seconds.
function VFX.spawn(name: string, cf: CFrame, life: number?): Instance
	local obj = template(name)
	local c = obj:Clone()
	if c:IsA("BasePart") then
		c.CFrame = cf
	elseif c:IsA("Model") then
		c:PivotTo(cf)
	end
	c.Parent = folder
	VFX.emit(c)
	Debris:AddItem(c, life or 3)
	return c
end

-- Grow + fade a mesh (ring/crown/dome/slash from vfx_meshes.py). size = final Size multiplier.
function VFX.burst(name: string, cf: CFrame, size: number, t: number, spin: number?)
	local p = VFX.spawn(name, cf, t + 0.1) :: BasePart
	local final = p.Size * size
	p.Size *= 0.15
	tween(p, t, { Size = final, Transparency = 1 }, Enum.EasingStyle.Quint)
	if spin then
		tween(p, t, { CFrame = cf * CFrame.Angles(0, math.rad(spin), 0) }, Enum.EasingStyle.Quint)
	end
end

-- Camera shake (decaying random offset). Cheap: one RenderStepped binding at a time.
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

-- Colour flash / tint (ColorCorrection in Lighting named "VFXCC", created once).
local cc = Lighting:FindFirstChild("VFXCC") :: ColorCorrectionEffect? or Instance.new("ColorCorrectionEffect")
cc.Name = "VFXCC"
cc.Parent = Lighting
function VFX.flash(tint: Color3, brightness: number, t: number)
	cc.TintColor, cc.Brightness = tint, brightness
	tween(cc, t, { TintColor = Color3.new(1, 1, 1), Brightness = 0 })
end

-- Anime IMPACT FRAME: 2-4 frames of black/white inverted silhouettes, then snap back.
-- Highlight on the characters (black fill) + white/inverted scene via ColorCorrection.
function VFX.impactFrame(chars: { Model }, dur: number?)
	local hl: { Highlight } = {}
	for _, m in chars do
		local h = Instance.new("Highlight")
		h.FillColor, h.FillTransparency, h.OutlineTransparency = Color3.new(0, 0, 0), 0, 1
		h.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
		h.Parent = m
		table.insert(hl, h)
	end
	cc.Contrast, cc.Saturation, cc.Brightness = 3, -1, 0.6 -- scene blows out to white
	task.delay(dur or 0.07, function()
		for _, h in hl do
			h.FillColor = Color3.new(1, 1, 1) -- second frame: invert
		end
		cc.Brightness, cc.Contrast = -0.6, 3
		task.wait(dur or 0.07)
		for _, h in hl do
			h:Destroy()
		end
		cc.Contrast, cc.Saturation = 0, 0
		VFX.flash(Color3.new(1, 0.85, 0.9), 0.3, 0.25)
	end)
end

-- Screen speed lines (ScreenGui "VFXGui" with ImageLabel "SpeedLines" in StarterGui, image = speedlines.png).
function VFX.speedLines(t: number)
	local gui = game:GetService("Players").LocalPlayer.PlayerGui:FindFirstChild("VFXGui")
	local img = gui and gui:FindFirstChild("SpeedLines") :: ImageLabel?
	if not img then
		return
	end
	img.ImageTransparency, img.Rotation, img.Size = 0.1, math.random(0, 360), UDim2.fromScale(1.2, 1.2)
	tween(img, t, { ImageTransparency = 1, Size = UDim2.fromScale(1.6, 1.6) })
end

-- Short local freeze for heavy hits (hit-stop): slow your own animation tracks briefly.
function VFX.hitStop(tracks: { AnimationTrack }, dur: number)
	for _, tr in tracks do
		tr:AdjustSpeed(0.05)
	end
	task.delay(dur, function()
		for _, tr in tracks do
			tr:AdjustSpeed(1)
		end
	end)
end

-- RECIPES: compose the primitives above. Add entries; keep each one short.
VFX.RECIPES = {
	Punch = function(cf: CFrame)
		VFX.spawn("HitSpark", cf, 1)
		VFX.burst("vfx_ring", cf * CFrame.Angles(math.rad(90), 0, 0), 4, 0.25)
		VFX.shake(1.5, 0.15)
	end,
	Ultimate = function(cf: CFrame, chars: { Model })
		VFX.impactFrame(chars)
		VFX.speedLines(0.6)
		VFX.burst("vfx_crown", cf, 6, 0.6)
		VFX.burst("vfx_dome", cf, 10, 0.5)
		VFX.burst("vfx_ring", cf, 14, 0.7, 90)
		VFX.spawn("SparkleBurst", cf, 2)
		VFX.shake(4, 0.5)
	end,
}

function VFX.play(name: string, cf: CFrame, ...: any)
	local r = VFX.RECIPES[name]
	if r then
		r(cf, ...)
	end
end

return VFX
