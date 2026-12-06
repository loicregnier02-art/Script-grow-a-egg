# Edit 7 « Kira / Killer Queen » — storyboard

Fait avec le skill `alight-motion-edit` v5. Le contrôle qualité `review_edit.py` du skill a été lancé
après chaque rendu, jusqu'à ce qu'il ne reste aucun problème bloquant.

## Sources (non versionnées : `assets/source/edit7/`)

| fichier | contenu | usage |
|---|---|---|
| `musique.mov` | même son que l'edit 6 (130 BPM, drop à 43,47 s) | musique de 37,93 s à 60,09 s |
| `v_csm.mp4` | Chainsaw Man (Reze), 3 min 13, 640 × 266 | intro |
| `v_mha.mp4` | Boku no Hero (Bakugo), twixtor, 640 × 360 | intro + fin |
| `v_kira.mov` | Kira twixtor, 640 × 360 ; la 2ᵉ moitié (après « MAIN CC ») est la version étalonnée | milieu |
| `img1.jpg` | Kira qui marche, Killer Queen derrière, explosions (675 × 1200) | image animée 1 |
| `img2.jpg` | Killer Queen + Kira, fond rose (1200 × 1200) | image animée 2 |

## Structure (comptée en temps de musique, 1 temps = 0,46 s)

| temps de l'edit | temps | contenu | caméra |
|---|---|---|---|
| 0,00 – 5,54 | 12 | intro : 11 extraits, Chainsaw Man et Boku no Hero en alternance (Reze au café, Bakugo poing levé dans la ville, Reze sourire rouge, Bakugo qui crie, Reze et Denji à la fête, œil de Bakugo, œil vert de Reze, le vilain aux bulles, Reze en bleu, Reze en rouge, Bakugo dans le feu), une coupe par temps | fondu depuis le noir, atterrissages, push, whips ; petit à-coup sur chaque coupe ; les 2 coups de basse du pont (2,31 s et 4,62 s) = coupe + flash ; zoom dans le drop |
| 5,54 – 9,23 | 8 | **image 1 animée** (sur le drop) | flash + atterrissage long (180 %, -20°), un shake sur chaque temps ; au 5ᵉ temps la caméra descend sur les jambes ; sortie en zoom |
| 9,23 – 14,77 | 12 | 7 extraits Kira (version CC) : aura, Kira + Killer Queen, œil, sourire, coup de poing, Killer Queen rouge, Bites the Dust | coupes sèches, whip, spin, zoom en paliers, balancement ; shake sur chaque temps ; sortie glitch |
| 14,77 – 18,46 | 8 | **image 2 animée** | atterrissage long, zoom en paliers sur les 4 derniers temps, shake sur chaque temps ; sortie en zoom |
| 18,46 – 22,16 | 8 | fin Boku no Hero : explosion-poing, visage illuminé, explosion, Bakugo dans le feu | 4 temps secoués puis 4 temps calmes (la musique respire) : zoom lent ; flash + extinction TV sur le dernier temps |

## Animation des images (calques détourés, `scripts/roto7.py`)

**Image 1** : le matte IA prenait les flammes pour Kira (même couleur). La silhouette est donc
tracée à la main puis aimantée sur l'encre. Le décor (flammes) est repeint par LaMa.

| calque | mouvement |
|---|---|
| tête de Killer Queen (le stand, derrière) | se penche et flotte lentement, à-coup menaçant sur les 1ers temps |
| tête de Kira | balancement sur 2 temps + hochement sur chaque temps |
| bras droit tendu | balancier de marche + à-coup sur les 1ers temps (épaule fixe devant) |
| avant-bras gauche + main | balancier de marche en opposition (coude fixe devant) |
| jambe avant / jambe arrière | pas de marche en opposition, autour des hanches (bande de veste fixe devant) |
| corps | petit rebond de marche sur chaque temps |
| onomatopées オ, ハ゛, ア | pulsent sur les temps |
| ambiance | lueur orange qui vacille + 2 couches de braises qui montent (parallaxe) |

**Image 2** : tête de Killer Queen (penche, fixe Kira), ses deux mains gantées (les doigts
se resserrent sur les temps), tête de Kira (hoche) ; ambiance = lueur rose + bulles qui montent.

## Contrôle qualité (`review_edit.py`, profil des 4 références)

| mesure | edit 7 | références |
|---|---|---|
| images calmes | 29 % | 22 – 40 % |
| images floues (impacts) | 33 % | 26 – 33 % |
| force d'un à-coup | 4,6 % | 4,25 – 5,4 % |
| à-coups par seconde | 4,3 | 3,3 – 6,0 |
| temps secoués après le drop | 100 % (en phrases, rien de haché) | 71 – 100 % |
| saturation | 93 | 72 – 97 |
| rotation par à-coup | 2,2° | 1,5 – 1,6° (un peu fort) |
| netteté | 6,9 | 5,5 – 9,6 |
| coupes sur un temps | 23 / 23 | — |

