# v6 — ÉVEIL, refait de zéro en R6 (skill version D)

Personnages originaux « inspirés » : **Chevalier Écarlate** (`CrimsonKnight`) et **Mage d'ombre** (`ShadowMage`).
Ordre suivi : skill → rig R6 (`assets/r6_base.glb`) → concept 2D → modélisation 3D → animation → mouvement secondaire → rendu.

## 1. Concept 2D
`concept/concept_r6.py` produit `concept/concept_r6.png`. Les deux persos y sont aux proportions R6 exactes, de face, de profil et de dos :
- heaume à crête centrale et ailerons, panache, cape en lambeaux, griffes, épée dorée ;
- manteau long évasé, capuche baissée, manches retroussées, cheveux en bataille.

## 2. Modèles 3D, construits par-dessus le R6 de base
```
blender -b --factory-startup -P knight.py -- chars    # 36 MeshParts, ~29k tris
blender -b --factory-startup -P mage.py   -- chars    # 18 MeshParts, ~26k tris
```
Le build sépare 5 textures de 1024 px (`*_Head/Torso/Arms/Legs/Hair.png`) et cuit la lumière dans les textures.

Chaque script produit aussi :
- `*_fit.json` : contrôle de collision en pose debout, en marche et à genoux ;
- `*_dynamics.json` : liste des pièces qui bougent.

`QUICK=1` donne un aperçu 5 vues en quelques secondes (`tools/quick_view.py`), pratique pour itérer sur la forme.

## 3. Animations
- `anims/Caster.json` et `anims/Knight.json` sont la source.
- `roblox/anims/*.rbxmx` est généré par `rbx_anim.py`.
- Le mage entre en marchant, puis lance l'invocation (`Circle`), suivi de `Arise`, `Land`, `EyesGlow` et `Kneel`.

## 4. Mouvement secondaire (cheveux, manteau, capuche, cape, panache, mantelet, lambeaux)
**Dans la cinématique**, `tools/rbx_dynamics.py` fait une vraie simulation :
- brins Verlet, collisions contre les boîtes R6, sol ;
- vent piloté par les VFX (aspiration vers le cercle pendant la charge, souffle à l'Arise et à l'atterrissage) ;
- sortie en cache PC2 sur chaque pièce.

**En jeu**, `roblox/luau/Secondary.luau` fait pivoter chaque pièce avec un ressort amorti :
```lua
local char = R6Rig.build(model, { textures = { Head = "rbxassetid://…", Torso = "…", Arms = "…", Legs = "…", Hair = "…" } })
Secondary.attach(char, Secondary.KNIGHT)   -- ou Secondary.MAGE
```
Ce script n'a pas été testé dans Studio : Studio ne tourne pas sous Linux.

## 5. Rendu
```
blender -b --factory-startup -P cinematic.py -- frames      # 240 images, Eevee, 1280x720
bash make_video.sh frames eveil_v6.mp4                     # montage + SFX + VFX 2D
```
Options :
- `--stills 12,90,180` : rend seulement ces images ;
- `--no-render --blend` : sauvegarde la scène sans la rendre ;
- `--samples N` et `--res WxH` : qualité et taille.

Le rapport de simulation est écrit dans `frames/dynamics_report.txt`.

## Import dans Roblox Studio
1. 3D Importer : importer le FBX (pas en « single mesh »).
2. Uploader les 5 PNG, plus le visage du mage en Decal (Face = Front) sur Head.
3. Appeler `R6Rig.build` avec les IDs des textures, puis `Secondary.attach`.
4. Publier les `.rbxmx` (clic droit sur la KeyframeSequence, puis Save/Publish to Roblox).
