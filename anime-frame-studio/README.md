# anime-frame-studio (skill)

Skill de production d'animation 2D style anime au format « genga vs final ».

## Installation

- **Claude Code** : copier le dossier `anime-frame-studio/` dans `~/.claude/skills/`
  (ou `.claude/skills/` d'un projet). Le skill se declenche quand tu demandes une
  animation, une fiche personnage, un genga, etc.
- **Claude.ai / Claude Desktop** : Parametres → Capacites → Skills → importer
  `anime-frame-studio.zip`.
- Dependances : Python 3.9+, `pip install numpy pillow`, et `ffmpeg` pour la video.
- Krita : connecte ton MCP Krita dans la meme application que le skill. Le skill
  audite lui-meme ses outils (aucun nom d'outil n'est suppose).

## Essai rapide

```bash
cd anime-frame-studio
python scripts/toolcheck.py
python scripts/render.py turnaround examples/character_hero.json /tmp/turnaround.png
python scripts/render.py shot examples/shot_ground_punch.json /tmp/C-01
python scripts/qc.py /tmp/C-01
python scripts/compare.py /tmp/C-01 /tmp/C-01/compare.mp4
```

## Contenu

- `SKILL.md` : protocole de production (phases, commandes, criteres de passage).
- `references/` : style cible, timing, modele de personnage + antiseche de poses,
  Krita/MCP, grille de notation.
- `scripts/` : moteur de traits (`ink.py`), construction et dessin (`rig.py`),
  composition genga/final (`compose.py`), feuille d'exposition (`xsheet.py`),
  effets (`fx.py`), lanceur (`render.py`), inspection (`review.py`), controles
  mesures (`qc.py`), video comparative (`compare.py`), passerelle Krita
  (`krita_bridge.py`), audit (`toolcheck.py`).
- `examples/` : personnage original et plan de demonstration.
