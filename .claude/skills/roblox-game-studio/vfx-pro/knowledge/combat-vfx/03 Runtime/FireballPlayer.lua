local combatVfx = script.Parent
local vfxPlayer = require(combatVfx:WaitForChild("VfxPlayer"))

local fireballPlayer = {}

local function setStreams(ball, enabled)
	for _, object in ball:GetDescendants() do
		if object:GetAttribute("Stream") and (object:IsA("ParticleEmitter") or object:IsA("Trail")) then
			object.Enabled = enabled
		elseif object:IsA("PointLight") then
			object.Enabled = enabled
		end
	end
end

function fireballPlayer.explode(cframe, options)
	options = options or {}
	if options.impactFrame then
		vfxPlayer.impactFrame()
	end
	return vfxPlayer.play(combatVfx.FireballExplosion, cframe, options)
end

function fireballPlayer.shoot(origin, target, options)
	options = options or {}
	local speed = options.speed or 80
	local parent = options.parent or workspace
	local ball = combatVfx.Fireball:Clone()
	ball.CFrame = CFrame.lookAt(origin, target)
	ball.Parent = parent
	setStreams(ball, true)
	local distance = (target - origin).Magnitude
	local travelTime = distance / speed
	local started = os.clock()
	while true do
		local alpha = math.min((os.clock() - started) / travelTime, 1)
		ball.CFrame = CFrame.lookAt(origin:Lerp(target, alpha), target + (target - origin).Unit)
		if alpha >= 1 then
			break
		end
		task.wait()
	end
	setStreams(ball, false)
	task.delay(1.2, function()
		ball:Destroy()
	end)
	return fireballPlayer.explode(CFrame.new(target), { parent = parent, scale = options.scale, impactFrame = options.impactFrame })
end

return fireballPlayer
