--!nonstrict
-- CityGen.luau — procedural city builder (run ONCE in Studio: command bar / Studio MCP, then save the place).
-- Not a game script: do not leave it in ServerScriptService.
--
--   local CityGen = require(game.ReplicatedStorage.Shared.CityGen)
--   CityGen.build({ seed = 7, blocks = 6, origin = Vector3.new(0, 0, 0) })      -- 6x6 blocks, ~1000x1000 studs
--   CityGen.lighting("sunset")                                                   -- "day" | "sunset" | "night"
--
-- Layout: grid of square blocks separated by roads (asphalt + dashed lanes + crosswalks + curbed sidewalks).
-- District by distance to centre: DOWNTOWN (glass towers 120-260 studs), MID (brick/concrete apartments
-- 40-110), OUTSKIRTS (houses with pitched roofs, gardens). ~8 % of blocks become parks (grass, trees, fountain).
-- Buildings are built from stacked floor slabs + recessed glass bands + pillars: reads as windows from far
-- with ~30-60 parts per building (no per-window parts). Lamps every `lampEvery` studs, trees, benches, hydrants.
-- Replace primitives by your Blender props: opts.props = { Lamp = model, Tree = model, Bench = model, Car = model }
-- (cloned, PivotTo'ed at the spot; pivot = base centre, facing -Z).
-- Perf: everything Anchored, small props CastShadow=false / CanCollide=false; use StreamingEnabled for > 4x4 blocks.
local CityGen = {}

local Lighting = game:GetService("Lighting")

local PALETTE = {
	asphalt = Color3.fromRGB(46, 48, 54), lane = Color3.fromRGB(235, 235, 225), yellow = Color3.fromRGB(245, 196, 40),
	sidewalk = Color3.fromRGB(176, 172, 166), curb = Color3.fromRGB(140, 136, 130), grass = Color3.fromRGB(88, 168, 72),
	glassDown = { Color3.fromRGB(70, 120, 170), Color3.fromRGB(60, 90, 120), Color3.fromRGB(110, 160, 190), Color3.fromRGB(40, 60, 80) },
	frameDown = { Color3.fromRGB(210, 214, 220), Color3.fromRGB(60, 64, 72), Color3.fromRGB(150, 156, 166) },
	wallMid = { Color3.fromRGB(168, 84, 62), Color3.fromRGB(196, 170, 130), Color3.fromRGB(150, 150, 156), Color3.fromRGB(122, 70, 58), Color3.fromRGB(220, 206, 180) },
	glassMid = Color3.fromRGB(58, 80, 100),
	house = { Color3.fromRGB(240, 232, 214), Color3.fromRGB(190, 214, 230), Color3.fromRGB(236, 200, 170), Color3.fromRGB(200, 222, 190) },
	roof = { Color3.fromRGB(150, 60, 50), Color3.fromRGB(70, 74, 84), Color3.fromRGB(110, 80, 60) },
	leaf = { Color3.fromRGB(70, 150, 60), Color3.fromRGB(56, 128, 54), Color3.fromRGB(96, 170, 70) },
	trunk = Color3.fromRGB(110, 78, 52), metal = Color3.fromRGB(60, 62, 68), lampGlow = Color3.fromRGB(255, 214, 150),
}

local rng: Random
local function pick(t) return t[rng:NextInteger(1, #t)] end

local function part(parent, size: Vector3, cf: CFrame, color: Color3, mat: Enum.Material?, o)
	local p = Instance.new((o and o.class) or "Part")
	p.Anchored, p.Size, p.CFrame, p.Color = true, size, cf, color
	p.Material = mat or Enum.Material.SmoothPlastic
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	if o then
		if o.small then
			p.CastShadow, p.CanCollide = false, false
		end
		if o.shape then
			(p :: Part).Shape = o.shape
		end
		if o.name then
			p.Name = o.name
		end
	end
	p.Parent = parent
	return p
end

local function folder(name, parent)
	local f = Instance.new(if name == "City" then "Model" else "Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function placeProp(opts, kind: string, parent, cf: CFrame): boolean
	local m = opts.props and opts.props[kind]
	if not m then
		return false
	end
	local c = m:Clone()
	c:PivotTo(cf)
	c.Parent = parent
	return true
end

-- ---------------------------------------------------------------- props
local function lamp(opts, parent, pos: Vector3, facing: number)
	local cf = CFrame.new(pos) * CFrame.Angles(0, facing, 0)
	if placeProp(opts, "Lamp", parent, cf) then
		return
	end
	local m = folder("Lamp", parent)
	part(m, Vector3.new(0.6, 16, 0.6), cf * CFrame.new(0, 8, 0), PALETTE.metal, Enum.Material.Metal, { small = true })
	part(m, Vector3.new(0.4, 0.4, 4), cf * CFrame.new(0, 15.8, -1.8), PALETTE.metal, Enum.Material.Metal, { small = true })
	local head = part(m, Vector3.new(1.4, 0.5, 2), cf * CFrame.new(0, 15.5, -3.6), PALETTE.lampGlow, Enum.Material.Neon, { small = true })
	local l = Instance.new("SpotLight")
	l.Face, l.Range, l.Angle, l.Brightness, l.Color = Enum.NormalId.Bottom, 26, 110, 2, PALETTE.lampGlow
	l.Parent = head
end

local function tree(opts, parent, pos: Vector3, scale: number)
	local cf = CFrame.new(pos) * CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), 0)
	if placeProp(opts, "Tree", parent, cf) then
		return
	end
	local m = folder("Tree", parent)
	local h = 7 * scale
	part(m, Vector3.new(1.2, h, 1.2) * Vector3.new(scale, 1, scale), cf * CFrame.new(0, h / 2, 0), PALETTE.trunk, Enum.Material.Wood, { small = true })
	local leaf = pick(PALETTE.leaf)
	for k = 1, 3 do -- 3 overlapping balls = stylised canopy
		local r = (5 + rng:NextNumber(0, 2)) * scale
		local off = Vector3.new(rng:NextNumber(-1.5, 1.5), h + r * 0.4 + (k - 1) * 1.4 * scale, rng:NextNumber(-1.5, 1.5))
		part(m, Vector3.new(r, r, r) * 1.0, cf * CFrame.new(off), leaf, Enum.Material.Grass, { small = true, shape = Enum.PartType.Ball })
	end
end

local function bench(opts, parent, cf: CFrame)
	if placeProp(opts, "Bench", parent, cf) then
		return
	end
	local m = folder("Bench", parent)
	local wood = Color3.fromRGB(150, 100, 60)
	part(m, Vector3.new(6, 0.4, 1.6), cf * CFrame.new(0, 1.6, 0), wood, Enum.Material.Wood, { small = true })
	part(m, Vector3.new(6, 1.4, 0.3), cf * CFrame.new(0, 2.6, 0.75), wood, Enum.Material.Wood, { small = true })
	for _, x in { -2.6, 2.6 } do
		part(m, Vector3.new(0.3, 1.6, 1.4), cf * CFrame.new(x, 0.8, 0), PALETTE.metal, Enum.Material.Metal, { small = true })
	end
end

local function hydrant(parent, pos: Vector3)
	local red = Color3.fromRGB(200, 40, 36)
	part(parent, Vector3.new(1, 2.4, 1), CFrame.new(pos + Vector3.new(0, 1.2, 0)), red, nil, { small = true, name = "Hydrant" })
	part(parent, Vector3.new(1.6, 0.5, 0.5), CFrame.new(pos + Vector3.new(0, 1.6, 0)), red, nil, { small = true })
end

local function car(opts, parent, cf: CFrame)
	cf *= CFrame.new(0, 0.4, 0) -- road surface
	if placeProp(opts, "Car", parent, cf) then
		return
	end
	local m = folder("Car", parent)
	local col = pick({ Color3.fromRGB(200, 40, 40), Color3.fromRGB(240, 240, 240), Color3.fromRGB(30, 30, 36), Color3.fromRGB(40, 90, 200), Color3.fromRGB(240, 190, 40) })
	part(m, Vector3.new(6, 2, 13), cf * CFrame.new(0, 1.9, 0), col, Enum.Material.SmoothPlastic, { small = true })
	part(m, Vector3.new(5.4, 1.8, 6.5), cf * CFrame.new(0, 3.8, 0.6), Color3.fromRGB(40, 50, 60), Enum.Material.Glass, { small = true })
	for _, x in { -2.9, 2.9 } do
		for _, z in { -4, 4.2 } do
			part(m, Vector3.new(1, 2.2, 2.2), cf * CFrame.new(x, 1.1, z), Color3.fromRGB(20, 20, 22), nil, { small = true, shape = Enum.PartType.Cylinder })
		end
	end
end

-- ---------------------------------------------------------------- buildings
-- base = ground centre of the lot, w x d footprint, front = direction (radians) the entrance faces.
local function tower(parent, base: CFrame, w: number, d: number, h: number)
	local m = folder("Tower", parent)
	local glass, frame = pick(PALETTE.glassDown), pick(PALETTE.frameDown)
	local floorH = 12
	local floors = math.max(3, math.floor(h / floorH))
	-- lobby (taller, darker glass) + floors: slab (frame) + recessed glass band
	part(m, Vector3.new(w - 2, floorH * 1.4, d - 2), base * CFrame.new(0, floorH * 0.7, 0), Color3.fromRGB(30, 36, 44), Enum.Material.Glass)
	local y = floorH * 1.4
	for _ = 1, floors do
		part(m, Vector3.new(w, 1.2, d), base * CFrame.new(0, y + 0.6, 0), frame, Enum.Material.Concrete)
		part(m, Vector3.new(w - 1.2, floorH - 1.2, d - 1.2), base * CFrame.new(0, y + 1.2 + (floorH - 1.2) / 2, 0), glass, Enum.Material.Glass)
		y += floorH
	end
	part(m, Vector3.new(w + 0.6, 2.4, d + 0.6), base * CFrame.new(0, y + 1.2, 0), frame, Enum.Material.Concrete) -- crown
	-- vertical mullions: corners + every ~10 studs (pillars read as window columns)
	local nx, nz = math.max(2, math.floor(w / 10)), math.max(2, math.floor(d / 10))
	for i = 0, nx do
		local x = -w / 2 + w * i / nx
		for _, z in { -d / 2, d / 2 } do
			part(m, Vector3.new(0.8, y - floorH * 1.4, 0.8), base * CFrame.new(x, floorH * 1.4 + (y - floorH * 1.4) / 2, z), frame, Enum.Material.Metal)
		end
	end
	for j = 1, nz - 1 do
		local z = -d / 2 + d * j / nz
		for _, x in { -w / 2, w / 2 } do
			part(m, Vector3.new(0.8, y - floorH * 1.4, 0.8), base * CFrame.new(x, floorH * 1.4 + (y - floorH * 1.4) / 2, z), frame, Enum.Material.Metal)
		end
	end
	-- roof: stepped setback on tall ones, AC units, antenna
	if h > 160 then
		local w2, d2 = w * 0.6, d * 0.6
		part(m, Vector3.new(w2, 24, d2), base * CFrame.new(0, y + 2.4 + 12, 0), glass, Enum.Material.Glass)
		part(m, Vector3.new(w2 + 0.6, 1.5, d2 + 0.6), base * CFrame.new(0, y + 2.4 + 24.75, 0), frame, Enum.Material.Concrete)
		part(m, Vector3.new(0.6, 30, 0.6), base * CFrame.new(0, y + 2.4 + 25.5 + 15, 0), PALETTE.metal, Enum.Material.Metal, { small = true })
		local tip = part(m, Vector3.new(1.2, 1.2, 1.2), base * CFrame.new(0, y + 2.4 + 25.5 + 30, 0), Color3.fromRGB(255, 40, 40), Enum.Material.Neon, { small = true })
		tip.Name = "BeaconLight"
	else
		for _ = 1, rng:NextInteger(2, 4) do
			local p = Vector3.new(rng:NextNumber(-w / 3, w / 3), y + 2.4 + 1.5, rng:NextNumber(-d / 3, d / 3))
			part(m, Vector3.new(4, 3, 4), base * CFrame.new(p), Color3.fromRGB(170, 172, 176), Enum.Material.DiamondPlate, { small = true })
		end
	end
end

local function apartment(parent, base: CFrame, w: number, d: number, h: number)
	local m = folder("Apartment", parent)
	local wall = pick(PALETTE.wallMid)
	local floorH = 10
	local floors = math.max(2, math.floor(h / floorH))
	local mat = if rng:NextNumber() < 0.5 then Enum.Material.Brick else Enum.Material.Concrete
	-- solid core slightly inset, window bands proud of it, wall slabs between bands
	part(m, Vector3.new(w - 1, floors * floorH, d - 1), base * CFrame.new(0, floors * floorH / 2, 0), wall, mat)
	for f = 0, floors - 1 do
		local y = f * floorH
		part(m, Vector3.new(w, 1.4, d), base * CFrame.new(0, y + 0.7, 0), wall:Lerp(Color3.new(1, 1, 1), 0.25), Enum.Material.Concrete)
		if f > 0 then
			part(m, Vector3.new(w - 3, 4.5, d - 0.6), base * CFrame.new(0, y + 5, 0), PALETTE.glassMid, Enum.Material.Glass)
			part(m, Vector3.new(w - 0.6, 4.5, d - 3), base * CFrame.new(0, y + 5, 0), PALETTE.glassMid, Enum.Material.Glass)
		end
	end
	-- vertical piers cutting the window bands into windows (front/back and sides)
	for i = 1, math.floor(w / 7) - 1 do
		local x = -w / 2 + i * w / math.floor(w / 7)
		part(m, Vector3.new(1.4, floors * floorH - floorH, d + 0.2), base * CFrame.new(x, floorH + (floors * floorH - floorH) / 2, 0), wall, mat)
	end
	for i = 1, math.floor(d / 7) - 1 do
		local z = -d / 2 + i * d / math.floor(d / 7)
		part(m, Vector3.new(w + 0.2, floors * floorH - floorH, 1.4), base * CFrame.new(0, floorH + (floors * floorH - floorH) / 2, z), wall, mat)
	end
	-- ground-floor shop front facing the street (-Z) + awning
	part(m, Vector3.new(w - 4, 7, 0.4), base * CFrame.new(0, 4, -d / 2 - 0.1), Color3.fromRGB(150, 190, 210), Enum.Material.Glass)
	part(m, Vector3.new(w - 2, 0.4, 4), base * CFrame.new(0, 8.6, -d / 2 - 2), pick({ Color3.fromRGB(200, 50, 50), Color3.fromRGB(40, 120, 70), Color3.fromRGB(40, 70, 150) }), Enum.Material.Fabric, { small = true })
	-- roof parapet + water tank
	local top = floors * floorH
	part(m, Vector3.new(w + 0.4, 2, d + 0.4), base * CFrame.new(0, top + 1, 0), wall:Lerp(Color3.new(0, 0, 0), 0.2), Enum.Material.Concrete)
	if rng:NextNumber() < 0.6 then
		part(m, Vector3.new(8, 6, 6), base * CFrame.new(rng:NextNumber(-w / 4, w / 4), top + 5, rng:NextNumber(-d / 4, d / 4)) * CFrame.Angles(0, 0, math.pi / 2),
			Color3.fromRGB(120, 90, 60), Enum.Material.Wood, { small = true, shape = Enum.PartType.Cylinder })
	end
end

local function house(opts, parent, base: CFrame, w: number, d: number)
	local m = folder("House", parent)
	local wall, roof = pick(PALETTE.house), pick(PALETTE.roof)
	local hw, hd, hh = w * 0.6, d * 0.5, 11
	local c = base * CFrame.new(0, 0, d * 0.05)
	part(m, Vector3.new(w, 0.3, d), base * CFrame.new(0, 0.15, 0), PALETTE.grass, Enum.Material.Grass) -- garden
	part(m, Vector3.new(hw, hh, hd), c * CFrame.new(0, hh / 2, 0), wall, Enum.Material.Plaster)
	-- pitched roof: two wedges meeting at the ridge (overhang 1.5)
	local rh = 6
	for _, s in { -1, 1 } do
		local wd = part(m, Vector3.new(hw + 3, rh, hd / 2 + 1.5), c * CFrame.new(0, hh + rh / 2, s * (hd / 4 + 0.75)) * CFrame.Angles(0, if s > 0 then math.pi else 0, 0), -- slope faces -Z: tall side at the ridge
			roof, Enum.Material.Slate, { class = "WedgePart" })
		wd.Name = "Roof"
	end
	-- door, windows, path, fence, tree
	part(m, Vector3.new(3.5, 7, 0.3), c * CFrame.new(0, 3.5, -hd / 2 - 0.1), Color3.fromRGB(110, 70, 45), Enum.Material.Wood)
	for _, x in { -hw / 3, hw / 3 } do
		part(m, Vector3.new(3.4, 3.4, 0.3), c * CFrame.new(x, 6.5, -hd / 2 - 0.1), Color3.fromRGB(150, 200, 230), Enum.Material.Glass)
		part(m, Vector3.new(4, 0.4, 0.6), c * CFrame.new(x, 4.6, -hd / 2 - 0.2), Color3.new(1, 1, 1), nil, { small = true })
	end
	part(m, Vector3.new(3, 0.35, d / 2 - hd / 2), base * CFrame.new(0, 0.3, -d / 2 + (d / 2 - hd / 2) / 2), PALETTE.sidewalk, Enum.Material.Concrete, { small = true })
	for _, x in { -w / 2 + 0.3, w / 2 - 0.3 } do
		part(m, Vector3.new(0.4, 2.6, d - 1), base * CFrame.new(x, 1.3, 0), Color3.new(1, 1, 1), Enum.Material.Wood, { small = true })
	end
	tree(opts, m, (base * CFrame.new(w / 2 - 5, 0.3, -d / 2 + 6)).Position, 0.9)
end

local function park(opts, parent, base: CFrame, size: number)
	local m = folder("Park", parent)
	part(m, Vector3.new(size, 0.4, size), base * CFrame.new(0, 0.2, 0), PALETTE.grass, Enum.Material.Grass)
	for _, a in { 0, math.pi / 2 } do -- cross paths
		part(m, Vector3.new(6, 0.45, size), base * CFrame.Angles(0, a, 0) * CFrame.new(0, 0.25, 0), Color3.fromRGB(196, 180, 150), Enum.Material.Sand, { small = true })
	end
	-- fountain
	part(m, Vector3.new(2, 20, 20), base * CFrame.new(0, 1, 0) * CFrame.Angles(0, 0, math.pi / 2), Color3.fromRGB(200, 200, 205), Enum.Material.Marble, { shape = Enum.PartType.Cylinder })
	part(m, Vector3.new(1.6, 17, 17), base * CFrame.new(0, 1.3, 0) * CFrame.Angles(0, 0, math.pi / 2), Color3.fromRGB(70, 150, 220), Enum.Material.Glass, { shape = Enum.PartType.Cylinder, small = true })
	part(m, Vector3.new(6, 1.6, 1.6), base * CFrame.new(0, 4, 0) * CFrame.Angles(0, 0, math.pi / 2), Color3.fromRGB(200, 200, 205), Enum.Material.Marble, { shape = Enum.PartType.Cylinder, small = true })
	for _ = 1, math.floor(size / 9) do
		local p = Vector3.new(rng:NextNumber(-size / 2 + 6, size / 2 - 6), 0.4, rng:NextNumber(-size / 2 + 6, size / 2 - 6))
		if math.abs(p.X) > 7 and math.abs(p.Z) > 7 then
			tree(opts, m, (base * CFrame.new(p)).Position, rng:NextNumber(0.9, 1.4))
		end
	end
	for _, a in { 0, math.pi / 2, math.pi, -math.pi / 2 } do
		bench(opts, m, base * CFrame.Angles(0, a, 0) * CFrame.new(6, 0.4, -14))
	end
end

-- ---------------------------------------------------------------- roads
local function road(parent, cf: CFrame, len: number, width: number)
	part(parent, Vector3.new(width, 0.4, len), cf * CFrame.new(0, 0.2, 0), PALETTE.asphalt, Enum.Material.Asphalt)
	local dash, gap = 8, 8
	local n = math.floor(len / (dash + gap))
	for i = 0, n - 1 do -- centre double yellow on avenues, dashed white otherwise
		local z = -len / 2 + (i + 0.5) * (dash + gap)
		part(parent, Vector3.new(0.5, 0.05, dash), cf * CFrame.new(0, 0.42, z), PALETTE.lane, Enum.Material.SmoothPlastic, { small = true })
	end
end

local function crosswalk(parent, cf: CFrame, width: number)
	for i = -3, 3 do
		part(parent, Vector3.new(2, 0.05, 7), cf * CFrame.new(i * (width / 8), 0.42, 0), PALETTE.lane, Enum.Material.SmoothPlastic, { small = true })
	end
end

-- ---------------------------------------------------------------- public
export type Opts = {
	seed: number?, blocks: number?, blockSize: number?, roadWidth: number?, sidewalk: number?, origin: Vector3?,
	lampEvery: number?, parkChance: number?, cars: number?, parent: Instance?, props: { [string]: Model }?,
}

function CityGen.build(opts: Opts?): Model
	local o = opts or {}
	rng = Random.new(o.seed or 1)
	local nB, B, R, S = o.blocks or 6, o.blockSize or 140, o.roadWidth or 30, o.sidewalk or 10
	local origin = o.origin or Vector3.zero
	local pitch = B + R
	local total = nB * pitch + R
	local city = folder("City", o.parent or workspace)
	local roads, blds, props = folder("Roads", city), folder("Buildings", city), folder("Props", city)

	local half = total / 2
	local function at(x, z) return CFrame.new(origin + Vector3.new(x - half, 0, z - half)) end

	-- roads: nB+1 lines each way, crosswalks at every intersection
	for i = 0, nB do
		local c = R / 2 + i * pitch
		road(roads, at(c, half), total, R)
		road(roads, at(half, c) * CFrame.Angles(0, math.pi / 2, 0), total, R)
	end
	for i = 0, nB do
		for j = 0, nB do
			local x, z = R / 2 + i * pitch, R / 2 + j * pitch
			part(roads, Vector3.new(R, 0.41, R), at(x, z) * CFrame.new(0, 0.205, 0), PALETTE.asphalt, Enum.Material.Asphalt)
			for _, k in { -1, 1 } do
				crosswalk(roads, at(x, z + k * (R / 2 + 4)), R)
				crosswalk(roads, at(x + k * (R / 2 + 4), z) * CFrame.Angles(0, math.pi / 2, 0), R)
			end
		end
	end

	local centre = (nB - 1) / 2
	for bi = 0, nB - 1 do
		for bj = 0, nB - 1 do
			local cx, cz = R + bi * pitch + B / 2, R + bj * pitch + B / 2
			local bc = at(cx, cz)
			-- sidewalk slab (raised curb) covering the block
			part(roads, Vector3.new(B, 0.8, B), bc * CFrame.new(0, 0.4, 0), PALETTE.sidewalk, Enum.Material.Concrete)
			part(roads, Vector3.new(B + 0.6, 0.6, B + 0.6), bc * CFrame.new(0, 0.3, 0), PALETTE.curb, Enum.Material.Concrete)
			-- lamps, hydrants, sidewalk trees along the 4 edges
			local every = o.lampEvery or 35
			for k = 0, math.floor(B / every) - 1 do
				local t = -B / 2 + (k + 0.5) * B / math.floor(B / every)
				for side = 0, 3 do
					local rot = CFrame.Angles(0, side * math.pi / 2, 0)
					local edge = bc * rot * CFrame.new(t, 0.8, -B / 2 + 1.5)
					lamp(o, props, edge.Position, side * math.pi / 2)
					if k % 2 == 1 then
						tree(o, props, (bc * rot * CFrame.new(t + every / 2, 0.8, -B / 2 + 4)).Position, 0.8)
					end
				end
			end
			hydrant(props, (bc * CFrame.new(B / 2 - 2, 0.8, -B / 2 + 2)).Position)

			local dist = math.max(math.abs(bi - centre), math.abs(bj - centre)) / math.max(centre, 1) -- 0 centre .. 1 edge
			local lotBase = bc * CFrame.new(0, 0.8, 0)
			local inner = B - S * 2
			if rng:NextNumber() < (o.parkChance or 0.08) and dist > 0.2 then
				park(o, blds, lotBase, inner)
			elseif dist < 0.45 then -- DOWNTOWN: 1-2 towers per block
				if rng:NextNumber() < 0.5 then
					tower(blds, lotBase, inner * 0.8, inner * 0.8, rng:NextNumber(150, 260) * (1 - dist * 0.6))
				else
					local w = inner / 2 - 4
					tower(blds, lotBase * CFrame.new(-inner / 4, 0, 0), w, inner * 0.7, rng:NextNumber(110, 220) * (1 - dist * 0.5))
					tower(blds, lotBase * CFrame.new(inner / 4, 0, 0), w, inner * 0.7, rng:NextNumber(90, 180) * (1 - dist * 0.5))
				end
			elseif dist < 0.8 then -- MID: 2x2 apartments, shop fronts facing outward
				local w = inner / 2 - 3
				for _, q in { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } } do
					local face = if q[2] < 0 then 0 else math.pi
					apartment(blds, lotBase * CFrame.new(q[1] * inner / 4, 0, q[2] * inner / 4) * CFrame.Angles(0, face, 0), w, w, rng:NextNumber(40, 110))
				end
			else -- OUTSKIRTS: 3x2 houses
				local w, d = inner / 3, inner / 2
				for ix = -1, 1 do
					for _, iz in { -1, 1 } do
						local face = if iz < 0 then 0 else math.pi
						house(o, blds, lotBase * CFrame.new(ix * w, 0, iz * d / 2) * CFrame.Angles(0, face, 0), w - 2, d - 2)
					end
				end
			end
		end
	end

	-- parked cars along random kerbs
	for _ = 1, o.cars or nB * nB * 2 do
		local i, j = rng:NextInteger(0, nB), rng:NextInteger(0, nB - 1)
		local along = R + j * pitch + rng:NextNumber(15, B - 15)
		local side = if rng:NextNumber() < 0.5 then -1 else 1
		local x = R / 2 + i * pitch + side * (R / 2 - 4.5)
		if rng:NextNumber() < 0.5 then
			car(o, props, at(x, along) * CFrame.Angles(0, if side > 0 then 0 else math.pi, 0))
		else
			car(o, props, at(along, x) * CFrame.Angles(0, if side > 0 then math.pi / 2 else -math.pi / 2, 0))
		end
	end
	return city
end

-- Lighting presets matched to a city (call once; tweak after).
function CityGen.lighting(mode: string?)
	local m = mode or "day"
	for _, c in Lighting:GetChildren() do
		if c:IsA("Atmosphere") or c:IsA("BloomEffect") or c:IsA("ColorCorrectionEffect") or c:IsA("SunRaysEffect") then
			c:Destroy()
		end
	end
	Lighting.Technology = Enum.Technology.Future
	local atm, bloom, cc = Instance.new("Atmosphere"), Instance.new("BloomEffect"), Instance.new("ColorCorrectionEffect")
	atm.Parent, bloom.Parent, cc.Parent = Lighting, Lighting, Lighting
	if m == "night" then
		Lighting.ClockTime, Lighting.Brightness, Lighting.EnvironmentDiffuseScale = 0.5, 1, 0.4
		atm.Density, atm.Haze, atm.Color, atm.Decay = 0.35, 1.5, Color3.fromRGB(60, 70, 110), Color3.fromRGB(30, 30, 60)
		bloom.Intensity, bloom.Size, bloom.Threshold = 1, 30, 0.9
		cc.Saturation, cc.Contrast, cc.TintColor = 0.1, 0.15, Color3.fromRGB(210, 220, 255)
	elseif m == "sunset" then
		Lighting.ClockTime, Lighting.Brightness, Lighting.EnvironmentDiffuseScale = 17.6, 2.5, 0.8
		atm.Density, atm.Haze, atm.Color, atm.Decay = 0.35, 2, Color3.fromRGB(255, 190, 150), Color3.fromRGB(140, 90, 110)
		bloom.Intensity, bloom.Size, bloom.Threshold = 0.7, 24, 1.3
		cc.Saturation, cc.Contrast, cc.TintColor = 0.15, 0.1, Color3.fromRGB(255, 236, 220)
	else
		Lighting.ClockTime, Lighting.Brightness, Lighting.EnvironmentDiffuseScale = 14, 3, 1
		atm.Density, atm.Haze, atm.Color, atm.Decay = 0.3, 1, Color3.fromRGB(199, 221, 255), Color3.fromRGB(106, 112, 125)
		bloom.Intensity, bloom.Size, bloom.Threshold = 0.5, 24, 1.6
		cc.Saturation, cc.Contrast = 0.15, 0.08
	end
end

return CityGen
