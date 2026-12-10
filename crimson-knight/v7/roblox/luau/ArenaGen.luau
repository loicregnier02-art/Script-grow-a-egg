--!strict
-- ArenaGen.luau (ServerScriptService ou ReplicatedStorage.Shared) : construit l'arène de l'éveil (salle du trône)
-- à partir d'ArenaData (généré par crimson-knight/v7/arena.py, mêmes pièces que la cinématique Blender).
--   local Arena = require(path.ArenaGen)
--   local model = Arena.build(workspace, CFrame.new(0, 0, 0))   -- origine = place du lanceur, -Z vers le trône
--   Arena.points(model) -> { caster = CFrame, circle = CFrame, throne = CFrame } pour placer les persos / l'invocation
local Lighting = game:GetService("Lighting")
local Data = require(script.Parent:WaitForChild("ArenaData"))

local Arena = {}

local function hex(h: string): Color3
	return Color3.fromHex(h)
end

local function applyLighting()
	Lighting.Ambient = Color3.fromRGB(34, 32, 44)
	Lighting.OutdoorAmbient = Color3.fromRGB(40, 40, 56)
	Lighting.Brightness = 1.2
	Lighting.ClockTime = 20.5
	Lighting.EnvironmentDiffuseScale = 0.4
	Lighting.EnvironmentSpecularScale = 0.6
	local atm = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	atm.Density = 0.42
	atm.Offset = 0.1
	atm.Color = Color3.fromRGB(154, 154, 184)
	atm.Decay = Color3.fromRGB(60, 40, 52)
	atm.Glare = 0
	atm.Haze = 2.2
	atm.Parent = Lighting
	local cc = Lighting:FindFirstChild("ArenaGrade") :: ColorCorrectionEffect? or Instance.new("ColorCorrectionEffect")
	cc.Name = "ArenaGrade"
	cc.Contrast = 0.12
	cc.Saturation = -0.08
	cc.TintColor = Color3.fromRGB(232, 232, 255)
	cc.Parent = Lighting
	local bloom = Lighting:FindFirstChildOfClass("BloomEffect") or Instance.new("BloomEffect")
	bloom.Intensity = 0.6
	bloom.Size = 30
	bloom.Threshold = 1.6
	bloom.Parent = Lighting
end

function Arena.build(parent: Instance, origin: CFrame?): Model
	local base = origin or CFrame.new()
	local model = Instance.new("Model")
	model.Name = "AriseArena"
	local mats = Data.materials
	for _, p in Data.parts do
		local name, matKey, pos, size, r = p[1], p[2], p[3], p[4], p[5]
		local m = mats[matKey]
		local part = Instance.new("Part")
		part.Name = name
		part.Anchored = true
		part.TopSurface = Enum.SurfaceType.Smooth
		part.BottomSurface = Enum.SurfaceType.Smooth
		part.Size = Vector3.new(size[1], size[2], size[3])
		part.CFrame = base * CFrame.new(pos[1], pos[2], pos[3], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9])
		part.Color = hex(m.color)
		part.Material = if m.neon then Enum.Material.Neon else (Enum.Material :: any)[m.material]
		part.CastShadow = not m.neon
		if matKey == "window" then
			part.Transparency = 0.15
			part.CanCollide = false
		elseif matKey == "carpet" or matKey == "carpet_b" then
			part.CanCollide = false
		end
		part.Parent = model
	end
	for _, l in Data.lights do
		local anchor = Instance.new("Part")
		anchor.Name = "Light_" .. l.kind
		anchor.Anchored = true
		anchor.CanCollide = false
		anchor.CanQuery = false
		anchor.Transparency = 1
		anchor.Size = Vector3.new(0.2, 0.2, 0.2)
		local at = base * Vector3.new(l.pos[1], l.pos[2], l.pos[3])
		local look = base * Vector3.new(l.look[1], l.look[2], l.look[3])
		anchor.CFrame = CFrame.lookAt(at, look)
		local light: Light
		if l.kind == "SPOT" or l.kind == "AREA" then
			local s = Instance.new("SpotLight")
			s.Angle = if l.kind == "SPOT" then 45 else 90
			s.Face = Enum.NormalId.Front
			s.Brightness = if l.kind == "SPOT" then 3 else 2
			light = s
		else
			local pl = Instance.new("PointLight")
			pl.Brightness = 1.6
			light = pl
		end
		light.Color = hex(l.color)
		light.Range = math.min(l.range, 60)
		light.Shadows = l.kind ~= "POINT"
		light.Parent = anchor
		anchor.Parent = model
	end
	for i, f in Data.fires do
		local emitter = Instance.new("Part")
		emitter.Name = "Fire" .. i
		emitter.Anchored = true
		emitter.CanCollide = false
		emitter.Transparency = 1
		emitter.Size = Vector3.new(1, 0.2, 1)
		emitter.CFrame = base * CFrame.new(f[1], f[2], f[3])
		local fire = Instance.new("Fire")
		fire.Size = 4
		fire.Heat = 9
		fire.Color = Color3.fromRGB(255, 120, 40)
		fire.SecondaryColor = Color3.fromRGB(255, 200, 90)
		fire.Parent = emitter
		emitter.Parent = model
	end
	model.WorldPivot = base
	model.Parent = parent
	applyLighting()
	return model
end

function Arena.points(model: Model)
	local base = model.WorldPivot
	return {
		caster = base, -- le lanceur, face au trône (-Z)
		circle = base * CFrame.new(0, 0, -7) * CFrame.Angles(0, math.pi, 0), -- l'invoqué émerge ici, face au lanceur
		throne = base * CFrame.new(0, 4.95, -30.5),
	}
end

return Arena
