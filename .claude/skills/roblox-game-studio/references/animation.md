# Animations R6 (combat, cinématiques, invocations) — niveau "battlegrounds"

C'est la partie la plus jugée par l'utilisateur. Avant d'animer, **regarde** :
`images/ref_anim_r6_boxing_sheet.jpg` (combat R6 pro), `images/ref_combat_anim_frames.jpg` (grabs/slams),
`images/ref_anim_vfx_sheet_2.jpg`, `images/ref_anim_vfx_sheet_3.jpg`, et l'anti-référence
`images/antiref_bad_output_sheet.jpg` (ce qu'il ne faut PAS produire : persos raides, membres collés).

## Outil : `scripts/tools/rbx_anim.py`

```
python3 rbx_anim.py spec.json OUT --sheet --video        # 1 anim -> .rbxmx + planche PNG + mp4 30 fps + contrôle sol
python3 rbx_anim.py --scene scene.json OUT               # plusieurs acteurs (attaquant + victime, invocateur + invoqué)
ffmpeg -v error -i OUT/X.mp4 -vf "fps=4,scale=360:-1,tile=5x3" -frames:v 1 OUT/X_sheet.png   # puis Read
```
- Le spec (docstring du script) : `keyframes` avec `t`, `use` (pose(s) de `poses_r6.json`), `mirror`, `pose`
  (surcharges), `ease` ("Cubic/In"…), `air` ; `markers`. Articulations collantes ; non citées = non animées.
- **Auto-plant** : chaque clé au sol corrige la hauteur du Torso pour que le pied le plus bas touche le sol.
  `"air": true` pour les sauts, projections, invocations qui sortent du sol (le preview cache ce qui est sous le sol).
- Le rapport "contact sol" doit dire OK. Toujours lire la planche/vidéo avant de livrer, corriger, régénérer (max 2 itérations).
- Bibliothèque `poses_r6.json` (42 poses, toutes déjà "détachées") — classiques : Rest Idle Guard JabExtend WindUp
  CrossExtend Uppercut Hook KickFront KickSide Block HitFront HitBig LieBack Kneel SuperLand Crouch AirTuck Dash Grab
  LiftOverhead Slam CommandForward SummonRaise PowerUp SwordReady SwordOverhead SwordSlashEnd ;
  **IK (reach/twist, style vidéos de réf)** : CrossGuard ForearmBlock DoubleWindUp Backhand HammerUp HammerDown
  ElbowStrike HighKick SideKick AxeKickUp Lunge ChargeLow DownedSit Stagger.
  **Compose** (`"use": ["Guard", "JabExtend"]`) et surcharge ; ajoute une pose à la lib plutôt que répéter des chiffres.
- Exemples testés : `anim_examples/brawler_*.json` (**le modèle à suivre**, rendu : `images/example_anim_brawler_frames.jpg` : garde croisée → double armé → revers →
  marteau à deux mains → high kick qui lance la victime, qui finit assise au sol), `anim_examples/combo_*.json`
  (boxe), `anim_examples/summon_*.json` (invocation : lanceur main levée, soldat qui sort du sol, marqueurs `Circle`, `Arise`, `Land`, `EyesGlow`).

Repère (espace parent, degrés, CFrame.Angles X,Y,Z ; studs) : bras/jambe `rx+` = vers l'avant/haut (90 = tendu
devant, 180 = au-dessus) ; Right `rz+` / Left `rz-` = écarter ; Torso `rx-` = pencher en avant, `ry+` = tourner à
gauche, `pos` = déplacer tout le haut du corps ; Head `rx-` = baisser la tête.

## La règle R6 : on ne PLIE pas, on DÉPLACE et on TOURNE les pièces

R6 = 6 blocs rigides, ni coude ni genou. Un animateur R6 pro ne cherche pas à plier : il **décroche** le bloc de son
socket, le **place** où la main/le pied doit être, et le **fait pivoter sur lui-même** pour montrer sa face plate.
L'utilisateur l'exige : "au lieu de plier, déplacer les parties ; décoller le bras du torse ; le bras va se tourner".

**Outil : `reach` (IK) — pense en "où va la main", pas en angles.**
```json
"Right Arm": {"reach": [0.3, 0.6, -3.2]}                 // direct : poing loin devant, bras décroché de l'épaule
"Left Arm":  {"reach": [0.9, 1.1, -1.2], "twist": 90}    // avant-bras croisé DEVANT le visage, face plate vers l'ennemi
"Right Leg": {"reach": [0.5, 0.5, -2.4], "twist": 20}    // high kick (pied à hauteur de torse)
"Right Arm": {"reach": [2.6, 0.6, 1.4], "twist": 40, "max": 1.4}   // armé large derrière, décroché jusqu'à 1.4 stud
```
- Espace **Torso** : centre du torse = 0, +X = droite du perso, +Y = haut, **-Z = devant**. Épaules à y 0.5..1, hanches y -1.
  Bras = 2 studs, jambe = 2 studs : une cible à > 2 studs de l'épaule ⇒ le bloc se décroche (limité par `max`, défaut 1 stud).
