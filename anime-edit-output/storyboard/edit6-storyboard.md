# Edit « 6 images » v6 : zooms et shakes refaits avec le skill alight-motion-edit v4

Retour sur la v5 : « les zooms ne sont pas bons, les shakes aussi ; faut que ce soit précis quand tu croppes ».

## Mesures (motion_curves.py du skill, partie après le drop)

| Mesure | 4 références | v5 | v6 |
|---|---|---|---|
| images calmes | 11–21 % | 46 % | **13 %** |
| à-coups de position (> 2 % / image) | 45–99 images, médiane 4.4–5.5 % | 52, médiane 2.8 % | 46, médiane 4.1 % |
| durée max d'un mouvement | 21–49 images | 5 | 29 |

La v5 répétait le même petit à-coup sur chaque temps (« mécanique »), sans atterrissage ni balancement.

## Ce qui change (edit6_v3.py, `PHRASE`)

Chaque plan a sa propre phrase de caméra, aux valeurs mesurées sur les références :
- **atterrissage** (`zoom_settle`) : le plan arrive à 125–185 %, incliné de 8 à 26°, et se pose en 0,35–0,55 s ;
- **poussée** (`push`, +10 à +18 % qui reste) et/ou **balancement** (`rock`, ±9 à 13° d'un temps à l'autre) ;
- **rafale forte** (`burst`, 125–155 px, 6,5–8,5°) sur chaque coupe, puis un à-coup sur chaque temps
  avec une force irrégulière (×0,6 à ×1,25) ;
- **sortie zoomée** (+62 à +70 %, 0,45 s) dans les coupes en zoom ; transitions zoom, whip, zoom, glitch, zoom.
- Cadrages E3, E5, E6 remontés : les têtes restent entières au zoom maximal (poussée × balancement).
- Calques, détourage et animations des parties : ceux de la v5.

Rendu : `render/edit6_v6/edit6_v6.mp4`, `render/edit6_v6/edit6_images_v6.zip` (40 calques, 62 effets).

# Edit « 6 images » v5 : qualité des images 2 à 6 au niveau de l'image 1

Retour sur la v4 : « la première image est parfaite (animation), les autres beaucoup moins bien :
améliore bien la qualité, et tu n'as pas bien croppé les dernières images ».

## Diagnostic

- Les sources 2 à 6 sont petites (e3 : 350 × 452 px, e2 : 542 × 1200, e6 : 720 × 831) et la caméra les
  agrandit ×1,5 à ×3 : traits baveux, image molle, alors que l'image 1 est nette.
- E5 : les rayons de lumière dessinés par-dessus le dos se cassaient quand les bras bougeaient.
- E2 : LaMa inventait un rocher dans le ciel derrière la tête ; frange verte autour du personnage.
- E3 : trace sombre sous l'aiguille quand elle tourne ; cadrage trop serré.
- Animations des têtes plus molles que sur l'image 1.

## Ce qui est fait

