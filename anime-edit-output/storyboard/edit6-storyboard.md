# Edit « 6 images » : storyboard et timeline

- **Format** : 1080 × 1080, 30 i/s, HEVC (hvc1, BT.709), environ 15,5 s.
- **Intro et musique** : celles fournies par l'utilisateur.
- **Style** : famille A de la bible v2 (`style/style-reference.md`).

## Choix du moment de la musique (mesuré)

La musique (`musique.mov`) dure 75,7 s. Mesures sur la piste :
- énergie par bande de fréquence ;
- attaques de grosse caisse ;
- tempo par autocorrélation.

Résultats :
- **Tempo : 129,2 BPM**, soit un temps de 0,4644 s (13,93 images à 30 i/s). La grille tombe sur les attaques mesurées à ±10 ms.
- **Pont calme de 37,2 à 43,4 s** : la basse disparaît, il ne reste que des aigus.
- **Drop à 43,474 s** : retour de la basse et attaque la plus forte du morceau.

Le pont dure environ 6,3 s, soit **exactement la longueur de l'intro** (189 images). La musique démarre donc à **37,174 s** :
- l'intro passe sur le pont ;
- le drop tombe sur la première image de l'edit, à 6,300 s.

C'est la structure de la famille A : accroche calme, puis drop sur une attaque forte.

Les deux autres drops possibles :
- 6,5 s : début du morceau, sans montée ;
- 60 s : coupure plus courte que l'intro.

## Timeline

Les temps de la musique sont notés `t0`, `t1`… `t16`. Une frappe tombe sur chaque temps.

| Images | Temps (s) | Temps musique | Plan | Cadrage et caméra | Animation des calques | Effets |
|---|---|---|---|---|---|---|
| 0–188 | 0–6,27 | pont | Intro fournie | telle quelle | — | 4 dernières images : flou vertical et blanc qui monte |
| 189–216 | 6,30–7,20 | t0–t1 | 4 (blessé, gros plan) | punch arrière de 46 % en 13 images (ease-out) avec redressement de −2,5°, puis dérive | tête, cheveux au vent, boule qui pulse, aiguille du cadran qui tremble | flash blanc 2 images, shake 7 %, puis shake 4,5 % |
| 217–258 | 7,23–8,60 | t2–t4 | 1 (devant la porte) | flou fouetté vertical, punch arrière de 36 % sur la tête, puis descente lente vers les mains | les deux bras se balancent (épaule → coude → main), la tête se relève, le journal suit la main, ス… pulse | 3 shakes, flash léger sur t4, voile chaud |
| 259–286 | 8,63–9,53 | t5–t6 | 6 (face-à-face) | glitch vertical d'entrée de 9 images, punch arrière de 37 % | bras et main sur le revolver, cape qui ondule, ゴゴゴ qui pulse | trame de points noir et blanc, inversée sur t6 |
| 287–313 | 9,57–10,43 | t7–t8 | 3 (cadran) | punch avant de 25 % sur le cadran, rotation 2° → 0 | **l'aiguille bat la mesure** (−34°, puis retour sur chaque temps), tête, boule, ゴゴ | flash 2 images, teinte unie bleue sur t8 |
| 314–341 | 10,47–11,37 | t9–t10 | 2 (pelle, cavaliers) | punch arrière de 36 % sur le visage, puis pan rapide vers le bas jusqu'aux mains et ゴゴ | bras replié, main sur la ceinture, tête, ゴゴ qui pulsent | flash, flou de mouvement du pan |
| 342–369 | 11,40–12,30 | t11–t12 | 5 (fenêtre, de dos) | glitch vertical d'entrée, punch arrière de 33 % | les deux bras se balancent, cheveux | rais de lumière renforcés (glow), voile doré |
| 370–411 | 12,33–13,70 | t13–t15 | 4 (gros plan) | flash, TGP sur les yeux, punch arrière, dérive, puis zoom-through sur l'œil (ease-in, bascule −4°) | comme au drop | flash 2 images, shakes |
| 412–424 | 13,73–14,13 | t16 | Sortie | flash ovale, ligne qui se rétracte, point qui s'éteint | — | — |
| 425–463 | 14,17–15,47 | — | Noir | — | — | la musique continue puis s'éteint en fondu sur 0,45 s |

## Règles de la bible appliquées

- **Une frappe par temps.** 16 rafales :
  - amplitude de 4,5 % de la largeur vue, 5,5 % sur les changements de plan, 7 % au drop ;
  - rotation jusqu'à 1,1–1,6° ;
  - nouvelle position toutes les 3 images (1 image en mouvement floue, 2 images nettes), puis arrêt net.
- **Plans de 2 temps.** Deux plans de 3 temps « encaissent » plusieurs frappes : l'image 1 et le final.
- **Punch d'entrée.** 25 à 46 % en 12 à 13 images (0,4 s) avec ease-out, le plus souvent arrière.
- **Accents.**
  - 6 flashs blancs, soit environ 1 par seconde.
  - 2 glitchs verticaux.
  - 2 changements de traitement : la trame noir et blanc et la teinte bleue.
- **Couleur.**
  - Une dominante par plan : rose, ambre, noir et blanc, violet, vert, or.
  - Contraste en S, glow sur les hautes lumières, vignettage et grain léger.
- **Sortie.** Celle de la famille A : flash ovale, ligne qui se rétracte, puis 1,3 s de noir.

## Calques (assets/layers/edit6, non versionnés)

| Image | Parties détourées (PNG transparents) | Animées |
|---|---|---|
| 1 porte | jambes, torse, peau du torse, ceinture, bras ×2, avant-bras ×2, mains ×2, journal, visage, cheveux, ス… | bras, avant-bras, mains, journal, tête, cheveux, ス…, respiration |
| 2 pelle | jambes, torse, peau, ceinture, bras, avant-bras, main dans la poche, main sur la ceinture, visage, cheveux, ゴゴ ×2 | bras, main, tête, cheveux, ゴゴ, respiration |
| 3 cadran | corps, boule, visage, cheveux, aiguille, ゴゴ | aiguille, tête, cheveux, boule, ゴゴ |
| 4 blessé | corps, boule, visage, cheveux, aiguille verticale | tête, cheveux, boule, aiguille, respiration |
| 5 fenêtre | jambes, torse, ceinture et holster, bras ×2, cheveux | bras, cheveux, respiration |
| 6 face-à-face | personnage de droite, cape, jambes, torse, ceinture, bras ×2, main, cheveux, ゴゴゴ | bras, main, cape, personnage de droite, ゴゴゴ |

Chaque dossier contient aussi :
- `01_fond.png` : le fond reconstruit (LaMa) ;
- `00_masque_parties.png` : le contrôle de la découpe ;
- `00_apercu_recompose.png` : l'image recomposée à partir des calques.

L'écart moyen entre l'image recomposée et l'original est de 0,8 à 2,3 niveaux sur 255.

Retouches des sources :
- **Image 3** (350 × 452 px) : agrandie ×3 avant la découpe.
- **Image 5** : les deux cartouches de texte vides (rectangles blancs) sont repeints par LaMa, à pleine résolution.
- **Image 4** : son filigrane est conservé.

## Limites

- **Aiguille diagonale de l'image 4** : elle est dessinée en transparence par-dessus les tuyaux, et un détourage propre est impossible. C'est l'aiguille verticale, opaque, qui tremble sur les temps.
- **Image 3** : l'agrandissement ×3 depuis 350 px reste plus doux que les autres plans.
- **Image 5** : la jambe gauche dans l'ombre n'est pas détourée. Elle reste dans le décor, et rien ne la fait bouger.
