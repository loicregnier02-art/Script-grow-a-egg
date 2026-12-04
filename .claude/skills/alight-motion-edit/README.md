# Skill Claude Code : `alight-motion-edit`

Fait des edits style TikTok (intro meme → drop, zooms, shakes, flashs, glitch, transitions,
extinction TV, personnages animés) pour **Alight Motion**, à partir de tes médias, de ta musique et
de tes vidéos de référence.

## Installation
- Pour ce projet : le dossier est déjà dans `.claude/skills/alight-motion-edit/`.
- Pour tous tes projets : copie le dossier dans `~/.claude/skills/alight-motion-edit/`.
- Dépendances : `python3`, `ffmpeg`, `pip install numpy pillow`.

## Utilisation (exemples de demandes à Claude)
- « Fais-moi un edit Alight Motion avec ces 6 clips et cette musique, légende : SOUNDMAN BEING A PICKY EATER »
- « Analyse cette référence et refais le même style avec mes images »
- « Anime mon perso (PNG) : il arrive en marchant, saute sur le drop, et salue »
- « Explique-moi comment faire le shake et le zoom punch à la main dans Alight Motion »

Claude livre :
1. `<nom>.zip` → à dézipper dans `Téléchargements/<nom>/` sur le téléphone, puis ouvrir `<nom>.xml` avec Alight Motion ;
2. `GUIDE_MONTAGE.md` → chaque calque, keyframe (temps, valeur, easing) et effet ;
3. `preview.mp4` → aperçu pour valider le rythme avant d'ouvrir l'app.

## Contenu
- `SKILL.md` : la méthode suivie par Claude
- `scripts/` : beatmap (BPM/beats/drop), analyse de référence, plan auto, génération XML, preview, inspection d'XML
- `references/` : style des références, techniques manuelles AM, format du plan, format XML AM
- `examples/` : plan d'edit complet généré, animation de personnage (marionnette)
