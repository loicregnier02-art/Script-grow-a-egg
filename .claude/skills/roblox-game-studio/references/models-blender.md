# Modèles 3D & montures dans Blender (style des références)

## Limites Roblox à respecter

- MeshPart : **max 20 000 triangles** (vise 8-15k pour une monture, 1-3k pour un prop, < 500 pour un mesh VFX).
- Textures : 1024x1024 max (au-delà, réduites). Une texture couleur par mesh suffit pour ce style.
- Skinning : 4 influences max par sommet ; bones nommés sans espaces.
- Échelle : kit = 1 unité Blender = 1 stud. Un joueur R6 fait ~5 studs ; une monture ~7-10 studs de haut/large.
- Face avant : **-Y dans Blender** (devient l'avant Roblox à l'export).

## Pipeline (kit `scripts/blender/rbx_blender.py`)

```
reset() -> matériaux painted(top, bottom) -> formes blob/limb/prim/spikes -> finalize(max_tris)
-> bake_painted(png) -> [rig + key_pose] -> export_fbx -> preview() -> Read des PNG -> itérer
```
Lance : `blender -b --factory-startup -P monstre.py -- assets/models/monstre`. Copie
`example_crab_mount.py` / `example_croc_mount.py` / `example_whale_mount.py` comme point de départ et utilise les pièces
de `rbx_creature.py` (section suivante) ; ne réécris pas le kit.

- `painted(name, top, bottom, ao, noise)` : dégradé dessus/dessous + AO + bruit, **cuit** dans la texture
  (c'est ce qui donne le look "peint à la main" des références même sous l'éclairage Roblox).
- `blob` : ellipsoïdes lisses (corps, tête, yeux, ventre). `limb(points, rayons)` : tubes organiques
  (pattes, bras, queue, cou, tentacules) via Skin modifier — mets un rayon plus gros aux articulations.
- `prim(kind, bevel=)` : objets durs (planches, coffres, selle, mâts) — toujours un petit bevel, jamais d'arêtes vives.
- `spikes(target, count, length, radius, where=lambda co, n: ...)` : pics orientés selon la normale
  (carapace, dos, pattes). `tilt` pour l'aspect organique.
- `mirror_x(obj)` pour la symétrie ; `finalize(..., remesh=0.08)` fusionne les parties organiques
  (plus propre pour le skinning, mais perd les arêtes nettes : à utiliser sur le corps seul).

## Kit créatures RELL : `scripts/blender/rbx_creature.py` (v9)

Le crabe v6 (pattes-spaghetti `limb`, petites pinces, pas de visage, peinture lisse) a été refusé à côté de
`ref_mount_crab.jpg`. Ce qui fait une monture RELL, et l'outil qui le fait :

