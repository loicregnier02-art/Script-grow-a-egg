# Bible de style — référence v1

Source analysée : `snaptik_7711156489938947361_hd.mp4` (edit anime/manga de 14 s, analysé le 2026-12-03).
Légende de confiance : **Observé** = visible ou mesuré · **Estimé** = déduit des images, approximatif · **Inconnu** = non déterminable ici.

---

## 1. Résumé du style

- L'edit est construit en **deux actes séparés par un fondu au noir**. L'acte 1 (0–7,85 s) est lent et atmosphérique, avec une question en sous-titre. L'acte 2 (7,85–12,95 s) part sur le *drop* musical et devient très rythmé.
- L'acte 1 compte **3 plans longs** de 2 à 3,5 s : un gros plan menaçant, un plan large, puis un détail. Ils sont liés par un **flou bokeh qui monte vers le blanc**.
- L'acte 2 cale **un événement visuel sur chaque temps fort**, toutes les ~0,65 s (≈ 92 BPM). Ces événements sont des cuts, des shakes avec flou de mouvement, des *glitch flashes* à stries verticales et un *zoom-through*.
- Les plans de l'acte 2 durent **1 à 1,3 s** et alternent plans larges et très gros plans de visages.
- La finition est **contrastée et nette** (aspect « HD/sharpen »), avec du **bloom** sur les hautes lumières. Chaque plan a sa propre dominante de couleur : violet/vert acide, cyan, lavande, rose corail, puis orange/teal.
- La fin utilise un effet d'**extinction de télé cathodique** : flash ovale blanc, puis ligne horizontale, puis point, puis noir.
- Le texte est rare : une seule question en **police serif blanche**, centrée, présente sur tout l'acte 1, qui disparaît avec le fondu.

## 2. Fiche technique du média (Observé, ffprobe)

| Propriété | Valeur |
|---|---|
| Durée | 14,00 s (vidéo 13,98 s) |
| Résolution / ratio | 1080 × 1080, **1:1 (carré)** |
| Fréquence d'images | **60 fps** constant (839 images) |
| Codec vidéo | HEVC (H.265), yuv420p |
| Audio | AAC, 44,1 kHz, stéréo |
| Débit global | ≈ 1,5 Mb/s |

> Le ratio source est **carré**. `/anime-edit` sort par défaut en 9:16, ce qui est un choix de sortie et pas une propriété de la référence.

## 3. Timeline plan par plan

