# Edit — livrables et import dans Alight Motion (iPhone)

## Ce qui est fait automatiquement

- `render/final_v3.mp4` : la vidéo finale, déjà montée et animée.
  - Format : 1080×1080, 60 fps, 14 s, H.264 + AAC.
  - Elle se poste telle quelle, sans passer par Alight Motion.
- `assets/layers/plan_A … plan_D/` : un PNG transparent par partie du corps.
  - Ce sont exactement les calques utilisés pour la vidéo.
- `assets/layer-manifest.json` : pour chaque calque, l'ordre, le rôle, le parent, le pivot et les keyframes (toutes les 0,1 s).
- `00_apercu_recompose.png` (dans chaque dossier) : tous les calques remis en place. L'écart moyen avec l'image d'origine est inférieur à 0,25 niveau sur 255.

Claude ne pilote pas l'app Alight Motion : aucune intégration iOS n'existe dans cet environnement. Les calques et les valeurs ci-dessous servent si tu veux refaire ou modifier l'animation toi-même dans l'app.

## Calques par plan

Tous les PNG d'un même plan ont la taille de l'image d'origine. Importés en plein cadre, ils se superposent donc exactement.

| Plan (temps dans l'edit) | Calques (de l'arrière vers l'avant) | Parent |
|---|---|---|
| A — accroupi (7,87–9,15 s) | 01 fond · 02 cape · 03 torse · 04 bras gauche · 05 bras droit · 06 cheveux · 07 tête | cape, bras, tête → torse · cheveux → tête |
| B — visage monocle (9,15–10,48 s) | 01 fond · 02 corps · 03 tête · 04 iris gauche · 05 iris droit · 06 pupille monocle · 07 cheveux gauche · 08 cheveux droite | tête → corps · iris, pupille, cheveux → tête |
| C — agenouillé (10,48–11,78 s) | 01 fond · 02 stand · 03 corps · 04 avant-bras · 05 cheveux · 06 tête | avant-bras, tête → corps · cheveux → tête |
| D — gros plan ドド (11,78–12,95 s) | 01 fond · 02 iris droit · 03 iris gauche · 04 mèches · 05 onomatopée droite · 06 onomatopée gauche | — |

Les iris doivent être masqués par la forme de l'œil, pour ne pas dépasser des paupières. Dans Alight Motion, cela se fait avec un masque sur le calque iris (forme ellipse) placé sur l'ouverture de l'œil.

## Refaire l'animation dans Alight Motion

1. Crée un projet 1:1 à 60 fps.
2. Ajoute les calques d'un plan dans l'ordre 01, 02, 03… (`+` → Image) et mets chacun en plein cadre.
3. Pour chaque calque, place le point de pivot sur les valeurs `pivot_pct` du manifeste, en % de la largeur et de la hauteur.

   | Calque | Pivot (largeur %, hauteur %) |
   |---|---|
   | Tête du plan A | 50,0 / 26,7 (le cou) |
   | Bras gauche du plan A | 32,1 / 67,5 |
   | Tête du plan C | 57,0 / 36,7 |
   | Avant-bras du plan C | 66,1 / 59,2 (le coude) |

4. Pour respecter la colonne « Parent », regroupe les calques (groupe ou calque parent) : quand le torse bouge, le bras et la tête suivent.
5. Pose les keyframes de rotation, de position et d'échelle indiqués dans `keyframes` du manifeste.
   - Exemple pour la tête du plan C (elle se relève) : 0° à 0 s, +0,53° à 0,3 s, −2,19° à 0,8 s, −2,46° à 1,2 s.
   - Pour les cheveux et la cape, une rotation légère suffit (±1,5 à 2,6°) ; ajoute l'effet « Wave » de faible amplitude si tu veux l'ondulation.
6. Ajoute ensuite la caméra, les shakes et les glitchs aux temps de la bible de style (`style/style-reference.md`).

## Refaire le rendu automatique

    python3 scripts/render_edit.py --ref REFERENCE.mp4 --src assets/source --out render/final_v3.mp4

Les calques sont redécoupés et réexportés automatiquement à partir de `scripts/layers.py`, qui contient les contours, les pivots et les animations.
