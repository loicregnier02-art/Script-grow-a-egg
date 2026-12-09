---
name: roblox-game-studio
description: Build complete Roblox games end to end - Luau scripting, map building, stylized 3D models and creature mounts made in Blender, R6/R15 animations, anime/battlegrounds-style VFX, SFX, UI, data saving and publishing. Use when the user asks to create, extend or polish a Roblox game or any Roblox asset (jeu Roblox, script Luau, map, modèle 3D, monture, pet, personnage R6 / anime, armure, cheveux, animation de combat R6, cinématique, invocation, VFX, effets, SFX, sons, Blender, Rojo, Roblox Studio).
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
| Blender 4.x (headless) | modèles 3D, rig, anims de créatures, rendus de contrôle | `blender -b --factory-startup -P script.py -- OUT` |
| `scripts/blender/rbx_blender.py` | kit : `blob/limb/prim/spikes/painted/finalize/bake_painted/rig/key_pose/export_fbx/preview` | importé par tes scripts Blender |
| `scripts/blender/rbx_character.py` | **personnages R6 en relief** : armure, manteau, manches, bottes, cheveux/barbe/plume en mèches, cape, casque ; atlas unique, MeshParts nommées | voir `references/characters.md` |
| `scripts/blender/example_*.py` | exemples testés : `crab_mount` (monture), `knight` (armure + plume), `captain` (cheveux, barbe, cache-œil, manteau) | copier/adapter |
| `scripts/blender/vfx_meshes.py` | meshes VFX optionnels : crown, ring, dome, swirl, slash, pillar, spikes | `blender -b -P vfx_meshes.py -- OUT crown` |
| `scripts/tools/vfx_textures.py` | textures VFX pro en couches (slash, impact, wind, smoke/fire/aura flipbooks, magic_circle, lightning, blood…) + palettes | `python3 vfx_textures.py OUT [noms] --palette purple [--sheet]` |
| `scripts/tools/decals.py` | visages anime (yeux, sourcils, bouche, cicatrice, cache-œil) et tatouages (éclairs…) | `python3 decals.py face OUT.png --eyes angry ...` |
| `scripts/tools/sfx_synth.py` | 31 SFX procéduraux .ogg, dont combat/cinéma en couches (hit_heavy, sword_clash, dark_riser, summon_boom…) | `python3 sfx_synth.py OUT [noms] [--seed N]` |
| `scripts/tools/rbx_anim.py` + `poses_r6.json` | anims R6 en JSON -> `.rbxmx` ; bibliothèque de 28 poses ; planche + **vidéo** + contrôle du sol ; scènes multi-acteurs | `python3 rbx_anim.py spec.json OUT --sheet --video` / `--scene scene.json OUT` |
| `scripts/anim_examples/` | combo boxe attaquant/victime, invocation lanceur/invoqué (+ scènes) | copier/adapter |
| `luau/` | runtime : `Net` (remotes sécurisés), `Kit` (sons, anims, hitbox, knockback), `VFX` (sprites, presets, crater, dôme, aura, impact frames, title card, recettes), `R6Rig` (FBX perso -> rig R6 animable), `Data` (sauvegarde) | copier dans `src/` |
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
   vidéo/planche `rbx_anim.py --video` relue (frames en mosaïque) ; planche `vfx_textures.py --sheet` ; checklist perf.
7. **Livraison** : dis clairement ce qui est fait, ce que l'utilisateur doit faire dans Studio
   (import FBX, publier les anims, upload), et les IDs à remplir.

## Ce qui se fait où

- **Ici (Claude)** : tout le code Luau, la génération des modèles FBX + textures, des anims `.rbxmx`,
  des textures VFX, des sons, de la map en Luau/`.model.json`, les rendus de contrôle.
- **Dans Roblox Studio (utilisateur ou Studio MCP)** : importer FBX (3D Importer), publier animations
  ("Save/Publish to Roblox" sur la KeyframeSequence), uploader images/sons si pas d'API key Open Cloud,
  Play-test. Donne des étapes numérotées courtes pour ça.
- Studio ne tourne pas sous Linux : ne prétends jamais avoir testé en jeu si ce n'est pas le cas.

## Barre de qualité (l'utilisateur a rejeté un rendu qui ne la respectait pas)

Compare chaque asset aux références ET à l'anti-référence `references/images/antiref_bad_output_sheet.jpg`.
Interdit :
- **Membres R6 collés au corps / poses raides** → poses de `poses_r6.json`, `pos` sur les membres, posture basse et
  large, torse tourné, anticipation + overshoot (`references/animation.md`).
- **Cheveux/plume/fourrure en fils ou piques fines** → mèches larges qui se chevauchent (`hair`, `mane`, `beard`).
- **Personnage = blocs nus** → pièces en relief (armure détaillée avec liserés, manteau, manches, bottes, ceinture),
  visage anime en Decal, une palette de 3-4 couleurs + métal.
- **VFX en sphères facettées, tubes fins, Neon plein** → couches texturées (flash + forme + étincelles/vent + fumée),
  timing rapide/lent, étalonnage, impact frames, son, shake (`references/vfx.md`).
- **SFX d'une seule couche** → transitoire + corps + queue, calé sur le même tableau de temps (`references/sfx.md`).

Montures : silhouettes exagérées, dégradé peint + AO cuit, accessoires narratifs (île, bateau, selle), 8-15k tris.

## Scène cinématique (ex. "le héros invoque son chevalier d'ombre")

1. **Beat sheet** (une table, avant tout code) : `t | caméra | anim lanceur | anim invoqué | VFX | SFX`, beats de 0.3-1 s.
2. Personnages avec `rbx_character.py` (+ `decals.py`), contrôle des 3 vues.
3. Anims des 2 acteurs écrites ensemble, marqueurs aux beats, vérifiées en `--scene` (partir de `anim_examples/summon_*`).
4. Recette VFX alignée sur les marqueurs (partir de `VFX.RECIPES.Summon`), textures de la bonne palette.
5. SFX par beat (`dark_riser`, `summon_boom`, `electric_crackle`, `armor_clank`…).
6. Script client de caméra (plans courts, FOV, shake) ; le serveur ne déclenche qu'un événement.
Personnages d'anime connus : version originale "inspirée" (voir IP).

## Propriété intellectuelle

Les références peuvent montrer des personnages d'anime connus. Crée des **personnages originaux dans ce style**
(coiffure en pics, tatouages, ceinture, couleurs) plutôt que des copies exactes avec noms/marques : la
modération Roblox retire les contenus qui violent des droits. Si l'utilisateur veut un fan-game, préviens du risque une fois.
