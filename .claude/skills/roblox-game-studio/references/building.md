# Building : maps, ambiance, performance

## Construire la map sans clics

- **Petites structures / props** : modèles Blender (FBX) ou Parts générées.
- **Map** : un module builder Luau exécuté **une fois** (barre de commande Studio ou Studio MCP),
  qui crée Parts/Terrain à partir d'une table (`{ {"Part", size, cframe, color, material}, ... }`).
  Ensuite la map est sauvegardée dans la place : le builder n'est pas un script du jeu (ne pas le laisser dans ServerScriptService).
- **Terrain** : `workspace.Terrain:FillBlock/FillBall/FillCylinder` (eau, sable, herbe) — îles, lagons, collines.
- Grille de gameplay lisible : zones claires (spawn, boutique d'œufs, arène, zone de montures), chemins larges,
  points de repère hauts (phare, épave géante) pour l'orientation.

## Ville complète : `luau/CityGen.luau`

```lua
local CityGen = require(game.ReplicatedStorage.Shared.CityGen)   -- barre de commande Studio / Studio MCP, UNE fois
CityGen.build({ seed = 7, blocks = 6 })        -- 6x6 pâtés (~1000x1000 studs), puis sauvegarder la place
CityGen.lighting("sunset")                      -- "day" | "sunset" | "night" (lampadaires allumés, bloom)
```
- Grille de rues (asphalte, pointillés, passages piétons, trottoirs à bordure), **quartiers par distance au centre** :
  centre = tours de verre 110-260 studs (dalles + bandeaux vitrés + meneaux, retrait + antenne à feu rouge sur les plus
  hautes), anneau = immeubles brique/béton avec vitrines et auvents au rez-de-chaussée, périphérie = maisons à toit en
  pente avec jardin et clôture ; ~8 % de pâtés en **parcs** (fontaine, arbres, bancs, allées).
- Props : lampadaires (SpotLight) tous les 35 studs, arbres, bancs, bouches à incendie, voitures garées.
- **Remplacer les primitives par tes modèles Blender** : `CityGen.build({ props = { Lamp = m1, Tree = m2, Bench = m3, Car = m4 } })`
  (pivot = centre de la base, face -Z). Un modèle par type, cloné : la mémoire reste partagée.
- Options : `blockSize` (140), `roadWidth` (30), `sidewalk` (10), `lampEvery`, `parkChance`, `cars`, `origin`, `parent`.
- Pour un style précis (ville japonaise, médiévale, futuriste) : copie les fonctions `tower/apartment/house` et change
  palettes/formes ; garde la grille et les props. Repères de gameplay (arène, boutique, spawn) = pâtés réservés : construis
  la ville puis remplace le contenu de ces pâtés.
- Perf : ~2-4k Parts pour 6x6 ; au-delà de 4x4 active `StreamingEnabled`. Les fenêtres sont des bandeaux, pas des Parts
  individuelles (ne "améliore" pas en ajoutant une Part par fenêtre).
- **Non testé dans Studio depuis ici** : après le build, regarde la ville en jeu/Studio et corrige (toits, hauteurs).

## Ambiance (style cartoon lumineux des références)

**Préférer `luau/Look.luau`** (`Look.apply("day"|"golden"|"night"|"hall"|"storm")` puis `Look.audit()`) : mêmes
principes, avec contrôle anti-teinte. Voir `lighting-look.md`. Les valeurs ci-dessous restent valables pour `CityGen`.

```lua
Lighting.Technology = Enum.Technology.Future   -- ombres douces ; ShadowMap si perf
Lighting.Brightness = 3; Lighting.ClockTime = 14; Lighting.EnvironmentDiffuseScale = 1; Lighting.EnvironmentSpecularScale = 0.5
Atmosphere: Density .3, Haze 1, Color (199,221,255), Decay (106,112,125)
ColorCorrection: Saturation .2, Contrast .1 ;  Bloom: Intensity .6, Size 24, Threshold 1.6 ; SunRays: Intensity .05
Sky : nuages Roblox `Clouds` (Cover .6, Density .7) pour le ciel bleu à gros nuages des vidéos
```
Arène de test (comme les vidéos) : grand Baseplate gris à motif de grille, ciel bleu, rien d'autre.
Matériaux : SmoothPlastic + couleurs saturées pour le cartoon ; Neon uniquement pour la lumière/VFX.

## Checklist performance

- Parts statiques `Anchored`, `CanCollide` off pour le décor non marchable, `CastShadow` off pour les petits props.
- `StreamingEnabled` on pour les grandes maps ; modèles importants en `ModelStreamingMode = Persistent` si besoin.
- MeshParts : `RenderFidelity Automatic`, `CollisionFidelity Box/Hull` (jamais PreciseConvexDecomposition sur un gros mesh).
- Réutiliser meshes et textures (instances du même MeshId = mémoire partagée).
- Moins de 1 script actif par objet : un système central itère sur des tags (`CollectionService`).
