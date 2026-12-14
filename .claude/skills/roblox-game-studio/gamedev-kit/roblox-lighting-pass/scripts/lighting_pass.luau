--!strict
-- lighting_pass.luau - YorusDevs video #17 as switches. Run in Studio edit mode (robloxstudio MCP execute_luau:
-- paste this module's body, then call Pass.apply(Pass.PROFILES.golden, {"envScales", "lowSun"}) etc.).
-- Every step: own switch, snapshot first so Pass.restore() undoes everything. Values are his (frame-checked where noted)
-- or starting points for an A/B; the user picks.
local Lighting = game:GetService("Lighting")
local Pass = {}

local SNAP_NAME = "LightingPass_Snapshot"
local LIGHT_PROPS = { "Ambient", "OutdoorAmbient", "Brightness", "ClockTime", "GeographicLatitude",
	"ColorShift_Top", "ColorShift_Bottom", "EnvironmentDiffuseScale", "EnvironmentSpecularScale",
	"ShadowSoftness", "ExposureCompensation" }

function Pass.snapshot()
	if Lighting:FindFirstChild(SNAP_NAME) then return end
	local f = Instance.new("Configuration"); f.Name = SNAP_NAME
	for _, p in LIGHT_PROPS do f:SetAttribute(p, (Lighting :: any)[p]) end
	local kids = Instance.new("Folder"); kids.Name = "Children"; kids.Parent = f
	for _, c in Lighting:GetChildren() do
		if c ~= f and (c:IsA("PostEffect") or c:IsA("Sky") or c:IsA("Atmosphere") or c:IsA("Clouds")) then
			c:Clone().Parent = kids
		end
	end
	f.Parent = Lighting
end

function Pass.restore()
	local f = Lighting:FindFirstChild(SNAP_NAME); if not f then return end
	for _, p in LIGHT_PROPS do (Lighting :: any)[p] = f:GetAttribute(p) end
	for _, c in Lighting:GetChildren() do if c:GetAttribute("LightingPass") then c:Destroy() end end
	for _, c in (f :: any).Children:GetChildren() do
		local existing = Lighting:FindFirstChild(c.Name)
		if not existing then c:Clone().Parent = Lighting end
	end
	f:Destroy()
end

local function make(class: string, name: string, props: { [string]: any }): Instance
	local old = Lighting:FindFirstChild(name); if old then old:Destroy() end
	local i = Instance.new(class); i.Name = name; i:SetAttribute("LightingPass", true)
	for k, v in props do (i :: any)[k] = v end
	i.Parent = Lighting
	return i
end

-- Each step = one function taking the profile. Names match GUIDE.md.
local STEPS = {}
STEPS.renderFidelity = function(_) -- step 1: far thin meshes stop thinning out
	for _, d in workspace:GetDescendants() do
		if d:IsA("MeshPart") then pcall(function() (d :: any).RenderFidelity = Enum.RenderFidelity.Precise end) end
	end
end
STEPS.envScales = function(p) -- step 5: PBR maps show only with these > 0 (both default 0, API reference)
	Lighting.EnvironmentDiffuseScale = p.envDiffuse; Lighting.EnvironmentSpecularScale = p.envSpecular
	Lighting.Ambient = p.ambient; Lighting.OutdoorAmbient = p.outdoorAmbient
end
STEPS.lowSun = function(p) -- step 8
	Lighting.ClockTime = p.clockTime; Lighting.GeographicLatitude = p.latitude
	Lighting.Brightness = p.brightness; Lighting.ColorShift_Top = p.colorShiftTop
end
STEPS.sky = function(p) -- step 9: own skybox (faces from panorama_to_skybox.py, uploaded ids), 3D clouds off
	if p.skyFaces then
		local s = make("Sky", "LP_Sky", { CelestialBodiesShown = false })
		for face, id in p.skyFaces do (s :: any)["Skybox" .. face] = id end
	end
	for _, c in workspace.Terrain:GetChildren() do if c:IsA("Clouds") then (c :: any).Enabled = false end end
end
STEPS.atmosphere = function(p) -- step 10
	make("Atmosphere", "LP_Atmosphere", { Density = p.hazeDensity, Haze = p.haze, Color = p.hazeColor, Decay = p.hazeDecay })
end
STEPS.shadowSoftness = function(p) Lighting.ShadowSoftness = p.shadowSoftness end -- step 12 (0.2 = default)
STEPS.postFx = function(p) -- step 24
	make("BloomEffect", "LP_Bloom", { Intensity = p.bloom[1], Size = p.bloom[2], Threshold = p.bloom[3] })
	make("SunRaysEffect", "LP_SunRays", { Intensity = p.sunRays[1], Spread = p.sunRays[2] })
	make("ColorCorrectionEffect", "LP_Grade", { Contrast = p.grade[1], Saturation = p.grade[2], TintColor = p.grade[3] })
end
STEPS.depthOfField = function(p) -- step 25 (High graphics only)
	make("DepthOfFieldEffect", "LP_DOF", { FocusDistance = p.dof[1], InFocusRadius = p.dof[2], FarIntensity = p.dof[3], NearIntensity = 0 })
end

Pass.PROFILES = {
	golden = { -- his frame-checked numbers where known; the rest are A/B starting points
		envDiffuse = 1, envSpecular = 1, ambient = Color3.fromRGB(0, 0, 0), outdoorAmbient = Color3.fromRGB(110, 100, 105),
		clockTime = 12, latitude = -42.5, brightness = 2.3, colorShiftTop = Color3.fromRGB(255, 180, 112),
		hazeDensity = 0.3, haze = 1.5, hazeColor = Color3.fromRGB(255, 214, 170), hazeDecay = Color3.fromRGB(150, 110, 90),
		shadowSoftness = 0.2, bloom = { 0.6, 24, 1.6 }, sunRays = { 0.08, 0.6 },
		grade = { 0.08, 0.05, Color3.fromRGB(255, 246, 236) }, dof = { 40, 30, 0.25 }, skyFaces = nil,
	},
}

function Pass.apply(profile, steps: { string })
	Pass.snapshot()
	for _, s in steps do
		local f = STEPS[s]; assert(f, "unknown step " .. s); f(profile)
	end
end
Pass.STEPS = STEPS
return Pass