- **Real-ESRGAN x4plus anime 6B** (`superres.py`, modèle ONNX) : chaque calque des images 2 à 6 est
  agrandi par IA (×2,4 pour E2, ×4 depuis l'original pour E3, ×1,5 E4, ×1,25 E5, ×1,9 E6). La découpe
  reste celle de la v4 (calculée à la résolution d'origine), seuls les pixels sont refaits en haute résolution.
- Décor et dessous des parties repeints par LaMa à pleine résolution (tuiles 512), sous l'aiguille de E3
  directement à la résolution agrandie ; ciel derrière la tête de E2 en remplissage lisse.
- E5 : calque « rayons » fixe au-dessus du personnage, rayons effacés des parties qui bougent.
- Bords nets (alpha resserré après agrandissement), plus de liseré clair autour des cheveux.
- Animations comme l'image 1 : tête qui hoche sur chaque temps + rebond, bras ±3° sur 2 temps,
  corps qui s'écrase sur chaque temps.
- Cadrage E3 élargi (tête + cadran entiers).

Rendu : `render/edit6_v5/edit6_v5.mp4`, `render/edit6_v5/edit6_images_v5.zip` (40 calques, 69 effets).

# Edit « 6 images » v4 : détourage refait proprement (roto6.py)

Retour sur la v3 : « tu animes mal, tu détoures mal, il y a des bouts… si quand tu crop il y a des
espaces vides blancs, tu les recomptes ».

## Diagnostic (vu en pleine résolution sur chaque morceau)

- La découpe par watershed coupait les parties le long de traits d'encre au hasard :
  - E1 : cheveux dans le torse, bout de veste noire dans la main droite, visage réduit à un bout ;
  - E1 : du bois du décor (vu entre le bras et le torse) collé au bras ;
  - E3 : le polygone de l'aiguille était décalé, une moitié d'aiguille restait sur le torse (aiguille « fantôme ») ;
  - E5 : le col blanc en contre-jour manquait (trous dans le corps) ; points cyan dans le décor.
- Trop de petites parties (bras, avant-bras, main…) : chaque articulation laissait voir une coupure.

## Ce qui est fait

- **Peu de parties, chacune entière**, tracée à la main (polygone) puis aimantée sur le trait d'encre :
  - E1 : bras gauche entier + journal, bras droit entier, tête (visage + cheveux), onomatopée ス ;
  - E2 : tête de profil, bras replié (pivot sur la main dans la poche), ゴゴ ;
  - E3 : tête, aiguille (avance d'un cran sur chaque temps jusqu'à « 60 »), ゴゴ ;
  - E4 : tête ; E5 : tête, deux bras ; E6 : le personnage de droite entier (balancement), bras sur le revolver, tête, ゴゴゴ.
- **Manches posées devant** le haut des bras (E1, E2) : l'articulation de l'épaule est cachée, comme un vrai rig.
- **Aucun vide sous ce qui bouge** : décor reconstruit loin du corps, LaMa pleine résolution (tuiles 512) près du corps.
- **Décor vu entre deux parties** (entre bras et torse) tracé à la main et rendu au décor.
- **Zones** : seuls les personnages respirent (plus de poutres ni de poêle qui bougent avec le corps).
- Recomposition au repos identique à l'image d'origine (écart moyen 0,3 à 2,8 sur 255, seulement le liseré d'un pixel du bord).
- Cadrage E2 recentré sur le personnage (tête entière).
- Montage, rythme, transitions et effets : identiques à la v3 (`edit6_v3.py`, drop à 6,300 s).

Rendu : `render/edit6_v4/edit6_v4.mp4` et `render/edit6_v4/edit6_images_v4.zip` (39 calques, 68 effets).

# Edit « 6 images » v3 : refait avec le skill alight-motion-edit (v2 du skill)

Retours sur la v2 :
- les animations sont bonnes ;
- « pas au bon rythme », le drop ne tombe pas « au bon truc » ;
- pourquoi une image en noir et blanc ?

## Diagnostic (mesuré)

- **Le drop de la musique était bien placé.**
  - Le `beatmap.py` du nouveau skill trouve le même drop : 43,468 s, tempo 130 BPM.
  - Dans la v2, il tombait exactement à 6,300 s, la fin de l'intro (corrélation audio 0,99).
- **Les coupes de l'intro ne tombaient pas sur les temps.**
  - L'intro a 7 changements de plan, entre 215 ms d'avance et 105 ms de retard sur les temps de la musique.
  - Les deux gros coups de basse du pont (40,24 s et 42,55 s du morceau) arrivaient au milieu d'un plan.
- **Les impacts étaient « mous ».**
  - Les shakes duraient 0,3 s, avec du flou presque en permanence.
  - Le guide de style du skill demande un à-coup violent de 5 à 6 images sur le temps, puis une image nette jusqu'au temps suivant.
  - C'est le défaut « shakes mous, laiteux » de sa section 7.

## Ce qui est fait (edit6_v3.py)

- **Intro recalée.**
  - Chaque plan de l'intro est légèrement accéléré ou ralenti (×0,59 à ×1,43) pour que chaque coupe tombe sur un temps.
  - Les coupes 4 et 7 tombent sur les deux coups de basse, avec un à-coup et un petit flash.
  - Le dernier plan (le personnage devant la porte) passe en léger ralenti avant le drop. Il finit par un zoom-through (`zoom_transition_out`).
- **Structure de `auto_plan.py` du skill.**
  - Drop : flash court, RGB, zoom blur, et l'image 1 arrive en zoom.
  - Ensuite, un plan toutes les 4 temps, avec la coupe sur le 1er temps : porte → blessé → face-à-face → cadran → pelle → fenêtre.
  - Transitions : zoom, whip gauche, glitch, whip haut, zoom.
- **Un `hit` sur chaque temps.**
  - 90 px et 6° sur les 1ers temps, 60 px et 4° sur les autres, plus un petit zoom.
  - Mesure sur la vidéo : les images entre deux temps sont environ 10 fois plus nettes que les images d'impact.
- **Couleurs.**
  - Petit flash sur chaque 1er temps ; étalonnage `punchy` sur tout l'edit.
  - **Plus de noir et blanc** : le face-à-face reste en couleur.
- **Fin.** Elle tombe sur un 1er temps (54,55 s du morceau) : flash, puis extinction TV. Plus de 1,3 s de noir.
- **Gardé de la v2.**
  - Les personnages découpés et leur animation : balancier des bras sur 2 temps (épaule → coude → main), corps qui rebondit, tête.
  - La caméra du skill (presets `hit`, `zoom_transition`, `slide`, `tv_off` évalués par `am_core`) est appliquée à l'écran, puis combinée image par image avec la chaîne des articulations. Chaque morceau reçoit ses keyframes exactes.
- **Limite.** Comme dans le projet AM, les morceaux sont rigides : l'ondulation des cheveux et de la cape de la v2 n'est plus là.

# Edit « 6 images » v2 : storyboard et timeline (version précédente)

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

## Timeline v2

Les temps de la musique sont notés `t0`, `t1`… `t16`. Une frappe (shake) tombe sur chaque temps. Sur les temps sans coupe, s'ajoute un zoom punch : 112 %, ou 116 % sur t2 et t13, avec retour en 0,3 s.

| Images | Temps (s) | Temps musique | Plan | Entrée / caméra | Animation des calques | Effets |
|---|---|---|---|---|---|---|
| 0–188 | 0–6,27 | pont | Intro fournie | telle quelle | — | 4 dernières images : flou vertical et blanc qui monte |
| 189–244 | 6,30–8,13 | t0–t3 | **1 (porte), juste après l'intro** | arrive en zoom (450 → 800 px, bascule −3° → 0), flou fouetté vertical sur t2, descente jusqu'aux mains, puis sortie en zoom-through vers la tête | bras qui balancent sur 2 temps (épaule ±9°, coude ±7°, main ±8°), corps qui s'écrase et rebondit sur chaque temps, tête qui se relève, journal, ス… qui pulse | flash blanc + glitch au drop, tilt de 6° sur t2 |
| 245–272 | 8,17–9,07 | t4–t5 | 4 (blessé) | entre en zoom depuis le zoom-through | tête qui hoche sur les temps, cheveux au vent, boule qui pulse, respiration | flash, zoom blur |
| 273–299 | 9,10–9,97 | t6–t7 | 6 (face-à-face) | glitch d'entrée, punch arrière, sortie en whip vers la droite | cape qui ondule fort, bras, main sur le revolver, personnage de droite, ゴゴゴ | trame noir et blanc, inversée 3 images sur t7 |
| 300–327 | 10,00–10,90 | t8–t9 | 3 (cadran) | arrive en glissant (whip horizontal) | **l'aiguille bat la mesure**, tête, boule, ゴゴ | flash, teinte bleue et tilt −6° sur t9 |
| 328–355 | 10,93–11,83 | t10–t11 | 2 (pelle) | **spin_in** (−100° → 0), puis pan rapide vers le bas | bras, main, tête, cheveux, corps qui rebondit, ゴゴ | flash, flou fouetté |
| 356–383 | 11,87–12,77 | t12–t13 | 5 (fenêtre) | glitch d'entrée, punch arrière, sortie en zoom-through sur la tête | les deux bras balancent, cheveux, respiration | glow doré, tilt 5° sur t13 |
| 384–411 | 12,80–13,70 | t14–t15 | 4 (gros plan) | flash, punch arrière, puis zoom-through dans l'œil (bascule −5°) | comme au plan 2 | flash, shakes |
| 412–424 | 13,73–14,13 | t16 | Sortie | flash ovale, ligne qui se rétracte, point qui s'éteint | — | — |
| 425–463 | 14,17–15,47 | — | Noir | — | — | la musique continue puis s'éteint en fondu sur 0,45 s |

## Ancienne méthode ou nouveau skill (alight-motion-edit) : ce qui a été gardé

| Point | Choix | Pourquoi |
|---|---|---|
| Animation du personnage | **ancienne** : calques découpés (ISNet + watershed), pivots et parents | Le skill anime un PNG entier (squash, sway). Les membres ne bougent que si le personnage est découpé en morceaux, ce que fait l'ancienne chaîne. Ses presets ont quand même inspiré les mouvements v2 (squash & stretch, balancier). |
| Détection du drop | **ancienne** (mesure à 43,474 s) | `beatmap.py` du skill plaçait le drop à 39,99 s, dans le pont calme, avec une grille de temps décalée. |
| Shakes | **ancienne** : bible v2 mesurée, 1 position toutes les 3 images | Mesurés sur les vidéos de référence. Le `shake` du skill bouge toutes les 2 images avec une amplitude fixe en pixels. |
| Fin | **ancienne** : sortie de la famille A + 1,3 s de noir | Mesurée sur les références. Le `tv_off` du skill est gardé dans le projet AM. |
| Trame de points, glitch, étalonnage | **anciens** | Absents du skill (la trame se règle à la main dans AM). |
| Zoom punch sur les temps sans coupe | **skill** | Donne un impact par temps en plus du shake. |
| Transitions variées | **skill** | zoom_transition in/out, whip (flou directionnel), spin_in, slide, glitch. En v1, presque tout était un punch arrière. |
| Tilt (coup de rotation avec rebond) | **skill** | Sur 3 accents. |
| Bords en miroir (Tile) | **skill** | Plus de bord étiré pendant les shakes forts et le spin. |
| Projet Alight Motion `.xml`, guide, zip | **skill** | `export_am6.py` calcule les keyframes de chaque morceau et les passe à `build_am_xml.py`. Contrôlé avec `preview_plan.py`. |

## Règles de la bible appliquées

- **Une frappe par temps.** 16 rafales :
  - amplitude de 4,8 % de la largeur vue, 5,5 % sur les changements de plan, 7 % au drop ;
  - rotation jusqu'à 1,1–1,6° ;
  - nouvelle position toutes les 3 images (1 image en mouvement floue, 2 images nettes), puis arrêt net.
- **Plans de 2 temps.** Seule l'image 1, sur le drop, dure 4 temps, pour qu'on voie bien le personnage bouger.
- **Punch d'entrée.** 25 à 46 % en 12 à 13 images (0,4 s) avec ease-out, le plus souvent arrière.
- **Accents.**
  - 6 flashs blancs, soit environ 1 par seconde.
  - 3 glitchs verticaux (drop, plan 3, plan 6).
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
- **Images 1, 2 et 6 (v2)** : le décor derrière le personnage est repeint par LaMa à basse résolution (512 px de haut). À cette échelle, LaMa prolonge les vraies planches, le cadre de porte et les poutres au lieu d'une tache lisse. C'est nécessaire, car les bras s'écartent beaucoup plus qu'en v1.
- **Image 1 (v2)** :
  - le trait noir du contour des mains, que la découpe avait laissé à la ceinture et au pantalon, est rendu aux mains ;
  - le prolongement de la ceinture et du pantalon sous les mains est raccourci ;
  - sans ces deux corrections, des taches sombres apparaissaient à côté des hanches quand les bras balancent.

## Limites

- **Aiguille diagonale de l'image 4** : elle est dessinée en transparence par-dessus les tuyaux, et un détourage propre est impossible. C'est l'aiguille verticale, opaque, qui tremble sur les temps.
- **Image 3** : l'agrandissement ×3 depuis 350 px reste plus doux que les autres plans.
- **Image 5** : la jambe gauche dans l'ombre n'est pas détourée. Elle reste dans le décor, et rien ne la fait bouger.
