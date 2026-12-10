# Personnages R6 style Roblox/anime — modélisés PAR-DESSUS l'avatar R6 de base

Regarde : `images/ref_char_r6_1.jpg`, `ref_char_r6_2.jpg`, `ref_char_r6_3.jpg` (pirate cache-œil métal, vieux barbu à
tresses, perso torse nu tatoué), `ref_char_anime_1/2.jpg`, puis les sorties du kit `example_knight_preview.png`
(chevalier concept-art), `example_captain_preview.png` (pirate), `example_brawler_preview.png` (shonen).
Anti-référence : `antiref_bad_output_sheet.jpg` (blocs nus, armure "gonflée", plume en fils).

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
5. **Peinture cel-shading anime** `toon()` (dans `rbx_blender.py`) : 3 tons plats (ombre/base/lumière), lignes d'encre
   dans les creux, plis de tissu peints (`folds`, `fold_axis`), liseré clair sur les arêtes, dégradé racine→pointe et
   reflet "anneau d'ange" pour les cheveux (`grad='attr'`, `root`, `sheen`). Cuit dans UN atlas.
6. **Visage** = Decal anime (`decals.py`), **tatouages** = Decal sur le bras/torse.

## Outil : `scripts/blender/rbx_r6kit.py` (+ `rbx_character.py` pour `Character`, `rbox`, `at`, `build`)

```python
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *
reset(); OUT = out_dir()
skin = toon('skin', '#f0c79a', shade='#c48d60', light='#ffe0bd', ink=.2, rim=.1)
pants = toon('pants', '#3a3026', shade='#1e1812', light='#5a4a3a', folds=.6)
jack = toon('jacket', '#5d6a2e', shade='#333c14', light='#7f8c45', folds=.8, ink=.6)
hair = toon('hair', '#d0642a', shade='#8a3412', light='#f09a5a', root='#5a1a08', grad='attr', sheen=.5)
ch = Character('Pirate')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': pants})       # l'avatar R6 de base
ch.add('Torso', 'jacket', [cloth(ch, 'jk', 'Torso', jack, inflate=.08, z0=-1.15), ring('collar', 'Torso', .92, jack)])
ch.add('Head', 'hair', hair_cap('cap', hair) + flowing('back', hair, root=HEAD_C + Vector((0, .45, .2)),
       direction=(0, .3, -1), count=18) + bangs('fr', hair))
ch.build(OUT, atlas=1024, face=OUT + '/face.png')                                  # FBX + atlas + 3 vues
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
- **Peinture** : `toon()` avec `folds` sur le tissu et `ink` ; palette 3-4 couleurs + accent ; pas de couleurs délavées.
- Budget : 6-15k tris par perso, < 20k par MeshPart, atlas 1024.
- Relis les 3 vues (Read) en les comparant à l'image de référence ; corrige une fois si besoin.

## Visage et tatouages : `scripts/tools/decals.py`

```
python3 decals.py face OUT/face.png --eyes sharp|round|angry|tired|closed --iris '#ffb02e' --brows angry|calm|thick
                   --mouth smirk|grin|line|open|frown|teeth --extra patch_right,scar,stubble,marks,lightning,blush
python3 decals.py tattoo OUT/tattoo.png --style lightning|tribal|stripes|runes --color '#141016'
```
Visage = Decal (Face Front) sur `Head`. Tatouages = Decal sur la face voulue d'un bras/du torse.

## Dans Roblox : `luau/R6Rig.luau`

Importer le FBX (3D Importer, un Model), `R6Rig.build(model, { texture = "rbxassetid://ATLAS" })` : soude chaque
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


## Règles d'implémentation et de validation supplémentaires

La documentation ne crée pas de fonctionnalités. Inspecter le code avant d'appeler un helper. Le kit actuellement présent doit être vérifié pour confirmer les signatures exactes de `cloth`, `ring`, `face_plate`, `band`, `hair_cap`, `clump`, `bangs`, `flowing`, `braid`, `coat`, `sleeve`, `cape` et `Character.build`.

### Plis de tissu
- Distinguer les plis peints dans `toon()` des plis réellement sculptés dans la géométrie.
- Les plis géométriques sont prioritaires sur les pans de manteau, revers, capuches et poignets qui doivent se détacher visiblement.
- Placer les plis selon les points d'attache, la gravité, la compression et le sens du mouvement.
- Éviter les ondulations répétitives ou les plis uniformes.
- Si le générateur actuel ne sait pas créer le relief demandé, ajouter un helper réellement implémenté et un exemple Blender ; ne pas seulement ajouter une ligne dans le prompt.

### Capuche et manteau
- La capuche doit avoir une coque extérieure, une ouverture de visage, une épaisseur de bord et idéalement une doublure intérieure.
- Les revers sont des panneaux distincts superposés au manteau, pas des bandes plates peintes.
- Les pans avant doivent se séparer pour révéler la doublure ; le pan arrière doit former une silhouette continue.
- Les poignets et manchettes doivent être des pièces distinctes avec une jonction propre aux manches.
- Tester toutes ces pièces sur les poses R6 extrêmes.

### Textures
- Vérifier la sortie réelle de `Character.build` avant de promettre plusieurs atlas ou plusieurs textures.
- Si plusieurs atlas 1024 sont nécessaires, implémenter une séparation par matériau/partie avec assignation Roblox vérifiée dans `R6Rig.luau`.
- Contrôler l'orientation UV, la netteté, le padding et les coutures de texture.
- Ne pas augmenter la résolution sans vérifier la taille mémoire et la qualité réelle à l'écran.

### Rendu
- Toujours produire une passe neutre sans VFX, une passe présentation et une passe gameplay.
- La passe neutre décide si la géométrie est bonne. La lumière cinématique ne doit jamais masquer une mauvaise modélisation.


## Nouveaux générateurs géométriques — version RELL Seas Tools

Les fonctions ci-dessous sont réellement présentes dans `scripts/blender/rbx_character.py` :
- `_premium_panel_mesh(...)` : panneaux textiles maillés avec relief de plis, épaisseur et ourlet.
- `hood(name, part="Head", mat=..., lining=None, trim=None, ...)` : coque de capuche, ouverture faciale et doublure.
- `premium_coat(name, mat, lining=None, trim=None, ...)` : manteau en panneaux séparés avec relief de plis.
- `hair_premium(name, mat, style="swept", ...)` : coiffure en masses et mèches larges courbes.
- `premium_materials(...)` : matériaux cohérents et différenciés.

Ces fonctions ne remplacent pas le contrôle visuel. Le pipeline d'export actuel `Character.build()` bake toujours un atlas unique par personnage. Ne pas annoncer plusieurs atlas ou quatre textures automatiques tant que cette fonctionnalité n'a pas été codée et testée. Pour une texture plus nette, utiliser `atlas=2048` uniquement après avoir vérifié le budget mémoire, la taille du fichier et le rendu Roblox.