- `twist` (degrés) = rotation du bloc **autour de sa longueur** : 60-90° pour les gardes/blocages (on voit la face large),
  30-50° sur les coups (effet de vrille), signe opposé sur l'autre bras. Marche aussi avec `rot`.
- `mirror` inverse automatiquement reach.x et twist.
- **Croiser la ligne médiane** est normal (bras gauche à x +0.9 devant le torse) ; les blocs peuvent **s'interpénétrer**
  légèrement (bras dans le torse, avant-bras l'un dans l'autre) : en R6 ça se lit comme de la profondeur, pas comme un bug.
- Torse : grosses valeurs (`rx` ±20-35, `ry` ±40-70, `rz` ±10-25, `pos y` -0.3..-1.2) — c'est lui qui vend le mouvement.
- Jambes en appui : `rot [±25-40, 0, ±20-40]` + `pos [±0.1, 0.2-0.3, 0]` (la jambe remonte dans la hanche = genou plié).

Contrôle qualité d'une clé (refais-la si un point échoue) :
1. au moins un membre décroché (`pos` ≠ 0 ou `reach` loin) et un membre avec `twist` ;
2. bras asymétriques, jamais pendants le long du corps ;
3. torse tourné/penché ≥ 15° ; silhouette lisible de face ET de profil sur la planche ;
4. coups : la main/le pied finit **dans** la hitbox de la victime (≈ 3-4 studs devant), pas à côté.

## Ce que montre la référence boxe (à reproduire)

- **Posture basse et large en permanence** : Torso `pos y -0.2..-0.8`, jambes très écartées (stance "sumo"),
  torse penché en avant (`rx -12..-25`) et tourné 25-50° (`ry`) vers l'adversaire, tête contre-tournée.
