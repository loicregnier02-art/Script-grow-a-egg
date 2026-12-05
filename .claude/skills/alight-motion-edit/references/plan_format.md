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
`pivot` `[x, y]` (point écran autour duquel les zooms se font ; défaut : centre du calque, ou centre de
l'écran pour un média cadré automatiquement).

**Cadrage automatique** (image/vidéo en `fit: cover` sans `size`) : bandes noires incrustées rognées,
fenêtre centrée sur le perso, marge anti-bord (voir `scripts/framing.py`). Champs : `crop`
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

## Scène perso (`auto_plan.py --scene`)
Deux calques générés à partir de `cutout.py` : `SCENE FOND` (image sans le perso, trou repeint,
`size`/`x`/`y` calculés, `pivot` au centre de l'écran, léger flou + assombri) et `SCENE PERSO`
(`<nom>_perso.png`, `fit: none`, `size` = taille du PNG × la même échelle, posé exactement sur sa place,
`no_camera: true`, animé : sortie +12 %, `float`, `squash` + petit `hit` sur les temps).
