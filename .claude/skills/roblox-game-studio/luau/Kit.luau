--!strict
-- Kit.luau (ReplicatedStorage.Shared.Kit) — small shared helpers: sounds, animations, hitboxes.
-- One module on purpose: fewer files, fewer requires, nothing duplicated across scripts.
local SoundService = game:GetService("SoundService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Debris = game:GetService("Debris")

local Kit = {}

-- All asset ids live in ONE config module (ReplicatedStorage.Shared.Config.Assets):
--   return { Sounds = { punch = { id = "rbxassetid://1", volume = 0.8 } }, Anims = { HeavyPunch = "rbxassetid://2" } }
local Assets = require(ReplicatedStorage.Shared.Config.Assets) :: any

-- SOUNDS: Kit.sound("punch", hrp) plays positional; Kit.sound("ui_click") plays 2D.
-- Random pitch avoids repetition fatigue.
function Kit.sound(name: string, at: Instance?, pitchVar: number?)
	local cfg = Assets.Sounds[name]
	if not cfg then
		return warn("[Kit] missing sound " .. name)
	end
	local s = Instance.new("Sound")
	s.SoundId, s.Volume = cfg.id, cfg.volume or 0.6
	s.RollOffMaxDistance = cfg.range or 120
	s.PlaybackSpeed = (cfg.speed or 1) * (1 + (math.random() * 2 - 1) * (pitchVar or 0.08))
	s.Parent = at or SoundService
	s:Play()
	Debris:AddItem(s, cfg.length or 4)
end

-- ANIMATIONS: tracks cached per Animator. onMarker = { Hit = function() ... end } (KeyframeMarkers).
local cache: { [Animator]: { [string]: AnimationTrack } } = setmetatable({}, { __mode = "k" }) :: any
function Kit.track(animator: Animator, name: string): AnimationTrack
	local c = cache[animator] or {}
	cache[animator] = c
	if not c[name] then
		local a = Instance.new("Animation")
		a.AnimationId = assert(Assets.Anims[name], "missing anim " .. name)
		c[name] = animator:LoadAnimation(a)
	end
	return c[name]
end
function Kit.play(animator: Animator, name: string, onMarker: { [string]: () -> () }?, speed: number?): AnimationTrack
	local tr = Kit.track(animator, name)
	if onMarker then
		local conns = {}
		for marker, fn in onMarker do
			table.insert(conns, tr:GetMarkerReachedSignal(marker):Connect(fn))
		end
		tr.Stopped:Once(function() -- interrupted or finished: never leak marker handlers
			for _, c in conns do
				c:Disconnect()
			end
		end)
	end
	tr:Play(0.05, 1, speed or 1)
	return tr
end

-- HITBOX (server): box in front of a root part; returns each hit Humanoid once, excluding attacker.
function Kit.hitbox(attacker: Model, cf: CFrame, size: Vector3): { Humanoid }
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { attacker }
	local hits, seen = {}, {}
	for _, part in workspace:GetPartBoundsInBox(cf, size, params) do
		local model = part:FindFirstAncestorOfClass("Model")
		local hum = model and model:FindFirstChildOfClass("Humanoid")
		if hum and hum.Health > 0 and not seen[hum] then
			seen[hum] = true
			table.insert(hits, hum)
		end
	end
	return hits
end

-- KNOCKBACK (server): impulse on the victim's root; set network owner to server briefly so it's authoritative.
function Kit.knockback(victimRoot: BasePart, dir: Vector3, power: number, up: number?)
	pcall(victimRoot.SetNetworkOwner, victimRoot, nil)
	victimRoot.AssemblyLinearVelocity = dir.Unit * power + Vector3.new(0, up or power * 0.3, 0)
	task.delay(0.6, function()
		local plr = game:GetService("Players"):GetPlayerFromCharacter(victimRoot.Parent)
		if plr and victimRoot.Parent then
			pcall(victimRoot.SetNetworkOwner, victimRoot, plr)
		end
	end)
end

return Kit