| # | Début | Fin | Durée | Cadrage / contenu | Mouvement | Effets | Transition d'entrée | Audio | Confiance |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0,00 | 3,53 | 3,53 s | **Gros plan** visage d'un antagoniste menaçant (chapeau, dents, œil lumineux) | Quasi statique. Le mouvement vient surtout de l'animation source (la main quitte le visage entre 0 et 0,4 s). Micro-dérive possible | Netteté qui monte de 0 à 0,5 s (léger *defocus* d'ouverture). Sous-titre serif | Début de la vidéo | Intro calme, ≈ −30 dB. Accent à 0,28 s | Observé (cadrage), Estimé (mouvement) |
| 2 | 3,53 | 5,90 | 2,37 s | **Plan large** dans la neige : profil au premier plan à gauche, silhouette au centre, personnage au chapeau à droite | Animation source (tête qui tourne, explosion de neige à ≈ 4,9 s). Pas de mouvement caméra net mesuré | De 5,07 à 5,90 s, **flou bokeh progressif + montée de lumière** (luminance 125 → 162, netteté divisée par 2) | **Cut sec** | Montée progressive. Accent fort à ≈ 5,2 s | Observé |
| 3 | 5,90 | 7,85 | 1,95 s | **Détail / insert** : objets-clés en plan serré, teal + rose | **Glissement d'entrée vertical** (≈ 5 % du cadre) qui se stabilise en ~15 images (ease-out), avec légère rotation | Vignettage, contraste élevé. **Fondu au noir** de 7,18 à 7,85 s (~40 images), le texte disparaît avec | **Cut** au sommet du blanc de la transition précédente | Riser vers le drop, accent à 7,62 s | Observé (fondu, entrée), Estimé (rotation) |
| 4 | 7,87 | ≈ 9,15 | ≈ 1,3 s | **Plan large** paysage montagneux, personnage accroupi au centre | **Push-in rapide** depuis le noir avec flou radial (7,83–8,08 s). **Zoom punch** à 8,50 s. Push-in lent de 8,6 à 9,0 s | **Shake** à l'entrée. **Glitch flash** blanc à stries verticales à 8,50–8,58 s. Petits *lens flares* | Fondu au noir → **reveal flou + shake** | **DROP à ≈ 7,88 s**. Temps fort à 8,53 s | Observé (événements), Estimé (amplitudes) |
| 5 | ≈ 9,40 | 10,48 | ≈ 1,1 s | **Très gros plan** visage (chapeau, monocle, sourire) | Tenue, micro push-in | Bloom léger | **Zoom-through** de 9,0 à 9,4 s : poussée accélérée sur le sujet avec fort flou de mouvement, cut pendant le flou, retour au net à 9,4 s | Temps fort ≈ 9,18 s | Observé |
| 6 | 10,48 | 11,78 | 1,30 s | **Plan moyen-large** : personnage agenouillé sous un ciel rose, bulle de manga | Entrée **shake + flou horizontal** (10,48–10,72 s) | **Glitch flash** à stries verticales à 11,10–11,20 s | **Cut + shake** | Temps forts à 10,49 et 11,14 s | Observé |
| 7 | 11,78 | ≈ 12,40 | ≈ 0,6 s | **Très gros plan** yeux/joue avec onomatopée katakana « ドド » (appartient à l'image source) | Entrée shake (11,78–11,97 s), puis push lent | Flou de mouvement à l'entrée | **Cut + shake** | Temps fort à 11,79 s | Observé |
| 8 | ≈ 12,40 | 12,95 | ≈ 0,55 s | **Très gros plan** même personnage, cheveux au vent | Lent, quasi tenu | — | **Transition floue / fondu enchaîné court** (≈ 12,3–12,5 s, netteté en baisse) | Temps fort à 12,45 s | Estimé (type de transition) |
| 9 | 12,95 | 14,00 | 1,05 s | **Outro** | Effet **extinction TV** : ovale blanc (12,95) → ligne horizontale (13,08) → point (≈ 13,3) → noir (13,4–14,0) | Flash blanc vignetté | Coupe sur le flash | Dernier temps fort à 13,10 s, puis la musique s'éteint | Observé |

**Plans comptés : 8, plus l'outro.** La durée moyenne d'un plan est de ≈ 1,6 s : ≈ 2,6 s dans l'acte 1 et ≈ 1,0 s dans l'acte 2.

## 4. Shakes et impacts

Les amplitudes viennent d'une corrélation de phase sur des images de 160 px. Les images floues faussent cette mesure : prendre les valeurs comme des **ordres de grandeur**.

| # | Timecode | Durée | Axe | Amplitude relative | Intensité | Décroissance | Déclencheur | Confiance |
|---|---|---|---|---|---|---|---|---|
| S1 | 7,87–8,10 s | ≈ 14 images (0,23 s) | X + Y combinés | pics ≈ 5–9 % du cadre, puis < 2 % | Forte | Rapide, stable vers 8,1 s | Drop musical (7,88 s), associé au reveal flou | Estimé |
| G1 | 8,50–8,58 s | ≈ 5 images | Saut vertical + stries verticales | ≈ 7 % en Y sur 1 image + changement d'échelle | Forte (impact bref) | Immédiate | Temps fort à 8,53 s | Observé (événement) / Estimé (valeur) |
| S2 | 10,48–10,72 s | ≈ 14 images (0,24 s) | X dominant au départ, puis X+Y | 1re image ≈ 12 % en X, puis oscillations ±1–10 % | Forte → moyenne | Amortie en ~0,25 s | Cut sur le temps à 10,49 s | Estimé |
| G2 | 11,10–11,20 s | ≈ 6 images | Stries verticales + flash | Saut Y ≈ 17 % sur 1 image | Forte (impact bref) | Immédiate | Temps fort à 11,14 s | Observé (événement) / Estimé (valeur) |
| S3 | 11,78–11,97 s | ≈ 12 images (0,2 s) | X + Y combinés | pics ≈ 10–20 % (mesure peu fiable à cause du flou) | Forte | Rapide, stable vers 11,97 s | Cut sur le temps à 11,79 s | Estimé (faible) |
| E1 | 5,90–6,15 s | ≈ 15 images | Y (glissement) + légère rotation | ≈ 5 % → 0 | Moyenne | Ease-out | Cut après le flash blanc | Observé |

**Règle commune** : chaque shake dure **0,2 à 0,25 s (12 à 15 images à 60 fps)** et commence sur un cut ou un temps fort. Il est mêlé à du flou de mouvement et retombe au repos sans rebond prolongé. **Il n'y a aucun tremblement continu.**

## 5. Zooms et mouvements de caméra

| Timecode | Type | Détail | Easing | Confiance |
|---|---|---|---|---|
| 0,00–0,50 | Mise au point d'ouverture | Léger flou puis net | Ease-out | Estimé |
| 5,07–5,90 | Flou vers blanc (transition) | Bokeh croissant + luminosité ↑, cut au maximum | Ease-in (accélère vers le cut) | Observé |
| 5,90–6,15 | Glissement d'entrée | Image décalée vers le bas/tournée, qui revient en place | Ease-out | Observé |
| 7,18–7,85 | Fondu au noir | ~0,67 s, linéaire à légèrement ease-in | Linéaire | Observé |
| 7,83–8,08 | Push-in reveal | Le sujet grossit fortement avec un flou radial, puis le cadre se fixe | Ease-out marqué | Observé |
| 8,50–8,67 | Zoom punch | Saut d'échelle ≈ +15 à 25 % sur le temps (Estimé), avec glitch | Instantané | Observé / Estimé |
| 8,67–9,00 | Push-in lent | Continuité du punch | Linéaire | Estimé |
| 9,00–9,40 | Zoom-through | Poussée accélérée sur le personnage, cut au milieu du flou vers le très gros plan, retour au net | Ease-in → ease-out | Observé |
| 11,80–12,40 | Push / pan lent | Dérive sur le visage | Linéaire | Estimé |
| 12,95–13,40 | Extinction TV | Échelle Y → 0 (ligne), puis X → 0 (point) | Rapide | Observé |

**Parallaxe** : aucune séparation en couches observable. Le mouvement vient soit de l'animation source, soit d'un recadrage global (Estimé).

## 6. Palette et finition

- **Une dominante par plan**, avec des contrastes complémentaires :
  - plan 1 : violet profond, vert acide, teal ;
  - plan 2 : cyan/teal désaturé, blancs bloomés ;
  - plan 3 : teal + rose chair ;
  - plan 4 : lavande / gris-violet ;
  - plan 5 : peau chaude + lavande ;
  - plan 6 : rose corail + vert ;
  - plans 7–8 : orange / teal.
- **Contraste élevé, netteté renforcée** : les contours paraissent accentués (Estimé).
- **Bloom / glow** sur les ciels et les hautes lumières (Observé : plans 2, 4, 6).
- **Vignettage** sur l'insert (plan 3) et sur le flash final (Observé).
- **Glitch** : stries verticales et étirement de l'image, possiblement avec séparation RVB (aberration chromatique : Estimé).
- **Grain** : Inconnu, non distinguable de la compression.
- **Texte**
  - Police **serif blanche grasse** (type Times), avec une ombre ou un contour sombre discret, sur 2 lignes centrées.
  - Elle occupe ≈ 55–60 % de la largeur, avec un centre à ≈ 58 % de la hauteur.
  - Elle reste visible de 0 à ≈ 7,5 s et disparaît avec le fondu.
- **Filigrane** du créateur en bas au centre, petit et en faible opacité, présent tout du long.

## 7. Musique et son

| Élément | Valeur | Confiance |
|---|---|---|
| Structure | Intro douce de 0 à 7,6 s (≈ −30 → −22 dB), **drop à ≈ 7,88 s** (≈ −18 dB), fin qui s'éteint à 13,5–14 s | Observé (forme d'onde) |
| Tempo de l'acte 2 | Pulsations fortes vers 8,53 · 9,18 · 9,84 · 10,49 · 11,14 · 11,79 · 12,45 · 13,10 s, soit **un intervalle de ≈ 0,65 s, ≈ 92 BPM** (ou 184 BPM avec des accents tous les 2 temps) | Estimé (mesure de l'enveloppe) |
| Acte 1 | Accents isolés à 0,28 · 3,1 · 4,8 · 5,2 · 7,62 s, sans pulsation régulière nette | Estimé |
| Synchronisation | **Chaque pulsation de l'acte 2 porte un événement visuel** : glitch (8,53), zoom-through (9,18), cut + shake (10,49), glitch (11,14), cut + shake (11,79), transition (12,45), extinction TV (≈ 13,0–13,1). Seul le temps de 9,84 s n'a pas d'événement net (respiration) | Observé |
| Sound design | Impossible d'isoler des whooshes ou des hits distincts de la musique | Inconnu |

