# v10 : Mage d'ombre, Chevalier écarlate et Épéiste écarlate, faits avec le skill Ominia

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
| `references/character-photo.jpg`, `references/character-photo-2.jpg` | photos de départ (la 2e : manteau à capuche ouvert, t-shirt blanc, cheveux en bataille) |
| `references/clothing-sheet.png` (+ `-padded`) | planche Higgsfield v10 |
| `build_mage.py` | tenue seule (sauvegardes `build_mage.v1.bak.py`, `build_mage.v2.bak.py`) |
| `head.json`, `make_head.sh` | tête v3 : générateur de tête anime du skill `roblox-game-studio` (cheveux + visage) |
| `mage_hair.v2.bak.py`, `paint_hair.v2.bak.py`, `paint_face.v2.bak.py` | ancienne tête v2 (sauvegardes, plus utilisées) |
| `r6_mage.blend / .glb / .fbx` | modèle et exports |
| `preview/v5_all.png`, `preview/check_limbs.png`, `sweep/sweep_sheet.png`, `headcheck/`, `headcheck_mag/` | rendu, test de pose, sweep, contrôle de la tête (9 vues) et test magenta du cuir chevelu |

Contenu du modèle :
- long manteau ouvert jusqu'au mollet, avec doublure sombre ;
- t-shirt blanc entre les revers ;
- manches remontées sous le coude, avec les avant-bras nus ;
- capuche posée dans le dos ;
- pantalon slim avec ses propres panneaux avant, arrière et côtés ;
- baskets montantes modélisées, couleurs prises sur le dessin de la planche ;
- tête v3, faite avec le générateur de tête anime (style RELL Seas, round 13) du skill `roblox-game-studio` :
  - coupe : preset `short`, raie côté écran droit, frange sur le front, bleu nuit `#272b3b`, volume 1,1 ;
  - 11 mèches ajoutées dans `head.json` (`locks`) : 9 épis sur le dessus, rejetés vers l'arrière et décollés (`lift`),
    et 2 mèches qui rebiquent au-dessus des oreilles, pour le désordre de la photo au lieu d'un casque lisse ;
  - yeux : forme `sharp`, cils masculins, iris bleu-gris `#4a5f8e`, paupière à 0,38, sourcils `stern`, bouche neutre ;
  - contrôles : 9 vues (`headcheck/`) et test magenta sans cuir chevelu visible (`headcheck_mag/`).

Chiffres :
- triangles évalués : 91 922 au total (cheveux : 16 566), maillage le plus lourd 19 520 (une manche) ;
- le manteau passe de 33 472 à 8 544 triangles une fois sa subdivision réglée à 1 ;
- 39 maillages, images intégrées au .blend, armature `Object_4` à 12 os ;
- test de pose (bras et jambes levés) réussi : les cheveux et le visage suivent l'os de la tête.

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

## Épéiste écarlate (`swordswoman/`)
Personnage « inspiré » d'une épéiste blonde en uniforme rouge (photo de l'utilisateur), même pipeline Ominia.
| Fichier | Rôle |
|---|---|
| `references/character-photo.jpg` | photo de départ |
| `references/clothing-sheet.png` (+ `-padded`, `-alpha`) | planche Higgsfield v10 (`nano_banana_2_1`, 1,5 crédit) et sa copie alpha (`make_alpha_sheet.py`) |
| `build_swordswoman.py` | build de la tenue (sauvegardes `build_swordswoman.v1/v2.bak.py`) |
| `make_head.sh`, `head.json` | tête v3 : coupe et yeux faits avec le générateur de tête anime du skill `roblox-game-studio` (`anime-r6/tools`) |
| `sword_hair.v1/v2.bak.py`, `paint_hair.v1/v2.bak.py`, `paint_face.v1.bak.py` | anciennes versions des cheveux et du visage (remplacées par la tête v3) |
| `r6_swordswoman.blend / .glb / .fbx` | modèle et exports |
| `preview/v4_tile.png`, `preview/check_limbs.png`, `sweep/sweep_sheet.png`, `headcheck/`, `headcheck_mag/` | rendu, test de pose, sweep, contrôle de la tête (9 vues) et test magenta du cuir chevelu |
| `references/character-photo-2.jpg` | référence utilisée pour la tête v3 |
| `references/hair-video/` | images tirées de la vidéo de cheveux envoyée par l'utilisateur (étapes + résultat) |

