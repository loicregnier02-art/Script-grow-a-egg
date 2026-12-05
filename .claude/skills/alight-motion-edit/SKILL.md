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
| `scripts/auto_plan.py` | Brouillon complet d'edit (plan JSON) dans le style « intro meme → drop » (choisit aussi le meilleur passage de chaque clip) |
| `scripts/cutout.py` | Détourage IA propre d'un perso (sans « bouts » ni halo) + **décor avec le trou repeint** + fiche de contrôle |
| `scripts/framing.py` | Cadrage auto : retire les bandes noires incrustées, centre le 9:16 sur le perso (appelé automatiquement) |
| `scripts/build_am_xml.py` | Plan JSON → projet Alight Motion `.xml` + `GUIDE_MONTAGE.md` + médias + `.zip` |
| `scripts/preview_plan.py` | Plan JSON → preview MP4 (+ planche d'images) avec la musique ; `--final` = rendu 1080×1920 propre |
| `scripts/inspect_am_xml.py` | Lit un `.xml` exporté par AM : effets, paramètres, easings ; `--learn` sauvegarde les effets |
| `scripts/am_core.py` | Moteur : easings, presets d'animation et d'effets, fusion des keyframes |
| `references/style_guide.md` | **Le style** : analyse des références, structure, règles de rythme, recettes |
| `references/am_manual.md` | Faire chaque effet **à la main dans AM** (zoom, shake, flash, glitch, TV off, perso…) |
| `references/plan_format.md` | Format du plan JSON, tous les presets et leurs paramètres |
| `references/am_xml_format.md` | Format XML d'Alight Motion (vérifié sur des exports réels 5.0.273) |
| `examples/` | Plans d'exemple (edit complet, animation de personnage) |

Les scripts demandent `python3`, `ffmpeg`, `numpy`, `Pillow`, `opencv-python-headless` ; le détourage
IA et le cadrage sur le perso utilisent `rembg` + `onnxruntime` (modèle `isnet-anime`, téléchargé une
fois dans `~/.u2net`, ou `U2NET_HOME=dossier` s'il est déjà là) :
`pip install numpy pillow opencv-python-headless rembg onnxruntime`. Sans rembg : GrabCut / saillance (moins bon). Lance-les avec le chemin du skill, par ex.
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

### 3 bis. Préparer les médias (qualité !)
- **Bandes noires / cadrage** : rien à faire, `framing.py` est appelé par la preview et le build pour
  chaque média en `fit: cover` (défaut) : bandes incrustées rognées, fenêtre 9:16 centrée sur le
  perso (visage), marge pour que les shakes ne montrent jamais de bord. Pour vérifier un média :
  `python3 scripts/framing.py clip.mp4 img.png --check verif/` puis regarde `*_cadrage.png`
  (rouge = contenu utile, vert = ce qui sera à l'écran, jaune = focus). Forcer : `"focus": [0.4, 0.3]`, `"crop": [x0,y0,x1,y1]`.
- **Personnage à animer** : ne JAMAIS animer une image entière ou un détourage grossier. Utilise :
  ```bash
  python3 scripts/cutout.py image.png --out cut            # ou: clip.mp4 --at 5.2
  ```
  Ça donne `<nom>_perso.png` (détouré propre : fragments supprimés, trous bouchés, bord sans halo),
  `<nom>_fond.png` (l'image SANS le perso, trou **repeint**), `<nom>_cutout.json` (position exacte) et
  `<nom>_check.png`. **Regarde `_check.png`** : s'il reste des bouts ou s'il manque un bras, relance avec
  `--keep 2` (2 persos), `--rect x,y,w,h` (zone du perso) ou `--model isnet-general-use` (style réaliste).
  Choisis une image où le perso est entier et net, sans texte par-dessus.

### 4. Construire le plan
- Point de départ rapide :
  ```bash
  python3 scripts/auto_plan.py --audio song.mp3 --media-dir DIR --media c1.mp4 c2.png c3.mp4 ... \
      --caption "TEXTE MEME" --scene cut/img_cutout.json --signature=-PSEUDO- --out plan.json \
      [--max-duration 16 --audio-start 0 --intensity 1.0 --style drop|smooth|hype --cut-every 0 \
       --grade punchy|clean|dark|bw|none --character perso.png]
  ```
  (écris `--signature=-PSEUDO-` avec `=` si le texte commence par un tiret)
- Puis **affine le JSON à la main** selon la référence et `references/style_guide.md` :
  changer l'ordre des plans, mettre la meilleure image sur le drop, ajouter `tilt`, `spin_in`,
  `bw`, `stretch`, un perso qui saute sur un impact, etc. Le format complet est dans
  `references/plan_format.md`. Les temps peuvent s'écrire `"b12"`, `"h3"`, `"drop"`, `"drop+0.5"`.
- Règles de style clés (détails dans le style guide) :
  - intro calme 3–6 s (léger push-in, légende meme), puis **montée** 0.3 s avant le drop ;
  - **sur le drop** : flash blanc COURT (5–6 images) + zoom-through + à-coup violent ;
  - après le drop : un **`hit` sur chaque temps** : à-coup de 60–90 px et 4–6° pendant 5–6 images,
    une clé par image, + motion blur → les images d'impact sont floues de mouvement, **puis l'image
    est NETTE et quasi immobile jusqu'au temps suivant** (c'est ce contraste qui fait le style ;
    un flou ou un shake qui dure = edit « baveux ») ;
  - un nouveau plan toutes les ~2 s (3–4 temps), coupe SUR un temps, transitions courtes
    (0.14–0.25 s) : zoom-through, whip (slide + flou directionnel), glitch RGB, spin ;
  - petit flash d'exposition (+0.3, 4 images) sur les temps forts, étalonnage `punchy`
    (contraste, saturation, netteté, vignette) ;
  - jamais de bandes noires ni de bord vide, jamais de tête coupée (framing.py s'en charge) ;
  - fin **sur un temps fort** : flash, **extinction TV**, pas de noir qui traîne.

### 5. Vérifier avec la preview
```bash
python3 scripts/preview_plan.py plan.json --out preview.mp4 --frames-sheet sheet.png [--from 3 --to 8]
python3 scripts/preview_plan.py plan.json --out edit_final.mp4 --final      # rendu 1080x1920 à livrer
```
Regarde `sheet.png` (Read), puis zoome sur les passages clés image par image
(`ffmpeg -ss 6 -t 0.8 -i preview.mp4 -vf "fps=15,scale=180:-1,tile=12x1" -frames:v 1 z.png`) et
**compare avec les mêmes passages des références** (même méthode). Checklist avant de livrer :
- [ ] le drop et les impacts tombent sur les temps (entends-le aussi : `--from` autour du drop) ;
- [ ] entre deux temps l'image est nette (pas de flou permanent, pas de « fantômes ») ;
- [ ] aucune bande noire, aucun bord vide, aucun visage coupé ;
- [ ] perso détouré propre (pas de bouts de décor), décor derrière repeint ;
- [ ] texte lisible, pas deux textes l'un sur l'autre (attention aux légendes déjà incrustées dans les clips) ;
- [ ] fin sur un temps fort, pas de noir à la fin. Corrige le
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
- Le perso doit être un **PNG détouré propre** : fais-le avec `scripts/cutout.py` (voir 3 bis) et
  vérifie `_check.png`. Ne livre jamais un détourage avec des morceaux de décor autour.
- **Scène perso (le plus beau rendu)** : `auto_plan.py --scene cut/<nom>_cutout.json` met le décor
  repeint (légèrement flou/assombri) + le perso posé exactement à sa place : il « sort » de l'image
  (+12 %), rebondit sur chaque temps (squash + petit à-coup), le décor prend les hits caméra →
  parallaxe. Comme le trou est repeint, rien de bizarre n'apparaît quand le perso bouge.
  À la main : calque décor (`size`, `x`, `y`, `"pivot": [540, 960]`) + calque perso (`size` = taille du
  PNG × même échelle, `"fit": "none"`, `"no_camera": true`).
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
