# Gobelin chaman (R6, méthode Ominia)

Personnage R6 d'après l'image de l'utilisateur (`references/character-photo.jpg`), avec une silhouette de chaman gobelin :
- peau verte, masque en crâne à deux cornes sombres, longues oreilles pointues ;
- sourire plein de dents pointues, regard lumineux dans les orbites ;
- cape-capuche marron à bande zigzag, broche en croissant argentée ;
- ceinture à boucle ronde en bronze, pagne à crocs, bourse ;
- bandages aux poignets et aux tibias, sangle à crocs sur les bras, pieds nus griffus.

Écrit, non testé dans Studio.

## Méthode (skill roblox-character-modeling / Ominia)

1. `make_sheet.py` : planche **peinte par code**. Il n'y a plus de crédits Higgsfield, et l'étape ChatGPT demande un navigateur connecté. Elle contient :
   - le torse nu (face et dos), le bras avec bandages et sangle, les jambes (face, dos, côté) avec bandages ;
   - le tissu de la cape (bande zigzag) et le pagne ;
   - la décalcomanie du visage (`references/face.png`).
2. `build_goblin.py` :
   - rig R6 standard + coques Cel Paint du skill en peau verte, avec la planche projetée case par case ;
   - parties modelées, ombrées en cel par une rampe figée dans la texture (`celkit.py`, repris de la fourmi) : masque-crâne (crâne, museau en bec, arcade, orbites, narines, fêlures), cornes, oreilles, cape-capuche, capuche, broche, cape, ceinture, ceinture de corde, boucle, pagnes, crocs, bourse, pieds griffus.

## Commande

```
python -I make_sheet.py .
blender -b --factory-startup --python build_goblin.py
```

## Résultats

- `r6_goblin.blend/.glb/.fbx` ; pour Studio, importer le `.fbx`.
- Rendus : `preview/v2_*`. Test des membres : `preview/check_pose_*`. Jointures : `sweep/sweep_sheet.png`.
- **16 220 triangles pour tout le personnage** (budget 20k).
