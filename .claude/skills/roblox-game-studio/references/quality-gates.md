# Quality gates — validation avant livraison

Ces contrôles sont obligatoires. Un export réussi n'est pas une preuve de qualité.

## 1. Fidélité au rig R6
- [ ] Le rig fourni reste composé des six parties R6 d'origine.
- [ ] Dimensions, proportions, pivots et articulations n'ont pas été changés.
- [ ] Les vêtements sont des coques ou pièces ajoutées autour du corps.
- [ ] Chaque pièce est soudée à la partie R6 correcte.
- [ ] Masquer les accessoires révèle toujours le rig d'origine.
- [ ] Les articulations peuvent bouger sans collision visuelle majeure.

## 2. Silhouette et proportions
- [ ] La silhouette fonctionne en face, profil, dos et 3/4.
- [ ] Le personnage reste lisible à la distance réelle de caméra.
- [ ] Les accessoires n'écrasent pas la silhouette principale.
- [ ] La tête, les cheveux, les épaules et les bottes ont des proportions intentionnelles.

## 3. Vêtements et tissus
- [ ] Les vêtements ont un volume et un relief lisibles, pas l'apparence d'une texture plaquée.
- [ ] Les plis suivent la gravité, les attaches et les zones de compression.
- [ ] Les revers, pans, poignets, cols et capuches ont une épaisseur et une séparation visibles lorsqu'ils sont présents dans le design.
- [ ] Les pièces ne flottent pas et ne pénètrent pas visiblement le corps.
- [ ] Les plis sont visibles à l'échelle de jeu, sans bruit géométrique excessif.

## 4. Armures et accessoires
- [ ] L'armure est un assemblage : sous-couche, plaques primaires, plaques secondaires, attaches et détails.
- [ ] Les plaques ont des bords et une épaisseur crédibles.
- [ ] Les articulations restent libres.
- [ ] Pas de gros volumes gonflés ou de cubes décoratifs sans logique.
- [ ] Les matériaux sont différenciés : métal, cuir, tissu, os, pierre, bois, énergie.
- [ ] **Armes** (`rbx_weapons`) : proportions épaisses lisibles en main, lame facettée + liseré clair, or/laiton chaud
      contre acier froid, poignée tressée, garde/pommeau avec du caractère ; jamais un bâton gris fin.

## 4b. Montures et créatures (RELL)
- [ ] Membres trapus et SEGMENTÉS (gonflés au milieu, pincés aux jointures, bande claire), pics en rangée sur le dessus.
- [ ] Un VISAGE qui se lit de 20 studs : yeux avec iris + pupille + reflet + paupière/arcade, bouche (dents, sourire).
- [ ] Peinture deux tons nette (dessus saturé, dessous crème/blanc), AO dans les creux ; 3 couleurs + accents.
- [ ] Une histoire sur le dos (île/épave/trésor, selle + sangles + boucles + paquetage) quand c'est une monture.
- [ ] Vues avant ET arrière relues ; `ref_compare.py compare` contre l'image de l'utilisateur ; < 20k tris par MeshPart.
- [ ] Yeux des personnages (decal v9) : GRANDS (≈1/4 de la largeur du visage chacun), ouverture haute, iris énorme coupé par
      un trait de cils épais à aile, 1 gros reflet, sourcils couleur cheveux, peau peinte ; **vérifiés sur la tête 3D**
      (`blender/face_check.py`), pas sur le PNG à plat.

## 5. Cheveux
- [ ] La calotte couvre la tête et intègre les racines.
- [ ] Les mèches principales sont larges et sculptées.
- [ ] Les mèches secondaires se chevauchent.
- [ ] Les pointes prolongent les mèches au lieu de former des cônes indépendants.
- [ ] Pas de trous, de fils, de mèches flottantes ni de couronne de pics aléatoires.
- [ ] La coiffure est convaincante de face, profil, dos et 3/4.

