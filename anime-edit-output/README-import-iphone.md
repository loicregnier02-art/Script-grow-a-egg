# Edit — livrables

- `render/final.mp4` : la vidéo finale en 1080×1080, 60 fps, 14 s, H.264 + AAC. Elle se lit directement sur iPhone (Photos, TikTok, Alight Motion).
- `scripts/render_edit.py` : le script qui refait le rendu à partir de la vidéo de référence et des 4 images.

## Montage

| Temps | Contenu | Mouvement / effets |
|---|---|---|
| 0–7,87 s | Intro d'origine, sans changement, avec son fondu au noir | — |
| 7,87–9,15 s | Image 1 (personnage accroupi) | Entrée floue + shake sur le drop, léger recul, glitch + zoom punch à 8,5 s, zoom-through |
| 9,15–10,48 s | Image 2 (visage, monocle) | Entrée floue + shake, puis push-in lent |
| 10,48–11,78 s | Image 3 (personnage agenouillé) | Entrée shake + recul, glitch + zoom punch à 11,1 s |
| 11,78–12,95 s | Image 4 (gros plan, ドド) | Entrée shake, puis pan vers l'autre œil |
| 12,95–14,0 s | Extinction TV | Flash blanc, puis ligne, puis point |

La musique est la piste de la vidéo de référence, gardée telle quelle.

## Refaire le rendu

    python3 scripts/render_edit.py --ref REFERENCE.mp4 --src assets/source --out render/final.mp4
