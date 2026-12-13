local tweenService = game:GetService("TweenService")
local debris = game:GetService("Debris")

local vfxPlayer = {}

local function scaleSequence(sequence, scale)
	local keypoints = {}
	for _, keypoint in sequence.Keypoints do
		table.insert(keypoints, NumberSequenceKeypoint.new(keypoint.Time, keypoint.Value * scale, keypoint.Envelope * scale))
	end
	return NumberSequence.new(keypoints)
end

function vfxPlayer.scale(root, scale)
	if scale == 1 then
		return
	end
	for _, object in root:GetDescendants() do
		if object:IsA("ParticleEmitter") then
			object.Size = scaleSequence(object.Size, scale)
			object.Speed = NumberRange.new(object.Speed.Min * scale, object.Speed.Max * scale)
			object.Acceleration *= scale
		elseif object:IsA("Attachment") then
			object.Position *= scale
		elseif object:IsA("Beam") then
			object.Width0 *= scale
			object.Width1 *= scale
			object.CurveSize0 *= scale
			object.CurveSize1 *= scale
		elseif object:IsA("PointLight") then
			object.Range *= scale
		end
	end
	if root:IsA("BasePart") then
		root.Size *= scale
	end
end

local function fire(object)
	if object:IsA("PointLight") then
		object.Brightness = object:GetAttribute("FlashBrightness") or 5
		tweenService:Create(object, TweenInfo.new(object:GetAttribute("FlashTime") or 0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Brightness = 0 }):Play()
		return
	end
	if object:IsA("ParticleEmitter") then
		local startScale = object:GetAttribute("TimeScale_Start")
		if startScale then
			object.TimeScale = startScale
			tweenService:Create(object, TweenInfo.new(object:GetAttribute("TimeScale_Duration") or 0.1), {
				TimeScale = object:GetAttribute("TimeScale_End") or startScale,
			}):Play()
		end
		local count = object:GetAttribute("EmitCount") or object:GetAttribute("Amount")
		if count and count > 0 then
			object:Emit(count)
		end
	end
	local duration = object:GetAttribute("EmitDuration") or 0
	if duration > 0 then
		object.Enabled = true
		task.delay(duration, function()
			object.Enabled = false
		end)
	end
end

function vfxPlayer.emit(root)
	local longest = 0
	for _, object in root:GetDescendants() do
		local isEmitter = object:IsA("ParticleEmitter")
		if not (isEmitter or object:IsA("Beam") or object:IsA("Trail") or object:IsA("PointLight")) then
			continue
		end
		local delay = object:GetAttribute("EmitDelay") or 0
		local duration = object:GetAttribute("EmitDuration") or 0
		local life = isEmitter and object.Lifetime.Max / math.max(object.TimeScale, 0.05) or 0
		longest = math.max(longest, delay + duration + life)
		if delay > 0 then
			task.delay(delay, fire, object)
		else
			fire(object)
		end
	end
	return longest
end

function vfxPlayer.play(template, cframe, options)
	options = options or {}
	local clone = template:Clone()
	clone:PivotTo(cframe)
	vfxPlayer.scale(clone, options.scale or 1)
	clone.Parent = options.parent or workspace
	local longest = vfxPlayer.emit(clone)
	debris:AddItem(clone, longest + 0.5)
	return clone
end

function vfxPlayer.impactFrame(holdTime)
	local correction = Instance.new("ColorCorrectionEffect")
	correction.Name = "ImpactFrame"
	correction.Parent = game:GetService("Lighting")
	tweenService:Create(correction, TweenInfo.new(0.05), { Saturation = -1, Brightness = -1, Contrast = 6 }):Play()
	task.delay(holdTime or 0.075, function()
		local tween = tweenService:Create(correction, TweenInfo.new(0.05), { Saturation = 0, Brightness = 0, Contrast = 0 })
		tween.Completed:Once(function()
			correction:Destroy()
		end)
		tween:Play()
	end)
end

return vfxPlayer