La piste musicale n'a été **ni identifiée ni extraite**. Pour `/anime-edit`, fournis une piste que tu possèdes ou une musique libre de droits : idéalement **~90–95 BPM**, avec une intro calme et un drop.

## 8. Règles à reproduire

1. **Structure en deux actes.** Faire une intro lente avec 2 ou 3 plans longs (2 à 3,5 s), puis un **fondu au noir d'environ 0,6 s juste avant le drop**, puis un acte rapide avec des plans d'environ 1 s.
2. **Un temps fort = un événement visuel** (cut, shake, glitch ou zoom-through). Laisser au moins un temps sans effet pour respirer.
3. **Shakes** : durée de 0,2 à 0,25 s, sur deux axes, avec flou de mouvement. Prévoir un pic fort sur la 1re image puis un amortissement rapide. Jamais en continu.
4. **Glitch flash** : 5 à 6 images de stries verticales blanches ou surexposées, à utiliser au maximum 2 fois par edit.
5. **Zoom-through** pour passer d'un plan large à un très gros plan : accélérer le push-in, couper au milieu du flou, puis retrouver la netteté en 0,1 à 0,2 s.
6. **Transition « flou vers blanc »** dans l'acte calme : bokeh croissant et montée de lumière pendant environ 0,8 s, puis cut au maximum.
7. **Entrée d'insert** avec un léger glissement ou une légère rotation (environ 5 % du cadre) qui se stabilise en ease-out en 0,25 s.
8. **Alterner** large → très gros plan → large → très gros plan dans l'acte 2.
9. **Finition** : contraste fort, netteté, bloom sur les hautes lumières, une dominante de couleur par plan.
10. **Texte unique** et sobre en serif blanc, centré, uniquement dans l'acte calme. Il disparaît avec le fondu.
11. **Outro en extinction TV**, environ 0,5 s puis noir jusqu'à la fin.

## 9. Éléments à ne pas copier littéralement

- La **phrase du sous-titre**, propre à l'univers et aux personnages d'origine. Écrire un texte adapté au nouveau personnage, ou n'en mettre aucun.
- Le **filigrane du créateur** de l'edit, en bas au centre.
- Les **images, personnages et onomatopées** de l'œuvre source (dont « ドド »). On reprend la grammaire, pas les visuels.
- La **piste musicale** d'origine.

## 10. Limites de l'analyse

- Les **amplitudes** des shakes viennent d'une corrélation de phase sur des images réduites. Le flou de mouvement les rend peu fiables : ce sont des ordres de grandeur.
- Les **zooms** ne sont pas mesurés en pourcentage exact (pas d'OpenCV pour estimer l'échelle). Ce sont des estimations visuelles.
- On ne peut pas toujours séparer le **mouvement caméra** de l'**animation source**.
- Le **tempo** vient de l'enveloppe d'amplitude. Il peut s'agir de 92 ou de 184 BPM.
- Le grain, les paramètres exacts du bloom et l'aberration chromatique ne sont pas mesurables avec certitude.
- Les planches-contact sont dans `anime-edit-output/style/contact-sheets/` (gardées en local et non versionnées, car elles contiennent des images de l'œuvre source).
