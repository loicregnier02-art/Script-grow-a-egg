--!strict
-- EveilScene.client.luau (StarterPlayerScripts) : la cinématique ÉVEIL EN JEU, même découpage que le rendu Blender.
-- Arène (ArenaGen) + persos (R6Rig) + anims publiées (ShadowMage_Eveil / CrimsonKnight_Eveil) + VFX d'ombre du kit
-- (VFX.RECIPES ShadowGather / ShadowArise / ShadowEmerge / ShadowEyes) déclenchés par les MARQUEURS des anims
-- + mouvement secondaire (Secondary) + caméra scriptée (mêmes plans) + titre + bande son.
-- Prérequis : ReplicatedStorage.Shared = { ArenaGen, ArenaData, R6Rig, VFX, Secondary, Config.Assets } ;
--             ReplicatedStorage.Characters = { ShadowMage, CrimsonKnight } (FBX importés, R6Rig.build déjà appliqué) ;
--             remplir IDS ci-dessous après publication des anims / upload du son.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Arena = require(Shared:WaitForChild("ArenaGen"))
local VFX = require(Shared:WaitForChild("VFX"))
local Secondary = require(Shared:WaitForChild("Secondary"))

local IDS = {
	caster = "rbxassetid://0", -- ShadowMage_Eveil.rbxmx publiée
	knight = "rbxassetid://0", -- CrimsonKnight_Eveil.rbxmx publiée
	sound = "rbxassetid://0", -- sfx/eveil.wav uploadé (bande son complète, 10 s)
}

-- plans caméra (générés depuis SHOTS de cinematic.py, coordonnées Roblox relatives à l'origine de l'arène)
local SHOTS = {
	{ t0 = 0.000, t1 = 1.583, c0 = {-5.20, 1.50, -4.40}, c1 = {-4.20, 1.70, -5.20}, l0 = {0.00, 3.60, 6.00}, l1 = {0.00, 3.30, 1.40}, fov = 53.7 },
	{ t0 = 1.583, t1 = 2.500, c0 = {-4.40, 2.30, -6.40}, c1 = {-4.00, 2.30, -6.00}, l0 = {0.00, 3.40, 0.00}, l1 = {0.00, 3.40, 0.00}, fov = 39.8 },
	{ t0 = 2.500, t1 = 3.917, c0 = {6.20, 1.00, -5.00}, c1 = {5.80, 1.00, -4.60}, l0 = {0.00, 2.40, -2.40}, l1 = {0.00, 2.50, -2.80}, fov = 45.7 },
	{ t0 = 3.917, t1 = 4.208, c0 = {-3.90, 3.10, -5.60}, c1 = {-3.80, 3.10, -5.40}, l0 = {0.00, 3.40, -0.30}, l1 = {0.00, 3.50, -0.30}, fov = 39.8 },
	{ t0 = 4.208, t1 = 5.000, c0 = {-6.80, 1.10, -1.60}, c1 = {-6.40, 1.20, -1.90}, l0 = {0.00, 3.20, -4.40}, l1 = {0.00, 3.60, -4.60}, fov = 49.4 },
	{ t0 = 5.000, t1 = 6.583, c0 = {2.60, 1.20, -1.20}, c1 = {2.30, 1.30, -2.00}, l0 = {0.00, 3.60, -7.50}, l1 = {0.00, 3.00, -7.50}, fov = 42.6 },
	{ t0 = 6.583, t1 = 7.583, c0 = {-1.60, 2.30, -1.20}, c1 = {-1.50, 2.30, -1.40}, l0 = {0.00, 2.90, -6.20}, l1 = {0.00, 2.95, -6.20}, fov = 28.4 },
	{ t0 = 7.583, t1 = 10.000, c0 = {-6.40, 5.60, 3.40}, c1 = {-5.60, 5.00, 2.20}, l0 = {0.00, 2.40, -6.00}, l1 = {0.00, 2.60, -7.00}, fov = 49.4 },
}

