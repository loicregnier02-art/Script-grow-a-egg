# Format du plan JSON (entrée de build_am_xml.py et preview_plan.py)

```jsonc
{
  "title": "Soundman edit",          // nom du projet (le dossier/zip prend un nom sans accents)
  "fps": 30, "width": 1080, "height": 1920,
  "duration": 15.0,                  // secondes
  "audio": "song.mp3",               // pour la preview (et --with-audio) ; chemin relatif au plan
  "media_folder": "/storage/emulated/0/Download/Soundman_edit",   // optionnel (défaut: Download/<slug>)
  "bpm": 110, "drop": 4.06,          // infos (le drop sert aux temps "drop+0.5")
  "beats": [0.21, 0.76, ...],        // depuis beatmap.py -> permet "at": "b12"
  "hits":  [0.34, 0.52, ...],        // -> "at": "h3"
  "bookmarks": [4.06, 4.62, ...],    // repères dans la timeline AM (défaut: hits)
  "layers": [ ... ],                 // du BAS vers le HAUT
  "camera": [ ... ],                 // presets appliqués à tous les plans image/vidéo visibles à ce moment
  "fx": [ ... ],                     // presets d'effets sur un calque d'ajustement "FX GLOBAL" au-dessus
  "grade": "punchy"                  // étalonnage global : punchy | clean | dark | bw (ou liste d'effets fixes)
}
```

**Temps** : nombre en secondes, ou `"b12"` (12e temps), `"h3"` (3e impact), `"drop"`,
`"drop+0.5"`, `"b8-0.1"`. Tout est arrondi à l'image.

## Calques

