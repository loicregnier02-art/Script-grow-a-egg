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
`example_crab_mount.py` comme point de départ ; ne réécris pas le kit.

- `painted(name, top, bottom, ao, noise)` : dégradé dessus/dessous + AO + bruit, **cuit** dans la texture
  (c'est ce qui donne le look "peint à la main" des références même sous l'éclairage Roblox).
- `blob` : ellipsoïdes lisses (corps, tête, yeux, ventre). `limb(points, rayons)` : tubes organiques
  (pattes, bras, queue, cou, tentacules) via Skin modifier — mets un rayon plus gros aux articulations.
- `prim(kind, bevel=)` : objets durs (planches, coffres, selle, mâts) — toujours un petit bevel, jamais d'arêtes vives.
- `spikes(target, count, length, radius, where=lambda co, n: ...)` : pics orientés selon la normale
  (carapace, dos, pattes). `tilt` pour l'aspect organique.
- `mirror_x(obj)` pour la symétrie ; `finalize(..., remesh=0.08)` fusionne les parties organiques
  (plus propre pour le skinning, mais perd les arêtes nettes : à utiliser sur le corps seul).

## Recettes par référence

**Crabe-île pirate** (voir exemple) : carapace = blob aplati rouge saturé (`#ff5a3c` / dessous `#f2b58c`),
anneau de bord, 20+ pics coniques sur le pourtour, 8 pattes `limb` avec genou épais et pointe claire,
2 pinces = blob + doigt + pouce, yeux sur pédoncules (jaune + pupille), visage colérique (sourcils = petits
prims inclinés), **île sur le dos** : disque herbe, rochers, coffre/trésor doré, épave (coque cylindre
couché + bordage en prims), mât + drapeau noir (Decal tête de mort originale sur le plan du drapeau dans Roblox), ancre gravée (Decal).

**Baleine-monture** : corps = `limb` le long de l'axe Y avec rayons croissants puis décroissants
(tête massive), ventre blanc rayé = matériau séparé avec `painted('belly', '#e8ecff', '#b9c3e6')` sur un blob
aplati collé dessous, nageoires = blobs aplatis (scale z faible) inclinés, queue = 2 blobs aplatis en V,
bosses sur la tête = `spikes` très courts et larges ou petits blobs, œil bleu brillant (blob + pupille).
Selle : `prim('cylinder')` aplati + bevel, tapis rouge sous la selle, sangles = `prim('cube')` fins qui
entourent le corps, boucle dorée, sacs de couchage verts = cylindres couchés. Marques blanches : un
deuxième matériau clair sur des blobs fins posés sur la peau.

**Crocodile doré à carapace** : corps bas `limb` + 4 pattes courtes épaisses, gueule = 2 blobs allongés
(mâchoires) + dents (`spikes` blanches orientées vers le bas/haut le long des mâchoires), crête de
pics sur la carapace (`spikes` filtrés `n.z > .5`), carapace/selle = coque `blob` brune + bord crénelé,
harnais blanc = bandes `prim` ; queue en `limb` effilée terminée par une forme en croissant (2 limbs).
Couleur `#e8c21e` / dessous `#a88a10`, `metal=.3` pour l'éclat doré.

## Rig & animations de créature

`rig(obj, bones)` : liste `(nom, tête, queue, parent)`, poids automatiques. Pour une monture :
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
