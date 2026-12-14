# gamedev-kit — kit « Roblox AI game dev kit » (D4Seven, MIT) fusionné

Installé dans `roblox-game-studio` comme sous-dossier (comme `vfx-pro/` et `anime-r6/`). Les 8 skills d'origine
sont gardés tels quels ; seul leur `SKILL.md` est renommé **`GUIDE.md`** (le frontmatter d'origine est gardé en
commentaire HTML) pour que le skill principal reste le seul point d'entrée. L'aiguillage est dans `../SKILL.md`,
section « Kit D4Seven (gamedev-kit) ».

| Dossier | Sert à | Outils | Besoin |
|---|---|---|---|
| `walk-cycle/` | marche/course R6/R15 sans glissement, pieds plantés, miroir exact, courbes propres | `walk_gates.py` (portes chiffrées, exit 1 = FAIL) | Python 3 ; Blender pour le nettoyage/export |
| `combat-camera/` | règles caméra de combat : hit-stop, shake, impact frames, ligne à ne pas franchir, finisher skippable | — | — |
| `roblox-lighting-pass/` | 27 étapes de lumière/matériaux, chacune un interrupteur A/B annulable | `scripts/lighting_pass.luau`, `scripts/panorama_to_skybox.py` | Studio (MCP conseillé) ; Pillow pour la skybox |
| `stylized-buildings/` | maisons/boutiques/tours stylisées par script Blender, budgets, portes qualité | `scripts/house_kit.py` | Blender |
| `vfx-capture-metrics/` | noter un VFX en chiffres : couverture, contraste sol, blanc brûlé, flashs/s | `scripts/metrics.py`, `scripts/video/*.py` | numpy, Pillow, ffmpeg (vidéo) |
| `studio-plugins/` | ce que font SineVFX, Arc, VFX Forge, Eclipse Animator, Rojo, Gen3d et comment les piloter en code | — | Studio MCP |
| `roblox-ai-project-setup/` | démarrer un projet : dossier, prompt de jeu en 12 parties, MINE / CONFIRMED / AI PROPOSAL, clés hors git | — | — |
| `gemini-watch/` | faire regarder une vidéo YouTube à Gemini (AI Studio) puis vérifier sur de vraies frames | `run.js` | **Claude in Chrome** + compte Google de l'utilisateur |

Autres fichiers : `LIBRARY.md` (76 outils/skills/plugins Roblox notés ✅/🟡/⚪), `UNRELATED_SKILLS.md` (97 skills hors
Roblox), `README_ORIGINAL.md` (README du dépôt d'origine, avec les liens), `LICENSE` (MIT, D4Seven — à garder).

Priorité des règles : règles du projet de l'utilisateur > `../SKILL.md` / `anime-r6/` / `vfx-pro/` > ces guides.
