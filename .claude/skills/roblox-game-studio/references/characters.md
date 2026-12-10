# Personnages R6 style Roblox/anime — modélisés PAR-DESSUS l'avatar R6 de base

Regarde : `images/ref_char_r6_1.jpg`, `ref_char_r6_2.jpg`, `ref_char_r6_3.jpg` (pirate cache-œil métal, vieux barbu à
tresses, perso torse nu tatoué), `ref_char_anime_1/2.jpg`, puis les sorties du kit `example_knight_preview.png`
(chevalier concept-art), `example_captain_preview.png` (pirate), `example_brawler_preview.png` (shonen),
`example_monarch_preview.png` (chasseur à long manteau à capuche : LA référence pour les vêtements en 3D).
Anti-référence : `antiref_bad_output_sheet.jpg` (blocs nus, armure "gonflée", plume en fils).

## Pourquoi les vêtements avaient l'air "2D" (refusé 3 fois) et ce qui le règle

Rendu refusé : veste de Jin-woo = boîte collée au corps, couleur unie, aucune ombre → on dirait un autocollant.
Ce qui fait "ressortir" les vêtements des références :
1. **La lumière est PEINTE dans la texture** (haut des volumes clair, bas et dessous sombres, ombre portée de
   l'écharpe sur la veste, des cheveux sur le visage, des plaques les unes sur les autres, arêtes arrondies par la lumière).
   → `Character(name)` le fait par défaut : passe de lumière Cycles (lampe douce + ciel + normales biseautées) cuite et
   multipliée dans l'atlas, teinte d'ombre froide, reflet additif sur les crêtes (les tissus noirs gardent leurs plis).
   `toon()` ne fait donc plus que la couleur de base (+ encre, liserés, cheveux) ; ne remets pas `tones=True`.
2. **Les plis sont de la GÉOMÉTRIE**, pas des traits peints : `cloth(..., folds=, bunch=, flare=, puff=, dome=)`
   sculpte un maillage dense (plis de gravité, plis tassés en bas des manches/pantalons, évasement, bouffant, épaules
   arrondies), puis l'export est décimé (`lod`) et les plis fins + leurs ombres sont **cuits du high-poly vers le
   low-poly** (bake selected-to-active automatique dans `build`). Ne mets plus `folds=` dans `toon()` pour un tissu sculpté
   (traits peints + vrais plis = bouillie).
3. **Des couches qui se décollent** : pans de manteau évasés qui bougent avec les jambes (`open_inner=True`),
   ouverture devant (`open_front`) montrant le T-shirt, revers (`lapels`), capuche baissée (`hood`), poignets plus larges
   que la manche, pantalon qui se tasse sur les bottes, plaques d'armure à panneau surélevé (`face_plate(panel=.2)`).
4. **4 textures 1024** (Head / Torso / Arms / Legs, `build(split=True)` par défaut) au lieu d'un atlas flou.
5. Tissu noir : base `#2f3140` (bleu-gris foncé), jamais `#111` (sinon ni plis ni ombres lisibles).

Modèle à copier pour tout vêtement long/manteau : `example_monarch.py` (rendu `images/example_monarch_preview.png`).
Temps de build : ~4 min par perso (4 bakes haute qualité) — lance-le en arrière-plan, ne relance pas pour rien.

## Le workflow de l'utilisateur (ses vidéos) — à suivre, pas à réinventer

1. **Partir de l'avatar R6 de base** `assets/r6_base.glb` (tête Roblox ronde, blocs biseautés, proportions exactes).
   On ne remodèle JAMAIS le corps : on construit dessus.
2. **Vêtements = coques du corps** : on duplique la partie (torse, bras, jambe), on la gonfle de 0.04-0.15 stud, on coupe
   en hauteur (manche courte, pantalon jusqu'à la cheville, bottes) et on donne une épaisseur → `cloth()`. Puis les
   détails par-dessus : col/revers/ourlets (`ring`), boutons, bretelles (`strap`), ceinture à poches (`pouch_belt`),
   écharpe (`scarf`), revers de veste et V de col (`face_plate`).
3. **Armure = plaques plates extrudées et nettes** posées sur les faces (`face_plate` + formes `chevron`/`shield`),
   bandes autour des membres (`band`, encoche en V), casque anguleux (`angular_helm` + `eye_slits` en `_glow`).
   Pas d'armure "gonflée" ronde : arêtes vives, petit biseau, plusieurs couches superposées.
4. **Cheveux = mèche par mèche** : une calotte (`hair_cap`) puis des mèches épaisses à facettes (`clump`) plantées sur le
   crâne : `spiky` (shonen), `bangs` (frange), `flowing` (cheveux longs / plume / queue), `braid` (tresses), barbe =
   `flowing` dirigé vers le bas depuis le menton. 20-40 mèches larges (0.3-0.75 stud) qui se chevauchent.
5. **Peinture** : `toon()` = couleur de base + encre dans les creux + liseré clair + cheveux (dégradé racine→pointe,
   reflet "anneau d'ange" : `grad='attr'`, `root`, `sheen`). La lumière/les ombres sont cuites par `Character` (voir plus haut).
6. **Visage** = Decal anime (`decals.py`), **tatouages** = Decal sur le bras/torse.

## Outil : `scripts/blender/rbx_r6kit.py` (+ `rbx_character.py` pour `Character`, `rbox`, `at`, `build`)

```python
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *
reset(); OUT = out_dir()
skin = toon('skin', '#f0c79a', shade='#c48d60', light='#ffe0bd', ink=.2, rim=.1)
pants = toon('pants', '#3a3026', shade='#1e1812', light='#5a4a3a', folds=.6)
jack = toon('jacket', '#66713f', ink=.25, rim=.25)
hair = toon('hair', '#d0642a', shade='#8a3412', light='#f09a5a', root='#5a1a08', grad='attr', sheen=.5)
ch = Character('Pirate')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': pants})       # l'avatar R6 de base
ch.add('Torso', 'jacket', [cloth(ch, 'jk', 'Torso', jack, inflate=.09, folds=.35, puff=.03, flare=.07), ring('collar', 'Torso', .92, jack)])
ch.add('Left Arm', 'sleeve', cloth(ch, 'slvL', 'Left Arm', jack, inflate=.1, z0=-.62, folds=.5, bunch=.6, puff=.06, dome=.06))
ch.add('Head', 'hair', hair_cap('cap', hair) + flowing('back', hair, root=HEAD_C + Vector((0, .45, .2)),
       direction=(0, .3, -1), count=18) + bangs('fr', hair))
ch.build(OUT, face=OUT + '/face.png')     # FBX + 4 textures (Head/Torso/Arms/Legs) avec lumière cuite + 3 vues
```
Repère : 1 unité = 1 stud, le perso regarde **-Y**, sa GAUCHE = +X, sol z=0, centre tête `HEAD_C` (0,0,4.5).
`part` relatif : z -1 (bas) .. 1 (haut) de la partie. `face_plate(name, part, face, pts2D, mat, depth, lift)` :
`face` = front/back/left/right/top, points 2D en coordonnées de la face (-1..1).
Exemples testés à copier : `example_knight.py` (armure anguleuse cramoisie, plume rouge en mèches, yeux lumineux,
cape déchirée), `example_captain.py` (veste olive, écharpe rouge, bretelles, ceinture à poches, cache-œil métal,
cheveux longs roux + barbe), `example_brawler.py` (cheveux en pics, gi ouvert, ceinture nouée, pantalon large).
Pour un vieux maître barbu : `example_captain` + `braid()` dans la barbe et les cheveux, couleurs grises.
`rbx_character.py` reste utile pour : `cape`, `pauldron`, `helmet`, `mane`, `rivets`, `plate`.

## Règles de qualité (ce que l'utilisateur a refusé)

- **Base R6 visible et respectée** : tête ronde Roblox, proportions R6 ; les vêtements suivent le corps (+0.04-0.15).
- **Relief partout** : au moins 3 niveaux superposés (corps → vêtement → détails : col, boutons, sangles, poches, plaques).
- **Cheveux/plume** : mèches épaisses à facettes, volume à la racine, pointes nettes ; jamais de fils ni de cônes fins.
- **Armure** : plaques nettes multicouches, V/chevrons, encoches, liserés ; couleurs base + ombre + clair + glow.
- **Volume** : lumière cuite (défaut), plis sculptés (`folds`/`bunch`), couches qui se décollent ; regarde la vue de dos :
  si elle est uniforme sans ombre ni pli, c'est raté.
- Budget : 15-30k tris par perso (décimation auto), < 20k par MeshPart, 4 textures 1024.
- Relis les 3 vues (Read) en les comparant à l'image de référence ; corrige une fois si besoin.

## Visage et tatouages : `scripts/tools/decals.py`

```
python3 decals.py face OUT/face.png --eyes sharp|round|angry|tired|closed --iris '#ffb02e' --brows angry|calm|thick
                   --mouth smirk|grin|line|open|frown|teeth --extra patch_right,scar,stubble,marks,lightning,blush
python3 decals.py tattoo OUT/tattoo.png --style lightning|tribal|stripes|runes --color '#141016'
```
Visage = Decal (Face Front) sur `Head`. Tatouages = Decal sur la face voulue d'un bras/du torse.

## Dans Roblox : `luau/R6Rig.luau`

Importer le FBX (3D Importer, un Model), uploader les 4 PNG, `R6Rig.build(model, { textures = { Head = "rbxassetid://…",
Torso = "…", Arms = "…", Legs = "…" } })` (ou `texture = …` si `build(split=False)`) : soude chaque
`<Part>__pièce` à sa partie, crée HumanoidRootPart + Motor6D R6 standard + Humanoid R6 + Animator, Neon sur `_glow`,
retourne le modèle s'il regarde à l'envers. Toutes les anims de `rbx_anim.py` jouent dessus. Ajoute le Decal visage.
Pour un starter character : renommer en `StarterCharacter` dans `StarterPlayer`.

## Avatar classique (sans Blender)

Pour des PNJ secondaires : rig R6 de Studio + `BodyColors` + Classic Shirt/Pants (template 585x559 peint avec Pillow)
+ Decal visage + accessoires (cheveux en MeshPart via `hair()` exporté seul).

## Garde-fou IP

Personnages **originaux** inspirés du style (silhouette, palette, vibe) ; pas de copie exacte de noms/symboles/designs.
Si l'utilisateur veut un personnage d'anime précis : préviens une fois du risque de modération, puis fais une version
"inspirée" (couleurs/attributs changés).
