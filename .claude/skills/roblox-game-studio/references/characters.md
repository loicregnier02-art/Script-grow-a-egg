# Personnages R6 style Roblox/anime — modélisés PAR-DESSUS l'avatar R6 de base

Regarde : `images/ref_char_r6_1.jpg`, `ref_char_r6_2.jpg`, `ref_char_r6_3.jpg` (pirate cache-œil métal, vieux barbu à
tresses, perso torse nu tatoué), `ref_char_anime_1/2.jpg`, puis les sorties du kit `example_knight_preview.png`
(chevalier concept-art), `example_captain_preview.png` (pirate), `example_brawler_preview.png` (shonen),
`example_monarch_preview.png` (chasseur à long manteau à capuche : LA référence pour les vêtements en 3D),
`example_elder_preview.png` (vieux marin style RELL Seas : LA référence pour les cheveux et la barbe).
Anti-référence : `antiref_bad_output_sheet.jpg` (blocs nus, armure "gonflée", plume en fils).
Direction artistique (RELL Seas × dark fantasy anime) : `visual-direction-rell-solo-leveling.md`, contrôles :
`quality-gates.md`.

**À lire aussi pour tout perso anime R6 : `anime-r6-fiche.md`.** C'est la fiche illustrée : 3 passes, bords modélisés
vs plis peints, cheveux depuis la silhouette, diagnostic magenta, visage sans cheveux, 3 révisions, contrôle de
livraison.
Perso **d'après une image** (« make this R6 ») → pipeline Ominia `../anime-r6/OMINIA.md` (tenue projetée depuis une
planche). Ce fichier-ci couvre les persos **originaux** construits avec le kit. Dans les deux cas, lance
`../anime-r6/tools/join_sweep.py` sur le `.blend` avant de montrer.

## Cheveux : `scripts/blender/rbx_hair.py` (refusé : "des petits pics bizarres")

Rendu refusé : cônes fins / rubans plats plantés au hasard, une seule couleur, aucune mèche lisible.
Ce que sont les cheveux des persos RELL Seas (capitaine roux, vieux marin, bagarreur) et ce que fait `rbx_hair` :
1. **Mèches sculptées** (`lock`) : larges (0.3-0.6 stud), section en lentille courbée vers la tête, 2-4 **sillons**
   le long de la mèche (sous-mèches), renflement après la racine, **pointe fourchue** (2-4 pointes, pas une aiguille),
   racine enterrée dans le cuir chevelu (sinon la racine forme une pointe qui dépasse du crâne).
