--!strict
-- Net.luau (ReplicatedStorage.Shared.Net) — the ONLY place remotes are created/fetched.
-- Server: Net.on(name, handler, perSecond) validates rate + wraps errors. Client: Net.fire / Net.invoke.
-- Rule: clients send INTENT ("UseSkill", "Hatch", eggId), never results (damage, coins, positions).
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local IS_SERVER = RunService:IsServer()

local Net = {}
local folder: Folder
if IS_SERVER then
	folder = ReplicatedStorage:FindFirstChild("Remotes") :: Folder? or Instance.new("Folder")
	folder.Name = "Remotes"
	folder.Parent = ReplicatedStorage
else
	folder = ReplicatedStorage:WaitForChild("Remotes") :: Folder
end

local function get(name: string, class: string): any
	local r = folder:FindFirstChild(name)
	if not r then
		assert(IS_SERVER, "remote " .. name .. " not created by server yet")
		r = Instance.new(class)
		r.Name = name
		r.Parent = folder
	end
	return r
end

-- SERVER --------------------------------------------------------------
local buckets: { [Player]: { [string]: { n: number, t: number } } } = {}
local function allowed(plr: Player, name: string, perSecond: number): boolean
	local b = buckets[plr] or {}
	buckets[plr] = b
	local e = b[name] or { n = 0, t = os.clock() }
	b[name] = e
	if os.clock() - e.t >= 1 then
		e.n, e.t = 0, os.clock()
	end
	e.n += 1
	return e.n <= perSecond
end
if IS_SERVER then
	game:GetService("Players").PlayerRemoving:Connect(function(p)
		buckets[p] = nil
	end)
end

function Net.on(name: string, handler: (Player, ...any) -> (), perSecond: number?)
	get(name, "RemoteEvent").OnServerEvent:Connect(function(plr: Player, ...)
		if allowed(plr, name, perSecond or 10) then
			local ok, err = pcall(handler, plr, ...)
			if not ok then
				warn(("[Net] %s from %s: %s"):format(name, plr.Name, tostring(err)))
			end
		end
	end)
end

function Net.handle(name: string, handler: (Player, ...any) -> ...any, perSecond: number?)
	get(name, "RemoteFunction").OnServerInvoke = function(plr: Player, ...)
		if not allowed(plr, name, perSecond or 5) then
			return nil
		end
		return handler(plr, ...)
	end
end

function Net.fireClient(name: string, plr: Player, ...: any)
	get(name, "RemoteEvent"):FireClient(plr, ...)
end
function Net.fireAll(name: string, ...: any)
	get(name, "RemoteEvent"):FireAllClients(...)
end

-- CLIENT --------------------------------------------------------------
function Net.fire(name: string, ...: any)
	(folder:WaitForChild(name) :: RemoteEvent):FireServer(...)
end
function Net.invoke(name: string, ...: any): ...any
	return (folder:WaitForChild(name) :: RemoteFunction):InvokeServer(...)
end
function Net.listen(name: string, fn: (...any) -> ())
	return (folder:WaitForChild(name) :: RemoteEvent).OnClientEvent:Connect(fn)
end

-- Server must also declare client-bound events up front so clients can WaitForChild them.
function Net.declare(...: string)
	for _, n in { ... } do
		get(n, "RemoteEvent")
	end
end

return Net
