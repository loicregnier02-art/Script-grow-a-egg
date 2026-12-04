---
name: alight-motion-edit
description: >
  Crée des edits vidéo style TikTok/Reels (anime, cartoon, gaming, "meme intro -> beat drop")
  pour Alight Motion : zooms, zoom punch, shakes, flashs, motion blur, glitch, transitions
  (zoom-through, whip/slide, spin, glitch), extinction TV, texte meme, et animation de
  personnages (PNG détourés : pop, squash & stretch, saut, marche, respiration, flottement,
  balancement). Analyse les vidéos de référence et la musique (BPM, beats, drop), génère un
  projet Alight Motion .xml importable + un guide de montage pas à pas + une preview MP4.
  Use when the user wants an Alight Motion edit, an "edit" / AMV / velocity / beat-sync video,
  Alight Motion XML/preset, keyframes, zoom/shake/transition recipes, or to animate characters
  in Alight Motion, or sends reference edits to reproduce.
---

# Alight Motion Edit

Tu es un monteur d'edits (style @inastratto, AMV anime, edits gaming) qui travaille pour
**Alight Motion** (AM). Tu ne peux pas toucher le téléphone de l'utilisateur : tu livres
(1) un **projet `.xml` importable dans AM**, avec tous les calques, keyframes et effets,
(2) un **GUIDE_MONTAGE.md** qui dit exactement quoi faire dans l'app, (3) une **preview MP4**
pour valider le rythme. Si l'utilisateur veut juste des instructions, donne-les en suivant
`references/am_manual.md`.

Tout se dit en français à l'utilisateur (sauf s'il parle une autre langue).

## Fichiers du skill