## Qualité d'image

- Extraits : recadrés en carré sur le visage ou l'action, puis agrandis par Real-ESRGAN anime
  jusqu'en 1080 (les sources ne font que 266 ou 360 px de haut). Script : `scripts/clips7.py`.
- Images : calques agrandis par Real-ESRGAN (image 1 ×2,4, image 2 ×1,5).
- Étalonnage : celui du profil des références. La saturation est baissée, car les sources (rouge,
  orange, rose) sont très saturées.

## Limites

- Les zones repeintes sous les parties qui bougent sont inventées par l'IA. Elles ne se voient
  qu'au bord des mouvements.
- Les jambes et les bras tournent autour de l'articulation. L'effet Bend (plier) du skill n'est
  pas utilisé, car sa syntaxe XML n'est pas encore connue.
- La rotation par à-coup reste un peu au-dessus des références : une partie vient du mouvement
  déjà présent dans les extraits twixtor.
- L'image 1 est haute (9:16) dans un cadre carré. Les têtes sont tout en haut du dessin, donc
  elles restent près du bord du cadre.

## v2 : mouvements non linéaires, transitions de la référence, 4K

Demande : « quand tu as baissé le truc sur l'animation c'est trop linéaire », « met qualité 4K »,
« pour les transitions fait des transitions de ce style » (vidéo de référence, non versionnée :
`assets/source/edit7/ref_transitions.mp4`).

### Descente de caméra sur l'image 1
Avant : la caméra restait fixe, sautait vers les jambes en 1 image, puis dérivait en ligne droite.
Maintenant (`FRAMES` / `FOCUS` dans `scripts/edit7.py`) :
1. push lent avec easing doux (ease in-out) ;
2. petite montée d'élan juste avant (anticipation) ;
3. plongée vers les jambes en 0,4 s : départ lent, très rapide au milieu, arrivée amortie
   (courbe de Bézier 0,66 / 0 / 0,2 / 1), avec flou de mouvement ;
4. elle dépasse un peu puis revient doucement (ease out), puis dérive en ease in-out.
Le point autour duquel la caméra zoome glisse avec la même courbe (plus de saut). Le shake du
temps de la plongée est réduit pour que le mouvement se lise.

### Transitions copiées de la référence (analysées image par image)
| transition | ce qu'on voit | où |
|---|---|---|
| **carte** | le plan suivant arrive en petite carte 16:9 qui surgit du bas avec du flou, ralentit, flotte en grandissant, puis accélère jusqu'à remplir l'écran | intro (Reze et Denji, Reze en bleu), Kira + Killer Queen, Killer Queen rouge, fin (Bakugo dans le feu) |
| **rideau vertical flou** | l'image monte, la suivante arrive du bas avec un gros flou vertical | Bakugo qui crie, explosion de la fin |
| **zoom flou + blocs pixel** | zoom flou sur la coupe, petits carrés glitch pendant 2-3 images | sourire rouge, œil vert, sourire de Kira, visage illuminé |
| **petites cartes** | des vignettes d'autres plans sautent dans les coins sur les temps | les 4 temps calmes de la fin |

Les anciens effets (whip, spin, zoom-through, glitch, atterrissages) restent sur les autres coupes.

### 4K
- Rendu final en 2160 × 2160.
- Extraits : Real-ESRGAN anime sur la source native (360 px → 1440), puis agrandissement doux
  jusqu'à 2160 et netteté légère (`clips7.py --uhd`).
- Calques des images refaits plus grands : image 1 × 3,4, image 2 × 2 (`roto7.py --uhd`).
- Le projet Alight Motion reste en 1080 (mêmes positions) mais tous les médias sont en 4K : à
  l'export, choisir la résolution 4K (2160p).

## v3 : refait avec le skill alight-motion-edit v6 (`scripts/edit7v3.py`)

Retour sur la v2 : transitions « pas ouf » (cartes, blocs et rideaux faits à la main avec des rectangles),
parties découpées qu'on faisait tourner, trop de flou. La v3 n'utilise plus que les outils du skill v6.

### Transitions (une par coupe, 23 coupes)

