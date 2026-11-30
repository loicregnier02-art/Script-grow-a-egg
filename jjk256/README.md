# JJK 256 — fan animation (Shinjuku : contre-attaque après le 2e Rayon Noir)

Séquence de 24,75 s (1920×1080, 24 i/s, son) produite de façon procédurale :

| Étape | Outil | Fichier |
|---|---|---|
| Décors 3D (escalier, mur de blocs, place, façade) + lignes Freestyle | **Blender 4.0** (Cycles) | `blender/build_sets.py` |
| Grading anime des décors (3 tons cel + encre) | Python/numpy | `anim/fx.py::plate` |
| Fiches personnages (proportions, palettes, coiffures, marques) | skia | `anim/characters.py`, `docs/model_sheet.png` |
| Rig 2D (cinématique directe), cel-shading, mouvements secondaires | skia | `anim/rig.py` |
| Layout, poses clés, timing (sur 1/2/3), caméra | Python | `anim/shots.py` |
| FX : Rayon Noir, fumée, débris, poussière, impact frames, onomatopées | skia | `anim/fx.py` |
| Sound design procédural | numpy | `anim/audio.py` |
| Rendu + export H.264/AAC | ffmpeg | `anim/render.py` |

Storyboard / timing : `docs/STORYBOARD.md` — contrôle qualité : `docs/QC.md`.

## Reproduire
```bash
pip install skia-python numpy pillow          # + apt install libegl1 libgl1
blender -b -P blender/build_sets.py -- $PWD/plates
python3 -m anim.render video                  # -> out/jjk256_sequence.mp4
python3 -m anim.render sheet S07 /tmp/s07.jpg 0 8 36   # planche de contrôle
```

OpenToonz n'est pas installable dans l'environnement de production utilisé (absent des dépôts Ubuntu 24.04, GitHub bloqué) :
l'animation 2D est donc dessinée en vectoriel par code, avec les mêmes concepts (Xsheet = `on(f, n)`, niveaux, palettes).

Fan-work non officiel. Jujutsu Kaisen © Gege Akutami / Shueisha. Aucune planche du manga n'est incluse ni décalquée.
