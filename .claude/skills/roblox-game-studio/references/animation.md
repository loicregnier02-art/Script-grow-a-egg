# Animations (combat R6, personnages, créatures)

## Outil : `scripts/tools/rbx_anim.py` (personnages R6/R15)

Écris l'animation en JSON (voir docstring + `scripts/anim_examples/heavy_punch.json`), puis :
`python3 rbx_anim.py assets/anims/HeavyPunch.json assets/anims --preview`
-> `HeavyPunch.rbxmx` (KeyframeSequence à insérer dans Studio et publier) + `HeavyPunch_preview.png`
(planche de poses R6, vue 3/4 avant + profil). **Lis toujours la planche** : bras du bon côté ? pose lisible ?
Corrige les angles puis régénère ; c'est beaucoup moins cher que de deviner.

Repère (espace du parent, CFrame.Angles X,Y,Z) :
- bras/jambes `rx+` = vers l'avant/haut (90 = bras tendu devant, 180 = au-dessus de la tête), `rx-` = vers l'arrière
- Right Arm/Leg `rz+` / Left Arm/Leg `rz-` = écarter sur le côté
- Torso `rx-` = se pencher en avant, `ry+` = tourner à gauche, `pos` = déplacer le corps (accroupi `[0,-0.8,0]`)
- Head `rx-` = baisser la tête, `ry+` = regarder à gauche
Les poses sont "collantes" : n'écris que ce qui change. Les articulations jamais citées ne sont pas animées
(une attaque haut du corps se superpose à la course).

## Principes pour des anims de combat qui claquent (vidéo de référence)

- **Timing** à 60 fps mental : anticipation 0.12-0.2 s -> coup 0.04-0.08 s (très rapide) -> tenue 0.15-0.3 s -> retour 0.2-0.3 s.
- **Easing** : `Cubic/In` vers l'impact (accélère), `Cubic/Out` après (amorti), `Constant` pour les poses "cut" type anime.
- **Overshoot** : la pose d'impact dépasse (torse tourné +10-15° de plus) puis revient.
- **Tout le corps** : le torse tourne et se déplace (`pos` vers l'avant de 0.5-1 stud), jambe arrière pousse.
- **Marqueurs** sur la frame d'impact (`Hit`, `Grab`, `Throw`, `Slam`) : le code serveur y branche dégâts,
  FX, sons, shake. Jamais de `task.wait(0.26)` codé en dur.
- **Hit-stop** : `VFX.hitStop(tracks, 0.06-0.1)` sur attaquant + victime au marqueur.
- **Réaction victime** : anims courtes `HitFront`, `HitBig` (arc arrière), `Knockdown`, `GetUp` ; ragdoll optionnel.

## Combos & grabs (comme la vidéo 1)

- Combo M1 : 4 anims `M1_1..4` (alterner bras), fenêtre de chaînage 0.6 s, le 4e = knockback + `HitBig`.
- **Grab/throw synchronisé** : deux anims de même durée, `GrabAttacker` et `GrabVictim`, écrites ensemble
  (mêmes temps de keyframes). La victime est weldée à la racine de l'attaquant (offset devant, ~3 studs),
  son anim positionne le corps (soulevée : `Torso pos [0,2,0]`, renversée : `rx 90..180`). Séquence type :
  saisie (0-0.3) -> soulève (0.3-0.6) -> slam au sol (0.6-0.75, marqueur `Slam` : crack decal + poussière + shake)
  -> lancer (marqueur `Throw` : retirer la weld + knockback vers le haut) -> attaquant saute et frappe en l'air.
- Effets d'accompagnement : swirl de vent (`vfx_swirl`) autour des membres pendant les rotations, traînées de
  poussière au sol au slam, disque spirale (`spiral.png` sur une `Part` cylindre fine qui tourne) pour une
  téléportation/hypnose.

## Caméra

Pour les ultimes : script client qui prend `Camera.CameraType = Scriptable` pendant 1-2 s, tween de plans
(gros plan visage -> plan large), FOV 70 -> 50 sur la charge puis 90 sur le relâchement, puis rend la caméra.
Uniquement pour le lanceur (et éventuellement la cible), pas tout le serveur.

## Créatures / montures

Rig + anims dans Blender (`rig`, `key_pose`, export FBX `anim=True`), voir `models-blender.md`.
Ou animation procédurale côté client (bob/tilt) : souvent suffisant et sans asset.

## Publication

Insert from File du `.rbxmx` sur un rig > clic droit sur la KeyframeSequence > Save/Publish to Roblox > ID
dans `Config/Assets.Anims`. Priorités : Idle/Movement pour les boucles, Action pour les attaques,
Action2-4 pour ce qui doit passer au-dessus (ultime, grab).