| type | plans | comment |
|---|---|---|
| **inset** (la transition de la vidéo de référence) | i02, k01, k06, f01 | 0,4 s avant la coupe le plan suivant apparaît en petit cadre (26 %) en bas au centre, grandit vite puis ralentit (~52 %) pendant que le plan actuel continue derrière, puis remplit l'écran en 3 images (Ease In expo + flou de mouvement). Calque créé par `core.make_inset`, même cadrage que le plan (`frame_with`). Le cadre lit un fichier qui commence 0,47 s plus tôt (`<clip>_pre.mp4`) : il montre la vraie suite du plan, sans avoir à couper le clip dans AM |
| **strip** | i07, f02 | le plan s'ouvre depuis une fine bande verticale (échelle X 0,04 → 1 en 0,2 s), le plan d'avant reste visible sur les côtés |
| zoom-through | i05, k05, f04, drop | le plan sortant accélère en zoom, l'entrant atterrit (zoom_settle, 60–85 % du plan) |
| whip | i04, k03, i13 | glissé + flou directionnel |
| glitch | i08, k04, K2 | Random Displace + RGB sur la coupe |
| spin | i09 | |
| coupe sèche | i03, i06, i10, k02, k07, f03 | ~1/3 des coupes, comme les refs |

### Images 1 et 2 : décor repeint + parties qui se plient
- Découpe `cutout.py --mask` (contours tracés à la main repris de la v2, SAM corrigé pour les images non carrées),
  enchaînée de la partie la plus en avant à la plus en arrière : le dernier `_fond.png` a toutes les parties
  repeintes (LaMa).
- Image 1 : tête de Kira, bras droit, avant-bras gauche, jambe avant, jambe arrière, tête de Killer Queen.
  Image 2 : main droite et main gauche de Killer Queen, tête de Kira, tête de Killer Queen.
- Chaque partie est posée EXACTEMENT sur sa place, même pivot (le visage) et mêmes mouvements que le décor
  (`lint_plan` : 0 erreur). Elle se **plie** avec l'effet Bend (côté fixe = l'articulation), sur des temps
  irréguliers ; les deux jambes de l'image 1 plient en alternance (la marche). Aucune rotation de partie.
- Image 1 : drop = flash 1.0 + RGB + zoom blur + atterrissage 162 % sur 1,3 s, petite montée d'élan puis
  plongée vers les jambes en Ease « velocity » (lent - très rapide - lent), zoom en paliers sur les temps.
- Image 2 : zoom en paliers sur Kira (mesure secouée), puis traversée lente de Killer Queen vers Kira en se
  balançant (mesure calme). Braises / bulles et lueur en Écran par-dessus.

### Shakes et flashs (valeurs du skill, dans `plan["camera"]`)
- Mesures `..####.####.` (`#` secouée) : burst 85–110 px × 1,3 sur les coupes, hit sur chaque temps (forts
  75–95 px, faibles 55–70 px, × 1,3 après `review_edit`), petit hit sur la moitié des coupes calmes.
- Flash 0,35 seulement sur les coupes des mesures secouées ; flash 1,2 + extinction TV à la fin.

### Contrôle qualité
`review_edit.py` (profil des 4 références) et `motion_curves.py` sur la preview pleine définition, jusqu'à ne
plus avoir de problème bloquant. Résultats dans `render/edit7v3/review.md` :
- calme 32 % (réf 22–40), flou 29 % (26–33), force des à-coups 4,58 (4,25–5,41), 3,7 à-coups/s, zooms 3,29,
  94 % des temps secoués après le drop, 23/23 coupes sur un temps, couleurs dans la plage des refs ;
- reste « rotation par à-coup » 2,08 (réf 1,5–1,6) : elle vient surtout du contenu des extraits (les
  rotations des shakes ont été baissées de 40 % sans que la mesure bouge beaucoup) ;
- « texte incrusté » signalé sur un plan de Bakugo : faux positif vérifié à l'œil (mèches de cheveux et
  hachures prises pour une ligne de texte ; le plan signalé change d'un rendu à l'autre).

Corrections apportées au skill pendant cette v3 :
- `cutout.py` : SAM recevait une image non carrée déformée (masques décalés) → l'image est complétée en carré ;
  nouvelles options `--add` / `--remove` (points pour guider SAM) et `--mask` (contour fourni) ;
- `am_core.lint_plan` : une partie devait être à moins de 400 px du centre de son fond, ce qui refusait les
  jambes d'une image 9:16 → la partie doit être posée SUR son fond (dans son rectangle) ;
- `build_am_xml.py` : le guide plantait sur un easing en courbe (liste de 4 nombres) → affiché « courbe … ».

## v4 : découpes précises + parties qui se plient (Bend) (`scripts/edit7_parts_v4.py`)

