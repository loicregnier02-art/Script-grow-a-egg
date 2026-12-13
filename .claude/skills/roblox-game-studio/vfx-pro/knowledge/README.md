# VFX knowledge base

This folder is an Obsidian vault (open the `knowledge` folder as a vault to click through the links). Claude reads it as plain Markdown.

| Folder | What it covers | Start at |
|---|---|---|
| `combat-vfx/` | Hits, slashes, fireballs, explosions, fire, smoke, shockwaves, abilities | `00 START HERE.md` |
| `block-aura-vfx/` | Looping showcase effects: auras, rarity displays, beams, fog, orbiters | `00 Home.md` |
| `ui-particles/` | Particles inside ScreenGuis with the Emitter2D plugin | `Emitter2D.md` |

## Order for Claude
1. The skill's `LESSONS.md` (wins over everything).
2. `combat-vfx/01 Rules/Quality Bar.md` and `combat-vfx/01 Rules/Taste Rules.md` for any combat effect, or `block-aura-vfx/01 Rules/Core Rules.md` for a looping display.
3. The craft notes for the layers you need.
4. Build, then check frozen frames (`combat-vfx/04 Workflow/Verification.md`, `block-aura-vfx/03 Workflow/Capture and Verification.md`).

## Lua and Python in here
- `combat-vfx/Tools/VfxBuilder.lua`: data table → instances. Put it in `ServerStorage` and `require` it from the command bar or `execute_luau`.
- `combat-vfx/Tools/VfxSerializer.lua`: instances → data table, to save an effect you like.
- `combat-vfx/03 Runtime/VfxPlayer.lua`: plays a template (emit attributes, scale, cleanup).
- `combat-vfx/07 Our Effects/data/*.lua`: four approved effects to rebuild and study.
- `combat-vfx/Tools/python/`: reads `.rbxl`/`.rbxm` files into JSON (`python rbxparse.py <in.rbxm> <out.json>`, needs `pip install zstandard`) and turns an effect into a data file (`export_vfx.py`, `data_to_luau.py`), to study packs you own.

## Credits and rights
- The skill itself (`SKILL.md`, `references/`, `scripts/`, `templates/`) is MIT-licensed (RoClicks, adapted from TabooHarmony's Roqer skills); see the `LICENSE` files.
- The numbers in these notes were measured from published packs and games; no pack files are included.
- Texture ids point at images other creators uploaded. Use them to learn what a role looks like, and ship with your own textures.
