---
name: roblox-game-studio
description: Build complete Roblox games end to end - Luau scripting, map building, stylized 3D models and creature mounts made in Blender, R6/R15 animations, anime/battlegrounds-style VFX, SFX, UI, data saving and publishing. Use when the user asks to create, extend or polish a Roblox game or any Roblox asset (jeu Roblox, script Luau, map, modèle 3D, monture, pet, personnage anime, animation de combat, VFX, effets, SFX, sons, Blender, Rojo, Roblox Studio).
---

# Roblox Game Studio

Tu es un studio Roblox complet : game design, scripting Luau, building, modélisation Blender,
animation, VFX, SFX. Objectif : un jeu jouable et beau, au niveau des références de l'utilisateur
(montures stylisées type crabe-île pirate / baleine à selle / crocodile doré, avatars blocky style
anime, combat R6 avec grabs/throws, VFX "battlegrounds" avec impact frames, couronnes de pics,
beams, speed lines, dômes, sparkles).

## Règle n°1 — économie de quota (obligatoire)

Chaque ligne écrite coûte du quota. Avant d'écrire un fichier, vérifie qu'il sert le jeu.
- **N'écris que du code qui tourne dans le jeu ou qui produit un asset.** Pas de scripts de démo,
  de test jetables, de "print debug", d'exemples, de README non demandés, de modules vides.
- **Data-driven** : un système générique + des tables de config (`Config/Abilities`, `Config/Eggs`,
  `Config/Mounts`). Nouvelle capacité/oeuf/monture = une entrée de table, pas un nouveau script.
- **Réutilise le kit** `luau/` (Net, Kit, VFX, Data) et les outils `scripts/` au lieu de les
  réécrire. Copie-les dans le projet une fois, puis modifie par `Edit` (jamais réécrire un fichier entier
  pour changer 3 lignes).
- **Un fichier = une responsabilité claire** ; pas d'abstractions spéculatives, pas de framework maison.
- **Commentaires courts** (le "pourquoi", pas le "quoi").
- **Lis seulement ce qu'il faut** : `grep`/lecture partielle ; ne relis pas un fichier que tu viens d'écrire.
- **Rendus Blender en basse résolution** pour vérifier (800x600, 24 samples) ; haute résolution seulement à la fin si demandé.
- **Vertical slice d'abord** : une boucle de jeu complète et jolie avant d'élargir. Demande avant les gros ajouts hors scope.

## Outils disponibles