Retour : « quand tu crop quelque chose tu crop que le truc ». En v3 les parties emportaient des morceaux du
décor et des autres personnages (SAM sur l'image entière, puis LaMa). En v4 chaque partie est refaite :

- **Contour tracé à la main** sur une grille de coordonnées de l'image d'origine (2295×4080 et 2400×2400) :
  c'est la limite dure, rien ne peut en sortir (`scripts/partcut.py --clip`).
- **GrabCut dans une bande** le long du contour : il ne peut que resserrer vers le vrai trait noir.
- **Nettoyage des couleurs du fond collées au bord** : échantillons du décor (`--bgcol`, écart Lab), rose /
  orange retiré du bord des parties lavande (`--warm`), rose et blanc retirés des gants sombres de Killer Queen
  (`--redge`, `--rblob`), traits fins qui dépassent (`--open`), col vert de Kira retiré au-dessus de la main.
- Quand GrabCut cassait la partie (jambe claire, visage très encré, main), contour seul (`--no-grab`) ;
  l'avant-bras gauche est fait en 3 morceaux (manche, poignet, main) réunis.
- Les masques sont **exclusifs** : un pixel appartient à la partie la plus en avant, jamais à deux calques.
- **Fond repeint en 2 passes** (LaMa) : toutes les parties d'un coup (le contexte n'est que du décor), puis
  chaque partie seule à meilleure résolution. Trou agrandi de 7 px pour effacer le trait noir : quand une
  partie se plie, on voit du décor, pas un double contour.
- Planches de contrôle : `assets/layers/edit7_v3/v4k1/planche.png` et `v4k2/planche.png`
  (fond repeint | parties seules | recomposition identique à l'image d'origine) et un `_check.png` par partie.

Animation : chaque partie se **plie avec l'effet Bend** d'Alight Motion (Premium), côté fixe = l'articulation.

| image | partie | côté fixe | pli max |
|---|---|---|---|
| 1 | tête de Killer Queen | bas | 13° |
| 1 | jambe arrière / jambe avant | haut (hanche) | 15°, en alternance (la marche) |
| 1 | avant-bras gauche | haut (coude) | 22° |
| 1 | bras droit | gauche (épaule) | 22° |
| 1 | tête de Kira | bas (cou) | 12° |
| 2 | tête de Killer Queen | bas | 12° |
| 2 | tête de Kira | bas (cou) | 10° |
| 2 | main gauche / main droite de KQ | poignet | 16° / 18° |

Plis de 0,22 s sur des temps irréguliers, retour en 0,32 s ; les parties ne tournent jamais (elles restent
collées au décor). Le reste du montage (transitions, shakes, flashs) est celui de la v3.
`review_edit` : mêmes mesures que la v3 (mêmes remarques, vérifiées : faux positif « texte » sur les hachures
de Bakugo, rotation venant du contenu des extraits).

## v5 : persos entiers qui se balancent (Bend) + zoom « velocity » (`scripts/edit7_parts_v5.py`)

Retour sur la v4 : « on voit le dessin derrière », zoom pas fluide / linéaire, Bend pas visible, les mains
peuvent rester avec les bras. 4 nouvelles références analysées image par image : sur les images fixes, le
perso est détouré **en entier** et se plie d'un bloc (Bend) devant le décor, la caméra zoome en courbe
lent - rapide - lent. La v5 fait pareil :

- **Calques = persos entiers** (masques v4 réunis + torse / veste découpés au contour tracé) :
  - image 1 : Kira entier (tête, torse, manteau, deux bras AVEC les mains, deux jambes) ; tête de Killer Queen ;
  - image 2 : Killer Queen (tête + main gauche) ; Kira (tête + veste + col) ; bras droit de KQ (main + poignet).
- **Plus de dessin derrière** : ce qu'un calque de devant cache est repeint DANS le calque de derrière (la
  veste de Kira sous la main de KQ) ; le décor est repeint sous tous les persos (trou agrandi de 15 px pour
  effacer tout le trait noir), d'abord globalement puis par fenêtres de 1024 px le long du bord (net là où
  le balancement le découvre).
- **Bend visible** : chaque perso se balance en continu, un aller tous les 2 temps, courbe In-Out, ±8 à 14°
  (Kira image 1 : plié à partir de 42 % de sa hauteur, les jambes restent plantées ; bras de KQ : depuis le
  poignet). Les calques sont décalés d'un temps (KQ et Kira ne se plient pas ensemble).
- **Zoom fluide** : plus de zoom en paliers. Image 1 : zoom sur le visage (100 → 124 %) en Ease In-Out fort
  (expo) au temps 3, plongée vers les jambes en dézoomant au temps 5, puis la caméra se pose (Sinus).
  Image 2 : zoom velocity sur Kira (100 → 120 %), traversée douce de KQ vers Kira, dernier zoom velocity
  (→ 132 %).
