local vfxBuilder = {}

local function numberSequence(points)
	local keypoints = {}
	for _, point in points do
		table.insert(keypoints, NumberSequenceKeypoint.new(point[1], point[2], point[3] or 0))
	end
	return NumberSequence.new(keypoints)
end

local function colorSequence(points)
	local keypoints = {}
	for _, point in points do
		table.insert(keypoints, ColorSequenceKeypoint.new(point[1], Color3.new(point[2], point[3], point[4])))
	end
	return ColorSequence.new(keypoints)
end

local function decode(value, made)
	if type(value) ~= "table" then
		return value
	end
	local kind, data = value[1], value[2]
	if kind == "NS" then
		return numberSequence(data)
	elseif kind == "CS" then
		return colorSequence(data)
	elseif kind == "NR" then
		return NumberRange.new(data[1], data[2])
	elseif kind == "V3" then
		return Vector3.new(data[1], data[2], data[3])
	elseif kind == "V2" then
		return Vector2.new(data[1], data[2])
	elseif kind == "C3" then
		return Color3.new(data[1], data[2], data[3])
	elseif kind == "CF" then
		return CFrame.new(table.unpack(data))
	elseif kind == "E" then
		return data
	elseif kind == "R" then
		return made[data]
	elseif kind == "N" or kind == "B" or kind == "S" then
		return data
	end
	return nil
end

local skipped = {
	Parent = true,
	Name = true,
}

function vfxBuilder.build(data, parent, pivot)
	local made = {}
	local deferred = {}
	local roots = {}
	for _, entry in data do
		local ok, instance = pcall(Instance.new, entry.c)
		if ok then
			instance.Name = entry.n
			made[entry.i] = instance
		end
	end
	for _, entry in data do
		local instance = made[entry.i]
		if instance then
			for key, value in entry.pr do
				if skipped[key] then
					continue
				end
				if type(value) == "table" and value[1] == "R" then
					table.insert(deferred, { instance, key, value[2] })
				else
					local decoded = decode(value, made)
					if decoded ~= nil then
						pcall(function()
							instance[key] = decoded
						end)
					end
				end
			end
			for key, value in entry.a or {} do
				local decoded = decode(value, made)
				pcall(function()
					instance:SetAttribute(key, decoded)
				end)
			end
			if instance:IsA("ParticleEmitter") or instance:IsA("Beam") or instance:IsA("Trail") then
				instance.Enabled = false
			end
		end
	end
	for _, item in deferred do
		local target = made[item[3]]
		if target then
			pcall(function()
				item[1][item[2]] = target
			end)
		end
	end
	for _, entry in data do
		local instance = made[entry.i]
		if instance then
			local parentInstance = made[entry.p]
			if parentInstance then
				instance.Parent = parentInstance
			else
				table.insert(roots, instance)
			end
		end
	end
	local container
	if #roots == 1 then
		container = roots[1]
	else
		container = Instance.new("Model")
		container.Name = "VfxBuild"
		for _, root in roots do
			root.Parent = container
		end
	end
	for _, object in container:GetDescendants() do
		if object:IsA("BasePart") then
			object.Anchored = true
			object.CanCollide = false
			object.CanQuery = false
			object.CanTouch = false
			object.Transparency = 1
		end
	end
	if container:IsA("BasePart") then
		container.Anchored = true
		container.CanCollide = false
		container.Transparency = 1
	end
	if pivot then
		container:PivotTo(pivot)
	end
	container.Parent = parent
	return container
end

return vfxBuilder
