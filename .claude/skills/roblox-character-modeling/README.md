# R6 anime character skill (Ominia) — setup

A Claude Code skill. Send Claude a picture of a character and say **"make this character R6"**. Claude then:

1. makes a flat clothing sheet in your ChatGPT from the picture + the templates in `assets/sheet-templates/`,
2. shows you the sheet,
3. builds the outfit in Blender on the standard R6 rig (sheet projected onto 3D cloth, modelled shoes/sandals),
4. finds hair, face and hat in the Roblox avatar catalog through Studio and exports them as OBJ,
5. checks every join with 25 close-ups and fixes faults,
6. exports `.glb` and `.fbx` for Roblox Studio.

## Install
1. Unzip so the folder sits at `~/.claude/skills/roblox-character-modeling/` (Windows: `C:\Users\<you>\.claude\skills\roblox-character-modeling\`). The folder must contain `SKILL.md` directly.
2. Restart Claude Code (the desktop app's Code tab is best: it has the browser and computer-use tools). Type `/` and check `roblox-character-modeling` is listed.

## What you need
| Need | Used for | Check |
|---|---|---|
| **Blender 4.2 or newer** (tested on 5.2) | every build, render and export, run headless | `blender --version` or open it once |
| **Python 3** with `numpy`, `scipy`, `pillow` | sheet padding, panel measuring, contact sheets | `pip install numpy scipy pillow` |
| **Claude in Chrome** extension, signed in to **ChatGPT** in that Chrome | the clothing sheet (image generation) | ChatGPT's image generation must work in your account |
| **Roblox Studio** with its **MCP server** enabled and connected to Claude | catalog search + loading hair/face/hat | Claude can run `list_roblox_studios` |
| **Computer use** allowed in the Claude desktop app | right-click → Export as Obj in Studio's Explorer | Claude asks for access the first time |

Without ChatGPT: make the sheet yourself (same layout as the templates) and save it as `references/clothing-sheet.png` in the project folder. Without the Studio MCP/computer use: export the hair/face/hat yourself (right-click → Save / Export → Export as Obj) into `hairface/hair`, `hairface/face`, `hairface/hat`.

If Blender or Python isn't on PATH, tell Claude where they are the first time.

## Where things land
Each character gets `~/Downloads/r6-<character>/`: `references/` (photo, sheet), `hairface/` (Studio OBJs), the build scripts, `sweep/` (join close-ups), `preview/` (turnaround), `r6_<name>.blend`, `.glb`, `.fbx`.

## Try it
`examples/luffy/` is a full worked build (it needs its own Studio export for the head step). To rebuild just the outfit from the included sheet:
```
python tools/pad_sheet.py examples/luffy/references/clothing-sheet.png
blender -b --factory-startup --python examples/luffy/build_luffy.py
```
Copy the example folder somewhere else first if you don't want build files inside the skill.

See `CREDITS.md` for where the rig and methods come from.
