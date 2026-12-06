# Skill Claude Code : `alight-motion-edit`

Fait des edits style TikTok (intro meme → drop, zooms, shakes, flashs, glitch, transitions,
extinction TV, personnages animés) pour **Alight Motion**, à partir de tes médias, de ta musique et
de tes vidéos de référence.

## Installation
- Pour ce projet : le dossier est déjà dans `.claude/skills/alight-motion-edit/`.
- Pour tous tes projets : copie le dossier dans `~/.claude/skills/alight-motion-edit/`.
- Dépendances : `python3`, `ffmpeg`, `pip install numpy pillow opencv-python-headless rembg onnxruntime`.
  Modèles IA téléchargés automatiquement au 1er usage : `isnet-anime` (trouver le perso), **SAM ViT-B**
  (découpe précise, ~360 Mo) et **LaMa** (repeint du décor, 208 Mo), dans `~/.u2net` et `~/.cache/am_skill/`.

## Utilisation (exemples de demandes à Claude)
- « Fais-moi un edit Alight Motion avec ces 6 clips et cette musique, légende : SOUNDMAN BEING A PICKY EATER »
- « Analyse cette référence et refais le même style avec mes images »
- « Anime mon perso (PNG) : il arrive en marchant, saute sur le drop, et salue »
- « Explique-moi comment faire le shake et le zoom punch à la main dans Alight Motion »

Claude livre :
1. `<nom>.zip` → à dézipper dans `Téléchargements/<nom>/` sur le téléphone, puis ouvrir `<nom>.xml` avec Alight Motion ;
2. `GUIDE_MONTAGE.md` → chaque calque, keyframe (temps, valeur, easing) et effet ;
3. `preview.mp4` / `edit_final.mp4` (1080×1920) → le rendu de l'edit, pour valider avant d'ouvrir l'app.

## Contenu
- `SKILL.md` : la méthode suivie par Claude
- `scripts/` : contrôle qualité (`review_edit.py`, `quality.py`), mesure des mouvements caméra (`motion_curves.py`), beatmap (BPM/beats/drop), analyse de référence, plan auto, détourage + décor repeint (`cutout.py`),
  cadrage auto (`framing.py`), génération XML, rendu preview/final, inspection d'XML
- `references/` : style des références, techniques manuelles AM, format du plan, format XML AM
- `examples/` : plan d'edit complet généré, animation de personnage (marionnette)

## Nouveautés v3 (après retour sur un edit raté)
- beats et drop recalés sur les kicks (décalage moyen < 1 image sur les références) ;
- impacts `hit` courts et violents comme les références, image nette entre les temps ;
- plus aucun flou permanent ; motion blur sans images fantômes ;
- bandes noires rognées et cadrage centré sur le perso ;
- détourage propre (plus de bouts de décor) + décor repeint derrière le perso (`--scene`) ;
- étalonnage `punchy`, fin calée sur un temps fort, rendu final 1080×1920 en parallèle.

## Nouveautés v4 (après retour sur l'edit v5)
- zooms et shakes **mesurés image par image** sur les références (`motion_curves.py`) : atterrissage
  zoomé + incliné, push, balancement, rafales irrégulières, sortie zoomée ; plus le même punch à chaque temps ;
- découpe **précise** (SAM) et **seulement de ce qui s'anime** (`--part` pour un bras, une tête…) ;
- décor derrière repeint par IA (**LaMa**) : plus d'effet « bras arraché » ;
- la découpe reste collée au décor (même taille, mêmes mouvements) et se **plie avec l'effet Bend**
  depuis son articulation (détectée automatiquement) au lieu de tourner d'un bloc ;
- le skill doit utiliser beaucoup les effets d'Alight Motion (Bend, Motion Blur, Glitch, Wave…).

## Nouveautés v5 (après retour sur l'edit v6)
- **contrôle qualité automatique** (`review_edit.py`) : profil de style des références, puis verdict
  chiffré sur chaque preview + liste des défauts avec la correction ; le skill boucle jusqu'à zéro défaut bloquant ;
- shakes en **phrases** qui suivent la musique (mesures secouées / calmes selon la densité de la
  musique), plus de shakes hachés ; plans tous différents (coupes sèches, atterrissages longs,
  **zoom en paliers**, balancement lent) ;
- plan réglé sur les références (`--profile`) : durée des plans, force des shakes, étalonnage ;
- cadrage : la tête reste dans l'image, les zooms vont vers le perso ;
- passages de clips **sans texte incrusté** (génériques, sous-titres) ; flashs seulement sur les coupes ;
- méthode pour améliorer le skill à chaque retour (section dans SKILL.md).

## Nouveautés v6 (après retour sur la preview + vidéo de référence des transitions)
- **Bend écrit dans l'XML** avec la vraie syntaxe d'Alight Motion (lue dans la définition de l'effet de
  l'app) : `bendwarp`, `originType`, `amount`, `offset`… Les parties découpées se plient au lieu de
  tourner. Bend, Zoom Blur, Wave Warp et Spin Blur sont signalés 💎 Premium avec une alternative.
- **Plus de personnage « fantôme »** : le décor sous une découpe est toujours le fond repeint (jamais
  l'original) ; `cutout.py` repeint plus large si le fond ressemble encore au perso.
- **Vérification du plan** avant chaque preview / build (`am_core.lint_plan`) : fantôme, découpe
  décollée, partie du corps qu'on fait tourner, zoom trop serré, pivot sur les pieds → bloquant.
- **Transition « petit cadre qui grandit »** (inset) mesurée sur la vidéo de référence, et transition
  « bande » (strip) : `"transition_in": "inset"` / `"strip"`, utilisées aussi par `auto_plan.py`.
- **Zooms vers le visage** : pivot d'une scène = visage du perso (`focus` du json de cutout.py),
  zoom en paliers plafonné à 130 %.
- **Qualité** : preview en pleine résolution par défaut, moins de flou de mouvement et de rotation
  sur les à-coups (mesurés dans la fourchette des références).

