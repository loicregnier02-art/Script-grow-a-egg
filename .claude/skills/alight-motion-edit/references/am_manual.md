# Faire chaque technique à la main dans Alight Motion

Noms d'interface en anglais / français (ils changent un peu selon la version et la langue :
cherche l'effet avec la loupe du menu Effets si le nom diffère). Valeurs pour un projet
1080×1920. Quand tu expliques à l'utilisateur, donne toujours **temps exacts (s et n° d'image),
valeurs et easing**.

## 0. Bases

- **Projet** : `+` → ratio 9:16, 1080p, 30 ou 60 i/s, fond noir.
- **Ajouter** : `+` → Media (photo/vidéo), Audio, Shapes (formes), Text, Element.
- **Repères sur les beats** : place la musique à 0:00 ; ajoute un repère/bookmark à chaque
  temps fort (icône repère près de la timeline, pendant la lecture ou image par image). Le XML
  généré les contient déjà.
- **Keyframes** : sélectionne le calque → **Move & Transform / Déplacer et transformer** →
  active le chronomètre/losange de la propriété (Position, Échelle, Rotation…) → déplace la tête
  de lecture → change la valeur : une nouvelle keyframe est créée.
  **Opacité** : dans **Blending & Opacity / Fusion et opacité**.
- **Easing** : touche une keyframe → courbe (icône graphe) → choisis un préréglage ou règle les
  poignées. L'easing décrit le mouvement qui **arrive** sur cette keyframe.
  Équivalences (Bézier x1, y1, x2, y2) :
  - Ease Out fort (atterrissage d'un zoom/slide) : 0.16, 1, 0.3, 1
  - Ease In fort (zoom de sortie qui accélère) : 0.7, 0, 0.84, 0
  - Velocity (lent-RAPIDE-lent) : 0.85, 0, 0.15, 1
  - Overshoot (dépasse puis revient) : 0.34, 1.56, 0.64, 1
  - Snap (départ instantané) : 0, 0.75, 0.15, 1
- **1 image** = 0.033 s à 30 i/s (0.017 s à 60 i/s). Avance image par image avec les flèches.
- **Changer un média sans perdre les keyframes** : calque → **Color & Fill / Couleur et remplissage**
  → **Media** → choisir la photo/vidéo.

## 1. Effets indispensables sur chaque plan
1. **Tile (Mosaïque)**, *Mirror* ON, échelle 1.0 : plus de bord noir quand l'image bouge, tourne ou dézoome.
2. **Motion Blur (Flou de mouvement)** en DERNIER dans la pile, réglage 1.5-1.9 : flou automatique
   sur tous les mouvements de keyframes (c'est ce qui donne le look « velocity »).

## 2. Zoom punch (sur un beat)
- Image du beat − 1 : Échelle 100 %.
- Image du beat : Échelle 118 % (linéaire = saut instantané).
- Beat + 0.3 s (≈ 9 images à 30 i/s) : Échelle 100 %, easing **Ease Out fort**.

## 3. Shake (secousse)
**Méthode keyframes (contrôle total, celle du XML)** : à partir du beat, une keyframe de Position
toutes les 2 images : X ±25, Y ±15 autour de la position de base, en alternant gauche/droite, amplitude
qui diminue (25 → 18 → 12 → 6 → 0) ; idem Rotation ±2° → 0. Dernière keyframe à la position de base
en Ease Out. Durée 0.3-0.4 s.
**Méthode effet** : **Shake** sur le calque (ou le calque d'ajustement) ; keyframe sur *Magnitude* :
0 (image avant) → 120 (beat) → 0 (beat + 0.35 s, Snap). Fréquence 2, angle 45°.
Ajoute **Directional Blur** 0 → 0.15 → 0 sur la même durée pour l'effet « coup ».

## 4. Zoom de transition (« traverser » l'image)
- Plan A (sortant) : Échelle 100 % à coupe − 0.3 s → **170 %** sur la coupe, **Ease In fort**.
- Plan B (entrant) : **170 %** sur la coupe → 100 % à coupe + 0.3 s, **Ease Out fort**.
- Motion Blur fort sur les deux (1.8) + flash d'exposition léger sur la coupe.

## 5. Slide / whip pan
- Plan A : Position X 540 → **-540** (sort à gauche) entre coupe − 0.22 s et la coupe, Ease In fort.
- Plan B : Position X **1620** → 540 (arrive de droite) entre la coupe et coupe + 0.28 s, Ease Out fort.
- Tile miroir + Motion Blur obligatoires (sinon bord noir et mouvement saccadé).

## 6. Glitch en bandes (transition du drop)
Calque d'ajustement (§ 12) au-dessus, effet **Random Displace** : *Magnitude* 0 (coupe − 0.12 s) →
**280** (coupe) → 0 (coupe + 0.12 s) ; *Evolution* qui monte de 0 à 3 pour que les bandes changent.
Ajoute **RGB Separation / Séparation RVB** 0 → 0.12 → 0.

## 7. Flash blanc
- Calque d'ajustement + **Exposure / Exposition** : 0 → **+1.2** (drop) ou +0.45 (mesure) → 0 en 0.25 s.
- Ou : forme rectangle blanche plein écran, Opacité 0 → 100 % (1 image) → 0 % en 0.2 s (Ease Out).

## 8. Étirement de pixels / vitesse
**Stretch** (échelle 1 → 1.7 → 1 en 0.3 s) ou **Directional Blur** très fort (0.25) sur 3-4 images.

## 9. Tilt / rotation caméra
Rotation 0° (beat − 1 image) → 8° (beat) → 0° (beat + 0.45 s, **Overshoot**). Avec Tile miroir.

## 10. Spin
Entrée : Rotation -150° → 0° et Échelle 40 % → 100 % en 0.35 s (Ease Out fort) + Motion Blur.

## 11. Noir & blanc, trame manga, glow
- N&B : **Saturation** -1 (+ **Brightness/Contrast** contraste +0.2).
- Trame : effet **Halftone** (si présent) après le N&B, taille des points moyenne.
- Contour lumineux (silhouette) : **Glow** ou **Inner Glow** blanc/bleuté, ou dupliquer le calque,
  le passer en blanc, flou gaussien, mode de fusion **Screen / Écran** en dessous.

## 12. Calque d'ajustement (effets sur tout ce qui est en dessous)
Forme rectangle plein écran → effet **Lift** en premier avec *Fill* = 0 → ajoute ensuite Shake,
Random Displace, Directional Blur, Exposure… Ils s'appliquent à toute l'image sous ce calque.
C'est le calque « FX GLOBAL » du XML généré.

## 13. Texte meme
Texte blanc, MAJUSCULES, police grasse (Montserrat Black/ExtraBold, Impact, Anton), taille 60-70,
2 lignes centrées vers le 1/3 bas. **Border & Shadow / Bordure et ombre** : contour noir 6-8 px +
ombre noire douce. Apparition : fondu 0.3 s. Disparaît sur le drop.

## 14. Bandes noires (letterbox) et cadre
Deux rectangles noirs pleine largeur (hauteur 200-300 px) en haut et en bas ; ils glissent depuis
l'extérieur (Position Y) sur le drop pour un effet cinéma.

## 15. Extinction TV (fin)
Sur un **groupe** de tous les calques (sélection multiple → Grouper) ou sur le dernier plan :
- fin − 0.3 s : Échelle (100 %, 100 %) ;
- fin − 0.15 s : Largeur 104 %, Hauteur **0.6 %** (Ease In fort) → une ligne blanche/claire ;
- fin : Largeur **0 %**, Hauteur 0.6 % → un point, puis noir.
Avec un flash d'exposition juste avant pour que la ligne soit blanche. (Déverrouille le lien
largeur/hauteur de l'échelle pour les régler séparément.)

## 16. Velocity sur une vidéo
Change la vitesse du clip (si ta version a un réglage de vitesse : accélère pendant les transitions,
ralentis sur le beat), ou simule-la avec un zoom en easing **Velocity** (0.85, 0, 0.15, 1)
+ Motion Blur.

## 17. Animer un personnage (PNG détouré)

**Préparer** : PNG à fond transparent, assez grand (1000+ px de haut). Pas de Tile miroir sur un perso
(il se répéterait) et ne lui applique pas les shakes de caméra.

| Animation | Recette |
|---|---|
| Pop in | Échelle 0 → 100 % en 0.35 s, **Overshoot** |
| Pop out | Échelle 100 → 0 % en 0.3 s, **Anticipation** |
| Squash & stretch (impact) | (118 %, 82 %) sur le beat → (91 %, 109 %) +0.18 s → (100 %, 100 %) +0.45 s Overshoot |
| Saut | Squash d'anticipation, Position Y -180 px au sommet (Ease Out), retour (Ease In), squash à l'atterrissage |
| Respiration | Échelle verticale 100 ↔ 102.5 % toutes les 0.9 s, easing Sinus |
| Flottement | Position Y 0 ↔ -14 px toutes les 1.1 s, Sinus |
| Balancement | Rotation -3° ↔ +3° toutes les 1 s, Sinus (pivot en bas pour un perso debout) |
| Marche | Toutes les 0.14 s : Y 0 / -12 px en alternance + rotation ±2.5° (un pas = 0.28 s) |
| Clignement des yeux | Calque « yeux fermés » visible 2-3 images toutes les 2-4 s |
| Parole | 2-3 PNG de bouche qui alternent toutes les 2-3 images pendant la réplique |
| Aura | Glow coloré + Oscillate/Wave léger sur une copie floutée derrière le perso (mode Screen) |

**Marionnette (bouger bras, tête…)** :
1. Découpe le perso en morceaux : corps, tête, bras haut, avant-bras, main… (un PNG par partie,
   même taille de canevas pour que tout s'aligne, ou repositionne à la main).
2. Un calque par partie. Règle le **pivot / point d'ancrage** de chaque partie sur son articulation
   (épaule pour le bras, cou pour la tête) dans Déplacer et transformer.
3. **Parente** chaque partie à son parent (avant-bras → bras → corps) si ta version le propose
   (option Parent / lien du calque), sinon groupe-les et anime le groupe pour les déplacements globaux.
4. Anime surtout la **Rotation** : bras qui salue -20° ↔ +25° (0.25 s, Sinus), tête qui hoche ±6°,
   et décale chaque partie de 2-3 images (effet de traîne naturel).
5. Effets **Swing** (balancement automatique : angles a1/a2, fréquence) ou **Oscillate** pour les
   mouvements en boucle sans keyframes.

**Bend (Plier) — plier un membre au lieu de le tourner** (le plus joli, à préférer à la rotation) :
1. Mets la partie découpée (bras, tête, perso entier) sur un calque **à sa place exacte** au-dessus du
   décor repeint (même taille, même position, mêmes mouvements de caméra que le décor).
2. Sur ce calque : **+ Ajouter un effet → (Déformation / Distorsion) → Bend**.
3. **Origine** = le côté qui reste fixe = l'articulation : **Haut** pour un bras qui pend de l'épaule,
   **Bas** pour un perso debout (pieds fixes), **Gauche/Droite** pour un bras tendu sur le côté.
4. **Début** : où la courbure commence (0 % = dès l'articulation, pour un membre ; 30-40 % pour un
   corps entier qui se penche à partir des hanches). **Avant le début** : figé.
5. Anime l'**Angle** (losange de keyframe à côté) : 0° juste avant le temps → **20-25°** en 0.2 s
   (Ease Out fort) → 0° en 0.3 s (Overshoot léger). Au temps suivant prévu, même chose vers **−20°**.
   Ne le fais pas sur tous les temps : 2-3 fois par plan, sur des temps irréguliers.
6. Le membre se plie en **arc** depuis l'articulation : il ne tourne pas d'un bloc, donc on ne voit
   pas que c'est un morceau découpé. Garde **Motion Blur** en dernier dans la pile d'effets.
7. Tune Head / Tune Tail (si ta version les a) : affinent la courbure aux deux bouts ; laisse-les au
   défaut au début.
8. 💎 Bend est un effet **Premium** (abonnement Alight Motion). Sans abonnement : laisse la partie
   immobile à sa place (elle suit la caméra avec le décor) — ne la fais JAMAIS tourner à la place.

**Transition « petit cadre qui grandit » (inset)** (à la main) :
1. Duplique le calque du plan SUIVANT et place la copie au-dessus du plan actuel, 12 images (0.4 s)
   avant la coupe ; elle finit pile sur la coupe. Garde le même cadrage que le plan suivant.
2. Clé 1 (début de la copie) : Échelle 26 %, Position un peu plus bas que le centre (+12 % de la
   hauteur), Flou gaussien 30 → 0 en 4 images.
3. Clé 2 (3 images avant la coupe) : Échelle 52 %, Position +6 %, easing **Ease Out**.
4. Clé 3 (sur la coupe) : Échelle 100 %, Position 0, easing **Ease In** fort + Motion Blur.
5. Le plan suivant commence pile sur la coupe : on ne voit aucun saut.

## 18. Export
Exporter → Vidéo → 1080p, 30 ou 60 i/s (même que le projet), débit élevé. Regarde l'aperçu entier
avant : chaque impact doit tomber sur un repère.