- **Silhouette lisible** : bras jamais le long du corps, toujours asymétriques (un devant le visage, l'autre armé).
- **Coups** : anticipation 0.08-0.15 s (bras qui recule, torse qui tourne à l'opposé) → impact en 1-2 frames (0.04-0.06 s,
  `Constant` ou `Cubic/In`) → tenue 0.06-0.1 s (pose dépassée : torse +10-15° de plus, bras +0.2 stud) → retour `Cubic/Out` 0.15-0.25 s.
- **Le corps entier frappe** : torse qui avance (`pos z -0.4..-0.8`), jambe arrière qui pousse, hanches qui tournent.
- **Victime** : recul immédiat (pas de délai), tête rejetée (`Head rx +25-30`), bras qui s'écartent, torse plié en arrière,
  pied qui glisse ; gros coup = `HitBig` + `air` + knockback.
- **Combo comptés** (x1…x10, "double block break") : chaque coup alterne bras/côté (`mirror`) et varie la hauteur
  (crochet, uppercut, direct) ; le dernier est plus lent à l'anticipation et beaucoup plus fort (VFX + hit-stop).
- **Caméra proche** sur le coup final (plan serré visages / poings) ; décor désaturé gris pour faire ressortir les VFX blancs.
- **Poings enveloppés d'énergie** (style "Black Flash") : `VFX.energyFist(arm, "red"|"blue")` sur l'anticipation, explosion au marqueur Hit.

## Timing et easing

| Phase | Durée | Easing |
|---|---|---|
| Anticipation | 0.08-0.2 s | `Cubic/Out` (on y arrive vite, on tient) |
| Coup / smear | 0.03-0.06 s | `Constant` (cut anime) ou `Cubic/In` |
| Impact tenu (hit-stop) | 0.05-0.12 s | rien ne bouge, `VFX.hitStop` |
| Retour | 0.15-0.3 s | `Cubic/Out` puis `Cubic/InOut` vers la garde |
| Cinématique (invocation, ultime) | beats de 0.3-1 s | `Cubic/InOut` pour les mouvements lents, `Constant` pour les "poses choc" |

Overshoot : la pose d'impact dépasse la cible puis revient. Jamais de mouvement linéaire uniforme sur tout le corps :
décale les membres de 1-2 frames (la tête suit le torse, les bras suivent avec retard = follow-through).

## Marqueurs → gameplay / VFX / SFX

Marqueurs sur la clé d'impact (`Hit`, `Grab`, `Slam`, `Throw`, `Arise`…). Le serveur y branche dégâts + un seul
`FX` réseau ; les clients jouent `VFX.play(recette)` + `Kit.sound`. Jamais de `task.wait(0.26)` codé en dur.
Les temps des recettes VFX (`luau/VFX.luau`) s'alignent sur les marqueurs : `Gather` 0.90 s → `ShadowGather`,
`Arise` 2.62 s → `ShadowArise`, `EyesGlow` 5.0 s → `ShadowEyes`. Les sons suivent la même table (`anim_examples/summon_sfx.json`).

## Contrôle automatique : `qualite anim` (round 6)

Retour sur `eveil_v6` : l'utilisateur aime les membres détachés, mais trouve que l'anim « gère un peu mal ».
`rbx_anim.py` imprime maintenant un **lint** après chaque build R6. Corrige chaque avertissement avant de livrer :

| Avertissement | Problème | Correction |
|---|---|---|
| `pose figée` | 0.4 s ou plus sans que rien ne bouge de plus de 2° : mort à l'écran | **moving hold** : clé intermédiaire qui dérive de 3-8° (tête, buste qui respire, bras qui se relâche) |
| `geste raide` | un bras tourne de plus de 70° pendant que le torse bouge de moins de 4° | le torse accompagne (rotation 8-20°), les hanches aussi |
| `pas d'anticipation` | une pose tenue, puis un grand mouvement (> 60°) en moins de 0.25 s | clé d'anticipation à contresens 0.15-0.35 s avant |
| `tout en Linear` | aucune accélération | `Cubic/Out` pour les coups, `Cubic/InOut` pour les mouvements lents |
| `bras jumeaux` | bras en miroir sur 60 % des clés ou plus | décale un bras (angle, timing de 1-2 frames, `twist`) |

**Invocation de référence** (`anim_examples/summon_caster.json` + `summon_soldier.json`, 6 s) :
- **lanceur** : Idle, puis la tête plonge (0.35), `ShadowGather` (0.90), moving hold, `AriseLoad` (2.35, la
  charge). Ensuite `AriseApex` (2.62 = `Arise`), overshoot (2.80), `AriseHold`, une dérive, puis `SovereignStand`
  (5.10) ;
- **soldat** : `EmergeHunch` sous terre (pos -5.6, `air`), monte jusqu'à 3.05, atterrit à 3.30 (`Land`), se
  dresse (`RiseTall`), puis `KnightKneel` (4.30), `KnightKneelBow`, et relève la tête (5.00 = `EyesGlow`).
`KnightKneel` a été réglé par recherche numérique : genou arrière, pied avant et poing touchent le sol, et la jambe
avant est un membre détaché `pos` caché dans le torse. Avant, la pose ressemblait à quelqu'un d'assis avec une
jambe qui flotte.

## Grabs, throws, cinématiques à 2 acteurs

Deux anims écrites **ensemble** (mêmes temps de clés) et vérifiées avec `--scene` (positions/yaw des acteurs).
La victime est weldée à la racine de l'attaquant pendant la séquence (offset devant, ~3-4 studs), son anim
place le corps (soulevée `Torso pos [0,2,0]`, renversée `rx 90..180`, `air: true`). Au marqueur `Throw` :
retirer la weld + knockback. Invocation : l'invoqué démarre `Torso pos y -5` (`air`), monte en 1-1.3 s, atterrit à genoux
(marqueur `Land`), se relève, regarde le lanceur (marqueur `EyesGlow` → allume les `_glow`).

## Caméra cinématique

Client du lanceur : `Camera.CameraType = Scriptable`, plans tweenés (gros plan visage → plan large → contre-plongée
sur l'invoqué), FOV 70 → 50 pendant la charge, 85 au relâchement, `VFX.shake` sur les impacts, puis caméra rendue.
Plans courts (0.4-1 s), coupes franches entre plans (pas de longs travellings).
**Gestes clés filmés de 3/4 FACE, en légère contre-plongée, jamais de dos.** Dans `eveil_v6`, la caméra était
derrière le lanceur au moment de l'invocation : le geste était illisible. Voir `cinematics.md`.

## Créatures / montures

Rig + anims dans Blender (`rig`, `key_pose`, export FBX `anim=True`), voir `models-blender.md`,
ou animation procédurale côté client (bob/tilt) : souvent suffisant et sans asset.

## Publication

Studio : rig R6 (ou le personnage construit par `R6Rig.build`) → Insert from File du `.rbxmx` → clic droit sur la
KeyframeSequence → Save/Publish to Roblox → ID dans `Config/Assets.Anims`. Priorités : Idle/Movement pour les boucles,
Action pour les attaques, Action2-4 pour ce qui doit passer au-dessus (ultime, grab, cinématique).
