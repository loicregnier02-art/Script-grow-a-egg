--!strict
-- Look.luau (ReplicatedStorage.Shared.Look) — RELL-Seas-like LIGHTING presets, cinematic character lights,
-- temporary "moments" and an AUDIT that catches the washed-out looks the user refused.
--
-- Why: eveil_v7 was refused as "pas assez RELL". Measured: 98 % of the pixels dyed blue-violet, tonal range 46
-- (RELL: 61 % chromatic pixels, range 72). Cause = scene lighting (coloured Ambient/OutdoorAmbient + dense coloured
-- Atmosphere + permanent tinted ColorCorrection), not the VFX. RELL lighting = a clear KEY light (sun / torches),
-- NEUTRAL ambient, light haze, saturated MATERIALS (the colour lives in the objects, not in the air), contrast.
--
--   Look.apply("hall")                       -- presets: day | golden | night | hall | storm
--   local undo = Look.rig(character, {key = Color3.fromRGB(255, 214, 170), rim = Color3.fromRGB(150, 180, 255)})
--   Look.moment("shadow", 0.6) ... Look.release(0.8)   -- dramatic grade ONLY during the beat, then back
--   Look.audit()                             -- prints TINT_WASH / FOG / DULL / TOO_DARK problems in the current Lighting
-- Run Look.audit() after every lighting change and ref_compare.py look on the captured video (references/lighting-look.md).
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local Look = {}

local rgb = Color3.fromRGB
type Preset = {
	lighting: { [string]: any },
	atmosphere: { [string]: any },
	bloom: { [string]: any },
	cc: { [string]: any },
	sunrays: { [string]: any }?,
}

