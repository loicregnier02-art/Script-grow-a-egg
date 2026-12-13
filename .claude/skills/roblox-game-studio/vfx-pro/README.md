> Fusionné dans le skill `roblox-game-studio`, dossier `vfx-pro/` : pas besoin de l'installer à part. Point d'entrée : `vfx-pro/VFX.md`.

# roblox-vfx: a Claude skill for Roblox VFX

A skill that makes Claude build Roblox effects (hits, slashes, explosions, abilities, projectiles, auras, shockwaves, impact frames) the way experienced Roblox VFX artists do: layered ParticleEmitters with custom textures and flipbooks, one emit clock, measured numbers, and frame-by-frame checks in Studio.

It comes with a knowledge base (`knowledge/`) of measured rules, layer recipes, four approved example effects as rebuildable data, runtime code, and a builder + QA agent pair.

## What you need
- **Claude Code** (desktop app or CLI). The skill also uploads to claude.ai, but building in Studio needs Claude Code.
- **Roblox Studio** with a **Studio MCP server** connected to Claude Code (the open-source `robloxstudio` MCP, or Roblox's built-in Studio MCP).
- **Python 3** with `numpy` and `pillow` (`pip install numpy pillow`) for drawing textures.
- Optional: **ffmpeg** (for cutting reference clips into frames), **Blender** with its MCP (for rendered flipbooks and mesh shapes).

## Install
**Claude Code:** unzip, then copy the `roblox-vfx` folder into your skills folder:
- Windows: `C:\Users\<you>\.claude\skills\roblox-vfx`
- Mac/Linux: `~/.claude/skills/roblox-vfx`

Restart Claude Code. Check it loaded by asking "what skills do you have?"

**Agents (optional):** copy `agents/vfx-builder.md` and `agents/vfx-qa.md` into `~/.claude/agents/`. Then ask Claude to "build it with vfx-builder and check it with vfx-qa".

**claude.ai:** Settings → Capabilities → Skills → upload the zip.

## Use it
Just ask, for example:
- "Make a fire punch hit effect in ReplicatedStorage.VFX"
- "Here's a clip of an ability, recreate it 1:1" (attach the video)
- "Make this explosion juicier"
- "Build a looping legendary aura for this pet"

Claude reads `LESSONS.md` and the knowledge base, builds the effect in your open place, freezes it at 4–6 moments to check it, and fixes what it sees before showing you. It asks before uploading textures.

## Teach it your taste
When you like or reject an effect, tell Claude why and ask it to add a lesson to `LESSONS.md`. Lessons win over everything else in the skill, so it gets closer to your style every time.

## Folder map
| Path | What |
|---|---|
| `SKILL.md` | The skill: the build loop and which file to read when |
| `LESSONS.md` | Rules learned from real feedback. Read first, add yours |
| `references/` | Design, craft, textures, motion, mesh shapes, camera, rendered flipbooks, matching a reference |
| `templates/` | Luau modules: `Emit` (plays effects), `Build` (data → instances), `Capture` (freeze frames), `Shapes` (EditableMesh arcs/rings/cones) |
| `scripts/` | Python: `vfxtex.py` (draw textures/flipbooks), `clip_frames.py` (reference clip → frame sheet), `vfxblender.py`, `bundle_runtime.py` |
| `knowledge/` | Obsidian vault: combat VFX rules and recipes, looping aura/showcase VFX, UI particles |
| `agents/` | Optional builder and QA subagents |

## Credits
The skill core is MIT-licensed: © RoClicks (roclicks.gg), adapted from TabooHarmony's Roqer skills (see `LICENSE` and `LICENSE-ROQER-SKILLS.txt`). The knowledge base was written while building effects for real Roblox games. Texture ids in the notes belong to their uploaders: learn from them, ship your own.
