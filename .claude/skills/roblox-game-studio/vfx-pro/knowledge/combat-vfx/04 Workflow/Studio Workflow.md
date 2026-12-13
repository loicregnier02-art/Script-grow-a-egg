---
tags: [workflow, studio]
---
# Studio Workflow (Roblox Studio MCP)

← [[00 START HERE]] · see also [[Verification]], [[Gotchas]]

## Tools
- `mcp__Roblox_Studio__list_roblox_studios`: pick the place by its name.
- `execute_luau` (Edit datamodel): build and modify instances, run tests and loops. **Never set `.Source` with it.**
- `multi_edit`: create or modify ModuleScripts/Scripts (the first edit with an empty `old_string` creates the file; pass `className`).
- `screen_capture` with camera_position + look_at_position, for frozen frames.
- `get_console_output`: errors and "Asset is not approved" warnings.
- `start_stop_play`: a quick Play sanity test.

## Install the runtime (once per place)
1. `multi_edit` → `game.ReplicatedStorage.CombatVfx.VfxPlayer` (ModuleScript) with the contents of `03 Runtime/VfxPlayer.lua`. Create the `CombatVfx` Folder first with `execute_luau` if it's missing.
2. `multi_edit` → `game.ReplicatedStorage.CombatVfx.VfxBuilder` with `Tools/VfxBuilder.lua`.
3. Optional: `FireballPlayer.lua`, `Tools/VfxSerializer.lua` (ServerStorage), `Tools/PackGalleryTool.lua` (ServerStorage).

## Data format
Effect files return a list of `{i, p, c, n, pr, a}` entries:
- `i` = id, `p` = parent id (−1 = root), `c` = ClassName, `n` = Name
- `pr` = properties, `a` = attributes

Typed values are tagged:
| Tag | Type |
|---|---|
| `{"NS",{{t,v,env}…}}` | NumberSequence |
| `{"CS",{{t,r,g,b}…}}` | ColorSequence |
| `{"NR",{min,max}}` | NumberRange |
| `{"V3",{…}}` / `{"V2",{…}}` | Vector3 / Vector2 |
| `{"C3",{r,g,b}}` | Color3 (0–1) |
| `{"CF",{x,y,z,r00…r22}}` | CFrame |
| `{"E",value}` | enum by number |
| `{"R",id}` | reference to another entry |

Attributes use `{"N",n}`, `{"B",b}`, `{"S",s}` and `{"C3",…}`. Plain numbers, bools and strings are literal.

## Rebuild an effect from data
```lua
local data = (function()
	-- paste the whole data file here (it starts with `return {`)
end)()
local builder = require(game.ReplicatedStorage.CombatVfx.VfxBuilder)
local root = builder.build(data, game.ReplicatedStorage.CombatVfx)
root.Name = "MyEffect"
```
The comment above is only a placeholder for this note; don't put comments in real code. To view it, build it to workspace at a CFrame, or use `VfxPlayer.play(root, CFrame.new(...))`. Big files (90–110 KB) still fit in one `execute_luau` call.

## Author a new effect
Write one `execute_luau` that builds the template with helper functions (`curve`, `emitter`, …; see [[Curves Timing and Motion]]) and parents it to `CombatVfx`. Iterate by patching properties in later calls; don't rebuild from scratch each time. When the effect is final, save it into the vault: `require(ServerStorage.VfxSerializer).serialize(template)` returns the data file text → write it to `07 Our Effects/data/<Name>.lua`.

## Edit-mode loop (for the user to watch without Play)
```lua
local vfx = require(game.ReplicatedStorage.CombatVfx.VfxPlayer)
local folder = Instance.new("Folder")
folder.Name = "MyEffectLive"
folder.Archivable = false
folder.Parent = workspace
local token = tostring(os.clock())
workspace:SetAttribute("MyEffectEditLoop", token)
task.spawn(function()
	while workspace:GetAttribute("MyEffectEditLoop") == token do
		vfx.play(game.ReplicatedStorage.CombatVfx.MyEffect, CFrame.new(x, y, z), { parent = folder })
		task.wait(2.5)
	end
end)
```
To stop it, set the attribute to `false`. Point the camera with `workspace.CurrentCamera.CFrame = CFrame.lookAt(...)`. Also add a `ServerScriptService.<Name>Preview` Script (via multi_edit) that loops in Play mode.

## Studying an existing place or pack file
- `Tools/python/rbxparse.py file.rbxl out.json` parses binary `.rbxl`/`.rbxm` files in pure Python (needs `zstandard`; run with `python -I`).
- `export_vfx.py` gives typed JSON; `data_to_luau.py` turns it into vault data files.
- `recipe.py` / `catalog.py` / `roles.py` give readable recipes and stats.
- Studio can't load local files from `execute_luau` (`LoadLocalAsset` is blocked). Ask the user to drag the file in, or convert it with the python tools.
