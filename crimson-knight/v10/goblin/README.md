# Gobelin chaman (R6, méthode Ominia)

## v2 — d'après la deuxième image (`references/character-photo-2.jpg`)

Personnage R6 inspiré de l'image de l'utilisateur (chaman gobelin de nuit) :
- peau vert olive, grand masque d'os blanc et pointu à taches sombres sur le haut de la tête ;
- yeux orange lumineux, long nez crochu, grande bouche ouverte qui rit avec crocs et langue rose ;
- longues oreilles pointues tachetées, anneaux verts aux oreilles ;
- longs cheveux violet sombre en désordre jusqu'aux cuisses, quelques mèches en pointes ;
- mantelet marron hirsute ouvert sur la poitrine, trois rangs de franges ;
- collier d'os avec deux petits crânes blancs et des éclats d'os ;
- pagne-jupe marron-mauve déchiré, ceinture de corde, bandages roses aux poignets ;
- jambières grises avec manchons roses aux tibias, pieds bandés ;
- bâton en bois tenu dans la main droite (il suit le bras).

Écrit, non testé dans Studio.

### Méthode (skill roblox-character-modeling / Ominia)

1. `make_sheet.py` : planche **peinte par code**. Il n'y a plus de crédits Higgsfield, et l'étape ChatGPT demande un navigateur connecté. Elle contient :
   - le torse nu (pectoraux, côtes, abdos), le bras avec bandages roses ;
   - les jambes (jambières grises, manchons roses) ;
   - le tissu du mantelet et celui de la jupe déchirée ;
   - la décalcomanie du visage (`references/face.png` : yeux, sourcils, bouche ouverte).
2. `build_goblin.py` :
   - rig R6 standard + coques Cel Paint du skill, avec la planche projetée case par case ;
   - parties modelées, ombrées en cel par une rampe figée dans la texture (`celkit.py`) : masque pointu et ses taches (posées par lancer de rayons sur le masque), pointe frontale, nez, oreilles, cheveux (mèches-rubans qui passent par-dessus le mantelet), mantelet et franges, colliers, crânes, ceinture, jupe, poignets, bâton, manchons, pieds.

Le mantelet couvre le haut des bras, qui sont fixés au torse : quand un bras se lève beaucoup, il traverse le mantelet (comme une cape R6 classique).

### Commande

```
python -I make_sheet.py .
blender -b --factory-startup --python build_goblin.py
```

### Résultats

- `r6_goblin.blend/.glb/.fbx` ; pour Studio, importer le `.fbx`.
- Rendus : `preview/v3_*`. Test des membres : `preview/check_pose_*`. Jointures : `preview/sweep_v2/sweep_sheet.png`.
- **19 316 triangles pour tout le personnage** (budget 20k).

## v1 — d'après la première image (`references/character-photo.jpg`)

Masque-crâne à deux cornes, cape-capuche à zigzag, ceinture à boucle de bronze, pagne à crocs, pieds griffus ; 16 220 triangles. Scripts : `build_goblin.v1.bak.py`, `make_sheet.v1.bak.py` ; rendus `preview/v2_*` et `sweep/` (les fichiers `r6_goblin.*` sont maintenant ceux de la v2, la v1 reste dans l'historique git).
