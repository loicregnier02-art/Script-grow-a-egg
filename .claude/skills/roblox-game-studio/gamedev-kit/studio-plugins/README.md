# studio-plugins

Explains what several Roblox Studio plugins do and how to drive them from code through a Roblox Studio MCP instead of clicking
their UI: SineVFX (`_G.SineVFX`, a real scripting API), VFX Forge (`shared.vfx` in edit mode), Arc (VFX timeline that
exports a playable ModuleScript), Eclipse Animator (saves standard KeyframeSequences in `<rig>.AnimSaves`, so clips can
be written and read back by code), Rojo, the MCP bridges and Gen3d. It also lists the traps (objects plugins leave on
rigs, selection changes while another session captures) and how to read a plugin's own `.rbxm` code (LZ4 chunks).
The notes come from the plugin files and six YouTube tutorials. Each claim says whether it was checked in code,
checked on a frame, or is only Gemini's reading.

## Files
- `GUIDE.md`: where plugins live, plugin by plugin, code APIs, which animator to use, traps, open questions.
- `references/tutorial-study-2026-11-26.md`: the six tutorials (ids and authors), what each showed, and the Gemini
  errors that frame checks caught.

## What it needs
- Roblox Studio on Windows (plugin paths are under `%LOCALAPPDATA%\Roblox\`).
- A Roblox Studio MCP server that can run Luau in edit mode (`execute_luau`) and take screenshots.
- The plugins you want to drive. Prices as noted in the skill: Arc is free; VFX Forge is $14.99; Eclipse Animator was
  free at launch, later paid (a price seen only through Gemini, not verified); Moon Animator 2 is paid (about $30
  according to one tutorial, not verified). No price is recorded here for SineVFX or Rojo.
- To read plugin code: any Python 3 (a small LZ4 block decoder, no packages).

## Example prompt
> I have SineVFX in Studio. Use studio-plugins to build a small charge-up spark with `_G.SineVFX.build` at the
> character's hand, fire it once, and export the recipe; don't change my selection while doing it.
