# Roblox character modelling (Ominia) — pipeline photo → R6

> Fusionné dans `roblox-game-studio` (dossier `anime-r6/`). Ce fichier est le SKILL.md d'origine du skill
> `roblox-character-modeling`, gardé tel quel (chemins mis à jour). Lis d'abord la section « Personnages anime R6 »
> du `SKILL.md` racine (aiguillage, fiche de style, règles), puis ce fichier pour les étapes Ominia.
> `${CLAUDE_SKILL_DIR}` = `roblox-game-studio/anime-r6` ici ; `<skill>` dans les commandes = ce dossier.

**Rule:** for an anime character from a picture ("make this R6"), Ominia is the method. Follow it every time, together with the illustrated style guide `FICHE.md`.

The knowledge vault is inside this skill at `${CLAUDE_SKILL_DIR}/ominia/` (Obsidian-style notes). Everything else the pipeline needs ships with the skill:

| Path in this skill | What it is |
|---|---|
| `assets/standard_r6_rigged.blend` / `.glb` | the standard R6 rig every character starts from (credit in `CREDITS.md`) |
| `assets/naruto_cel_paint.blend` | the Cel Paint cloth shapes (jacket, sleeves, pants, collar, shoes) the builds append and reshape |
| `assets/sheet-templates/` | the 3 template sheets + finished example uploaded to ChatGPT with the prompt, plus the past runs' sheets and builds |
| `tools/` | `pad_sheet.py`, `join_sweep.py`, `join_sweep_sheet.py`, `render_eevee.py`, `montage.py`, `export.py` |
| `tools/anime_head.py` + `tools/anime_face.py` | **anime hair + face generator, RELL Seas style by default** (presets bob / parted / short / spiky / long / ponytail as chunky layered locks with ragged tips and painted shading; face decal with big RELL eyes: deep iris, thick lash band, crease, thick brows, painted skin shading; `style: "cel"` / `--style anime` = the older smooth anime look), rigged to the head, unlit like the outfit: `ominia/Roblox/Anime-Characters/techniques/anime-head-generator.md` |
| `tools/head_check.py` | head review: front, 3/4 ×2, profile, back, above, below + full figure (`--magenta` = fiche diagnostic) |
| `FICHE.md` + `fiche/` | the illustrated style guide: what the result must look like and how to review it |
| `examples/luffy/` | complete worked build: open shirt, flared short sleeves, sash + knot + tail, shorts with fur cuffs, modelled sandals, hair + hat + face (`build_luffy.py`, `add_head.py`) |
| `examples/izuku/` | complete worked build: closed hero jacket, belt, sleeves over the hands as gloves, modelled sneakers, hair + face (`build_izuku.py` → `add_shoes.py` → `add_hair_face.py` → `polish.py`) |

The notes mention project folders `Downloads/r6-izuku/` and `Downloads/r6-luffy/`: their scripts are `examples/izuku/` and `examples/luffy/` here. Notes that point to a "Design Lab" note or `Downloads/r6-ninja-outfit/` refer to the original owner's files, which are not included; the example scripts already contain the unlit emission set-up and sheet UVs those notes describe.

## First use on a new machine: check the setup (once)
Run these and fix what fails before starting a character (details in `README.md`):
1. **Blender 5.2+** runs headless (the `.blend` assets are saved in Blender 5.2/5.3 format: Blender 4.x cannot open them; tested here with Blender 5.3.1): find `blender` on PATH, or on Windows `C:/Program Files/Blender Foundation/Blender <ver>/blender.exe`. Every build runs as `"<blender>" -b --factory-startup --python <script> -- <args>`.
2. **Python 3 with numpy, scipy, pillow** (`python -c "import numpy, scipy, PIL"`).
3. **Claude in Chrome** connected, and the user signed in to **ChatGPT** in that Chrome (for the clothing sheet).
4. **Roblox Studio MCP** connected (`list_roblox_studios` returns a Studio), and **computer use** allowed for Roblox Studio (for the hair/face/hat OBJ export).
If 3 or 4 are missing, say which step can't run and what the user can do instead (they make the sheet themselves; they export the OBJs from Studio themselves).

## Start here, every time
0. **Character photo + "make this R6"?** Follow `ominia/Roblox/Anime-Characters/techniques/photo-to-sheet-chatgpt.md` first:
   - Make the project folder `~/Downloads/r6-<character>/` with `references/` inside; save the photo there.
   - Ask the user once: "Send the photo + 4 templates to ChatGPT and save the sheet?" Then upload the photo + the 3 templates + the example from `assets/sheet-templates/` to ChatGPT (Claude in Chrome, the hidden `Attach photos` file input), send the saved prompt from that note (name every outfit part in it), wait for the image, download it (fetch the `blob:` image and click a temporary `<a download>`), save as `references/clothing-sheet.png`.
   - Show the user the sheet before building. One result plus at most one corrected version.
1. Read `ominia/Roblox/Anime-Characters/techniques/full-pipeline-checklist.md` (the whole job in order) and `photo-to-sheet-chatgpt.md` sections 2b and 2c (the sheet-projection build).
2. **Build** (headless Blender), copying the closest example into the project folder:
   - Open shirt / bare chest / sash / shorts → start from `examples/luffy/build_luffy.py`. Closed jacket / long pants / sneakers → `examples/izuku/`.
   - `python tools/pad_sheet.py <project>/references/clothing-sheet.png` first (no black background to bleed in).
   - Re-measure the sheet's panel boxes (connected components on non-black pixels, colour rows for where blue/fur/skin start) and put them in `PNL`; adjust the shape remaps (hem, sleeve, pant lengths) to the photo.
   - Scripts find the skill through `R6_SKILL_DIR` (default `~/.claude/skills/roblox-game-studio/anime-r6`) and use their own folder as the project folder.