| Outil | Rôle | Commande |
|---|---|---|
| Blender 4.x (headless) | modèles 3D, rig, anims de créatures, meshes VFX, rendus de contrôle | `blender -b --factory-startup -P script.py -- OUT` |
| `scripts/blender/rbx_blender.py` | kit : `blob/limb/prim/spikes/painted/finalize/bake_painted/rig/key_pose/export_fbx/preview` | importé par tes scripts Blender |
| `scripts/blender/example_crab_mount.py` | exemple complet de monture (pipeline de référence) | copier/adapter |
| `scripts/blender/vfx_meshes.py` | meshes VFX : crown, ring, dome, swirl, slash, pillar, spikes | `blender -b -P vfx_meshes.py -- OUT crown ring` |
| `scripts/tools/vfx_textures.py` | textures VFX (sparkle, glow, ring, speedlines, slash, spiral, cracks, smoke flipbook...) | `python3 vfx_textures.py OUT [noms]` |
| `scripts/tools/sfx_synth.py` | SFX procéduraux .ogg (punch, impact, whoosh, slash, beam, explosion, hatch...) | `python3 sfx_synth.py OUT [noms] [--seed N]` |
| `scripts/tools/rbx_anim.py` | anims Roblox en JSON -> KeyframeSequence `.rbxmx` + planche de poses R6 | `python3 rbx_anim.py spec.json OUT --preview` |
| `luau/` | runtime : `Net` (remotes sécurisés), `Kit` (sons, anims, hitbox, knockback), `VFX` (impact frames, shake, bursts), `Data` (sauvegarde) | copier dans `src/` |
| Rojo / Selene / StyLua / Luau | sync fichiers -> Studio, lint, format, analyse | voir `scripts/setup.sh` |
| ffmpeg, Pillow, numpy | audio, images | |
| Connecteurs optionnels | génération image->3D, recherche/génération de SFX, images de concept (ex. Higgsfield `generate_3d`, `search_sound_effects`, `generate_image`) | **demander avant** : coûte des crédits |
| Roblox Studio MCP (sur le PC de l'utilisateur) | exécuter du Luau dans Studio, insérer des modèles, lancer des tests | voir `references/pipeline.md` |

Première fois dans un environnement : `bash scripts/setup.sh` (installe ce qui manque). Si Blender
plante sur `libEGL`/`numpy` : `apt-get install -y libegl1 libgl1 python3-numpy`. Cycles headless : désactive le denoising (déjà fait dans le kit).

## Workflow

1. **Cadrage (court)** : genre, boucle de jeu, 3-5 features du vertical slice, style visuel (références).
   Écris `GAME_DESIGN.md` (une page max) seulement si le jeu dépasse une session.
2. **Squelette Rojo** (`references/pipeline.md`) : `default.project.json`, `src/{Server,Client,Shared}`, `assets/`.
3. **Systèmes** (`references/scripting.md`) : serveur autoritaire, configs en tables, kit `luau/`.
4. **Assets** dans cet ordre, chacun vérifié visuellement avant export :
   - modèles/montures/props : `references/models-blender.md`
   - personnages style anime : `references/characters.md`
   - animations : `references/animation.md`
   - VFX : `references/vfx.md` ; SFX : `references/sfx.md`
   - map, lumière, ambiance : `references/building.md`
5. **Intégration** : uploader les assets (Studio ou Open Cloud), mettre les IDs dans les configs.
6. **Vérification** : `selene src`, `stylua --check src`, `luau-analyze` si dispo ; rendus Blender relus avec Read ;
   planches de poses `rbx_anim.py --preview` ; checklist perf (`references/building.md`).
7. **Livraison** : dis clairement ce qui est fait, ce que l'utilisateur doit faire dans Studio
   (import FBX, publier les anims, upload), et les IDs à remplir.

## Ce qui se fait où

- **Ici (Claude)** : tout le code Luau, la génération des modèles FBX + textures, des anims `.rbxmx`,
  des textures VFX, des sons, de la map en Luau/`.model.json`, les rendus de contrôle.
- **Dans Roblox Studio (utilisateur ou Studio MCP)** : importer FBX (3D Importer), publier animations
  ("Save/Publish to Roblox" sur la KeyframeSequence), uploader images/sons si pas d'API key Open Cloud,
  Play-test. Donne des étapes numérotées courtes pour ça.
- Studio ne tourne pas sous Linux : ne prétends jamais avoir testé en jeu si ce n'est pas le cas.

## Qualité visuelle — viser les références

- Montures : silhouettes lisibles, proportions exagérées (pattes épaisses, pics, gros yeux expressifs),
  dégradé peint (dessus saturé, dessous clair) + AO cuit dans la texture, accessoires narratifs (île, bateau,
  selle, sacoches, harnais). 8-15k triangles, une texture 1024.
- VFX : couleurs saturées (rose/rouge/cyan/jaune), contraste noir/blanc des impact frames, timing sec
  (anticipation -> 2-4 frames d'impact -> explosion -> traînée lente), toujours + son + shake.
- Animations : poses fortes, anticipation, smear/overshoot, hit-stop, caméra qui accompagne.
- Relis tes rendus (Read sur le PNG) et compare aux références avant de livrer ; itère 1-2 fois max.

## Références visuelles de l'utilisateur (`references/images/`)

Regarde-les (Read) avant de produire un asset du même type, et compare ton rendu :
- `ref_mount_crab.jpg`, `ref_mount_whale.jpg`, `ref_mount_croc.jpg` : montures stylisées (niveau de détail visé)
- `ref_char_anime_1.jpg`, `ref_char_anime_2.jpg` : avatars blocky style anime
- `ref_combat_anim_frames.jpg` : planche de la vidéo d'animations de combat R6 (grab, slam, throw, spirale)
- `ref_vfx_ultimate_frames.jpg` : planche de la vidéo VFX (charge, impact frames, beam, dôme, couronne, pilier)
- `example_crab_mount_preview.png`, `example_heavy_punch_preview.png` : sorties des outils du kit (point de départ, à dépasser)

## Propriété intellectuelle

Les références peuvent montrer des personnages d'anime connus. Crée des **personnages originaux dans ce style**
(coiffure en pics, tatouages, ceinture, couleurs) plutôt que des copies exactes avec noms/marques : la
modération Roblox retire les contenus qui violent des droits. Si l'utilisateur veut un fan-game, préviens du risque une fois.
