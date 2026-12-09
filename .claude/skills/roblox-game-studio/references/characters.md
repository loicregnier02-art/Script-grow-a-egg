# Personnages R6 style Roblox/anime avec RELIEF

Regarde : `images/ref_char_r6_1.jpg`, `ref_char_r6_2.jpg`, `ref_char_r6_3.jpg` (avatars R6 visés : pirate cache-œil,
vieux barbu, tatouages éclairs), `ref_char_anime_1/2.jpg`, puis les sorties du kit `example_knight_preview.png`
et `example_captain_preview.png`. Anti-référence : `antiref_bad_output_sheet.jpg` (blocs nus, plume en piques plates).

## Principe

Un personnage = les 6 parties R6 (blocs **arrondis**, proportions R6 exactes) + des **pièces en relief** (armure,
manteau, manches, bottes, ceinture, cheveux, barbe, cape) qui dépassent du corps de 0.05-0.3 stud. Tout partage
**une seule texture atlas** peinte (dégradé + AO + reflets d'arêtes). Visage = Decal anime.

## Outil : `scripts/blender/rbx_character.py`

```python
from rbx_blender import reset, out_dir, painted
from rbx_character import *
reset(); OUT = out_dir()
skin = painted('skin', '#f2b98c', '#b9764e', ao=.5)
hairm = painted('hair', '#f4f4f8', '#8d8fa3', grad='attr', ao=.45, lines=.3)   # grad='attr' : racine sombre -> pointe claire
ch = Character('Name'); ch.body(torso=shirt, arms=skin, legs=pants, head=skin)
ch.add('Torso', 'coat', coat('coat', coatm, trim=gold))        # pièce = "<Part>__<nom>" dans le FBX
ch.add('Head', 'hair', hair('hair', hairm, style='spiky'))
ch.build(OUT, atlas=1024, face=OUT + '/face.png')               # FBX + atlas + 3 vues preview
```
Pièces : `rbox` (bloc arrondi), `plate` (plaque avec liseré + panneau en creux), `rivets`, `shell` (gaine autour d'un
membre), `pauldron` (épaulière à lames + pics), `belt` (`pad` si par-dessus un manteau), `strap`, `cape` (plis, bord
déchiré), `helmet`, `coat` (revers, col, pans), `sleeve` (manche bouffante + revers), `boots`, `hair`
(`spiky` shonen / `swept` / `messy` / `long`), `beard`, `eyepatch`, `mane` (plume/crinière/fourrure), `strand` (1 mèche).
Noms finissant par `_glow` → Neon en jeu (yeux, runes). Exemples testés : `example_knight.py` (armure complète,
plume en vraies mèches, cape), `example_captain.py` (cheveux, barbe, cache-œil, manteau en relief, visage).

## Règles de qualité (ce qui a été raté avant)

- **Cheveux / fourrure / plume = MÈCHES LARGES** (0.4-0.8 stud) qui se chevauchent, 20-45 mèches, un volume de racine,
  gravité, dégradé racine→pointe (`grad='attr'`). Jamais de cônes fins ni de fils.
- **Armure détaillée** : chaque plaque a un liseré (trim) + un panneau en creux ; épaulières en 2-3 lames ; rivets ;
  gorgerin, tassettes, genouillères, solerets ; couleurs : base + sombre + métal doré, reflets d'arêtes `edge .4-.6`.
- **Vêtements en relief** : manteau = coque + revers + col + pans ; manches avec revers ; bottes avec semelle et
  rabat ; ceinture/écharpe par-dessus. Le plat peint seul (Classic Shirt) ne suffit pas pour un perso principal.
- **Rond Roblox** : biseaux 0.12-0.3, tête très arrondie (0.32), pas d'arêtes vives.
- Budget : < 20k tris par MeshPart, 10-25k au total ; atlas 1024.
- Relis les 3 vues (Read) ; corrige une fois si nécessaire.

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
