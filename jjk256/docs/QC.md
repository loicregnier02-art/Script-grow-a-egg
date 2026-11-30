# Contrôle qualité — v1

Rendu vérifié : `out/jjk256_sequence.mp4`. H.264 1920×1080, 24 i/s, 24,75 s, 594 images, AAC stéréo.
Les images ont été contrôlées en planches (`docs/contact_sheet.jpg`).

| Critère | Note | Commentaire |
|---|---|---|
| Qualité des dessins | 4/10 | Les personnages sont dessinés par un rig vectoriel procédural, pas à la main. Les silhouettes sont lisibles et restent sur le modèle, mais le trait est uniforme et les mains et visages sont simplifiés. On est loin d'un key animator MAPPA. |
| Fluidité | 6/10 | Arcs et easings corrects. Les multiples marchent sur les déplacements rapides. Pas de vraies smear frames dessinées. |
| Timing | 7/10 | Les holds, snaps sur les impacts et changements de cadence (1/2/3) donnent du rythme. Les deux impacts de S07 sont bien séparés. |
| Cohérence anatomique | 5/10 | Proportions stables, mais certaines poses extrêmes (coups de pied, Sukuna plaqué) cassent un peu les épaules et les hanches. |
| Expressions | 4/10 | Yeux, sourcils, bouche et regard sont paramétrés. Peu de nuances : pas d'expressions dessinées sur mesure. |
| Caméra | 7/10 | Contre-plongée, angle hollandais, pano qui suit, zooms en snap, secousses amorties. La caméra est bornée au décor (pas de bords noirs). |
| Effets visuels | 7/10 | Rayon Noir (éclairs noirs et halo rouge), impact frames inversées ou rouges, débris balistiques, fissures, ondes de choc, poussière, onomatopées animées. |
| Éclairage | 5/10 | Cel-shading à 2 tons avec une direction de lumière par plan, décors en 3 tons. Pas de rim light ni d'ombres portées des personnages au sol. |
| Composition | 6/10 | Plans lisibles, actions centrées. Le plan large S06 met les personnages un peu petits. |
| **Qualité générale** | **5,5/10** | Un animatic avancé, ou un « motion comic » animé et sonorisé. Pas une scène de niveau broadcast. |

## Corrections faites pendant la production
- La caméra sortait du décor (bords noirs) : bornage automatique de la caméra.
- La corde traversait le visage de Sukuna : elle le plaque désormais au torse puis contre le mur.
- Le coup de pied de Choso ratait la tête : la position est résolue par cinématique (`reach`) pour que le talon touche la tête.
- Sukuna tombait au sol au lieu d'être encastré dans le muret : layout refait.
- La fumée et la poussière masquaient l'action : opacité réduite, sans encrage.
- Les cheveux couvraient mal le crâne (têtes « chauves ») : ajout d'une masse de cheveux au-dessus de la ligne d'implantation.
- Fichier de 128 Mo : débruitage léger avant encodage, 24 Mo.

## Limites connues / pistes v2
1. **OpenToonz indisponible** dans cet environnement. Pour un vrai niveau MAPPA, il faut dessiner à la main les poses clés et le clean-up dans OpenToonz par-dessus ce layout (les images de `out/frames` peuvent servir de *genga* de référence).
2. Ajouter des smear frames dessinées et des expressions spécifiques pour les gros plans.
3. Ajouter des ombres portées au sol, une rim light rouge pour le Rayon Noir et une passe de couleur par plan.
4. Faire valider les dialogues sur la traduction officielle française (ici ce sont des reformulations).
