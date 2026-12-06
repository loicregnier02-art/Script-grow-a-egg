# Style guide — edits « intro meme → beat drop »

Analyse des 4 références fournies par l'utilisateur (edits anime/cartoon signés « -INASTRATTO- »),
mesurée avec `analyze_reference.py` + `beatmap.py` et vérifiée image par image.

## 1. Les 4 références en bref

| Réf | Format | BPM | Drop | Contenu |
|---|---|---|---|---|
| Road Runner / Coyote | 1:1 576² | 167 | ~4.9 s | Intro dessin au trait sur fond blanc + texte meme « Are ya winning, son? », porte qui s'ouvre, bombe ; drop → Coyote + horloges, carte de visite, « BEEP BEEP », équations, fusée en flou de mouvement, fin TV off |
| JoJo référence GTA VI | 1:1 576² | 103 | ~5.8 s | Titre « JOJO REFERENCE IN GTA VI » qui sort du noir, capture du jeu + cercle rouge, comparaison avec l'artwork ; drop flash blanc → affiches style GTA, modèle 3D, carte « FOLLOW », glitch RVB étiré, flash, TV off |
| JoJo « WHERE IS HE GOING? » | 4:5 576×720 | 103 | ~4.7 s | Intro sombre + légende, fumée ; drop par glitch en bandes → perso qui marche (dos), lignes de vitesse, passage **manga noir & blanc tramé (halftone)**, silhouette noire avec **contour lumineux**, étirements de pixels, fin coucher de soleil + TV off |
| JoJo « SOUNDMAN… PICKY EATER » | 4:5 576×720 | 110 | ~6.6 s (visuel) | Légende blanche grasse au centre-bas sur 2 lignes, intro calme coupée sur les répliques ; drop par glitch → gag (barre d'inventaire Minecraft), zooms très flous, perso + stand, étirements verticaux, flash blanc, TV off |

## 2. Structure type (à reproduire)

```
0 s ─ INTRO (3–6 s) ──────────────┬─ MONTÉE (0.3–0.5 s) ─┬─ DROP ─┬─ CORPS (6–12 s) ─────────────┬─ FIN (0.5 s)
 fondu depuis le noir (0.3 s)     │ zoom qui accélère     │ flash  │ 1 plan / 2 temps (≤130 BPM)  │ dernier impact
 légende meme (texte blanc gras,  │ + flou / glitch       │ blanc  │ 1 plan / 4 temps (>130 BPM)  │ flash blanc
 contour/ombre noire)             │ (expo in)             │ glitch │ 1 IMPACT par temps           │ TV OFF (ligne
 plans calmes, léger push-in      │                       │ zoom   │ (1 sur 2 si > 140 BPM)       │ → point)
 coupe éventuelle sur un 1er temps│                       │ blur   │ flash léger sur chaque mesure│ FIN SUR UN TEMPS
```

Mesures sur les références (coupes et shakes détectés, alignés sur la musique) :
- après le drop, un shake/impact tombe **à 0–2 images d'un temps** dans 90 % des cas ;
- 103–110 BPM → un impact **à chaque temps** (~0.55–0.58 s) ; 167 BPM → **un temps sur deux** (~0.7 s) ;
- durée moyenne d'un plan : **1.7–2.4 s** (3–4 temps) ; les plus courts 0.1 s (flash/glitch) ;
- chaque coupe forte s'accompagne d'un flash (exposition +0.3 à +1) et/ou d'un flou de mouvement ;
- **anatomie d'un impact** (vue image par image) : sur le temps, 4–6 images d'à-coups violents
  (décalage mesuré 10–30 px sur une vignette de 96 px ≈ **60–300 px à 1080**, rotation de plusieurs
  degrés) étalés par le motion blur, puis l'image redevient **nette et presque immobile** jusqu'au
  temps suivant. Pas de flou permanent, pas de shake qui traîne.

### Mesures caméra image par image (`motion_curves.py`, 4 références vs un edit raté)
| Mesure | Références | Edit raté (v5) |
|---|---|---|
| images calmes (quasi immobiles) | **21–39 %** | 51 % |
| arrivée d'un plan (« atterrissage ») | zoom **140–190 % → 100 %** en 12–18 images (expo out) + rotation **20–32°** qui se pose en 13–21 images | aucun |
| push-in | +15–20 % en 9–10 images, puis reste | aucun |
| balancement | rotation ±16–23° et zoom ±20–60 % aller-retour, un sens par temps | aucun |
| shakes | rafales de 3–9 images, 6–28 % de la largeur / image, **irrégulières** (pas sur tous les temps) | le même punch identique à chaque temps, à-coup médian 2.8 % |
| sortie de plan | zoom +63–71 % en 14–20 images (expo in) | — |

### Grammaire d'ensemble (courbes `motion_curves.py --plot` des 4 refs vs edit v6)
- **Shakes en phrases** : par temps après le drop (`#` secoué, `.` calme), refs
  `.#####...######`, `##################`, `...#.#...###############`, `#################` →
  des blocs continus, chaque temps d'un bloc secoue vraiment ; v6 : `##.###.##.######..##.#.#`
  (haché, des temps faibles « oubliés » au milieu).
- **Pas de modèle répété** : v6 = pic de zoom de sortie + atterrissage + shakes identiques à chaque
  plan, toutes les 1.8 s. Les refs mélangent coupes sèches, atterrissages LONGS (la traîne dure
  presque tout le plan), paliers de zoom qui tiennent (ref ea27 : +X % à chaque temps), balancement
  lent et sinusoïdal (ref 23e6), zooms de sortie seulement parfois.
- **Le perso entier, la tête dans le cadre** : les refs montrent le perso en entier (plan large qui
  zoome) ; v6 coupait des têtes et zoomait sur une épaule.
- **Look** (médianes refs) : saturation 72–97, contraste 58–72, netteté 5.5–9.6 → pas de « punchy »
  sur-saturé / sur-accentué par défaut : `--profile` règle l'étalonnage sur les refs.

→ Un plan = une **phrase** : atterrissage → push et/ou balancement → shakes sur quelques temps →
sortie zoomée. Chaque plan a une recette différente (`auto_plan.py` tire au sort sans répéter, `--seed`).

## 3. Vocabulaire visuel → technique AM → preset

| Ce qu'on voit | Technique Alight Motion | Preset du plan |
|---|---|---|
| Zoom qui « tape » sur le beat | Échelle : 100 → 115-130 % en 1 image, retour 100 % en 0.25-0.4 s (Ease Out fort) + Motion Blur | `zoom_punch` |
| Arrivée d'un plan qui « atterrit » | Échelle 160-190 % → 100 % et Rotation ±18-30° → 0 en 0.45-0.6 s (Ease Out expo) ; Motion Blur | `zoom_settle` |
| Poussée vers le perso | Échelle 100 → 112-120 % en ~0.3 s, puis reste | `push` |
| Balancement sur les temps | Rotation ±7-11° alternée + échelle +14 % (aller-retour Ease In-Out) à chaque temps | `rock` |
| Rafale de shake sur une coupe | position ±85-110 px / rotation ±2,5-3,5° à chaque image pendant ~6 images | `burst` |
| Impact de beat | Keyframes de position ±40-90 px et rotation ±3-5° **à chaque image** pendant 4-5 images, côtés alternés, amplitude qui meurt vite ; Motion Blur fort. Sur les temps forts et ~la moitié des autres, PAS tous | `hit` |
| Bras / tête / perso qui bouge | **Effet Bend (Plier)** sur la partie découpée : côté fixe = articulation, angle 0 → 15-30° → 0 sur un temps. Se plie en arc au lieu de tourner d'un bloc | fx `bend` |
| Le plan suivant arrive en **petit cadre qui grandit** (vidéo de réf. des transitions) | Copie du plan suivant au-dessus : 0.4 s avant la coupe, échelle 26 % → 52 % (Ease Out, plan actuel visible derrière, léger flou à l'apparition) → 100 % en 3 images sur la coupe (Ease In expo + Motion Blur), même cadrage que le plan suivant | `"transition_in": "inset"` |
| Le plan s'ouvre depuis une **bande verticale** au centre | Échelle X 4 % → 100 % en 0.2 s (Ease Out expo) + flou directionnel horizontal ; plan précédent visible sur les côtés | `"transition_in": "strip"` |
| Image qui tremble longtemps (grondement) | Keyframes de position ±15-35 px et rotation ±1-3° toutes les 2 images (ou effet Shake) | `shake` / `shake_fx` |
| Plan qui arrive en zoom / « traverse » l'image | Plan sortant : échelle → 160-180 % (Ease In fort) ; plan entrant : 170 % → 100 % (Ease Out fort) ; Motion Blur fort | `zoom_transition_out` + `zoom_transition_in` |
| Plan qui glisse (whip pan) | Position : ±largeur → 0 en 0.25-0.3 s (Ease Out fort) ; Motion Blur + Tile miroir | `slide_in` / `slide_out` |
| Image découpée en bandes qui glissent | Random Displace (mag 0 → 250-320 → 0 en 0.25 s) + séparation RVB | fx `glitch` + `rgb` |
| Pixels étirés verticalement/horizontalement | Stretch (échelle 1 → 1.6-1.7 → 1) ou Directional Blur fort | fx `stretch`, `dblur` |
| Flash blanc | Exposition 0 → +1 / +1.4 → 0 (0.2-0.35 s) sur calque d'ajustement, ou solide blanc en opacité | fx `flash` / preset `flash` sur un `rect` blanc |
| Flou d'entrée/sortie | Gaussian Blur 0.35-0.6 → 0 | fx `blur_in` / `blur_out` |
| Zoom radial (flou vers le centre) | Zoom Blur 0.05-0.1 | fx `zoomblur` |
| Rotation sèche style caméra | Rotation 0 → 6-10° en 1 image, retour avec overshoot | `tilt` |
| Plan qui tourne en entrant | Rotation -120/-180° → 0 + échelle 0.3/0.6 → 1 | `spin_in` / `spin_out` |
| Passage noir & blanc | Saturation -1 (+ contraste) ; halftone dans l'app | fx `bw` |
| Image jamais figée | Drift (position ±25-40 px sur la durée du plan) ou zoom lent 100 → 108 % | `drift`, `zoom_in` |
| Fin « télé qui s'éteint » | Échelle (104 %, 0.6 %) en 0.15 s puis (0 %, 0.6 %) ; flash juste avant | `tv_off` + fx `flash` |
| Légende meme | Texte blanc, gras (Montserrat/Impact 800), contour noir 6-8 px + ombre, 2 lignes centrées au 1/3 bas | calque `text` |
| Silhouette avec contour lumineux, glow | Effets Glow / Inner Glow / Edge (dans l'app) | note + `learned_fx` |
| Trame manga (halftone) | Effet Halftone (dans l'app) + noir & blanc | `bw` + note |
| Bandes noires / cadre qui bouge | Solides noirs en haut/bas qui glissent, ou plan plus petit que l'écran qui glisse | `rect` + `slide_in` |

## 4. Intensités (valeurs pour 1080 px de large)

| Paramètre | Doux | Normal (références) | Hype |
|---|---|---|---|
| zoom punch | 108 % / 0.4 s | 114-122 % / 0.3 s | 130 % / 0.25 s |
| atterrissage `zoom_settle` | 140 %, 12° | 160-190 %, 18-30° | 210 %, 40° |
| `burst` (coupe) | 70 px, 4° | 110-140 px, 6-8° | 180 px, 10° |
| `hit` amplitude | 35 px, 2.5° | 40-60 px / 3° (temps), 75-95 px / 5° (temps fort) | 120 px, 8° |
| `bend` angle | 10° | 20-25° (partie), 10° (perso entier) | 35° |
| durée `hit` | 0.15 s | 0.17-0.2 s (5-6 images) | 0.25 s |
| zoom de transition | 140 % | 160-180 % | 220 % |
| flou directionnel (whip seulement) | 0.1 | 0.18 | 0.25 |
| flash (exposition) | 0.2 | 0.3 / 4 images (mesure), 1.0 / 6 images (drop) | 1.4 |
| glitch (random displace mag) | 120 | 260-320 | 500 |
| Motion Blur `tune` | 1.0 | 1.5-1.9 | 2.0 |

`auto_plan.py --intensity 0.6` ≈ doux, `1.0` = références, `1.4` ≈ hype.

## 5. Règles d'or
1. **Tout sur le beat.** Coupes et impacts sur les temps (`b…`) ou les kicks (`h…`). Une transition
   se *termine* sur le temps (le zoom de sortie finit sur la coupe, le plan entrant démarre dessus).
2. **Contraste calme / violent.** L'intro est lente et lisible (on doit lire la légende) ; tout explose au drop.
3. **Calme ≠ figé.** ~25-35 % des images sont calmes ; le reste est porté par des mouvements
   variés (atterrissage, push, balancement, rafales). Jamais le même punch répété mécaniquement.
   Aucun flou ne doit rester affiché (tout effet de flou revient à 0).
4. **Pas de bord noir.** Tile avec Miroir ON sur chaque média qui bouge (le plan le met d'office).
5. **Motion Blur sur tout ce qui bouge vite** (effet en dernier dans la pile).
6. **Varier les transitions** : zoom → slide → glitch → slide → zoom → spin… jamais 3 fois la même.
7. **Le meilleur plan sur le drop**, le 2e meilleur à la fin.
8. **Légende** : courte, en MAJUSCULES, 2 lignes max, visible 3-6 s, disparaît au drop.
9. **Fin propre** : la dernière image tombe sur un temps fort → flash → extinction TV (0.3 s). Pas de noir qui traîne.
10. **Découpe seulement si on anime**, et seulement la partie animée ; elle se plie (Bend), le décor
    derrière est repeint (LaMa). Pas de perso agrandi qui « sort » de l'image.
11. **Signature** discrète (30 px, 50 % d'opacité, bas de l'écran) si l'utilisateur en veut une.

## 6. Ordre des effets sur un calque média (comme dans les exports AM réels)
`Tile (miroir)` → effets de déformation/oscillation (Swing, Oscillate, Wave) → couleur
(Exposure, Saturation) → `Motion Blur` en dernier.
Calque d'ajustement : `Lift (fill 0)` en premier, puis Glitch, Directional Blur, Exposure, Gaussian Blur...

## 7. Défauts constatés sur un edit raté (à ne jamais refaire)
Diagnostic d'un edit généré par une ancienne version du skill, comparé aux références :
| Défaut | Cause | Correction (maintenant automatique) |
|---|---|---|
| Beats décalés de ~0.2 s, drop au mauvais endroit | grille de tempo calée sur les contretemps | `beatmap.py` cale la grille sur les kicks et trouve le drop par l'énergie soutenue |
| Edit flou en permanence après le drop | un `blur_out` restait à sa valeur max | tout preset d'effet revient à 0 |
| Shakes mous, « laiteux », images fantômes | shake 22 px sur 0.3 s + flou directionnel à chaque temps + motion blur à 4 sous-images | preset `hit` (à-coup violent court) ; rendu motion blur adaptatif |
| Bandes noires sur les côtés | bandes incrustées dans la source, gardées par le cadrage | `framing.py` rogne les bandes |
| Têtes coupées | recadrage 9:16 centré au lieu de suivre le perso | focus sur le perso (IA) |
| Perso détouré avec des morceaux de décor, trou vide derrière | détourage grossier, pas de fond repeint | `cutout.py` (fragments supprimés, bord nettoyé, décor repeint) + `--scene` |
| Zooms/shakes « pas comme les refs » : le même punch à chaque temps | recette unique répétée | phrases de caméra mesurées (`zoom_settle`, `push`, `rock`, `burst`), shakes irréguliers |
| Découpe qui dépasse, tout le perso découpé pour rien, perso agrandi décalé | rembg sur une case manga chargée + « pop » +12 % | SAM sur une zone précise, `--part` (seulement ce qui bouge), découpe collée au décor (même échelle, même caméra) |
| Décor repeint « bras arraché » | repeint OpenCV qui étale les couleurs | repeint IA LaMa |
| Bras qui tourne comme un morceau collé | rotation d'un bloc | effet **Bend** depuis l'articulation |
| Shakes hachés (un temps sur deux), tous les plans construits pareil | hit au hasard (55 %) par temps, même recette de transition partout | phrases de mesures secouées/calmes selon `beat_busy`, transitions tirées au sort avec ~1/3 de coupes sèches, `zoom_steps`, atterrissages longs |
| Génériques / sous-titres japonais dans l'intro | passage du clip choisi sans regarder le texte | `quality.text_score` : `best_in` évite les passages avec texte ; `review_edit.py` le signale |
| Tête coupée, zoom sur une épaule | cadrage centré + zooms autour du centre de l'écran | `framing.py` garde le haut de la tête (`head_top`), zooms et rotations autour du perso (pivot) |
| Plan final cramé jaune/blanc | étalonnage `punchy` + flash sur une image déjà claire | étalonnage du profil des refs, `punchy` adouci, flashs seulement sur les coupes ; `review_edit.py` mesure l'image cramée |
| Image molle, délavée | upscale sans netteté, pas d'étalonnage | étalonnage `punchy` (contraste, saturation, netteté, vignette) |
| 1.5 s de noir à la fin | durée = longueur du son | fin calée sur un temps fort + TV off |
| Personnage « laissé derrière » (fantôme) quand la découpe bouge | image d'origine (ou fond mal repeint) sous la découpe | décor = `_fond.png` repeint, jamais l'original ; `cutout.py` repeint plus large si le fond ressemble encore au perso ; `lint_plan` bloque un plan avec l'original sous la découpe |
| Parties du corps qui tournent, « on dirait qu'on les arrache » | `sway`/`tilt`/rotation sur un bras découpé ; Bend jamais écrit dans l'XML | Bend écrit dans l'XML avec la vraie syntaxe (`bendwarp`, `originType`/`amount`/`offset`) ; `lint_plan` interdit toute rotation propre d'une partie |
| Transitions « petit cadre » ratées (cadre vide jaune, mauvaise image, pas de croissance) | fabriquées à la main avec des rectangles | `"transition_in": "inset"` : calque cadre automatique, même média, même cadrage, croissance mesurée sur la ref |
| Zoom sur les pieds du perso | zooms d'une scène autour du centre de l'écran + zooms empilés qui tiennent | pivot = visage (`focus` de cutout.py), `zoom_steps` plafonné (`max_zoom` 1.3), `lint_plan` signale zoom tenu > 145 % et pivot bas |
| Qualité « pas ouf » | preview livrée en demi-résolution, trop de flou de mouvement (36 % d'images floues), rotations des à-coups trop fortes | preview pleine résolution par défaut (`--fast` = brouillon), motion blur 1.3–1.4, `burst` 85–110 px / ≤3,4°, `hit` ≤1,5° |