local function setVisible(model: Model, on: boolean)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d.Name ~= "HumanoidRootPart" then
			d.LocalTransparencyModifier = if on then 0 else 1
		end
	end
end

local function load(model: Model, id: string): AnimationTrack
	local hum = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	local animator = hum:FindFirstChildOfClass("Animator") or Instance.new("Animator", hum)
	local a = Instance.new("Animation")
	a.AnimationId = id
	return (animator :: Animator):LoadAnimation(a)
end

local function play()
	local origin = CFrame.new(0, 0, 0)
	local arena = workspace:FindFirstChild("AriseArena") :: Model? or Arena.build(workspace, origin)
	local pts = Arena.points(arena :: Model)
	local chars = ReplicatedStorage:WaitForChild("Characters")
	local caster = (chars:WaitForChild("ShadowMage") :: Model):Clone()
	local knight = (chars:WaitForChild("CrimsonKnight") :: Model):Clone()
	for _, m in { caster, knight } do
		local root = m:FindFirstChild("HumanoidRootPart") :: BasePart
		root.Anchored = true
	end
	caster:PivotTo(pts.caster * CFrame.new(0, 3, 0))
	knight:PivotTo(pts.circle * CFrame.new(0, 3, 0))
	caster.Parent = workspace
	knight.Parent = workspace
	setVisible(knight, false) -- sous le dallage jusqu'à Emerge : le panache dépasserait
	local stopC = Secondary.attach(caster, Secondary.MAGE)
	local stopK = Secondary.attach(knight, Secondary.KNIGHT)

	local tc, tk = load(caster, IDS.caster), load(knight, IDS.knight)
	local circle = pts.circle
	tc:GetMarkerReachedSignal("Gather"):Connect(function()
		VFX.play("ShadowGather", circle)
	end)
	tc:GetMarkerReachedSignal("Arise"):Connect(function()
		VFX.play("ShadowArise", circle, caster)
		task.delay(0.23, VFX.titleCard, "ÉVEIL", nil, Color3.fromRGB(234, 228, 255), 1.0)
	end)
	tk:GetMarkerReachedSignal("Emerge"):Connect(function()
		setVisible(knight, true)
		VFX.play("ShadowEmerge", circle, knight)
	end)
	tk:GetMarkerReachedSignal("EyesGlow"):Connect(function()
		VFX.play("ShadowEyes", circle, knight:FindFirstChild("Head"))
	end)

	local snd = Instance.new("Sound")
	snd.SoundId = IDS.sound
	snd.Volume = 0.8
	snd.Parent = workspace

	local cam = workspace.CurrentCamera
	cam.CameraType = Enum.CameraType.Scriptable
	local base = arena:GetPivot()
	local t0 = os.clock()
	tc:Play(0)
	tk:Play(0)
	snd:Play()
	local conn
	conn = RunService.RenderStepped:Connect(function()
		local t = os.clock() - t0
		for _, s in SHOTS do
			if t >= s.t0 and t < s.t1 then
				local k = (t - s.t0) / (s.t1 - s.t0)
				local c0, c1 = Vector3.new(table.unpack(s.c0)), Vector3.new(table.unpack(s.c1))
				local l0, l1 = Vector3.new(table.unpack(s.l0)), Vector3.new(table.unpack(s.l1))
				cam.CFrame = base * CFrame.lookAt(c0:Lerp(c1, k), l0:Lerp(l1, k))
				cam.FieldOfView = s.fov
				break
			end
		end
		if t > 10.2 then
			conn:Disconnect()
			cam.CameraType = Enum.CameraType.Custom
			cam.FieldOfView = 70
			stopC:Disconnect()
			stopK:Disconnect()
			caster:Destroy()
			knight:Destroy()
		end
	end)
end

local _ = Players.LocalPlayer.Character or Players.LocalPlayer.CharacterAdded:Wait()
task.wait(2)
play()
