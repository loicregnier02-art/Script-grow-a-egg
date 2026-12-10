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
| `scripts/blender/rbx_r6kit.py` + `assets/r6_base.glb` | **personnages modélisés PAR-DESSUS l'avatar R6 de base** (workflow de l'utilisateur) : vêtements-coques `cloth`, cols/boutons/bretelles/ceinture à poches/écharpe, plaques d'armure nettes `face_plate`/`band`/`angular_helm`, cheveux mèche par mèche `spiky/bangs/flowing/braid` ; peinture cel-shading `toon()` | voir `references/characters.md` |
| `scripts/blender/rbx_character.py` | `Character` (assemblage, atlas, FBX, 3 vues) + cape, épaulières, casque, crinière | idem |
| `scripts/blender/example_*.py` | exemples testés : `crab_mount` (monture), `knight` (chevalier concept-art : armure anguleuse, plume, cape), `captain` (pirate : veste, écharpe, bretelles, cheveux longs, barbe, cache-œil), `brawler` (shonen : pics, gi, pantalon large) | copier/adapter |
| `scripts/blender/vfx_meshes.py` | meshes VFX optionnels : crown, ring, dome, swirl, slash, pillar, spikes | `blender -b -P vfx_meshes.py -- OUT crown` |
| `scripts/tools/vfx_textures.py` | textures VFX pro en couches (slash, impact, wind, smoke/fire/aura/energy flipbooks, magic_circle, lightning, blood…) + palettes | `python3 vfx_textures.py OUT [noms] --palette purple [--sheet]` |
| `scripts/tools/decals.py` | visages anime (yeux, sourcils, bouche, cicatrice, cache-œil) et tatouages (éclairs…) | `python3 decals.py face OUT.png --eyes angry ...` |
| `scripts/tools/sfx_synth.py` | 41 SFX procéduraux masterisés (stéréo, compressés, même niveau), dont battlegrounds (punch_anime, kick_anime, black_flash, block, parry, body_fall…) ; `--sheet` = spectrogramme pour vérifier sans entendre | `python3 sfx_synth.py OUT [noms] --sheet` |
| `scripts/tools/rbx_anim.py` + `poses_r6.json` | anims R6 en JSON -> `.rbxmx` ; **IK `reach`/`twist`** (place la main/le pied, le membre se décroche et tourne) ; 42 poses ; planche + **vidéo** + contrôle du sol ; scènes multi-acteurs | `python3 rbx_anim.py spec.json OUT --sheet --video` / `--scene scene.json OUT` |
| `scripts/anim_examples/` | `brawler_*` (combo IK de référence + victime au sol), combo boxe, invocation lanceur/invoqué (+ scènes) | copier/adapter |
| `luau/` | runtime : `Net` (remotes sécurisés), `Kit` (sons, anims, hitbox, knockback), `VFX` (sprites, presets, crater, dôme, aura, poing d'énergie, impact frames, title card, recettes), `R6Rig` (FBX perso -> rig R6 animable), `CityGen` (ville procédurale complète : rues, tours, immeubles, maisons, parcs, props, lumière), `Data` (sauvegarde) | copier dans `src/` |
| Rojo / Selene / StyLua / Luau | sync fichiers -> Studio, lint, format, analyse | voir `scripts/setup.sh` |
| ffmpeg, Pillow, numpy | audio, images | |
| Connecteurs optionnels | génération image->3D, recherche/génération de SFX, images de concept (ex. Higgsfield `generate_3d`, `search_sound_effects`, `generate_image`) | **demander avant** : coûte des crédits |
| Roblox Studio MCP (sur le PC de l'utilisateur) | exécuter du Luau dans Studio, insérer des modèles, lancer des tests | voir `references/pipeline.md` |

Première fois dans un environnement : `bash scripts/setup.sh` (installe ce qui manque). Si Blender
plante sur `libEGL`/`numpy` : `apt-get install -y libegl1 libgl1 python3-numpy`. Cycles headless : désactive le denoising (déjà fait dans le kit).

## Direction artistique premium — règle transversale

Avant toute création visuelle, lire `references/visual-direction-rell-solo-leveling.md` et `references/quality-gates.md`.
La cible est un action-RPG dark fantasy en réalisme stylisé / semi-réaliste anime : finition et attention aux détails inspirées des présentations publiques de RELL Seas, atmosphère et mise en scène inspirées de Solo Leveling, mais avec des designs originaux.

Appliquer cette direction aux personnages, armures, vêtements, créatures, environnements, animations, VFX et cinématiques. Ne pas limiter cette direction aux descriptions de personnages. Le rendu doit rester lisible et performant sur Roblox et conserver la structure R6 fournie.

### Source de vérité des outils — ne pas confondre documentation et capacités réelles

- Les scripts présents dans `scripts/`, les modules dans `luau/` et leurs signatures sont la source de vérité des capacités réellement disponibles.
- Les fichiers Markdown définissent la qualité attendue et le workflow ; ils ne créent pas de nouvelles fonctions.
- Avant d'utiliser un helper, ouvrir sa définition et vérifier sa signature, ses arguments, ses unités, ses dépendances et son comportement.
- Ne jamais prétendre qu'un helper, une capuche, des plis sculptés, un système multi-atlas, quatre textures ou un exemple existe si le code du dossier ne le confirme pas.
- Si une amélioration nécessite un nouvel outil, modifier réellement le script concerné, ajouter un exemple exécutable et produire un rendu de contrôle. Ne pas présenter une simple consigne comme une amélioration du générateur.
- Avant de fusionner un autre ZIP, comparer les fichiers. Préserver les scripts et modules les plus récents et les plus complets ; ne jamais écraser des outils améliorés par une archive documentaire.
- Après fusion, vérifier les fichiers réellement présents, les imports Python, les fonctions appelées et les chemins relatifs.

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
   - map, **ville complète** (`CityGen`), lumière, ambiance : `references/building.md`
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
- **Membres R6 collés au corps / qui "plient" / poses raides** → en R6 on DÉPLACE et on TOURNE les blocs : `reach` (la main/le
  pied va où il faut, le membre se décroche de l'épaule), `twist` (le bras pivote sur lui-même), bras croisés devant,
  posture basse et large, torse tourné, anticipation + overshoot (`references/animation.md`).
- **Cheveux/plume/fourrure en fils ou piques fines** → mèches larges qui se chevauchent (`hair`, `mane`, `beard`).
- **Personnage = blocs nus ou modélisé from scratch** → partir de `assets/r6_base.glb` et modéliser PAR-DESSUS :
  vêtements-coques + détails, armure en plaques nettes, cheveux mèche par mèche, peinture `toon()` cel-shading,
  visage anime en Decal (`references/characters.md`).
- **VFX en sphères facettées, tubes fins, Neon plein** → couches texturées (flash + forme + étincelles/vent + fumée),
  timing rapide/lent, étalonnage, impact frames, son, shake (`references/vfx.md`).
- **SFX mous/d'une seule couche** → connecteur SFX ou Creator Store pour le réaliste ; sinon synthèse battlegrounds
  masterisée, transitoire + corps + queue, vérifiée au spectrogramme, calée sur les marqueurs (`references/sfx.md`).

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


## Pipeline de production premium obligatoire

Pour chaque personnage important (notamment le Mage d'ombre), travailler en étapes séparées et validées :

1. **Audit du package** : vérifier les fonctions réellement disponibles dans `rbx_r6kit.py`, `rbx_character.py`, `rbx_blender.py` et `R6Rig.luau`. Noter ce qui existe et ce qui manque.
2. **Blockout R6** : partir de `assets/r6_base.glb`. Faire une capture du rig nu et garder cette image comme comparaison.
3. **Vêtements en volume** : créer les coques, pans, revers, poignets, cols, capuches et doublures comme pièces géométriques distinctes quand le design le demande. Les plis doivent être construits là où le tissu se tend, se comprime ou pend. Une texture de plis ne remplace pas un relief géométrique nécessaire.
4. **Armure** : sous-couche, plaques principales, plaques secondaires, attaches, coutures et usure. Préserver la liberté des articulations R6.
5. **Cheveux** : calotte, masses principales, mèches secondaires superposées, pointes contrôlées. Refuser les mèches en aiguilles et les pics répétitifs.
6. **Matériaux** : différencier tissu, cuir, métal, peau, cheveux et énergie. Utiliser une palette limitée et une texture lisible.
7. **Rendus de validation** : produire au minimum face, profil, dos et 3/4 en lumière neutre. Corriger les défauts de silhouette et de volume avant les détails.
8. **Atlas et export** : vérifier le nombre réel d'atlas/textures générés par le code ; ne pas supposer qu'il y en a quatre. Vérifier UV, résolution, noms et assignation.
9. **Rigging** : vérifier les noms `<Part>__<piece>` et le comportement de `R6Rig.build`. Les pièces suivent leur partie R6 et ne sont pas soudées au mauvais membre.
10. **Test d'animation** : tester les poses extrêmes et les mouvements de base. Vérifier les intersections, flottements et déformations visuelles.
11. **Présentation finale** : seulement après validation neutre, ajouter éclairage cinématique, VFX et caméra.

### Règles spécifiques au Mage d'ombre
- Long manteau noir avec panneaux avant/arrière distincts, pans lisibles et doublure violette visible uniquement dans les ouvertures et mouvements.
- Capuche construite comme un volume textile avec intérieur, bordure et épaisseur ; elle ne doit pas être un simple cône ou une pièce rigide collée au crâne.
- Revers, col et poignets séparés du torse/manches avec une épaisseur crédible.
- Ceinture, attaches, fermoirs et accessoires ont une fonction visuelle cohérente.
- Cheveux noirs construits en mèches larges et sculptées ; éviter les pics fins aléatoires.
- Le manteau et la capuche doivent rester compatibles avec les rotations R6 et les animations. Si une pièce ne peut pas suivre correctement le rig, simplifier sa construction ou la séparer en éléments attachés aux bonnes parties.
- Palette noire/charbon + violet de doublure + accents métalliques limités. Le violet lumineux est réservé à l'énergie/VFX, pas à toutes les surfaces.
- Vérifier les vues face/profil/dos/3-4 et une courte animation avant de déclarer le personnage terminé.



## Outils de géométrie premium — v2 testée dans Blender (`scripts/blender/rbx_premium.py`)

Les générateurs v1 de `rbx_character.py` (`premium_coat`, `hood`, `hair_premium`, `_premium_panel_mesh`) ont été exécutés
et inspectés : pans de manteau à 1,3 stud du corps (offset Y appliqué deux fois), bord de capuche en Curve qui faisait
planter `Character.build`, capuche-sphère sans ouverture lisible, mèches en « oreilles de chat », corps en boîtes au lieu
du R6. Les deux bugs bloquants sont corrigés (v1 gardée pour compatibilité), mais **pour un personnage principal utiliser
la v2 `rbx_premium`**, construite PAR-DESSUS `base_body()` (assets/r6_base.glb) :

| fonction | pièce | à enregistrer sur |
|---|---|---|
| `coat_torso(name, mat, lining)` | haut de manteau ouvert, empiècement d'épaules, trou de col plus large que la tête R6 | `Torso` |
| `lapels(name, mat)` | revers roulés le long de l'ouverture | `Torso` |
| `coat_skirt(name, mat, lining)` → `{'Left Leg': …, 'Right Leg': …}` | pans longs, plis sculptés qui se creusent vers l'ourlet, fente avant + fente dos | chaque **jambe** (le pan suit la jambe : pas de jambe qui traverse le manteau en marchant) |
| `sleeve(name, part, mat, lining, cuff=)` | manche fermée à l'épaule, plis de compression coude/poignet | le bras |
| `sneaker(name, part, upper, sole, lace=)` | basket autour du pied (semelle autour, pas dessous : le pied R6 est à z=0) | la jambe |
| `hood_up(name, mat, lining, trim=)` | capuche relevée : ouverture ovale exacte, pointe, col qui repose sur les épaules, doublure, ourlet roulé qui suit l'ouverture | `Head` |
| `hood_down(name, mat, lining)` | capuche baissée : bourrelet autour du cou + poche dans le dos | `Torso` |
| `hair_layered(name, mat)` / `fringe()` / `side_locks()` / `scalp_cap()` / `lock()` | mèches qui « marchent » sur un crâne ajusté à la tête R6 puis le quittent (volume sans aiguilles) | `Head` |
| `pauldron(name, part, mat, trim=, lames=3)` | épaulière en dôme fermé + lames qui descendent vers l'extérieur (pas côté cou) | le bras |
| `capelet(name, mat, lining, tatter=)` | pèlerine courte posée sur les épaules (les côtés restent AU-DESSUS des bras), bord déchiré | `Torso` |
| `cape(name, mat, lining, tatter=)` | cape longue qui passe derrière la tête, plis qui s'ouvrent vers l'ourlet, bas déchiré | `Torso` |
| `coat_skirt(..., tatter=0.28, tatter_n=11)` | même pans, version tassette/jupe d'armure déchirée | chaque **jambe** |

Doublure = face intérieure de la même coque (Solidify `material_offset`), jamais une 2e coque (z-fighting).
Matériaux : `toon()` (cel-shading, couleurs lisibles) — pas `premium_materials()` (quasi noir à l'écran).

### Contrôles obligatoires (dans le script, avant `ch.build`)
```python
import rbx_premium as P
P.check_fit(ch, skip=('dagger',), report=OUT + '/fit.json')  # pénétration dans le R6 : repos, marche A/B, genou
hood = ch.add('Head', 'hood', P.hood_up('hood', coat, lining, trim=trim))
P.tuck_under(hair_objs, hood[0]); P.check_contained(hair_objs, hood[0])  # cheveux sous la capuche
```
- `check_fit` : au repos 100 % des pièces propres attendu. Les zones où les pièces R6 se touchent (bras/torse, main/hanche,
  jambe/jambe) sont comptées à part comme « contact zone » (cachées, inévitables en R6). Alerte « spike » si un sommet
  est à > 1,2 stud du corps. Genou à 80° : intersections inévitables torse↔cuisse → déboîter la jambe (`pos`) dans l'anim.
- Après export : `blender -b -P scripts/blender/inspect_fbx.py -- OUT/Name.fbx OUT/Name [face.png]` réimporte le FBX
  (noms `<Part>__<piece>`, 6 parties R6, < 20k tris/MeshPart, UV, texture), **simule la limite Roblox de 1024 px** (sauve
  `<atlas>_roblox1024.png` à uploader) et rend 8 angles + 4 gros plans tête. Regarder ces rendus avant de dire « fini ».

Exemple complet : `scripts/blender/example_shadow_mage_premium_v2.py` (`blender -b -P … -- OUT up|down`, `RBX_FACE=face.png`
optionnel) → 17 MeshParts, ~27k tris, check_fit 10/10 au repos.
Chevalier en armure : `crimson-knight/v5/knight_premium.py` du dépôt (pièces d'armure `rbx_r6kit` + pauldron/capelet/cape/tassette
déchirée de `rbx_premium`). Une cape attachée au `Torso` traverse les jambes en marche (~0,3 stud) : normal en R6, la cacher par
l'angle de caméra ou raccourcir `hem` pour un perso jouable.