-- Values tuned for Technology.Future. Ambient stays NEUTRAL grey: colour comes from the key light + materials.
Look.PRESETS = {
	-- RELL island daytime: high sun, blue sky, crisp shadows, saturated paint.
	day = {
		lighting = { ClockTime = 13.5, Brightness = 3, Ambient = rgb(70, 70, 76), OutdoorAmbient = rgb(128, 128, 136),
			ColorShift_Top = rgb(255, 242, 220), ColorShift_Bottom = rgb(0, 0, 0), EnvironmentDiffuseScale = 1,
			EnvironmentSpecularScale = 0.6, ShadowSoftness = 0.2, ExposureCompensation = 0 },
		atmosphere = { Density = 0.28, Offset = 0.1, Color = rgb(199, 221, 255), Decay = rgb(106, 128, 160), Glare = 0.2, Haze = 1 },
		bloom = { Intensity = 0.5, Size = 24, Threshold = 1.4 },
		cc = { Brightness = 0.02, Contrast = 0.12, Saturation = 0.15, TintColor = rgb(255, 255, 255) },
		sunrays = { Intensity = 0.06, Spread = 0.2 },
	},
	-- Golden hour: warm low sun, long shadows, warm haze but still neutral ambient.
	golden = {
		lighting = { ClockTime = 17.3, Brightness = 2.6, Ambient = rgb(68, 64, 66), OutdoorAmbient = rgb(122, 112, 118),
			ColorShift_Top = rgb(255, 196, 140), ColorShift_Bottom = rgb(0, 0, 0), EnvironmentDiffuseScale = 0.9,
			EnvironmentSpecularScale = 0.6, ShadowSoftness = 0.25, ExposureCompensation = 0 },
		atmosphere = { Density = 0.32, Offset = 0.15, Color = rgb(255, 210, 170), Decay = rgb(130, 100, 110), Glare = 0.5, Haze = 1.4 },
		bloom = { Intensity = 0.6, Size = 28, Threshold = 1.3 },
		cc = { Brightness = 0.02, Contrast = 0.15, Saturation = 0.2, TintColor = rgb(255, 250, 244) },
		sunrays = { Intensity = 0.12, Spread = 0.3 },
	},
	-- Night port / town: cool moon key, WARM lamp pools (PointLights in the map), deep but readable blacks.
	night = {
		lighting = { ClockTime = 0.3, Brightness = 1.3, Ambient = rgb(44, 44, 50), OutdoorAmbient = rgb(78, 84, 100),
			ColorShift_Top = rgb(176, 196, 255), ColorShift_Bottom = rgb(0, 0, 0), EnvironmentDiffuseScale = 0.6,
			EnvironmentSpecularScale = 0.5, ShadowSoftness = 0.15, ExposureCompensation = 0.1 },
		atmosphere = { Density = 0.3, Offset = 0.05, Color = rgb(92, 108, 150), Decay = rgb(40, 44, 64), Glare = 0, Haze = 0.6 },
		bloom = { Intensity = 0.9, Size = 30, Threshold = 1.1 },
		cc = { Brightness = 0, Contrast = 0.18, Saturation = 0.08, TintColor = rgb(255, 255, 255) },
		sunrays = nil,
	},
	-- Throne hall / interior: warm sun shafts through the windows + warm torches, neutral fill, LIGHT haze.
	-- (eveil_v7's hall: purple ambient + purple fog = refused.)
	hall = {
		lighting = { ClockTime = 16.2, Brightness = 2, Ambient = rgb(62, 60, 62), OutdoorAmbient = rgb(112, 110, 116),
			ColorShift_Top = rgb(255, 222, 182), ColorShift_Bottom = rgb(0, 0, 0), EnvironmentDiffuseScale = 0.8,
			EnvironmentSpecularScale = 0.7, ShadowSoftness = 0.2, ExposureCompensation = 0.15 },
		atmosphere = { Density = 0.22, Offset = 0, Color = rgb(206, 204, 210), Decay = rgb(92, 90, 98), Glare = 0, Haze = 0.5 },
		bloom = { Intensity = 0.7, Size = 26, Threshold = 1.2 },
		cc = { Brightness = 0.01, Contrast = 0.16, Saturation = 0.12, TintColor = rgb(255, 255, 255) },
		sunrays = { Intensity = 0.1, Spread = 0.25 },
	},
	-- Storm at sea: grey-blue but NEUTRAL, contrast kept, lightning flashes do the drama.
	storm = {
		lighting = { ClockTime = 14.5, Brightness = 1.7, Ambient = rgb(64, 66, 70), OutdoorAmbient = rgb(104, 108, 116),
			ColorShift_Top = rgb(220, 228, 240), ColorShift_Bottom = rgb(0, 0, 0), EnvironmentDiffuseScale = 0.8,
			EnvironmentSpecularScale = 0.5, ShadowSoftness = 0.4, ExposureCompensation = 0 },
		atmosphere = { Density = 0.4, Offset = 0.2, Color = rgb(156, 164, 176), Decay = rgb(70, 76, 88), Glare = 0, Haze = 2 },
		bloom = { Intensity = 0.6, Size = 24, Threshold = 1.3 },
		cc = { Brightness = 0, Contrast = 0.2, Saturation = -0.05, TintColor = rgb(255, 255, 255) },
		sunrays = nil,
	},
} :: { [string]: Preset }

local function child(className: string, name: string): Instance
	local c = Lighting:FindFirstChild(name)
	if not c then
		c = Instance.new(className)
		c.Name = name
		c.Parent = Lighting
	end
	return c :: Instance
end

local function set(inst: Instance, props: { [string]: any })
	for k, v in props do
		(inst :: any)[k] = v
	end
end

-- Apply a preset. Removes OTHER Atmosphere / ColorCorrection / Bloom / SunRays left by earlier tries (stacked
-- tinted ColorCorrections are the classic cause of a dyed screen). VFX.luau's "VFXCC" (moments) is kept.
function Look.apply(name: string)
	local p = Look.PRESETS[name]
	assert(p, "[Look] unknown preset " .. name)
	for _, c in Lighting:GetChildren() do
		local keep = c.Name == "VFXCC" or c.Name:sub(1, 5) == "Look_"
		if not keep and (c:IsA("Atmosphere") or c:IsA("ColorCorrectionEffect") or c:IsA("BloomEffect") or c:IsA("SunRaysEffect")) then
			c:Destroy()
		end
	end
	Lighting.Technology = Enum.Technology.Future
	Lighting.GlobalShadows = true
	set(Lighting, p.lighting)
	set(child("Atmosphere", "Look_Atmosphere"), p.atmosphere)
	set(child("BloomEffect", "Look_Bloom"), p.bloom)
	set(child("ColorCorrectionEffect", "Look_CC"), p.cc)
	local sr = Lighting:FindFirstChild("Look_SunRays")
	if p.sunrays then
		set(child("SunRaysEffect", "Look_SunRays"), p.sunrays)
	elseif sr then
		sr:Destroy()
	end
	Look.current = name
end

-- CINEMATIC CHARACTER LIGHTS (RELL movies: faces are always lit). Warm KEY from the front 3/4, cool RIM from
-- behind (separates the silhouette from a dark background), optional soft FILL. Attachments on the root part:
-- they follow the character. Returns a cleanup function.
function Look.rig(character: Model, opts: { key: Color3?, rim: Color3?, fill: Color3?, side: number?, power: number? }?)
	local o = opts or {}
	local root = character:FindFirstChild("HumanoidRootPart") or character.PrimaryPart
	assert(root, "[Look] character without root part")
	local side, power = o.side or 1, o.power or 1
	local made: { Instance } = {}
	local function spot(name: string, pos: Vector3, color: Color3, brightness: number, range: number, angle: number)
		local a = Instance.new("Attachment")
		a.Name = "Look_" .. name
		a.CFrame = CFrame.lookAt(pos, Vector3.new(0, 1.6, 0)) -- aim at the head (root-relative)
		a.Parent = root
		local l = Instance.new("SpotLight")
		l.Color, l.Brightness, l.Range, l.Angle, l.Shadows = color, brightness * power, range, angle, true
		l.Face = Enum.NormalId.Front
		l.Parent = a
		table.insert(made, a)
	end
	spot("Key", Vector3.new(4 * side, 3.5, -6), o.key or rgb(255, 214, 170), 2.2, 16, 55)
	spot("Rim", Vector3.new(-3 * side, 4, 5), o.rim or rgb(150, 180, 255), 3, 14, 50)
	if o.fill then
		spot("Fill", Vector3.new(-5 * side, 1.5, -4), o.fill, 0.6, 14, 80)
	end
	return function()
		for _, m in made do
			m:Destroy()
		end
	end
end

-- MOMENT: a dramatic grade for ONE beat (summon, ultimate, death), tweened in, then Look.release() tweens back.
-- Shadow magic = desaturate + CONTRAST + slight darken, NOT a purple tint (the tint is what washed eveil_v7).
local MOMENTS = {
	shadow = { Saturation = -0.4, Contrast = 0.3, Brightness = -0.04, TintColor = rgb(238, 240, 255) },
	rage = { Saturation = 0.15, Contrast = 0.3, Brightness = 0, TintColor = rgb(255, 236, 228) },
	awe = { Saturation = 0.1, Contrast = 0.1, Brightness = 0.05, TintColor = rgb(255, 250, 240) },
	flashback = { Saturation = -0.7, Contrast = 0.05, Brightness = 0.02, TintColor = rgb(255, 246, 230) },
}
local saved: { [string]: any }? = nil
function Look.moment(name: string, t: number?)
	local cc = child("ColorCorrectionEffect", "Look_CC") :: ColorCorrectionEffect
	local m = MOMENTS[name]
	assert(m, "[Look] unknown moment " .. name)
	if not saved then
		saved = { Saturation = cc.Saturation, Contrast = cc.Contrast, Brightness = cc.Brightness, TintColor = cc.TintColor }
	end
	TweenService:Create(cc, TweenInfo.new(t or 0.5, Enum.EasingStyle.Quad), m):Play()
end
function Look.release(t: number?)
	local cc = Lighting:FindFirstChild("Look_CC") :: ColorCorrectionEffect?
	if cc and saved then
		TweenService:Create(cc, TweenInfo.new(t or 0.8, Enum.EasingStyle.Quad), saved):Play()
	end
	saved = nil
end

-- AUDIT: reads the CURRENT Lighting and lists what will wash the image. Empty list = OK.
local function satOf(c: Color3): number
	local _, s, _ = c:ToHSV()
	return s
end
function Look.audit(): { string }
	local out: { string } = {}
	local function add(s: string)
		table.insert(out, s)
		warn("[Look] " .. s)
	end
	if satOf(Lighting.Ambient) > 0.25 then
		add("TINT_WASH: Lighting.Ambient is coloured " .. tostring(Lighting.Ambient) .. " -> neutral grey (60-75)")
	end
	if satOf(Lighting.OutdoorAmbient) > 0.25 then
		add("TINT_WASH: OutdoorAmbient is coloured -> neutral grey (100-130); colour belongs to the key light")
	end
	local nCC = 0
	for _, c in Lighting:GetDescendants() do
		if c:IsA("ColorCorrectionEffect") and c.Enabled then
			nCC += 1
			if satOf(c.TintColor) > 0.12 and c.Name ~= "VFXCC" then
				add("TINT_WASH: " .. c.Name .. ".TintColor is coloured (a permanent dyed screen) -> white; use Look.moment for a beat")
			end
			if c.Saturation < -0.3 and c.Name ~= "VFXCC" then
				add("DULL: " .. c.Name .. ".Saturation " .. c.Saturation .. " permanently -> >= 0 (RELL is saturated)")
			end
		elseif c:IsA("Atmosphere") then
			if c.Density > 0.45 then
				add(("FOG: Atmosphere.Density %.2f -> <= 0.35 (fog flattens the tonal range)"):format(c.Density))
			end
			if c.Haze > 2.2 then
				add(("FOG: Atmosphere.Haze %.1f -> <= 1.5"):format(c.Haze))
			end
			if satOf(c.Color) > 0.35 and c.Density > 0.25 then
				add("TINT_WASH: coloured Atmosphere.Color with density > .25 dyes everything -> desaturate it")
			end
		end
	end
	if nCC > 2 then
		add(("STACK: %d ColorCorrection effects stacked -> keep Look_CC + VFXCC"):format(nCC))
	end
	if Lighting.Brightness < 1 and Lighting.ExposureCompensation <= 0 then
		add("TOO_DARK: Brightness < 1 -> 1.3-3 (darkness comes from contrast and placed lights, not from no light)")
	end
	if #out == 0 then
		print("[Look] audit OK (" .. tostring(Look.current) .. ")")
	end
	return out
end

return Look
