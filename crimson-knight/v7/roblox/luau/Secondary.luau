--!strict
-- Secondary.luau (ReplicatedStorage.Shared.Secondary) — mouvement secondaire EN JEU des persos v6 (cape, panache,
-- mantelet, lambeaux, pan du manteau, capuche, cheveux). Roblox ne déforme pas une MeshPart soudée : chaque pièce
-- PIVOTE autour de sa charnière (haut de la pièce, ou `pivot`) avec un ressort amorti piloté par la vitesse de sa
-- partie R6 (la pièce traîne derrière le mouvement) et par son inclinaison (elle reste pendue vers le bas).
-- La cinématique Blender, elle, déforme les maillages (tools/rbx_dynamics.py) : ici c'est la version légère.
-- LocalScript, après R6Rig.build :
--   Secondary.attach(char, Secondary.KNIGHT)   /   Secondary.attach(char, Secondary.MAGE)
local RunService = game:GetService("RunService")

export type Spec = { gain: number?, stiffness: number?, damping: number?, max: number?, hang: number?, pivot: Vector3? }
local Secondary = {}

-- gain : rad par stud/s de vitesse ; hang : 1 = reste vertical quand le corps se penche, 0 = suit la partie
Secondary.KNIGHT = {
	["Torso__cape"] = { gain = 0.07, stiffness = 40, damping = 7, max = 1.2, hang = 1 },
	["Torso__mantle"] = { gain = 0.02, stiffness = 90, damping = 10, max = 0.25, hang = 0.2 },
	["Torso__tasset"] = { gain = 0.03, stiffness = 70, damping = 8, max = 0.5, hang = 0.6 },
	["Head__mane"] = { gain = 0.05, stiffness = 35, damping = 6, max = 0.6, hang = 0.3, pivot = Vector3.new(0, 1.19, 0.2) },
} :: { [string]: Spec }
Secondary.MAGE = {
	["Torso__coat_skirt"] = { gain = 0.05, stiffness = 55, damping = 8, max = 0.8, hang = 0.7 },
	["Torso__hood"] = { gain = 0.02, stiffness = 90, damping = 10, max = 0.25, hang = 0.3 },
	["Head__hair"] = { gain = 0.012, stiffness = 120, damping = 12, max = 0.12, hang = 0 },
} :: { [string]: Spec }

function Secondary.attach(model: Model, specs: { [string]: Spec }): RBXScriptConnection
	local items = {}
	for name, spec in specs do
		local piece = model:FindFirstChild(name, true) :: BasePart?
		local partName = string.match(name, "^(.-)__")
		local part = partName and model:FindFirstChild(partName) :: BasePart?
		if piece and part then
			for _, w in piece:GetChildren() do
				if w:IsA("WeldConstraint") then
					w:Destroy()
				end
			end
			local hingeW = if spec.pivot then part.CFrame * CFrame.new(spec.pivot)
				else CFrame.new((piece.CFrame * CFrame.new(0, piece.Size.Y / 2, 0)).Position) * part.CFrame.Rotation
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1 = part, piece
			weld.C0 = part.CFrame:ToObjectSpace(hingeW)
			weld.C1 = piece.CFrame:ToObjectSpace(hingeW)
			weld.Parent = piece
			table.insert(items, { part = part, weld = weld, c0 = weld.C0, s = spec, a = 0, b = 0, va = 0, vb = 0, last = part.Position })
		end
	end
	return RunService.RenderStepped:Connect(function(dt: number)
		dt = math.clamp(dt, 1 / 240, 1 / 30)
		for _, it in items do
			local s = it.s
			local cf = it.part.CFrame
			local lv = cf:VectorToObjectSpace((cf.Position - it.last) / dt)
			it.last = cf.Position
			local down = cf:VectorToObjectSpace(Vector3.new(0, -1, 0))
			local hang = s.hang or 1
			local ta = lv.Z * (s.gain or 0.06) + hang * math.atan2(-down.Z, -down.Y) -- tangage : traîne derrière
			local tb = -lv.X * (s.gain or 0.06) + hang * math.atan2(down.X, -down.Y) -- roulis : traîne sur le côté
			local k, c, m = s.stiffness or 50, s.damping or 8, s.max or 1
			it.va += (k * (ta - it.a) - c * it.va) * dt
			it.vb += (k * (tb - it.b) - c * it.vb) * dt
			it.a = math.clamp(it.a + it.va * dt, -m, m)
			it.b = math.clamp(it.b + it.vb * dt, -m, m)
			it.weld.C0 = it.c0 * CFrame.Angles(it.a, 0, it.b)
		end
	end)
end

return Secondary
