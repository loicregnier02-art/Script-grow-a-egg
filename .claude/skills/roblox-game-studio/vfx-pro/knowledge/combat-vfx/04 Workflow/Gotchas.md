---
tags: [workflow, gotchas]
---
# Gotchas

← [[00 START HERE]]

- **Don't set `.Source` with `execute_luau`**; use `multi_edit`.
- **Module cache in Edit**: `require` caches. To test changed module code in the same session, `Clone()` the ModuleScript, parent the clone next to the original (so `script.Parent` works), require the clone, then destroy it. An unparented clone breaks `script.Parent:WaitForChild`.
- **PlayerGui in Edit**: `Players.LocalPlayer` can exist without a PlayerGui. `WaitForChild("PlayerGui")` then yields forever and stalls the whole sequence. Use `FindFirstChildOfClass("PlayerGui")` and skip if it's missing, and run screen-space UI in `task.spawn`.
- **Asset not approved**: some textures fail for some accounts. Watch `get_console_output`. Seen: `16694595394`, `14850580310`, `106926966774026`, `14687560696`. Swap in a same-role texture.
- **`ContentProvider:PreloadAsync` false negatives**: from the plugin context it reports "Failure" for many textures that render fine. Trust the screenshot and console warnings, not the preload status.
- **Capture timing**: `screen_capture` happens seconds later. Always freeze-pose ([[Verification]]).
- **Studio "Emit" button / plugins**: the user pressing a VFX plugin's emit button can disturb or remove templates. Re-check that `CombatVfx` children exist before editing; recover from a posed clone if needed (reset TimeScale and attributes).
- **Baseplate top is at y = 8** in many places; effects at y < 8 are hidden.
- **Big parts** (walls) can swallow the camera; check `GetPartBoundsInRadius` around the camera spot.
- **Beam ZOffset** drifts stacked beams apart in perspective. See [[Beams Trails and Procedural]].
- **Emitters on Attachments** emit from a point. Disc/Box emission shapes need the emitter parented to a Part, and they use the part's size.
- **`LoadLocalAsset`** is blocked for the MCP; local files must be dragged in by the user or converted with the python tools.
- **Lighting**: never leave changed Lighting. Back it up and restore it ([[Verification]]).
- **Enum by number**: assigning a number to an enum property works (the builder relies on this).
