# v10 : Mage d'ombre et Chevalier écarlate, refaits de zéro avec le skill Ominia

Les deux personnages ont été refaits entièrement avec le skill `roblox-character-modeling` (Ominia), en suivant son pipeline étape par étape :
1. **Planche de vêtements** : générée sur Higgsfield à partir de la photo du personnage, des 3 gabarits du skill et de l'exemple fini, avec le prompt du skill.
   Le prompt nomme chaque pièce de la tenue et exclut cheveux, visage, casque, capuche et logos.
   Modèle utilisé : `nano_banana_2_1`, 1,5 crédit par planche. Le modèle `gpt_image_2_6` est refusé sur le plan gratuit.
2. **`pad_sheet.py`**, puis mesure des panneaux (composantes connexes) → dictionnaire `PNL` dans chaque build.
3. **Build** en Blender sans interface, à partir de `examples/izuku/build_izuku.py` du skill.
   Formes de tissu « Cel Paint » posées sur le rig R6 standard, puis la planche projetée panneau par panneau.
4. **Cheveux, visage et casque modélisés dans Blender** (pas d'export Studio possible ici) :
   - cheveux selon `anime-hair.md` (méthode PyroDev) ;
   - visage peint ;
   - casque, crête, ailerons, yeux lumineux et plumet modélisés.
5. **Join sweep** du skill (25 gros plans des jonctions), défauts corrigés puis sweep relancé.
6. **Rendu** (`render_eevee.py` + `montage.py`) et **export** (`export.py` → `.glb` + `.fbx`).

> État : **écrit, non testé dans Studio**. Rien n'a été importé dans Roblox Studio.

## Mage d'ombre (`mage/`)
| Fichier | Rôle |
|---|---|
| `references/character-photo.jpg` | photo de départ |
| `references/clothing-sheet.png` (+ `-padded`) | planche Higgsfield v10 |
| `build_mage.py` | build complet (sauvegarde `build_mage.v1.bak.py`) |
| `mage_hair.py`, `paint_hair.py` | cheveux modélisés (calotte + mèches à section triangulaire) et leur atlas peint |
| `paint_face.py` → `references/face.png` | visage peint (yeux en amande, iris bleu-gris, sourcils fins) |
| `r6_mage.blend / .glb / .fbx` | modèle et exports |
| `preview/v4_all.png`, `preview/check_limbs.png`, `sweep/sweep_sheet.png` | rendu, test de pose, sweep |

Contenu du modèle :
- long manteau ouvert jusqu'au mollet, avec doublure sombre ;
- t-shirt blanc entre les revers ;
- manches remontées sous le coude, avec les avant-bras nus ;
- capuche posée dans le dos ;
- pantalon slim avec ses propres panneaux avant, arrière et côtés ;
- baskets montantes modélisées, couleurs prises sur le dessin de la planche.

Chiffres :
- triangles évalués : 80 794 au total, maillage le plus lourd 19 520 (une manche) ;
- le manteau passe de 33 472 à 8 544 triangles une fois sa subdivision réglée à 1 ;
- 39 maillages, images intégrées au .blend, armature `Object_4` à 12 os.

## Chevalier écarlate (`knight/`)
| Fichier | Rôle |
|---|---|
| `references/character-photo.jpg` | planche manhwa de départ |
| `references/clothing-sheet.png` (+ `-padded`, `-alpha`) | planche Higgsfield v10 et sa copie alpha (`make_alpha_sheet.py`) pour les bords déchirés |
| `build_knight.py` | build complet (sauvegarde `build_knight.v1.bak.py`) |
| `r6_knight.blend / .glb / .fbx` | modèle et exports |
| `preview/v4_all.png`, `preview/check_limbs.png`, `sweep/sweep_sheet.png` | rendu, test de pose, sweep |

Contenu du modèle :
- cuirasse avec les agrafes en étoile ;
- plaques de bras qui couvrent les mains (gantelets) ;
- épaulières en dôme ;
- jambières jusqu'aux solerets modélisés ;
- ceinture à boucle et jupe de tassettes avec le pan de tissu déchiré ;
- cape déchirée en alpha, doublure noire, qui remonte sur les épaules en mantelet ;
- casque à proue, crête, ailerons latéraux et deux fentes d'yeux blanches lumineuses ;
- long plumet rouge.

Chiffres :
- triangles évalués : 87 530 au total, maillage le plus lourd 19 520 (une plaque de bras) ;
- tous les maillages sont sous la limite Roblox de 20 000 par MeshPart.

## Limites connues
- Les mains R6 pendent contre le torse : de petits bouts de doublure du manteau touchent l'intérieur des mains (limite notée dans `join-sweep-polish.md`).
- Le t-shirt monte jusqu'au menton : le R6 n'a pas de cou, et la planche n'a pas de zone de peau pour peindre un col.
- Chevalier : vu de profil, l'extrémité coupée de la ceinture dépasse un peu derrière la hanche (l'arrière est coupé pour ne pas traverser la cape).
- Les textures transparentes (cape, tassettes, visage) demandent dans Studio une texture avec canal alpha sur la MeshPart.

## Commandes
```
python -I ~/.claude/skills/roblox-character-modeling/tools/pad_sheet.py <perso>/references/clothing-sheet.png
blender -b --factory-startup --python mage/build_mage.py        # ou knight/build_knight.py
blender -b --factory-startup --python ~/.claude/skills/roblox-character-modeling/tools/join_sweep.py -- <perso>/r6_<nom>.blend <perso>/sweep
blender -b --factory-startup --python ~/.claude/skills/roblox-character-modeling/tools/render_eevee.py -- <perso>/r6_<nom>.blend <perso>/preview/v4
blender -b --factory-startup --python ~/.claude/skills/roblox-character-modeling/tools/export.py -- <perso>/r6_<nom>.blend
```
Il faut Blender 5.x (les fichiers .blend du skill sont en 5.x).