Champs communs : `type`, `label`, `start`, `end`, `x`, `y` (centre, px depuis le haut-gauche ;
défaut = centre), `scale` (nombre ou `[sx, sy]`, 1 = taille de base), `rotation` (degrés),
`opacity` (0-1), `blend` (`screen`, `multiply`, `linear-dodge`, `overlay`, `darken`, `lighten`,
`color-dodge`, `color-burn`, `hard-light`, `soft-light`, `diff`, `exclusion`), `hidden`,
`anim` (liste de presets d'animation), `fx` (presets d'effets ou effets fixes),
`motion_blur` (tune ; défaut 1.5 pour image/vidéo/texte, `null` pour couper),
`mirror_edges` (Tile miroir ; défaut true pour image/vidéo), `no_camera` (ignore `plan.camera`),
`learned_fx` (noms de snippets appris dans `assets/effects_library/`), `note` (texte pour le guide),
`pivot` `[x, y]` (point écran autour duquel les zooms ET les rotations se font ; défaut : centre du
calque, ou le visage du sujet pour un média cadré automatiquement ; mets-le TOUJOURS sur le visage,
jamais en bas de l'écran : sinon les zooms vont vers les pieds).
`transition_in` : `"inset"` (le plan arrive en petit cadre qui grandit au-dessus du plan précédent
puis remplit l'écran — transition des refs, voir ci-dessous) ou `"strip"` (le plan s'ouvre depuis une
fine bande verticale ; les calques qui finissent à son début restent visibles 0.2 s de plus). Deux calques avec le même `pivot`
et les mêmes `anim` restent collés l'un à l'autre (décor + découpe).

**Cadrage automatique** (image/vidéo en `fit: cover` sans `size`) : bandes noires incrustées rognées,
fenêtre centrée sur le perso, **haut de la tête gardé dans l'écran** (`head_top` 0–1 dans la source
pour le forcer), marge anti-bord, et **zooms/rotations autour du perso** (pivot = son visage à
l'écran ; `pivot` pour le changer) — voir `scripts/framing.py`. Champs : `crop`
`[x0,y0,x1,y1]` (px source), `focus` `[fx,fy]` (0–1 dans la source), `frame_margin` (1.03 ; 1.06 si
bandes), `auto_frame: false` pour désactiver. Pour une vidéo, `in` sert aussi à analyser le bon passage.

| type | champs propres |
|---|---|
| `image` | `src` (fichier), `fit`: `cover` (remplit l'écran, défaut) / `contain` / `stretch` / `none`, `size` `[w,h]` px pour forcer |
| `video` | idem `image` ; `in` = début dans le clip source (s) pour la preview (dans AM : couper le clip) |
| `text` | `text`, `font` (Google Font, défaut Montserrat), `weight` (800), `size` (64), `color` `#AARRGGBB`, `align` (`center`), `wrap` (largeur px), `outline` (px, preview), `shadow` (preview), `style_note` |
| `rect` | `color` `#AARRGGBB` (blanc par défaut), `w`, `h` (défaut plein écran) |
| `adjust` | calque d'ajustement plein écran (Lift fill 0 + `fx`) |

## Presets d'animation (`anim` et `camera`)

`{"p": "zoom_punch", "at": "b8", "amount": 1.2}`. Les presets s'**additionnent** (position, rotation)
ou se **multiplient** (échelle, opacité) : un shake par-dessus un zoom fonctionne.

| preset | paramètres (défauts) | effet |
|---|---|---|
| `zoom_in` | start, end, amount=1.15, ease='inout' | zoom avant lent |
| `zoom_out` | start, end, amount=1.15, ease='inout' | zoom arrière lent |
| `zoom_punch` | at, amount=1.25, dur=0.35, ease='expo_out' | saut d'échelle sur le beat, retour à 1 |
| `zoom_pulse` | at, amount=1.12, dur=0.3, ease='overshoot' | bosse douce avec rebond |
| `zoom_transition_out` | at, amount=1.8, dur=0.3, ease='expo_in' | plan SORTANT : zoom qui accélère et finit sur la coupe `at` |
| `zoom_transition_in` | at, amount=1.8, dur=0.35, ease='expo_out' | plan ENTRANT : part de `amount`, atterrit à 1 |
| `velocity_zoom` | start, end, amount=1.35, ease='velocity' | zoom lent-RAPIDE-lent |
| `shake` | at, dur=0.4, amp=28, rot=2.5, step=None (2 images), decay=True, seed=None | secousse position (px) + rotation (°) |
| `hit` | at, amp=70, rot=5, dur=0.2, zoom=1.06, seed | **impact de beat des références** : à-coup violent une clé par image (position + rotation alternées), mort en ~6 images, + petit zoom punch. Avec le motion blur → images d'impact floues puis image nette |
| `burst` | at, amp=120, rot=7, dur=0.2, zoom=1.0, seed | rafale de shake forte (sur une coupe) = `hit` plus fort |
| `zoom_settle` | at, amount=1.7, deg=0, dur=0.5, ease='expo_out' | **atterrissage** des références : le plan arrive à `amount` incliné de `deg`° et se pose à 100 % / 0° (rotation un peu plus lente) |
| `push` | at, amount=1.16, dur=0.32, deg=0, ease='expo_out' | poussée : zoom avant qui RESTE (pas de retour) |
| `zoom_steps` | beats (liste de temps ou `"b12"`), step=0.07, snap=2 (images), deg=0, ease='expo_out', max_zoom=1.3 | **zoom en paliers** : sur chaque temps l'image avance de `step` en `snap` images et reste (100 → 107 → 114 %), sans dépasser `max_zoom` ; `deg` = petite bascule alternée à chaque palier |
| `rock` | start, end, beats=None, period=0.46, deg=10, zoom=0.14, seed | balancement sur les temps : rotation ±deg alternée + respiration d'échelle, aller-retour Ease In-Out (`beats` = liste de temps, sinon `period`) |
| `impact` | at, amount=1.22, amp=30, dur=0.4, rot=3 | zoom punch + shake (plus mou que `hit`) |
| `wiggle` | start, end, amp=6, rot=0.8, step=0.12, seed=1 | caméra à l'épaule continue |
| `slide_in` | at, dur=0.3, frm='left', dx=None, dy=None, ease='expo_out' | arrive d'un côté (left/right/top/bottom) ou d'un décalage px |
| `slide_out` | at, dur=0.3, to='right', dx=None, dy=None, ease='expo_in' | sort ; `at` = moment où il est sorti (la coupe) |
| `drift` | start, end, dx=0, dy=-40, ease='linear' | glissement lent (image jamais figée) |
| `spin_in` | at, dur=0.4, deg=-180, amount=0.3, ease='expo_out' | entrée en tournant + zoom |
| `spin_out` | at, dur=0.35, deg=180, amount=0.3, ease='expo_in' | sortie en tournant |
| `tilt` | at, deg=6, dur=0.45, ease='overshoot' | coup de rotation puis retour |
| `fade_in` | at, dur=0.4, ease='out' | opacité 0 → 1 |
| `fade_out` | at, dur=0.4, ease='in' | opacité 1 → 0 (`at` = invisible) |
| `flash` | at, dur=0.25, peak=1.0, ease='out' | pour un `rect` blanc/noir : apparaît sur le beat puis s'efface |
| `pop_in` / `pop_out` | at, dur=0.35/0.3 | apparition overshoot / disparition anticipation |
| `squash` | at, amount=0.18, dur=0.45 | squash & stretch |
| `jump` | at, height=180, dur=0.55, squash=0.15 | saut complet avec squash |
| `breathe` | start, end, amount=0.025, period=1.8 | respiration |
| `float` | start, end, amp=14, period=2.2 | flotte haut/bas |
| `sway` | start, end, deg=3, period=2.0 | balancement de rotation |
| `walk` | start, end, step=0.28, bob=12, deg=2.5 | marche (rebond + bascule) |
| `tv_off` | at, dur=0.3 | extinction TV (ligne puis point) ; `at` = fin |
| `keys` | prop (`pos`/`scale`/`rot`/`opacity`), keys `[[t, valeur, ease], …]` | keyframes libres : `pos` en décalage px `[dx,dy]`, `scale`/`opacity` en facteur, `rot` en degrés ajoutés |

## Presets d'effets (`fx`)

Sur un calque : `"fx": [{"p": "dblur", "at": "b4", "strength": 0.2, "angle": 0}]`.
Globaux (tout l'écran) : `plan.fx`. Effet fixe : `{"effect": "vignette", "strength": 0.6}`.

| preset | paramètres (défauts) | effet AM |
|---|---|---|
| `flash` | at, dur=0.25, strength=1.0 | Exposure 0 → strength → 0 |
| `dark_hit` | at, dur=0.2, strength=-0.6 | Exposure négative (coup sombre) |
| `dblur` | at, dur=0.22, strength=0.2, angle (0 ou 90 : sens du flou, à vérifier dans l'app ; un seul angle par calque, le dernier gagne) | Directional Blur |
| `zoomblur` | at, dur=0.25, strength=0.08 | Zoom Blur |
| `blur_in` / `blur_out` | at, dur=0.4/0.3, strength=0.6 | Gaussian Blur → 0 / 0 → |
| `rgb` | at, dur=0.25, strength=0.12 | RGB Separation |
| `glitch` | at, dur=0.25, mag=260 | Random Displace (bandes) centré sur `at` |
| `shake_fx` | at, dur=0.35, mag=120 | effet Shake d'AM |
| `bw` | start, end | Saturation -1 |
| `stretch` | at, dur=0.3, scale=1.7 | Stretch |
| `wave` | at, dur=0.4, mag=6 | Wave Warp |
| `spinblur` | at, dur=0.3, angle=8 | Spin Blur |
| `bend` | at, angle=25, dur=0.35, back=0.3, start=0.25, origin='bottom', ease='expo_out', back_ease='overshoot' | **Bend (Plier)** : angle 0 → `angle` en `dur` → 0 en `back`. `origin` = côté fixe (`top`/`bottom`/`left`/`right` = l'articulation), `start` = où commence la courbure (0-1) |
| `bend_keys` | keys `[[t, angle, ease], …]`, start=0.25, origin='bottom' | Bend animé par clés libres |

**Bend dans l'XML** (écrit directement, syntaxe de la définition de l'effet dans l'app,
`assets/effects/bend.xml` de l'APK) : id `com.alightcreative.effects.bendwarp`, paramètres
`originType` (int : 0 gauche, 1 droite, 2 haut, 3 bas — défaut 3), `amount` (float, = Angle −180…180,
animé), `offset` (float 0–1, = Début), `oppositeType` (int : 0 figé, 1 plie pareil, 2 plie à l'inverse
= Avant le début), `highLimit` 0.75 / `lowLimit` 0.25 (Tune Head / Tail). Le preset traduit
`angle` → `amount`, `start` → `offset`, `origin` → `originType`. Effet **Premium** (abonnement AM),
comme `zoomblur`, `wave`, `spinblur` : le guide donne l'alternative sans abonnement.
La preview simule le pliage (arc de cercle depuis le côté fixe).

**Interdit sur une partie découpée** (bras, tête…) : `sway`, `tilt`, `spin_in/out`, `wiggle`, `walk`,
`keys` sur `rot`, ou des `anim` différentes de celles de son fond → la vérification du plan
(`am_core.lint_plan`, lancée par la preview et le build) les refuse : une partie se plie (`bend`),
elle ne tourne pas.

Effets fixes disponibles (`"effect": nom` + paramètres) : `tile`, `motionblur`, `exposure`, `dblur`,
`zoomblur`, `gaussianblur`, `rgbsep`, `shake`, `glitch`, `saturation`, `brightcont`, `vignette`,
`stretch`, `wave`, `oscillate` (mouvement en boucle : angle, freq, mag), `swing` (rotation en boucle :
freq, a1, a2), `spinblur`, `hueshift`, `sharpen`, `lift`. Paramètres et ids : `EFFECTS` dans `scripts/am_core.py`.

## Règle importante pour les nouveaux presets
Un preset d'effet doit commencer ET finir à 0 (valeur neutre) : les valeurs sont tenues avant la
première et après la dernière keyframe, et le calque FX GLOBAL dure tout l'edit.

## Étalonnage (`grade`)
| nom | effets (calque d'ajustement « ETALONNAGE ») |
|---|---|
| `punchy` | Contraste +0.12, Saturation +0.18, Netteté 0.18, Vignette 0.35 — le look anime net des références |
| `clean` | Netteté 0.12, Saturation +0.08 |
| `dark` | Luminosité −0.06, Contraste +0.2, Saturation −0.15, Netteté, Vignette forte |
| `bw` | Noir & blanc contrasté + netteté |

## Transition INSET (`"transition_in": "inset"`)
Mesurée sur la vidéo de référence des transitions : 0.4 s avant la coupe, le plan suivant apparaît en
**petit cadre** (26 % de l'écran, centré, un peu plus bas que le milieu, flou 0.12 s), grandit vite
puis ralentit jusqu'à ~52 % (Ease Out) pendant que le plan actuel **continue derrière**, puis remplit
l'écran en **3 images** (Ease In expo + flou de mouvement). Le calque cadre (`INSET -> …`) est créé
automatiquement : même média, même passage vidéo (`in` − 0.4 s), **même cadrage** (`frame_with`),
pivot au centre de l'écran, `no_camera`, pas de Tile miroir ; il finit pile au début du plan. Pour une
scène découpée, le cadre montre l'image d'origine (perso compris) et s'arrête avant que la découpe
n'apparaisse. Ne la fabrique pas avec des rectangles / masques à la main.

## Scène perso / partie (`auto_plan.py --scene`)
Deux calques générés à partir de `cutout.py` : `SCENE FOND` (image avec la découpe repeinte par LaMa,
`size`/`x`/`y` calculés pour mettre le visage dans le haut-milieu de l'écran, `pivot` = le
**visage** du perso (`focus` du json), NI flou NI assombri ; jamais l'image d'origine = fantôme) et `SCENE PERSO` /
`SCENE PARTIE` (`<nom>_perso.png`, `fit: none`, `size` = taille du PNG × la même échelle, posé
exactement sur sa place, **même pivot et mêmes mouvements de caméra que le fond** → collés, rien ne
dépasse ; animé par l'effet `bend` sur des temps irréguliers : ±22° pour une partie avec `start` 0,
±10° pour un perso entier avec `start` 0.35, `origin` = `bend_origin` du json).

## Profil des références (`auto_plan.py --profile profile.json`)
`review_edit.py --refs … --save-profile profile.json` mesure les refs ; `auto_plan.py --profile` en
déduit : temps par plan (`every`), part des mesures secouées (`shaken`), force des à-coups
(`amp_scale`) et des rotations (`rot_scale`), étalonnage (saturation/netteté au niveau des refs).
`plan["_phrases"]` montre les mesures secouées (`#`) et calmes (`.`) choisies.
