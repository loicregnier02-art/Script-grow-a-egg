# Reconstruction v5 : analyse de la référence et timeline

Toutes les valeurs ci-dessous sont mesurées sur la vidéo de référence : 1080 × 1080, 60 i/s, 839 images, 14,0 s. Les numéros d'image comptent depuis 0. À 60 i/s, une image dure 16,7 ms.

## Méthode de mesure

1. **Recalage image par image** (`scripts/refmatch.py register`).
   - Chaque image de la référence est recalée sur l'image fournie correspondante : points SIFT, puis similarité estimée par RANSAC.
   - On obtient, pour chaque image, la caméra de la référence en pixels de l'image fournie :
     - centre `cx, cy` ;
     - largeur de fenêtre `win` (zoom = 1080 / win) ;
     - rotation `rot` en degrés.
   - B, C et D sont les mêmes dessins que ceux de la référence. Le recalage y est direct (15 à 240 points concordants par image).
   - A est un autre dessin du même personnage. La caméra est mesurée en recalant chaque image du plan sur l'image 496 de la référence.
   - Plan C large : le haut du corps du personnage de la référence est animé (rotation d'environ 2,5°). La caméra y est donc mesurée d'image à image sur le bas du corps et le sol. Résultat : zoom avant lent de 1,9 % en 19 images, sans rotation.
2. **Lissage** : polynôme local de degré 2 sur 9 images. Il retire le bruit de mesure (±1 px, ±0,2°) sans aplatir les zooms ni les pans.
3. **Images floues** (entrées de plan, glitchs, pan rapide) : la mesure échoue. Les clés sont posées à la main, en partant des mesures voisines et des planches image par image. Elles sont listées dans la timeline.
4. **Résultat** : `assets/ref-camera.json`, une caméra par image pour les 307 images de l'acte 2.

## Timeline (acte 2)

| Images | Temps | Plan | Ce que fait la référence | Mesuré / conçu |
|---|---|---|---|---|
| 0–471 | 0–7,85 s | Intro | Intro d'origine, reprise telle quelle avec sa musique | copie exacte |
| 472–477 | 7,87–7,95 s | A | Révélation : très près, flou directionnel vertical, gros shake | conçu (win 820 → 1132) |
| 478–507 | 7,97–8,45 s | A | Plan très large du désert de neige lavande, personnage minuscule au centre. Zoom avant lent : win 1132 → 1041 | mesuré |
| 508–521 | 8,47–8,68 s | A | Glitch : étirement vertical par colonnes. Coupe vers un cadrage plus serré (win ≈ 710) | conçu, glitch de 14 images |
| 522–540 | 8,70–9,00 s | A | Plan rapproché, zoom avant lent : win 707 → 635 | mesuré |
| 541–548 | 9,02–9,13 s | A | Zoom-through avec bascule à −6° : win 626 → 300, flou radial croissant | mesuré jusqu'à 545, puis prolongé |
| 549–563 | 9,15–9,38 s | B | Entrée très secouée et floue sur le visage au monocle | conçu (win 820 → 1022) |
| 564–628 | 9,40–10,47 s | B | Zoom avant lent : win 1022 → 915, cy 807 → 747 | mesuré |
| 629–643 | 10,48–10,72 s | C | Entrée secouée et floue, zoom arrière vers le plan large | conçu (win 770 → 927) |
| 644–662 | 10,73–11,03 s | C | Plan large, ciel couchant, bulle avec un œil en haut à droite. Zoom avant de 1,9 % | mesuré |
| 663–678 | 11,05–11,30 s | C | Glitch long, puis cadrage serré buste + bulle (win ≈ 610), rotation de +2,4° | conçu, glitch de 16 images |
| 679–706 | 11,32–11,77 s | C | Plan serré : win 602 → 581, rotation qui revient de +2,3° à 0° | mesuré |
| 707–716 | 11,78–11,93 s | D | Entrée penchée (−5°), secouée et floue, sur l'œil, le halo rouge et ドド | conçu |
| 717–741 | 11,95–12,35 s | D | Pan lent vers la gauche à zoom fixe (win 392) : cx 534 → 451 | mesuré |
| 741–753 | 12,35–12,55 s | D | Pan rapide : cx 451 → 316, flou de mouvement | interpolé (Hermite) entre les mesures 740, 748, 749, 751, 752 et 754 |
| 754–778 | 12,57–12,97 s | D | Pan lent qui ralentit : cx 316 → 253 | mesuré |
| 779–839 | 12,98–14,0 s | Outro | Flash blanc ovale, écrasement en ligne, extinction TV | inchangé depuis la v4 |

## Couleur et décor par plan

| Plan | Référence | v5 |
|---|---|---|
| A | Désert de neige lavande, très désaturé, reflets roses en haut, filigrane INASTRATTO en bas. Le personnage est un autre dessin. | Décor : images 496 (large) et 535 (rapprochée) de la référence. Leur personnage est retiré (ISNet, puis LaMa), le filigrane est gardé à sa place. Notre personnage (image 1, 14 calques) est posé à la même place et à la même taille. Sa palette est rapprochée de celle du personnage de la référence (Lab, 85 %). |
| B | Même dessin, plus sombre et plus violet. | Polynôme RVB ajusté sur 22 images : écart médian 12 / 255. |
| C | Même personnage. Ciel couchant photographique rose et violet, bulle avec un œil, sol de sable plus large. Pas de stand dinosaure. | Ciel, sol et bulle repris de la référence, sur une toile élargie de 170 px à gauche, 180 px à droite et 70 / 90 px en haut / bas autour de l'image 3. Plan large : médiane de 19 images. Plan serré : image 692, car la bulle bouge à part du personnage dans la référence. Personnage : polynôme RVB (écart médian 15 / 255). |
| D | Même dessin. Halo rouge sur la joue près de l'œil droit. ドド plus à gauche que sur le dessin. | Halo rouge extrait de la référence (écart référence − rendu, médiane sur 12 images, ramené sur le dessin), qui s'éteint de l'image 741 à 747. ドド décalé de 87 px vers la gauche. Le dessous est repeint par LaMa. Polynôme RVB (écart médian 12 / 255). |

## Écarts connus avec la référence

- **Plan A :** ce n'est pas le même dessin. Le personnage de l'image 1 est vu de plus près et coupé par les bords de l'image. Ces bords sont fondus sur 70 px pour éviter une coupe nette.
- **Plan C, le stand :** le stand (dinosaure translucide) de l'image 3 est gardé, alors qu'il est absent de la référence. Il fait partie du dessin fourni. L'enlever demanderait de redessiner le pantalon qu'il recouvre.
- **Glitchs, shakes et flous des entrées de plan :** ils sont reproduits par des fonctions (positions pseudo-aléatoires amorties, étirement par colonnes), pas copiés image par image. Le flou empêche d'en mesurer la trajectoire exacte.
- **ドド du plan D :** dans la référence, il a un contour lumineux blanc et turquoise, qui n'est pas reproduit.

## Contrôle qualité (mesuré, `scripts/qc_compare.py`)

Chaque image de l'acte 2 du rendu est comparée à la même image de la référence :
- **décalage de cadrage** : corrélation de phase sur les contours, en px de sortie 1080, médiane sur les images nettes ;
- **écart de couleur** : moyenne Lab de l'image entière ; ΔL est exprimé en % de luminance.

| Plan | v4 : décalage | v5 : décalage | v4 : ΔL / Δa / Δb | v5 : ΔL / Δa / Δb |
|---|---|---|---|---|
| A | non mesurable (cadrage différent) | 0,8 px | −2,1 % / 0,6 / 6,3 | −0,8 % / −0,1 / 0,7 |
| B | 45,5 px | 8,9 px | 14,3 % / 0,6 / 14,5 | 0,0 % / 0,6 / 0,2 |
| C | 100,9 px | 1,7 px | 9,5 % / −16,9 / −11,9 | −0,1 % / −0,3 / 0,1 |
| D | 78,0 px | 4,9 px | 5,3 % / 0,8 / 12,3 | 0,3 % / −1,1 / −1,5 |
| Outro | 7,4 px | 7,4 px | identique | identique |

- **Plans B et D :** le décalage résiduel (5 à 10 px) vient de l'animation des parties du visage (tête, cheveux, iris), absente de la référence. Le décalage tourne lentement autour de zéro, sans dérive de la caméra.
- **Plan A :** le décor est celui de la référence, donc ses contours s'alignent à moins d'un pixel. Le personnage est un autre dessin et n'entre pas dans cette mesure.
- **Fichier vérifié avec ffprobe :**
  - vidéo HEVC Main (hvc1), 1080 × 1080, 60 i/s, 840 images, 14,0 s, BT.709 plage TV ;
  - audio AAC HE-v2 copié de la référence.
