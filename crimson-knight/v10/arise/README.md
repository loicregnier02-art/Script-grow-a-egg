# ARISE v10 : le Mage d'ombre relève le Chevalier écarlate

Cinématique de 10 s (24 images/s), rendue avec Blender 5.2 / Eevee à partir des persos v10 :
- le mage : `../mage/r6_mage.blend`, avec sa tête v3 ;
- le chevalier : `../knight/r6_knight.blend`.

Les VFX suivent le skill `roblox-game-studio` :
- `vfx-pro/LESSONS.md` et la *Quality Bar* ;
- `references/vfx.md` (l'encre d'ombre, pas de cercle violet) ;
- `references/cinematics.md` (plans, lisibilité, la cause avant l'effet).

| Fichier | Rôle |
|---|---|
| `arise.py` | scène complète : décor, persos, anims, VFX, caméra, lumières (`blender -b -P arise.py -- OUT`) |
| `vfx_tex.py` → `vfx/` | nouvelles textures dessinées avec `vfx-pro/scripts/vfxtex.py` (anneaux d'arcs ×3, aiguille, étincelle, éclat sombre, flipbooks anneau de fumée et gerbe d'encre) ; les textures d'encre de v7 sont copiées à côté |
| `post.py` | étalonnage, impact frames, bloom, vignette (remplace le compositeur Blender, dont l'API a changé en 5.x) |
| `sfx/arise_sfx.json` → `sfx/arise.wav` | bande son synthétisée par `sfx_synth.py` du skill, calée sur les marqueurs des anims |
| `make_video.sh` | post-traitement, son, titre ARISE, mp4, puis contrôle du son (`--check`) |
| `arise_v10.mp4`, `arise_v10_sheet.png` | la vidéo et sa planche d'images |

## Décor : la salle du trône
Le décor reprend la salle de `../../v7/arena.py`, recolorée d'après la case du chevalier :
- hautes fenêtres claires gris-bleu ;
- piliers sombres cerclés d'or ;
- escalier mauve rosé ;
- trône clair à dossier en ogive ;
- tapis rouge et braseros.

S'y ajoutent une brume volumétrique basse sur l'escalier et une brume légère dans toute la salle. La lumière du jour vient des fenêtres. Le violet n'est utilisé que pendant l'invocation : pas de lavis violet sur toute la vidéo.

## Persos et animation
Les deux `.blend` Ominia sont chargés tels quels, avec leur armature `Object_4` et leurs maillages skinnés.

- **Échelle.** Ces fichiers sont à l'échelle Sketchfab, soit 1 stud = 0,3125. Un empty `Root` les remet en studs.
- **Anims.** Les anims d'invocation de v7 (`../../v7/anims/Caster.json`, `Knight.json`) dérivent de `anim_examples/summon_*.json` du skill. Elles sont échantillonnées comme dans Roblox (easing + slerp) par `rbx_anim.py`.
- **Pose.** Chaque partie R6 reçoit une transformation rigide, appliquée à son os par-dessus la pose chargée : `A⁻¹ · M · A · pose`.
- **Repères pour les VFX.** Des empties « jointures » suivent les mêmes parties. Les VFX s'y accrochent : la main du mage, ainsi que le torse et le heaume du chevalier.
- **Yeux.** Le maillage `Helm_Eyes` du heaume reçoit un matériau émissif, qui s'allume au marqueur `EyesGlow`.

## Les VFX : un seul effet dense
Marqueurs : `Gather` image 61, `Arise` 102, `Land` 119, `Kneel` 143, `EyesGlow` 159.

**Aspiration (Gather)** — 9 couches :
1. flaque d'encre en 2 couches ;
2. traînée d'encre du mage jusqu'à la flaque ;
3. volutes qui rampent vers le mage ;
4. volutes qui montent de la flaque ;
5. points de lumière aspirés vers la flaque ;
6. anneaux de fumée qui se referment ;
7. flammes noires à la main ;
8. éclats de charge à la main.

**Arise** — une vingtaine de couches, chacune avec sa propre texture :
- méga-flash SOMBRE (2 images), puis un flash qui se contracte ;
- halo froid faible ;
- fissures lumineuses ;
- gerbe d'encre en flipbook, au sol et de face ;
- 3 anneaux d'arcs de textures différentes, dont un au ralenti ;
- 2 anneaux de vent noirs ;
- anneau de fumée au ralenti ;
- aiguilles violentes puis figées ;
- 60 étincelles avec gravité ;
- tentacules d'encre à liseré ;
- colonne d'encre ;
- gerbe de flammes noires et volutes ;
- éclats de dalles avec gravité ;
- lumière-flash de la flaque ;
- 2 impact frames en post.

**Émergence / genou à terre :**
- ombre accrochée au torse du chevalier ;
- poussière qui vieillit à l'atterrissage et au genou ;
- volutes qui retombent ;
- braises froides qui montent.

**Yeux :**
- les yeux blancs s'allument ;
- un éclat apparaît.

## Plans
1. Entrée du mage sur le tapis.
2. Plan moyen 3/4 face.
3. Contre-plongée sur l'aspiration.
4. Gros plan buste (la charge).
5. Arise, filmé depuis le côté du trône : on voit le geste du mage ET l'émergence.
6. Le chevalier se dresse puis met genou à terre, face caméra, avec l'escalier et le trône derrière (comme la case).
7. Gros plan du heaume : les yeux s'allument.
8. Plan large de côté : le chevalier à genoux devant le mage, le mage au premier plan à environ 20 % du cadre.

## Commandes
```
python3 vfx_tex.py                                                    # textures
blender -b --factory-startup -P arise.py -- FRAMES --res 960x540 --samples 12   # ~21 s par image sur ce conteneur
blender -b --factory-startup -P arise.py -- FRAMES --stills 104,150   # images de contrôle
bash make_video.sh FRAMES arise_v10.mp4
```

## Limites
- C'est un rendu Blender de la scène, pas une cinématique jouée dans Roblox Studio. Les recettes VFX ont des équivalents en Luau dans le kit du skill (`luau/VFX.luau` : `ShadowGather`, `ShadowArise`, `ShadowEmerge`, `ShadowEyes`), mais cette version n'a pas été montée ni testée dans Studio.
- Il n'y a pas de mouvement secondaire sur ces persos skinnés : la cape, le panache et le manteau suivent leurs os de façon rigide. Le simulateur de v7 (`rbx_dynamics.py`) travaillait sur des pièces séparées.
- Le chevalier n'a pas d'épée : le modèle v10 n'en a pas.
