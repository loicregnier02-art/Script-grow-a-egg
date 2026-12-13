# Fourmi d'ombre (`ant/`) : soldat-insecte en chitine noire, R6

Personnage inspiré de la référence envoyée (`references/character-photo.jpg`). Il est fait avec le skill
`roblox-game-studio` :
- rig R6 standard des assets `anime-r6` (Ominia) ;
- kit de créature `scripts/blender/rbx_creature.py` (`loft`, `horn`, `spike_row`, sections `BLADE`).

Il n'y a pas de planche de vêtements (plus de crédits Higgsfield) : **tout est modélisé**. La méthode est notée dans
le skill : `anime-r6/ominia/Roblox/Anime-Characters/techniques/modelled-chitin-creature-baked-ramp.md`.

| Fichier | Rôle |
|---|---|
| `references/character-photo.jpg` | référence |
| `build_ant.py` | build complet (sauvegardes `build_ant.v1.bak.py`, `build_ant.v2.bak.py` = passes 1 et 2) |
| `references/ramp.png`, `references/wing.png` | rampe cel (la lumière cuite) et membrane d'aile peinte, générées par le build |
| `r6_ant.blend / .glb / .fbx` | modèle et exports |
| `preview/v3_*.png` (+ `v1`, `v2`) | 4 vues des trois passes de révision |
| `preview/check_limbs.png` | test de pose, bras et jambes tournés |
| `sweep/sweep_sheet.png` | join sweep |

## Contenu du modèle
**Tête :**
- coque d'insecte pointue, avec une arête centrale du menton au sommet ;
- sourcils en V et yeux rouges lumineux en amande, montant vers l'extérieur ;
- joues, mandibules en crochet sous le menton ;
- trois pics sur la crête ;
- deux longues antennes en fouet, qui passent au-dessus des épaules et descendent jusqu'aux coudes.

**Torse :**
- pectoraux et abdominaux en plaques ;
- col, crête de pics le long du dos ;
- taille fine avec un ceinturon segmenté ;
- pagne clair qui pend entre les jambes ;
- deux ailes membraneuses lavande translucides, nervurées, repliées dans le dos et assez larges pour se voir à côté des bras de face.

**Bras :**
- épaulières à pics dentelés ;
- plaque et lames sur le haut du bras ;
- gemme rouge au coude ;
- avant-bras à garde hérissée de lames ;
- mains à quatre griffes en crochet.

**Jambes :**
- plaque de cuisse, genouillère à pic avant ;
- arête de tibia et pics derrière le mollet et sur la hanche ;
- pieds d'oiseau : trois griffes devant, un ergot derrière.

**Couleur :**
- la lumière est cuite dans la texture : chaque sommet reçoit une coordonnée sur une rampe cel, d'après sa normale face à une lumière clé et un contre-jour ;
- la chitine reste presque noire, avec des reflets gris-violet nets, comme sur la référence ;
- les coques lisses ont des bandes courbes ; les pics et les griffes ont des facettes.

## Chiffres et contrôles
- 88 pièces, 23 496 triangles au total ; la plus lourde est la coque de la tête, avec 1 792 triangles (limite : 20 000 par MeshPart).
- 3 passes de révision (`preview/v1` → `v3`) :
  - passe 1 → 2 : rampe assombrie (la passe 1 lisait comme du plastique lavande), bandes cel lisses au lieu de facettes en escalier, bras et jambes affinés ;
  - passe 2 → 3 : ailes élargies (visibles de face), plaques à lames sur le haut des bras, arête de tibia.
- Test de pose réussi : griffes, pics, épaulières, ailes et pieds suivent leurs os.
- Export `.glb` (1,4 Mo) et `.fbx` (2,0 Mo). Écrit, non testé dans Studio.

## Limites
- Le pagne est fixé au torse : une jambe levée très haut passe à travers.
- Les blocs R6 du corps sont cachés, pas supprimés : `export.py` ignore les maillages cachés.
- Dans Studio, la membrane des ailes demande une texture avec canal alpha sur la MeshPart.
- Pas de version animée ni de VFX pour ce perso pour l'instant.

## Commande
```
blender -b --factory-startup --python ant/build_ant.py
```

## v4 — refait avec le skill Ominia (roblox-character-modeling)

- `make_sheet.py` : planche de tenue au format Ominia (mêmes cases que la planche du chevalier), **peinte par code**. Il n'y a plus de crédits Higgsfield, et l'étape ChatGPT demande un navigateur connecté. Le résultat est `references/clothing-sheet.png`, puis `clothing-sheet-padded.png` (via `tools/pad_sheet.py`).
- `build_ant_ominia.py` : rig R6 standard + coques Cel Paint du skill, retaillées pour l'insecte (taille fine, bras et jambes minces). La planche est projetée case par case, comme le chevalier. Les parties modelées viennent de `build_ant.py` lancé avec `ANT_OMINIA=1` : tête d'insecte, antennes, épaulières à pointes, lames, gemmes, griffes, pieds, ailes, pagne.
- Sorties : `r6_ant_ominia.blend/.glb/.fbx`, `preview/om2_*`, `preview/om_check_pose_*`, `sweep_om/sweep_sheet.png` (25 vues).
- 68 pièces, 89 048 triangles ; la plus lourde est la manche, à 19 520 triangles (sous 20k).
- Test des membres : OK.
- Écrit, non testé dans Studio.

## v5 — d'après la planche de personnage de l'utilisateur (`references/character-sheet.png`)

- `make_sheet_concept.py` découpe les vues de face, de profil et de dos de la planche en 12 panneaux (torse, bras, jambes). Le fond et les ailes dessinées par-dessus le corps sont remplis avec la chitine la plus proche ; les reflets rouges des bras sont gardés. Résultat : `references/clothing-sheet-v5.png` et `.json`.
- `build_ant_v5.py` (méthode Ominia) :
  - silhouette R6 en blocs comme sur la planche : coques Cel Paint sur les blocs R6, chaque face prenant la vue qu'elle regarde ;
  - tête d'insecte noire avec les yeux rouges lumineux en V ;
  - antennes segmentées coudées ;
  - deux longues ailes lilas, du haut du dos jusqu'aux genoux.
- Retiré (absent de la planche) : pointes d'épaulières, lames, griffes, pieds d'oiseau, pagne.
- Sorties : `r6_ant_v5.blend/.glb/.fbx`, `preview/v5_*`, `preview/v5_check_pose_*`, `sweep_v5/`.
- 19 pièces, **19 080 triangles pour tout le personnage** (budget 20k). Les coques Cel Paint sont réduites de 78 720 à 15 720 triangles : 1 subdivision au lieu de 2, puis une décimation symétrique figée dans le maillage (`BUDGET` dans `build_ant_v5.py`). L'ancienne version est sauvegardée dans `build_ant_v5.v1.bak.py`.
- Test des membres : OK.
- Écrit, non testé dans Studio.