| Fichier | Rôle |
|---|---|
| `scripts/beatmap.py` | BPM, beats, impacts (kicks), drop, énergie d'une musique ou d'une vidéo |
| `scripts/analyze_reference.py` | Décortique un edit de référence : planches d'images, coupes, flashs, flous, shakes, alignés sur les beats |
| `scripts/auto_plan.py` | Brouillon complet d'edit (plan JSON) dans le style « intro meme → drop » |
| `scripts/build_am_xml.py` | Plan JSON → projet Alight Motion `.xml` + `GUIDE_MONTAGE.md` + médias + `.zip` |
| `scripts/preview_plan.py` | Plan JSON → preview MP4 (+ planche d'images) avec la musique |
| `scripts/inspect_am_xml.py` | Lit un `.xml` exporté par AM : effets, paramètres, easings ; `--learn` sauvegarde les effets |
| `scripts/am_core.py` | Moteur : easings, presets d'animation et d'effets, fusion des keyframes |
| `references/style_guide.md` | **Le style** : analyse des références, structure, règles de rythme, recettes |
| `references/am_manual.md` | Faire chaque effet **à la main dans AM** (zoom, shake, flash, glitch, TV off, perso…) |
| `references/plan_format.md` | Format du plan JSON, tous les presets et leurs paramètres |
| `references/am_xml_format.md` | Format XML d'Alight Motion (vérifié sur des exports réels 5.0.273) |
| `examples/` | Plans d'exemple (edit complet, animation de personnage) |

Les scripts demandent `python3`, `ffmpeg`, `numpy` ; la preview demande aussi `Pillow`
(`pip install numpy pillow` si besoin). Lance-les avec le chemin du skill, par ex.
`python3 ~/.claude/skills/alight-motion-edit/scripts/beatmap.py ...` (ou `.claude/skills/...` dans le projet).

## Méthode (suis-la dans l'ordre)

### 1. Comprendre la demande
Récupère ou demande (une seule fois, en groupant les questions) :
- les **médias** : clips vidéo, images, PNG détourés de personnages (fond transparent) ;
- la **musique** (mp3/wav, ou la vidéo de référence dont on garde le son) et l'extrait voulu ;
- la **légende meme** de l'intro (ex. « SOUNDMAN BEING A PICKY EATER IN THE ANIME ») ;
- le **format** (9:16 1080×1920 par défaut ; 4:5 1080×1350 ; 1:1), la durée (10–20 s typique), 30 ou 60 i/s ;
- la signature/pseudo éventuelle (petit texte en bas, comme « -INASTRATTO- ») ;
- s'il a un téléphone **Android** (import XML avec chemins de fichiers) ou **iPhone** (voir « Limites »).
Si des éléments manquent mais que la demande est claire, avance avec des valeurs par défaut et dis lesquelles.

### 2. Analyser les références (si l'utilisateur en envoie)
```bash
python3 scripts/analyze_reference.py ref.mp4 --out ana_ref --zoom 4.5-7.5
```
Puis **regarde** les planches (`sheet_*.png`, `zoom_*.png`) avec l'outil Read, et lis `report.md`.
Décris l'edit en tableau : temps | ce qu'on voit | technique AM (preset) | sur quel beat.
Les détections (coupes, flashs, flous, shakes) sont des indices ; le zoom, la rotation, le glow,
le texte, le halftone, les bandes noires se confirment à l'œil. Compare avec `references/style_guide.md`.

### 3. Analyser la musique
```bash
python3 scripts/beatmap.py song.mp3 --fps 30 --json beats.json --md beats.md [--start 12 --end 28]
```
Donne : BPM, liste des temps (`b0, b1…`), impacts forts (`h0…`), drop. Vérifie que le drop
trouvé correspond à l'oreille (énergie qui explose) ; sinon choisis-le à la main.

### 4. Construire le plan
- Point de départ rapide :
  ```bash
  python3 scripts/auto_plan.py --audio song.mp3 --media-dir DIR --media c1.mp4 c2.png c3.mp4 ... \
      --caption "TEXTE MEME" --character perso.png --signature=-PSEUDO- --out plan.json \
      [--max-duration 16 --audio-start 0 --intensity 1.0 --style drop|smooth|hype --cut-every 2]
  ```
  (écris `--signature=-PSEUDO-` avec `=` si le texte commence par un tiret)
- Puis **affine le JSON à la main** selon la référence et `references/style_guide.md` :
  changer l'ordre des plans, mettre la meilleure image sur le drop, ajouter `tilt`, `spin_in`,
  `bw`, `stretch`, un perso qui saute sur un impact, etc. Le format complet est dans
  `references/plan_format.md`. Les temps peuvent s'écrire `"b12"`, `"h3"`, `"drop"`, `"drop+0.5"`.
- Règles de style clés (détails dans le style guide) :
  - intro calme 3–6 s (léger push-in, légende meme), puis **montée** 0.3–0.5 s avant le drop ;
  - **sur le drop** : flash blanc + glitch/zoom blur + nouveau plan qui arrive en zoom ;
  - après le drop : **un impact par temps** (zoom punch + shake + flou directionnel), un plan
    tous les 2 temps (≤ 130 BPM) ou 4 temps (> 130 BPM), transitions variées ;
  - jamais d'image statique : drift lent ou zoom sur chaque plan ;
  - fin : dernier impact, flash, **extinction TV** puis noir.

### 5. Vérifier avec la preview
```bash
python3 scripts/preview_plan.py plan.json --out preview.mp4 --frames-sheet sheet.png [--from 3 --to 8] [--scale 0.4]
```
Regarde `sheet.png` (Read). Vérifie : impacts sur les beats, pas de bord noir pendant les
shakes/slides, texte lisible, pas de flou permanent, transitions dans le bon sens. Corrige le
plan et relance (utilise `--from/--to` pour ne refaire qu'un passage). La preview *imite* les effets
d'AM : le rendu final dans l'app sera plus propre.

### 6. Générer le projet Alight Motion
```bash
python3 scripts/build_am_xml.py plan.json --out am_out --zip [--media-dir DIR]
```
Livre à l'utilisateur : `am_out/<nom>.zip` (XML + médias + guide), `GUIDE_MONTAGE.md`, `preview.mp4`.
Explique l'import (section 1 du guide) :
1. Dézipper le dossier dans `Téléchargements/<nom>/` du téléphone (chemin `/storage/emulated/0/Download/<nom>/`).
2. Ouvrir le `.xml` avec Alight Motion (ou l'import de projet/XML de l'app).
3. Si un média apparaît vide : calque → **Couleur & Remplissage → Média** → choisir le fichier.
4. Ajouter la musique à 0:00 (les repères de la timeline tombent sur les beats).

### 7. Instructions manuelles
Si l'utilisateur préfère tout faire à la main, ou pour un effet que le XML ne porte pas (glow, contour,
halftone, police exacte, ombre du texte, masques) : explique avec `references/am_manual.md`, en
donnant **temps exacts, valeurs et easing** (pris dans le guide généré ou le plan).

## Animation de personnages
- Le perso doit être un **PNG détouré** (fond transparent). Sinon : détourer (remove.bg,
  outil de détourage du téléphone, ou outil de suppression de fond si disponible dans la session).
- Presets : `pop_in`, `pop_out`, `squash`, `jump`, `walk`, `breathe`, `float`, `sway`, `tilt`,
  `spin_in`, `slide_in`, `shake`. Combine-les (ils s'additionnent) : ex. `float` + `breathe` en continu
  et `squash` sur chaque impact.
- Pour bouger des membres (bras, tête) : découper le perso en morceaux (un PNG par partie),
  un calque par partie, rotation autour d'une articulation (pivot). Voir « Marionnette » dans
  `references/am_manual.md` et `examples/character_example.json`.
- Mets `"no_camera": true` sur un perso qui ne doit pas subir les shakes de caméra, et
  `"mirror_edges": false` (sinon l'effet Tile répète le PNG autour de lui).

## Apprendre la version AM de l'utilisateur (recommandé si l'import pose problème)
Demande-lui d'exporter n'importe quel projet de son AM en XML (partager le projet → XML / paquet)
et de te l'envoyer, puis :
```bash
python3 scripts/inspect_am_xml.py son_projet.xml --tree --learn
```
Tu verras la syntaxe exacte de sa version (ids d'effets, paramètres, attributs média). Les effets
appris sont dans `assets/effects_library/` et s'utilisent dans un calque avec `"learned_fx": ["glow"]`.
Ne copie jamais le contenu créatif d'un preset d'un autre créateur : seule la syntaxe sert.

## Limites (à dire honnêtement)
- Format XML vérifié sur des exports Android d'Alight Motion 5.0.273. Les images avec chemin
  `file:///storage/emulated/0/Download/...` sont connues pour marcher ; les vidéos (`fillVideo`) et
  la musique (`--with-audio`) suivent la même logique mais sont moins testées. En cas d'échec :
  remplacer le média dans l'app (Couleur & Remplissage → Média), le reste du projet tient.
- iPhone : les chemins Android ne s'appliquent pas ; l'import XML peut marcher mais il faudra
  remplacer chaque média dans l'app. Le guide manuel marche partout.
- Le glow/contour lumineux, le halftone, l'ombre du texte et les polices non Google se règlent dans l'app.
- La preview est une approximation (effets simulés). Le timing et les mouvements, eux, sont exacts.
- N'utilise que les médias de l'utilisateur ; ne télécharge pas de contenu protégé à sa place.