## 6. Matériaux, textures et éclairage
- [ ] Le modèle a été vérifié en lumière neutre avant le rendu cinématique.
- [ ] Les textures ne sont ni floues ni surchargées.
- [ ] Les matériaux ont des roughness et des reflets adaptés.
- [ ] Les détails importants sont lisibles sur mobile.
- [ ] L'éclairage dramatique ne bouche pas les ombres et ne brûle pas les reflets.
- [ ] Les VFX et le bloom ne masquent pas la géométrie.
- [ ] **Look RELL** (`lighting-look.md`) : `Look.audit()` affiche OK dans Studio, et `ref_compare.py look capture.mp4`
      signale au plus 25 % des images. Pas de TINT_WASH : l'écran entier ne doit jamais être teint d'une seule
      couleur (refus `eveil_v7`). La couleur vient des matériaux, l'ambiance reste neutre, et il y a une vraie
      lumière principale.
- [ ] Visage du héros éclairé dans chaque plan de cinématique (`Look.rig`). Visage peint RELL (`decals.py --style rell`).

## 7. Animation
- [ ] L'animation a anticipation, pose lisible, impact et récupération lorsque nécessaire.
- [ ] Les mouvements ont poids, transfert de masse et inertie.
- [ ] Les cheveux, capes et accessoires ont un secondaire maîtrisé.
- [ ] Aucun glissement, pop, traversée ou flottement non intentionnel.
- [ ] L'animation est vérifiée sans VFX avant la passe finale.

## 8. VFX et SFX
- [ ] Les VFX sont construits en couches et synchronisés avec les marqueurs.
- [ ] L'effet a un début, une forme principale, un impact et une dissipation.
- [ ] Les SFX soutiennent les événements et ne sont pas tous au même niveau.
- [ ] L'action et la silhouette restent lisibles.

## 9. Technique et performance Roblox
- [ ] Le nombre de triangles et de MeshParts respecte les budgets du projet.
- [ ] Les textures et atlas sont vérifiés après export.
- [ ] Les noms des parties suivent la convention attendue par `R6Rig.luau`.
- [ ] Le FBX et les textures ont été importés ou testés dans Roblox Studio si l'environnement le permet.
- [ ] Ne jamais prétendre avoir testé dans Studio si seul Blender a été exécuté.

## 10. Anti-références
Refuser et corriger :
- corps R6 remodelé ou proportions changées ;
- vêtements plats sans relief ;
- cheveux en fils, cônes ou pics uniformes ;
- armure gonflée et sans construction ;
- VFX en sphères facettées, tubes fins ou Neon plein ;
- rendu cinématique qui cache un modèle faible ;
- scène noyée dans une brume ou une teinte unique (violet, bleu) : refus `eveil_v7`.

## Personnage anime R6 — porte de la fiche (`../anime-r6/FICHE.md`)
- [ ] Rendu debout à côté du trio Megumin / Rudeus / Regalia, à hauteur de figure égale :
  - [ ] miniature lisible ;
  - [ ] portrait ressemblant ;
  - [ ] jonction de vêtement au niveau de Regalia.
- [ ] Join sweep propre (`anime-r6/tools/join_sweep.py` + `join_sweep_sheet.py`) : ni trou, ni peau, ni fond noir, ni
  pièce flottante.
- [ ] Cheveux : diagnostic magenta passé (pas de support exposé) ; ouverture du front tenue au quart de tour.
- [ ] Visage : décal sans cheveux, sur fond transparent, sans 2e patch de peau ; regard vérifié de face, de 3/4 et en
  pied.
- [ ] 3 passes de révision faites (silhouette → couches → ombrage), une modification à la fois sur une copie de la
  version préférée.
- [ ] Membres R6 tournés : aucun revers flottant ni vêtement sur le mauvais os.
- [ ] Fichier rouvert : textures empaquetées, rig intact, triangles comptés sur les meshes évalués.