Contenu du modèle :
- veste rouge ajustée jusqu'à la hanche : col haut noir et blanc, fermeture centrale, brandebourgs noirs ;
- tablier blanc bordé d'or, de la hanche jusqu'à la pointe au genou. Son contour est mesuré ligne par ligne sur la planche, donc la bordure dorée reste sur le bord ;
- manches rouges avec cubitières et canons d'avant-bras argentés, bandes or et noir, gantelets sur gants noirs ;
- épaulières modélisées : dôme argent à bande dorée, frange blanche (alpha) et éventail d'ailerons dorés (deux cartes alpha croisées) ;
- legging rouge et jambières argentées jusqu'au genou ;
- genouillères modélisées, avec l'hexagone doré pris sur le dessin de la planche ;
- deux longs pans gris argenté derrière les hanches (alpha) ;
- tête v3, faite avec le générateur de tête anime du skill `roblox-game-studio` (`anime_face.py` + `anime_head.py`) :
  - coupe : preset `bob` au menton, raie côté écran droit, frange balayée, blond pâle `#eed79e` ;
  - texture cel cuite : lumière clé, ombres de recouvrement, mèches, pointes claires, reflets en pointe ;
  - yeux : forme `sharp`, cils féminins, iris violet `#9468c8`, paupière à 0,3, sourcils fins `stern`, bouche neutre ;
  - contrôles : 9 vues (`headcheck/`) et test magenta sans cuir chevelu visible (`headcheck_mag/`) ;
- chaussures modélisées : semelle, empeigne argent, bride noire, talon, revers doré.

Chiffres :
- triangles évalués : 97 686 au total (cheveux : 11 154), maillage le plus lourd 19 520 (une manche) ;
- 37 maillages, images intégrées au .blend, armature `Object_4` à 12 os ;
- test de pose (bras et jambes levés) réussi : épaulières, genouillères et chaussures suivent leurs os.

Limites propres à ce personnage :
- les pans et le tablier sont des pièces fixes sur le torse : une jambe levée très haut passe à travers le tablier ;
- les manches Cel Paint sont plus larges qu'un bras fin : la planche y est un peu étirée en largeur ;
- vue de dessous, le bas de la main montre le gant noir (le R6 n'a pas de doigts modélisés).

## Limites connues
- Les mains R6 pendent contre le torse : de petits bouts de doublure du manteau touchent l'intérieur des mains (limite notée dans `join-sweep-polish.md`).
- Le t-shirt monte jusqu'au menton : le R6 n'a pas de cou, et la planche n'a pas de zone de peau pour peindre un col.
- Chevalier : vu de profil, l'extrémité coupée de la ceinture dépasse un peu derrière la hanche (l'arrière est coupé pour ne pas traverser la cape).
- Les textures transparentes (cape, tassettes, pans, franges, ailerons, visage) demandent dans Studio une texture avec canal alpha sur la MeshPart.

## Commandes
```
python -I ~/.claude/skills/roblox-character-modeling/tools/pad_sheet.py <perso>/references/clothing-sheet.png
(cd swordswoman && ./make_head.sh)                             # épéiste : tête v3, après build_swordswoman.py
(cd mage && ./make_head.sh)                                    # mage : tête v3, après build_mage.py (SKIP_CHECK=1 pour sauter les 2 x 9 vues)
blender -b --factory-startup --python mage/build_mage.py        # ou knight/build_knight.py, swordswoman/build_swordswoman.py
blender -b --factory-startup --python ~/.claude/skills/roblox-character-modeling/tools/join_sweep.py -- <perso>/r6_<nom>.blend <perso>/sweep
blender -b --factory-startup --python ~/.claude/skills/roblox-character-modeling/tools/render_eevee.py -- <perso>/r6_<nom>.blend <perso>/preview/v4
blender -b --factory-startup --python ~/.claude/skills/roblox-character-modeling/tools/export.py -- <perso>/r6_<nom>.blend
```
Il faut Blender 5.x (les fichiers .blend du skill sont en 5.x).
