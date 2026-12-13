# Agent en costume (R6, méthode Ominia)

Personnage R6 d'après la photo de l'utilisateur (`references/character-photo.jpg`) :
- costume sombre droit à un rang, chemise blanche et cravate noire ;
- cheveux roux courts relevés en pointes, pattes ;
- regard sévère, peau hâlée ;
- chaussures derby marron.

Écrit, non testé dans Studio.

## Méthode (skill roblox-character-modeling / Ominia)

1. `make_sheet.py` : planche de tenue **peinte par code**. Il n'y a plus de crédits Higgsfield, et l'étape ChatGPT du skill demande un navigateur connecté. La planche contient la veste (face et dos), la manche avec le poignet de chemise, et le pantalon (face, dos, côté). Couleurs relevées sur la photo. Sorties : `references/clothing-sheet.png` et `.json`.
2. `build_suit.py` :
   - rig R6 standard + coques Cel Paint du skill (veste à la hanche, manches jusqu'au poignet, pantalon cassé sur la chaussure) ;
   - la planche est projetée case par case : chaque face prend la case qu'elle regarde ;
   - mains en peau R6 ;
   - chaussures modelées (règle du skill : les chaussures sont des pièces modelées).
3. `make_head.sh` + `head.json` : générateur de tête du skill (anime_face + anime_head, style RELL Seas). Cheveux `short` sans frange, avec des mèches relevées en pointes le long du front et sur le haut du crâne, deux mèches courtes sur le front et des pattes. Le visage est généré avec yeux étroits marron, sourcils sévères et bouche droite.
4. `budget_hair.py` : décimation des cheveux (14 106 → 8 600 triangles), pour que tout le personnage tienne sous 20k triangles.

## Commande

```
python -I make_sheet.py .
blender -b --factory-startup --python build_suit.py
./make_head.sh
blender -b --factory-startup --python budget_hair.py -- "$PWD/r6_suit.blend" 8600
```

## Résultats

- `r6_suit.blend/.glb/.fbx` ; pour Studio, importer le `.fbx`.
- Rendus : `preview/v3_*`. Test des membres : `preview/check_pose_*`. Jointures : `sweep/sweep_sheet.png` (25 vues).
- **19 915 triangles pour tout le personnage**. Les plus grosses pièces sont les cheveux (8 600) et la veste (3 000).
