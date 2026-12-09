--!strict
-- Data.luau (ServerScriptService.Server.Data) — player save data with UpdateAsync, retries,
-- autosave, BindToClose, and a session lock to avoid item duplication across servers.
-- For games with TRADING or very valuable items, prefer the community ProfileStore module.
-- Usage: Data.get(plr) -> table (mutate it on the server only; push UI updates with Net.fireClient).
local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local RunService = game:GetService("RunService")

local STORE = DataStoreService:GetDataStore("PlayerData_v1") -- bump version only with a migration
local TEMPLATE = { coins = 0, inventory = {}, stats = {}, version = 1 }
local LOCK_TTL = 120 -- seconds a session lock is trusted without refresh
local Data = {}
local profiles: { [Player]: any } = {}

local function deepCopy(t: any): any
	if type(t) ~= "table" then
		return t
	end
	local c = {}
	for k, v in t do
		c[k] = deepCopy(v)
	end
	return c
end

local function retry<T>(fn: () -> T): (boolean, T)
	local ok, res
	for i = 1, 4 do
		ok, res = pcall(fn)
		if ok then
			break
		end
		task.wait(i * 1.5)
	end
	return ok, res
end

local function key(plr: Player)
	return "u_" .. plr.UserId
end

local function load(plr: Player)
	local data
	local ok = retry(function()
		STORE:UpdateAsync(key(plr), function(old)
			old = old or deepCopy(TEMPLATE)
			if old.lock and old.lock.job ~= game.JobId and os.time() - old.lock.t < LOCK_TTL then
				data = nil
				return nil -- locked by another live server: abort write, kick below
			end
			for k, v in TEMPLATE do -- add fields introduced after the player's last save
				if old[k] == nil then
					old[k] = deepCopy(v)
				end
			end
			old.lock = { job = game.JobId, t = os.time() }
			data = old
			return old
		end)
	end)
	if not ok or not data then
		plr:Kick("Your data is still saving on another server, please rejoin in a minute.")
		return
	end
	profiles[plr] = data
end

local function save(plr: Player, release: boolean)
	local data = profiles[plr]
	if not data then
		return
	end
	retry(function()
		STORE:UpdateAsync(key(plr), function(old)
			if old and old.lock and old.lock.job ~= game.JobId then
				return nil -- someone else owns it now; never overwrite
			end
			data.lock = if release then nil else { job = game.JobId, t = os.time() }
			return data
		end)
	end)
end

function Data.get(plr: Player): any
	return profiles[plr]
end

Players.PlayerAdded:Connect(load)
for _, p in Players:GetPlayers() do
	task.spawn(load, p)
end
Players.PlayerRemoving:Connect(function(plr)
	save(plr, true)
	profiles[plr] = nil
end)
task.spawn(function()
	while true do
		task.wait(60)
		for plr in profiles do
			task.spawn(save, plr, false)
		end
	end
end)
game:BindToClose(function()
	if RunService:IsStudio() then
		task.wait(1)
	end
	local pending = 0
	for plr in profiles do
		pending += 1
		task.spawn(function()
			save(plr, true)
			pending -= 1
		end)
	end
	while pending > 0 do
		task.wait()
	end
end)

return Data
