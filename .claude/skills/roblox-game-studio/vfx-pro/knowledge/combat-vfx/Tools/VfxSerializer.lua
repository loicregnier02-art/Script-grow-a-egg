local vfxSerializer = {}

local properties = {
	Part = { "Size", "CFrame" },
	Attachment = { "CFrame" },
	PointLight = { "Color", "Range", "Brightness", "Shadows" },
	ParticleEmitter = { "Texture", "Lifetime", "Size", "Transparency", "Color", "Speed", "SpreadAngle", "Orientation", "Shape", "ShapeInOut", "ShapeStyle", "EmissionDirection", "Rotation", "RotSpeed", "Drag", "Acceleration", "Squash", "LightEmission", "LightInfluence", "Brightness", "ZOffset", "LockedToPart", "TimeScale", "FlipbookLayout", "FlipbookMode", "FlipbookFramerate", "FlipbookStartRandom", "Rate", "VelocityInheritance" },
	Beam = { "Attachment0", "Attachment1", "Texture", "TextureMode", "TextureLength", "TextureSpeed", "Width0", "Width1", "CurveSize0", "CurveSize1", "Segments", "FaceCamera", "Color", "Transparency", "LightEmission", "LightInfluence", "Brightness", "ZOffset" },
	Trail = { "Attachment0", "Attachment1", "Texture", "TextureMode", "TextureLength", "Lifetime", "MinLength", "FaceCamera", "WidthScale", "Color", "Transparency", "LightEmission", "LightInfluence", "Brightness" },
}

local function number(value)
	local rounded = math.floor(value * 1000 + 0.5) / 1000
	if rounded == math.floor(rounded) then
		return tostring(math.floor(rounded))
	end
	return tostring(rounded)
end

local function encode(value, ids)
	local kind = typeof(value)
	if kind == "number" then
		return number(value)
	elseif kind == "boolean" then
		return tostring(value)
	elseif kind == "string" then
		return string.format("%q", value)
	elseif kind == "NumberSequence" then
		local parts = {}
		for _, keypoint in value.Keypoints do
			table.insert(parts, "{" .. number(keypoint.Time) .. "," .. number(keypoint.Value) .. "," .. number(keypoint.Envelope) .. "}")
		end
		return '{"NS",{' .. table.concat(parts, ",") .. "}}"
	elseif kind == "ColorSequence" then
		local parts = {}
		for _, keypoint in value.Keypoints do
			local c = keypoint.Value
			table.insert(parts, "{" .. number(keypoint.Time) .. "," .. number(c.R) .. "," .. number(c.G) .. "," .. number(c.B) .. "}")
		end
		return '{"CS",{' .. table.concat(parts, ",") .. "}}"
	elseif kind == "NumberRange" then
		return '{"NR",{' .. number(value.Min) .. "," .. number(value.Max) .. "}}"
	elseif kind == "Vector3" then
		return '{"V3",{' .. number(value.X) .. "," .. number(value.Y) .. "," .. number(value.Z) .. "}}"
	elseif kind == "Vector2" then
		return '{"V2",{' .. number(value.X) .. "," .. number(value.Y) .. "}}"
	elseif kind == "Color3" then
		return '{"C3",{' .. number(value.R) .. "," .. number(value.G) .. "," .. number(value.B) .. "}}"
	elseif kind == "CFrame" then
		local parts = {}
		for _, component in { value:GetComponents() } do
			table.insert(parts, number(component))
		end
		return '{"CF",{' .. table.concat(parts, ",") .. "}}"
	elseif kind == "EnumItem" then
		return '{"E",' .. value.Value .. "}"
	elseif kind == "Instance" then
		return ids[value] and ('{"R",' .. ids[value] .. "}") or nil
	end
	return nil
end

local function attributeValue(value)
	local kind = typeof(value)
	if kind == "number" then
		return '{"N",' .. number(value) .. "}"
	elseif kind == "boolean" then
		return '{"B",' .. tostring(value) .. "}"
	elseif kind == "string" then
		return '{"S",' .. string.format("%q", value) .. "}"
	elseif kind == "Color3" then
		return '{"C3",{' .. number(value.R) .. "," .. number(value.G) .. "," .. number(value.B) .. "}}"
	end
	return nil
end

local defaultCache = {}

local function defaultFor(className, name)
	local cache = defaultCache[className]
	if not cache then
		cache = {}
		local ok, instance = pcall(Instance.new, className)
		if ok then
			for _, property in properties[className] or {} do
				local readOk, value = pcall(function()
					return instance[property]
				end)
				if readOk then
					cache[property] = encode(value, {})
				end
			end
			instance:Destroy()
		end
		defaultCache[className] = cache
	end
	return cache[name]
end

function vfxSerializer.serialize(root)
	local list = { root }
	for _, object in root:GetDescendants() do
		if properties[object.ClassName] or object:IsA("Folder") then
			table.insert(list, object)
		end
	end
	local ids = {}
	for index, object in list do
		ids[object] = index
	end
	local lines = { "return {" }
	for index, object in list do
		local props = {}
		for _, name in properties[object.ClassName] or {} do
			local ok, value = pcall(function()
				return object[name]
			end)
			if ok then
				local encoded = encode(value, ids)
				if encoded and (encoded ~= defaultFor(object.ClassName, name) or name == "Texture") then
					table.insert(props, name .. "=" .. encoded)
				end
			end
		end
		local attrs = {}
		for name, value in object:GetAttributes() do
			local encoded = attributeValue(value)
			if encoded then
				table.insert(attrs, name .. "=" .. encoded)
			end
		end
		local parentId = object == root and -1 or (ids[object.Parent] or -1)
		table.insert(lines, string.format("\t{i=%d,p=%d,c=%q,n=%q,pr={%s},a={%s}},", index, parentId, object.ClassName, object.Name, table.concat(props, ","), table.concat(attrs, ",")))
	end
	table.insert(lines, "}")
	return table.concat(lines, "\n")
end

return vfxSerializer