2. **Coiffées** (`comb`) : chaque mèche part du cuir chevelu, est peignée en collant au crâne loin de la raie / du
   sommet, puis tombe avec la gravité, se pose sur les épaules (glisse devant/derrière, jamais à l'horizontale), contourne
   le visage ; une frange s'arrête aux sourcils. `target=` rassemble les mèches vers une attache (queue de cheval).
   2-3 **couches** (dessous plus sombre via `under=`), plus une calotte `scalp` dont les fibres rayonnent de la raie.
3. **Peinture** (`hair_mat`) : dégradé racine→milieu→pointes, fibres fines qui suivent chaque mèche, bords de mèche
   plus sombres (séparation), reflet anisotrope cassé ("anneau d'ange"), variation par mèche. Puis la lumière cuite
   ajoute ombres portées (frange sur le front, cheveux sur la nuque) et le relief des sillons.
4. **5e texture "Hair"** : toute pièce nommée `hair*`, `beard*`, `mane*`, `brows*`, `fur*`, `ponytail*` a sa propre
   texture 1024 (`<Nom>_Hair.png`) : les fibres ont besoin de pixels. Les mèches gardent leurs UV en bandes droites.

```python
from rbx_hair import hair_mat, hairdo, beard_locks
hm = hair_mat('hair', '#c8732a', root='#4a200a', tip='#f0a860', shine='#ffd29a')     # couleur, racine, pointes, reflet
hu = hair_mat('hair_under', '#9a5420', root='#3a1806', tip='#c8732a', ring=.2)      # couche du dessous plus sombre
ch.add('Head', 'hair', hairdo('hair', hm, style='long', part=.12, under=hu))        # raie à x=.12
ch.add('Head', 'beard', beard_locks('beard', hm, length=.5))                         # barbe + moustache + favoris
```
Styles : `long` (mi-long ondulé à raie, sur les épaules — capitaine), `slick` (plaqué en arrière + `ponytail=1.3`,
`tie_mat=` — vieux marin), `messy` (en bataille, frange — chasseur/Jin-woo), `swept` (shonen rabattu en arrière avec
volume — bagarreur), `short` (court). Réglages : `length`, `volume`, `detail` (nombre de mèches), `seed`, `fringe`.
Couleurs testées : roux `#c8732a`/`#4a200a`, noir bleuté `#2b2d3a`/`#0b0b12` (jamais `#000` : plus de reflets),
blanc `#dcd5c2`/`#8e8674`, rose `#ff7aa8`/`#7a1a44`. Pour une coiffure sur mesure : appelle `comb()` + `lock()` toi-même
(une mèche = un chemin peigné + une largeur), en gardant scalp + couches.
Les anciens `hair_cap`/`spiky`/`bangs`/`flowing`/`clump` restent pour les plumes/crinières de créatures, plus pour les
cheveux de personnages.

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
4. **4 textures 1024** (Head / Torso / Arms / Legs, `build(split=True)` par défaut) au lieu d'un atlas flou,
   + une 5e "Hair" dès qu'il y a des cheveux/barbe.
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
4. **Cheveux = mèche par mèche, coiffées** : `rbx_hair.hairdo()` + `beard_locks()` (voir la section Cheveux).
5. **Peinture** : `toon()` = couleur de base + encre dans les creux + liseré clair ; cheveux = `hair_mat()`.
   La lumière/les ombres sont cuites par `Character` (voir plus haut).
6. **Visage** = Decal anime (`decals.py`), **tatouages** = Decal sur le bras/torse.

## Outil : `scripts/blender/rbx_r6kit.py` (+ `rbx_character.py` pour `Character`, `rbox`, `at`, `build`)

```python
from rbx_blender import reset, out_dir, toon
from rbx_r6kit import *
from rbx_hair import hair_mat, hairdo, beard_locks
reset(); OUT = out_dir()
skin = toon('skin', '#f0c79a', shade='#c48d60', light='#ffe0bd', ink=.2, rim=.1)
pants = toon('pants', '#3a3026', shade='#1e1812', light='#5a4a3a', folds=.6)
jack = toon('jacket', '#66713f', ink=.25, rim=.25)
hair = hair_mat('hair', '#d0642a', root='#5a1a08', tip='#f09a5a')
ch = Character('Pirate')
base_body(ch, {'Torso': skin, 'Head': skin, 'arms': skin, 'legs': pants})       # l'avatar R6 de base
ch.add('Torso', 'jacket', [cloth(ch, 'jk', 'Torso', jack, inflate=.09, folds=.35, puff=.03, flare=.07), ring('collar', 'Torso', .92, jack)])
ch.add('Left Arm', 'sleeve', cloth(ch, 'slvL', 'Left Arm', jack, inflate=.1, z0=-.62, folds=.5, bunch=.6, puff=.06, dome=.06))
ch.add('Head', 'hair', hairdo('hair', hair, style='long'))
ch.add('Head', 'beard', beard_locks('beard', hair, length=.5))
ch.build(OUT, face=OUT + '/face.png')     # FBX + 5 textures (Head/Torso/Arms/Legs/Hair), lumière cuite + 3 vues
```
Repère : 1 unité = 1 stud, le perso regarde **-Y**, sa GAUCHE = +X, sol z=0, centre tête `HEAD_C` (0,0,4.5).
`part` relatif : z -1 (bas) .. 1 (haut) de la partie. `face_plate(name, part, face, pts2D, mat, depth, lift)` :
`face` = front/back/left/right/top, points 2D en coordonnées de la face (-1..1).
Exemples testés à copier : `example_knight.py` (armure anguleuse cramoisie, plume rouge en mèches, yeux lumineux,
cape déchirée), `example_captain.py` (veste olive, écharpe rouge, bretelles, ceinture à poches, cache-œil métal,
cheveux longs roux à raie + barbe), `example_brawler.py` (cheveux shonen rabattus, gi ouvert, ceinture nouée, pantalon
large), `example_monarch.py` (manteau long, cheveux noirs en bataille), `example_elder.py` (vieux marin : cheveux blancs
plaqués + queue de cheval + longue barbe, manches bouffantes, corset lacé, écharpe-ceinture — style RELL Seas),
**`example_admiral.py` (amiral à fourrure : manteau ouvert galonné d'or, pans longs, étole, chapeau large — LA référence vêtements RELL)**.
`rbx_character.py` reste utile pour : `cape`, `pauldron`, `helmet`, `mane`, `rivets`, `plate`.

## Vêtements RELL Seas : `coat_skirt`, `mantle`, `fur_collar`, `wide_hat`, `sash_wrap` (round 6)

Retour de l'utilisateur : « les vêtements, ça ressemble pas trop à RELL Seas ». Dans les vidéos et les films
RELL, les tenues ont presque toujours ces traits :
- une **silhouette surdimensionnée qui quitte le corps** : pans de manteau jusqu'aux tibias, manteau porté sur
  les épaules, étole de fourrure épaisse, chapeau à large bord ;
- **peu de plis, mais épais et durs** : des tubes arrondis séparés par des creux nets ;
- un **galon contrasté sur chaque bord** (or, blanc, rouge) ;
- des devants **ouverts**, souvent sur un torse nu musclé.
Des feuilles épaisses construites par surface paramétrique (`_sheet`) remplacent les coques gonflées :

| Fonction | Ce que c'est | Paramètres clés |
|---|---|---|
| `coat_skirt(name, mat, trim=gold)` | pans de long manteau sous la taille (sur le Torse), ouverts devant, fente dans le dos, ourlet évasé | `length` 1.8 = tibias, 1.2 = genoux ; `flare` .5 ; `open_front`→`open_hem` ; `n_folds` 7 ; `tatter` (ourlet déchiré en dents) ; `drape` |
| `mantle(name, mat, trim=gold)` | manteau ou cape **posé sur les épaules** (amiral, manteau blanc), roule sur les épaules, col relevé | `length` 3.1 ; `shoulder` (2.25, .98) couvre les bras ; `collar` .35 ; `open_front` ; `tatter` |
| `fur_collar(name, hair_mat(...))` | étole de fourrure : anneau bosselé + touffes fourchues couchées (texture Hair) | `radius`, `tube` .42, `lumps`, `tufts` 30, `front_drop` |
| `wide_hat(name, mat, band=)` | chapeau à large bord (cowboy, capitaine) : bords relevés, calotte creusée, pincée devant, ruban | `brim`, `crown`, `curl` .34, `dent`, `pinch`, `droop` (chapeau de paille), `tilt` |
| `sash_wrap(ch, name, mat)` | ceinture-écharpe (obi) avec plis enroulés, noeud sur le côté, 2 pans | `z0/z1`, `knot` (x), `tails` |
| `high_collar(name, mat, trim=)` | col de manteau relevé, ouvert devant, évasé vers le haut, plus haut derrière | `height` .34 (au-dessus = cache la bouche), `open_front` 1.0, `flare`, `back_rise` |

Cache toujours la jonction haute de `coat_skirt` sous `sash_wrap`, `ring` ou `pouch_belt`. Mets le haut du
manteau en `cloth(..., open_front=1.05)` avec des `lapels(gold)`. Pour les manches larges, utilise `cloth(...,
flare=.14)` avec un `ring` de poignet en or. Les jambes passent DANS les pans, comme en jeu RELL. Pour un rig de
combat, garde la cape courte (`mantle(length=1.6)`).
**Casque + `mantle` (Chevalier écarlate v9)** : l'anneau de cou de `mantle` est à hauteur de tête (haut du torse
+ .32) ; son col et ses dents déchirées cachaient la visière d'un `angular_helm`. Pour un col de cape en loques
sous un casque : `collar` ≈ .08, `length` ≈ .3, puis descends les objets de .25 (`o.location.z -= .25`).
Exemple complet testé : **`example_admiral.py`**. Il porte un manteau marine ouvert sur un torse nu (pecs et
abdos en léger relief, ombrés par la cuisson), des pans galonnés d'or, une étole crème, un chapeau à large bord,
une écharpe cramoisie et un pantalon bouffant dans des bottes.

### Itérer vite sur la forme (20 s au lieu de 7 min)
Ne cuis pas les textures à chaque essai. Construis les pièces, remplace les matériaux par des Principled unis et
ajoute un soleil rasant (`rotation (55°, 0, -65°)`). Ensuite appelle `preview(OUT/'test', views=((25,8),(155,8),(90,5)))`
sans `ch.build`. Les plis et les volumes se lisent tout de suite. Lance `ch.build` seulement quand la forme est
validée. Avant de modéliser d'après une image : `references/reference-analysis.md`. Après le build, compare avec
`tools/ref_compare.py compare`.

## Héros RELL (round 7) : `example_shadow_hunter.py`, `high_collar`, visage `--style rell`

Dans `eveil_v7`, le héros était trop simple : un manteau d'une seule coque, une chemise plate, aucun galon, un
visage plat. Un héros RELL empile des **couches qui se décollent**, chacune bordée d'un galon :
- chemise de valeur moyenne ;
- harnais en X avec anneau ;
- ceinture à boucle et poches ;
- manteau ouvert, revers de doublure violette ;
- **col relevé** (`high_collar`, derrière la mâchoire, bouche libre, galon argent) ;
- pans longs galonnés avec ourlet légèrement effiloché ;
- revers de manches, gants de cuir, bottes à sangle et boucle ;
- cheveux noirs avec reflet bleu ;
- visage peint.

Règle de valeurs : une masse sombre (manteau), une moyenne (chemise), du clair (galons, peau), et un accent
(violet, seulement à l'intérieur et au col). Tout sombre = illisible dans une scène sombre.

Visage : `decals.py face --style rell` (défaut, **v9**). v8 a été refusé : sur la vraie tête R6 les yeux étaient
minuscules, trop écartés, en amande fine (effet poupée). v9 est calé sur des gros plans du film RELL ET vérifié sur la
tête 3D (`images/face_rell_v9.jpg`) :
- **grands yeux** : chacun ~1/4 de la largeur du visage, centres à x .315/.685, y .5 ; ouverture **haute, presque
  rectangle arrondi** (dessus plat, côtés raides, bas rond) ; `angry`/`sharp` abaissent la paupière côté nez ;
- **iris énorme** (≈ 60 % de la largeur de l'œil, toute la hauteur) coupé par la paupière : tiers haut foncé, croissant
  clair en bas, contour foncé ; le blanc ne se voit qu'aux coins ; pupille = teinte la plus sombre de l'iris (`--pupil slit`
  = pupille fendue, yeux de bête/capitaine) ;
- **1 gros reflet** en haut à gauche + 1 petit en bas à droite (même côté sur les 2 yeux) ;
- **trait de cils très épais** brun-noir, encore plus lourd sur le tiers externe, avec une **aile** qui sort et retombe ;
  **pli de double paupière** marqué ; cil inférieur brun fin sur la moitié externe ; ombre gris-bleu sous le trait ;
- **sourcils épais** couleur des cheveux (`--hair`), lourds côté nez ;
- **peau peinte** teintée par `--skin` (creux des yeux, nez, narine, lèvre, mâchoire, blush).
**Contrôle obligatoire sur la tête 3D** (jamais sur le PNG à plat) :
`blender -b --factory-startup -P scripts/blender/face_check.py -- face.png check.png --skin '#c99a7c'`
→ vue de face + 3/4 de la tête R6 (`assets/r6_base.glb`) avec le décal ; compare à un gros plan RELL.
Toujours passer `--skin` (= couleur de la tête) et `--hair` (= couleur des cheveux) :
`python3 decals.py face OUT/face.png --eyes sharp --iris '#7a4630' --hair '#2a2230' --skin '#c99a7c' --brows angry --mouth line`.
`--style flat` garde l'ancien visage, jugé trop simple.

## Règles de qualité (ce que l'utilisateur a refusé)

- **Base R6 visible et respectée** : tête ronde Roblox, proportions R6 ; les vêtements suivent le corps (+0.04-0.15).
- **Relief partout** : au moins 3 niveaux superposés (corps → vêtement → détails : col, boutons, sangles, poches, plaques).
- **Cheveux** : `rbx_hair` uniquement — mèches larges à sillons et pointes fourchues, coiffées, en couches ; jamais de
  pics/cônes/fils, jamais de racine qui dépasse, jamais de mèche horizontale qui sort des épaules ou barre le visage.
  Vérifie face, profil, dos : le dos doit montrer des mèches qui tombent, pas des tentacules séparées.
- **Armure** : plaques nettes multicouches, V/chevrons, encoches, liserés ; couleurs base + ombre + clair + glow.
- **Volume** : lumière cuite (défaut), plis sculptés (`folds`/`bunch`), couches qui se décollent ; regarde la vue de dos :
  si elle est uniforme sans ombre ni pli, c'est raté.
- Budget : 15-35k tris par perso (décimation auto ; cheveux longs + barbe ~12k), < 20k par MeshPart, 4-5 textures 1024.
- Relis les 3 vues (Read) en les comparant à l'image de référence ; corrige une fois si besoin.

## Visage et tatouages : `scripts/tools/decals.py`

```
python3 decals.py face OUT/face.png --eyes sharp|round|angry|tired|closed --iris '#ffb02e' --brows angry|calm|thick
                   --mouth smirk|grin|line|open|frown|teeth --extra patch_right,scar,stubble,marks,lightning,blush
                   --hair '#hex' --skin '#hex' [--line '#hex'] [--pupil round|slit]
python3 decals.py tattoo OUT/tattoo.png --style lightning|tribal|stripes|runes --color '#141016'
```
Visage = Decal (Face Front) sur `Head`. Tatouages = Decal sur la face voulue d'un bras/du torse.

## Dans Roblox : `luau/R6Rig.luau`

Importer le FBX (3D Importer, un Model), uploader les PNG, `R6Rig.build(model, { textures = { Head = "rbxassetid://…",
Torso = "…", Arms = "…", Legs = "…", Hair = "…" } })` (ou `texture = …` si `build(split=False)`) : soude chaque
`<Part>__pièce` à sa partie, crée HumanoidRootPart + Motor6D R6 standard + Humanoid R6 + Animator, Neon sur `_glow`,
retourne le modèle s'il regarde à l'envers. Toutes les anims de `rbx_anim.py` jouent dessus. Ajoute le Decal visage.
Pour un starter character : renommer en `StarterCharacter` dans `StarterPlayer`.

## Avatar classique (sans Blender)

Pour des PNJ secondaires : rig R6 de Studio + `BodyColors` + Classic Shirt/Pants (template 585x559 peint avec Pillow)
+ Decal visage + accessoires (cheveux en MeshPart via `hair()` exporté seul).

## Règles d'implémentation (fusion du package "RELL Seas Tools")

- La documentation ne crée pas de fonction : ouvre la définition d'un helper avant de l'appeler (signature, unités).
- Une amélioration = du code réel + un exemple exécutable + un rendu de contrôle relu, pas une consigne de plus.
- Avant de fusionner une autre archive du skill, compare les fichiers : garde les scripts les plus récents et testés,
  n'écrase jamais un outil par une version documentaire ou non testée (voir `package-audit.md`).
- Passe neutre d'abord (géométrie, lumière simple, sans VFX), puis présentation, puis gameplay ; une lumière
  cinématique ne doit jamais cacher une mauvaise modélisation.
- Capuche, revers, pans, poignets = pièces distinctes avec épaisseur ; teste-les sur des poses R6 extrêmes.

## Garde-fou IP

Personnages **originaux** inspirés du style (silhouette, palette, vibe) ; pas de copie exacte de noms/symboles/designs.
Si l'utilisateur veut un personnage d'anime précis : préviens une fois du risque de modération, puis fais une version
"inspirée" (couleurs/attributs changés).