| Trait RELL | Fonction |
|---|---|
| pattes **trapues segmentées** : chaque segment gonfle au milieu et se pince à l'articulation, **bande claire** à chaque jointure, **rangée de pics coniques** sur le dessus, pointe crème | `seg_leg(name, joints, radii, mat, tip_mat, band_mat, spikes_per=3)` |
| **pinces énormes** bicolores : paume gonflée, doigt fixe + doigt mobile (ouverts de `open_deg`), pointes crème, petites dents internes, pics sur la paume | `pincer(name, joints, radii, mat, tip_mat, band_mat, claw_len, claw_r)` |
| un **visage** : œil 3D (blanc, iris peint dégradé, pupille, reflet), **paupière en colère** (calotte coupée en pente vers le nez), arcade, pédoncule | `creature_eye(name, center, r, iris, lid_mat, side, angry=26, stalk_from=...)` |
| **grand sourire plein de dents** (lèvres, dents triangulaires, une dent de travers), cigare avec braise | `toothy_mouth(name, center, width, height, lip_mat, grin, cigar=True)` |
| une **histoire sur le dos** : île (herbe qui coule par-dessus le bord, sable, rochers), épave (bordage, mât, vergue, beaupré, drapeau tête de mort), rocher doré, ancre | `island`, `shipwreck`, `treasure`, `anchor` |
| **selle** : siège creusé, pommeau, troussequin, quartiers, sangles autour du corps + boucles, paquetage roulé | `saddle(name, loc, width, length, leather, strap, girth=(rx, rz, cz))` |
| plaques dorsales (croco, dragon) | `scutes(name, pts, radii, mat, count, height, rows)` |
| peinture **deux tons nette** (dessus saturé → éclairé, dessous crème/blanc), bord éclaboussé (baleine) + v9 : **cavité** (creux assombris, Cycles), **taches** Voronoi, **marbrures** | `painted(..., mid=, split=.36, split_noise=.45, cavity=.5, spots=('#hex', échelle, rayon, opacité), blotch=('#hex', quantité))` (rbx_blender) |
| tubes / cornes / doigts / dents sur mesure (section ronde, aplatie ou custom `shape=`) | `loft`, `horn`, `spike_row` |
| **sections à arête** (v9) : coupe de patte en crête haute (`CREST`), lame plate pour les pointes (`BLADE`) — jamais un tube rond pour une carapace | `seg_leg(..., shape=CREST)`, `loft(..., shape=BLADE)` |
| **pores / verrues / tubercules** posés sur la surface évaluée (dômes lisses 12x7) | `bumps(target, count, r, mat, seed, where=lambda p,n: ..., flat=.5)` |
| **tête-capsule de crabe** à l'avant : blob bosselé, sourire à dents + cigare, yeux pédonculés croisés, antennes fines vers l'extérieur, petits bras-pinces de bouche | `crab_head(name, center, r, shell, cream, lip_mat, iris, cigar, antennae)` |
| **plaques ventrales** posées SUR l'ellipsoïde du corps (pas des œufs qui flottent) | `plate_grid(name, ell_center, ell_radii, mat, az, el, cols, rows)` |
| **couverture / drapé** sur le dos (section en arc 90 = dessus ; arc (10,170) = selle, PAS (-35,215) qui fait une couche-culotte) | `drape(name, pts, radii, mat, arc, thick)` |
| props : tonneau, épave avec drapeau déchiré + 2e mât + cabine, **île dans un plat** (bord de carapace + bosses) | `barrel`, `shipwreck`, `island(..., rim_mat=, rim=)` |
| rig **rigide** fiable (chaque pièce détachée → l'os le plus proche) + marche alternée | `rig_parts`, `walk_cycle`, `key_rot` |

Exemples testés (copie le plus proche, garde la structure) :
- `example_crab_mount.py` (v9) — crabe-île pirate : carapace bosselée + plaques ventrales, tête-capsule `crab_head`
  à l'avant, 8 pattes `seg_leg` à section CREST (emboîtures évasées, bandes crème, pics rouges, pores, pointe crème plate),
  2 grosses `pincer` à doigts BLADE dentés ; île dans un plat rouge + épave à drapeau déchiré + tonneaux + rocher doré
  + ancre. **2 MeshParts** : `CrabMount` 19,2k tris (texture 2048) + `CrabIsland` 11,6k tris (texture 1024), même rig.
  Rendu : `references/images/example_crab_mount_preview.png` (+ `_back`), comparaison réf / v8 / v9 : `creatures_v8_vs_v9.jpg`.
- `example_croc_mount.py` (v9) — croco jaune (peau tachetée + cavité, bosses, arcades et bosses du museau, pattes `limb` lisses,
  couverture blanche drapée + bordures cuir, mâchoires à dents en zigzag, corne en croissant sur le nez,
  queue en croissant, pattes courtes à griffes, plaques brunes, tapis blanc + selle) ; marche + queue/tête.
- `example_whale_mount.py` — baleine à bosse (dessus marine / ventre blanc éclaboussé, tubercules, longues nageoires
  bosselées, nageoire caudale sur un os `Tail`, petit œil, selle sur couverture rouge, sangle + boucle, paquetage vert) ; nage.
`QUICK=1 blender -b ... -P example_xxx.py -- OUT` = formes seules en ~30 s (pas de cuisson) pour itérer vite.
Gros plans : écris un petit pilote qui `exec` l'exemple (attrape `SystemExit`) puis rend 2-4 caméras
(centre, azimut, élévation, distance) sur la tête, une patte, la pince — c'est là que se voient les défauts
(bosses facettées, pics qui ressemblent à des éclats, antennes devant les yeux, plaques qui flottent).
Éclairage d'aperçu v9 : soleil chaud 1.6 + **contre-jour froid** `rbx_rim` 1.4 + ambiance bleutée → volumes lisibles.

Règles :
- Proportions : pattes de crabe rayon 0.4-0.5 stud (jamais < 0.3), pinces `claw_r` ≥ 0.8 ; le visage doit se lire de 20 studs.
- 3 couleurs par créature + accents : couleur de base saturée, dessous crème/blanc (`split`), bandes claires ; props
  (herbe, bois, or, roche) en couleurs franches.
- Chaque monture a un visage expressif (yeux à paupière, bouche) ou un œil mignon (baleine) — jamais une tête vide.
- Relis vue avant + vue arrière, puis `ref_compare.py compare REF.png preview.png` ; corrige les 2-3 plus gros écarts.
- Budget : `finalize(max_tris=19500)` (limite MeshPart 20k). Plus de détails ? Sépare l'île/la selle dans un 2e MeshPart
  (`rig_parts([corps, ile], ...)` accepte une liste : les 2 meshes suivent le même squelette).
- « Mid » = tubes ronds lisses + une couleur unie. Le niveau RELL vient de : arêtes (CREST/BLADE), bosses/pores,
  bandes aux articulations, pointes d'une 2e couleur, taches + cavité, et un visage qui raconte quelque chose.

## Armes RELL : `scripts/blender/rbx_weapons.py` (v9 : acier bleuté facetté plus contrasté, or chaud à cavité)

`katana`, `cutlass` (sabre de pirate à coquille et branche de garde), `greatsword` (garde à volutes, gemmes),
`dark_blade` (lame d'ombre à fil violet lumineux), `flintlock` (pistolet à silex), et les briques `blade(kind='single'|'double',
curve, taper, tip, clip)` (lame à facettes + **liseré clair** + gouttière sombre), `grip` (poignée à **tressage croisé**),
`weapon_mats(palette)` (acier froid, or chaud, cuir, tresse crème, gemme émissive ; `tag` pour une variante).
Règles RELL : proportions **épaisses** (lame 1.5-2x plus large que réel), acier facetté + or chaud, 2-3 matières,
garde/pommeau avec du caractère. Convention : poignée à l'origine, lame vers +Z (Roblox +Y), tranchant vers +X ;
arme = 1 MeshPart `Handle` d'un `Tool`, `Tool.Grip = CFrame.new()` ; ajoute une Attachment `Tip` au bout pour les traînées.
Exemple : `example_weapons.py` (5 armes, 2-6k tris chacune, texture 512) → `references/images/example_weapons_preview.png`.

## Rig & animations de créature

**Montures faites de pièces (pics, dents, props) : `rig_parts(obj, bones, reach={'Body': 1.6})`** (rbx_creature) — chaque
pièce détachée suit 100 % l'os le plus proche ; les poids automatiques échouent souvent sur des dizaines de pièces.
`walk_cycle(arm, [(os, tête, groupe 0|1)])` fait une marche alternée ; `key_rot(arm, os, frame, axe_monde, degrés)`.
`rig(obj, bones)` : liste `(nom, tête, queue, parent)`, poids automatiques (corps organique d'un seul tenant). Pour une monture :
`Root` (au sol) > `Body` > `Head`, `Tail1..n`, `Leg_FL_1/2`, etc. Anime avec `key_pose(arm, frame, {bone: (rx,ry,rz)})`
à 30 fps : idle (respiration 2 s, bob du corps), walk/run (cycle de pattes en opposition diagonale),
attaque optionnelle. Exporte avec `export_fbx([mesh, arm], path, anim=True)`. Dans Studio : importer le rig
FBX, puis dans l'Animation Editor > Import > From FBX Animation pour chaque action, et publier.
Alternative simple pour les montures : rig minimal (Root+Body) et animation procédurale côté client
(bob sinusoïdal + inclinaison selon la vitesse) — zéro asset d'animation, très bon rendu pour le coût.

## Contrôle qualité (avant export)

1. `preview()` -> lire les PNG : silhouette lisible de loin ? proportions exagérées ? couleurs saturées ?
2. Triangles affichés par `finalize` < limite ; taille en studs cohérente.
3. Pas de parties flottantes (tout se touche) ; pas de faces internes énormes.
4. Compare aux références de l'utilisateur ; corrige les 2-3 écarts les plus visibles, pas plus.

## Image -> 3D (optionnel, demander d'abord)

Si un connecteur de génération 3D est disponible (ex. `generate_3d`) et que l'utilisateur accepte le coût :
concept image dans le style des références -> modèle 3D -> import dans Blender (`bpy.ops.import_scene.gltf`)
-> `finalize(max_tris)` (décimation + UV) -> re-bake de la texture si besoin -> rig -> export.
C'est le chemin le plus rapide vers un niveau de détail "sculpté" ; le kit procédural reste la base
fiable et gratuite.
