--!strict
-- R6Rig.luau (ReplicatedStorage.Shared.R6Rig) — turn an imported character Model (from
-- rbx_character.py: MeshParts "Head", "Torso", "Left Arm"... + pieces "<Part>__<piece>") into a real
-- R6 rig: HumanoidRootPart, standard Motor6Ds, Humanoid R6 + Animator, pieces welded to their part.
-- Every R6 animation (rbx_anim.py, Moon Animator, Studio) then plays on it.
-- Use once in Studio (command bar / Studio MCP) and save the result, or at runtime on a clone.
--   R6Rig.build(workspace.CrimsonKnight, { texture = "rbxassetid://123", front = "Head__eyes_glow" })
--   split atlases (default of rbx_character.build): one texture per group, chosen by the part name prefix
--   R6Rig.build(model, { textures = { Head = "rbxassetid://1", Torso = "rbxassetid://2", Arms = "rbxassetid://3", Legs = "rbxassetid://4" } })
--   + Hair = "rbxassetid://5" when the export has <Name>_Hair.png (pieces hair*/beard*/mane*/brows*/fur*/ponytail*)
-- StarterCharacter: build it, name the Model "StarterCharacter", put it in StarterPlayer.
local R6Rig = {}

local ROT_R = CFrame.fromMatrix(Vector3.zero, Vector3.new(0, 0, -1), Vector3.new(0, 1, 0), Vector3.new(1, 0, 0))
local ROT_L = CFrame.fromMatrix(Vector3.zero, Vector3.new(0, 0, 1), Vector3.new(0, 1, 0), Vector3.new(-1, 0, 0))
local ROT_C = CFrame.fromMatrix(Vector3.zero, Vector3.new(-1, 0, 0), Vector3.new(0, 0, 1), Vector3.new(0, 1, 0))
-- name, part0, part1, C0, C1 : the standard R6 joints
local JOINTS = {
	{ "RootJoint", "HumanoidRootPart", "Torso", ROT_C, ROT_C },
	{ "Neck", "Torso", "Head", CFrame.new(0, 1, 0) * ROT_C, CFrame.new(0, -0.5, 0) * ROT_C },
	{ "Right Shoulder", "Torso", "Right Arm", CFrame.new(1, 0.5, 0) * ROT_R, CFrame.new(-0.5, 0.5, 0) * ROT_R },
	{ "Left Shoulder", "Torso", "Left Arm", CFrame.new(-1, 0.5, 0) * ROT_L, CFrame.new(0.5, 0.5, 0) * ROT_L },
	{ "Right Hip", "Torso", "Right Leg", CFrame.new(1, -1, 0) * ROT_R, CFrame.new(0.5, 1, 0) * ROT_R },
	{ "Left Hip", "Torso", "Left Leg", CFrame.new(-1, -1, 0) * ROT_L, CFrame.new(-0.5, 1, 0) * ROT_L },
}
local BODY = { "Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg" }

type Opts = { texture: string?, textures: { [string]: string }?, front: string?, anchored: boolean?, glowColor: Color3? }

function R6Rig.build(model: Model, opts: Opts?): Model
	local o: Opts = opts or {}
	local parts: { [string]: BasePart } = {}
	for _, n in BODY do
		local p = model:FindFirstChild(n)
		assert(p and p:IsA("BasePart"), "R6Rig: missing body part " .. n)
		parts[n] = p
	end
	local torso = parts.Torso

	-- Facing check: the chosen front piece must be in front of the torso (-Z). If the importer
	-- brought the model in backwards, turn it around before rigging.
	local front = o.front and model:FindFirstChild(o.front, true) :: BasePart?
	if front and torso.CFrame:PointToObjectSpace(front.Position).Z > 0 then
		model:PivotTo(model:GetPivot() * CFrame.Angles(0, math.pi, 0))
	end
	-- Align torso upright/unrotated around its own centre (pieces follow through welds below).
	local base = CFrame.new(torso.Position) * CFrame.Angles(0, select(2, torso.CFrame:ToOrientation()), 0)

	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true -- keep everything still while welding
			local tex = o.texture
			if o.textures and d:IsA("MeshPart") then
				local part = string.match(d.Name, "^(.-)__") or d.Name
				local piece = string.lower(string.match(d.Name, "__(.+)$") or "")
				local isHair = false
				for _, h in { "hair", "beard", "mane", "brows", "fur", "ponytail" } do
					if string.sub(piece, 1, #h) == h then
						isHair = true
					end
				end
				local group = if isHair and o.textures.Hair then "Hair"
					elseif part == "Head" or part == "Torso" then part
					elseif string.find(part, "Arm") then "Arms" elseif string.find(part, "Leg") then "Legs" else nil
				tex = group and o.textures[group] or tex
			end
			if d:IsA("MeshPart") and tex then
				d.TextureID = tex
			end
			local partName, piece = string.match(d.Name, "^(.-)__(.+)$")
			if partName and parts[partName] then
				d.CanCollide, d.CanQuery, d.CanTouch, d.Massless = false, false, false, true
				if string.sub(piece, -5) == "_glow" then
					d.Material = Enum.Material.Neon
					d.Color = o.glowColor or d.Color
				end
				local w = Instance.new("WeldConstraint")
				w.Part0, w.Part1 = parts[partName], d
				w.Parent = d
			end
		end
	end

	local hrp = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not hrp then
		local p = Instance.new("Part")
		p.Name, p.Size, p.Transparency, p.CanCollide = "HumanoidRootPart", Vector3.new(2, 2, 1), 1, false
		p.CFrame = base
		p.Parent = model
		hrp = p
	end
	assert(hrp)
	local all: { [string]: BasePart } = table.clone(parts)
	all.HumanoidRootPart = hrp
	for _, j in JOINTS do
		local m = Instance.new("Motor6D")
		m.Name, m.Part0, m.Part1, m.C0, m.C1 = j[1], all[j[2]], all[j[3]], j[4], j[5]
		m.Parent = all[j[2]]
	end
	parts.Torso.CanCollide, parts.Head.CanCollide = true, true
	for _, n in { "Left Arm", "Right Arm", "Left Leg", "Right Leg" } do
		parts[n].CanCollide = false
	end

	local hum = model:FindFirstChildOfClass("Humanoid") or Instance.new("Humanoid")
	hum.RigType = Enum.HumanoidRigType.R6
	hum.Parent = model
	if not hum:FindFirstChildOfClass("Animator") then
		Instance.new("Animator").Parent = hum
	end
	model.PrimaryPart = hrp
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = o.anchored == true and d == hrp
		end
	end
	return model
end

return R6Rig
