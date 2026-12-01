# anime-frame-studio (skill)

Skill de production d'animation 2D style anime au format « genga vs final ».

## Installation

- **Claude Code** : copier le dossier `anime-frame-studio/` dans `~/.claude/skills/`
  (ou `.claude/skills/` d'un projet). Le skill se declenche quand tu demandes une
  animation, une fiche personnage, un genga, etc.
- **Claude.ai / Claude Desktop** : Parametres → Capacites → Skills → importer
  `anime-frame-studio.zip`.
- Dependances : Python 3.9+, `pip install numpy pillow`, et `ffmpeg` pour la video.
- Krita : connecte les deux serveurs MCP de ton pack dans la meme application que le
  skill (Claude Code : fichier `.mcp.json` ou `claude mcp add`) :
  ```json
  {"mcpServers": {
    "kritapilot": {"type": "stdio", "command": "kritapilot", "args": []},
    "krita": {"type": "stdio", "command": "python3", "args": ["CHEMIN/VERS/krita-mcp/mcp_server.py"]}
  }}
  ```
  KritaPilot : `pip install kritapilot` puis `kritapilot install` (Krita ferme), demarrer
  Krita, verifier avec `kritapilot doctor`. Krita **5.3+** recommande : c'est la version
  ou `brush_stroke` peint avec les vrais presets (en 5.2 le skill passe en `ink_stroke`).

## Essai rapide

```bash
cd anime-frame-studio
python scripts/toolcheck.py
python scripts/render.py turnaround examples/character_hero.json /tmp/turnaround.png
python scripts/render.py shot examples/shot_ground_punch.json /tmp/C-01
python scripts/qc.py /tmp/C-01
python scripts/compare.py /tmp/C-01 /tmp/C-01/compare.mp4
python scripts/krita_bridge.py kritapilot /tmp/C-01 ~/KritaMCP/afs_C-01   # puis suivre MANIFEST.md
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
- `examples/` : personnage original et plan de demonstration ;
  `examples/demo_output/` : resultats reels (video, planches, rapport qc, .ora, MANIFEST
  d'exemple). Le paquet KritaPilot complet de la demo est livre a part
  (`anime-frame-studio-kritapilot-demo.zip` : a dezipper dans `~/KritaMCP/`).
