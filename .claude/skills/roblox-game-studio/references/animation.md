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
- Bibliothèque `poses_r6.json` (28 poses, toutes déjà "détachées") : Rest Idle Guard JabExtend WindUp CrossExtend
  Uppercut Hook KickFront KickSide Block HitFront HitBig LieBack Kneel SuperLand Crouch AirTuck Dash Grab
  LiftOverhead Slam CommandForward SummonRaise PowerUp SwordReady SwordOverhead SwordSlashEnd.
  **Compose** (`"use": ["Guard", "JabExtend"]`) et surcharge ; ajoute une pose à la lib plutôt que répéter des chiffres.
- Exemples testés : `anim_examples/combo_*.json` (combo boxe + victime), `anim_examples/summon_*.json`
  (invocation : le lanceur lève la main, le soldat sort du sol à genoux, se relève ; marqueurs `Circle`, `Arise`, `Land`, `EyesGlow`).

Repère (espace parent, degrés, CFrame.Angles X,Y,Z ; studs) : bras/jambe `rx+` = vers l'avant/haut (90 = tendu
devant, 180 = au-dessus) ; Right `rz+` / Left `rz-` = écarter ; Torso `rx-` = pencher en avant, `ry+` = tourner à
gauche, `pos` = déplacer tout le haut du corps ; Head `rx-` = baisser la tête.

## La règle R6 : DÉTACHER les membres (`pos`)

R6 n'a ni coude ni genou. Les animateurs pros **décalent les membres de leur socket** avec `pos` sur le Motor6D :
- coup de poing tendu : bras `pos [±0.3, 0.05, -1.0..-1.1]` (le bras part loin devant, détaché de l'épaule) ;
- garde : bras ramenés devant le visage `pos [±0.3, 0.4, -0.5]` + `rot [80-90, 0, ±25-40]` ;
- jambes écartées : `rot [±30-40, 0, ±28-42]` + `pos [±0.1, 0.25, 0]` → la jambe "plie" visuellement ;
- bras qui s'écartent du corps (bloqué, puissance, choc) : `pos [±0.2-0.4, …]` vers l'extérieur.
Si une clé a tous ses `pos` à 0 et des rotations < 20°, elle est raide : **refais-la**.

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
Les temps des recettes VFX (`luau/VFX.luau`) s'alignent sur les marqueurs (ex. `Summon` : dôme à 1.4 s = marqueur `Arise`).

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

## Créatures / montures

Rig + anims dans Blender (`rig`, `key_pose`, export FBX `anim=True`), voir `models-blender.md`,
ou animation procédurale côté client (bob/tilt) : souvent suffisant et sans asset.

## Publication

Studio : rig R6 (ou le personnage construit par `R6Rig.build`) → Insert from File du `.rbxmx` → clic droit sur la
KeyframeSequence → Save/Publish to Roblox → ID dans `Config/Assets.Anims`. Priorités : Idle/Movement pour les boucles,
Action pour les attaques, Action2-4 pour ce qui doit passer au-dessus (ultime, grab, cinématique).