3. **Hair, face, hat — the outfit stays as built; only the head changes.** Pick ONE route:
   - **Generator (default when the reference has a precise hairstyle/face, or no Studio access):** follow `ominia/Roblox/Anime-Characters/techniques/anime-head-generator.md`.
     - Default look = RELL Seas (the user's target): keep `style` at its default unless the user asks for a flat TV-anime look.
     - Read the reference: hair colour, cut (bob / parted / short / spiky / long / ponytail), parting side as seen from the front, fringe length, iris colour, eye shape, brows, mouth.
     - `anime_face.py` → `face.png`; write `head.json`; `anime_head.py` on the outfit `.blend` (re-runs replace the old head).
     - `head_check.py` (+ one `--magenta` run): compare front and 3/4 with the reference side by side; tune `length`, `volume`, `bangs`, `part`, `drop`, extra `locks`, then re-run. At least 3 rounds (fiche).
   - **Catalog:** Claude does the Studio step itself (catalog search from the Studio MCP, `game:GetObjects`, pick by screenshot, right-click → Save / Export → Export as Obj). Follow section 5 of `ominia/Roblox/Anime-Characters/techniques/hair-face-from-studio-tabby.md`, then `add_head.py` / `add_hair_face.py`. Measure each part's front; set backface culling on their materials; clamp hair inside a hat. If no catalog hair matches the reference cut and colour, switch to the generator.
   - A hat or helmet: keep the catalog/modelled hat, then generate hair with `volume` lowered or `drop: ["top"]`.
4. **Join sweep before showing anything:** `tools/join_sweep.py` + `tools/join_sweep_sheet.py` (25 close-ups of every join). Fix every fault and re-run until the sheet is clean: `join-sweep-polish.md`. Shoes and sandals are modelled parts, never a projected picture.
5. Render (`tools/render_eevee.py` + `tools/montage.py`), export (`tools/export.py` → `.glb` + `.fbx`), show the user.
6. Check each checklist box only with evidence (a saved file, a measured value or a Studio screenshot).

## Commands (fill in `<blender>`, `<python>`, `<skill>` = this folder, `<proj>` = the project folder)
```
<python> <skill>/tools/pad_sheet.py <proj>/references/clothing-sheet.png
"<blender>" -b --factory-startup --python <proj>/build_<name>.py
"<blender>" -b --factory-startup --python <proj>/add_head.py          # catalog route
<python> -I <skill>/tools/anime_face.py <proj>/face.png --iris "#9a6ad8" --hair "#e9c977" --eyes sharp --lashes female --brows stern   # generator route
"<blender>" -b --factory-startup --python <skill>/tools/anime_head.py -- <proj>/r6_<name>.blend <proj>/head.json
"<blender>" -b --factory-startup --python <skill>/tools/head_check.py -- <proj>/r6_<name>.blend <proj>/headcheck [--magenta]
<python> <skill>/tools/join_sweep_sheet.py <proj>/headcheck
"<blender>" -b --factory-startup --python <skill>/tools/join_sweep.py -- <proj>/r6_<name>.blend <proj>/sweep
<python> <skill>/tools/join_sweep_sheet.py <proj>/sweep
"<blender>" -b --factory-startup --python <skill>/tools/render_eevee.py -- <proj>/r6_<name>.blend <proj>/preview/v1
<python> <skill>/tools/montage.py <proj>/preview/v1 <proj>/preview/v1_all.png
"<blender>" -b --factory-startup --python <skill>/tools/export.py -- <proj>/r6_<name>.blend
```
The example scripts save `r6_luffy.blend` / `r6_izuku.blend`: rename the output in your copy for a new character.

## Map of the vault
- `ominia/CLAUDE.md`: how notes are written and how new knowledge is added (`Related:` line, index line).
- `ominia/INDEX.md`, `ominia/Roblox/INDEX.md`, `ominia/Roblox/Anime-Characters/INDEX.md`: entry points and topic map.
- `techniques/`: photo → sheet → build, join sweep, hair/face from Studio, outfit methods, folds, rope belt, hair, UV prep, hand painting, export, painted atlas and 3D cloth, R6 animation by script.
- `reference/`: Blender hotkeys, method comparison. `sources/`: PyroDev (Itachi, Sasuke outfit/hair/texturing) and Chefo 3D (Luffy clothing) video breakdowns.

## Ground rules
- Never real logos or emblems: swap each for an original one that keeps the feel but is clearly different (the prompt already says so).
- Facts come from the source; mark anything unverified. Credit PyroDev or Chefo 3D when a method is theirs. Study-only sources: rebuild the method, never copy their meshes or textures.
- Builds run in headless Blender. Some technique notes use the Blender MCP; say in the report when a step used the MCP instead.
- Before overwriting a project file, keep a backup (`name.vN.bak.py`).
- "Done" means checked at the size a player sees. If it was never imported into Studio, say "written, untested in Studio".
- After each character, add what was learned (new faults and fixes, catalog ids, timings) to the matching technique notes, like the Izuku and Luffy entries.
