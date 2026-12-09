# Building : maps, ambiance, performance

## Construire la map sans clics

- **Petites structures / props** : modèles Blender (FBX) ou Parts générées.
- **Map** : un module builder Luau exécuté **une fois** (barre de commande Studio ou Studio MCP),
  qui crée Parts/Terrain à partir d'une table (`{ {"Part", size, cframe, color, material}, ... }`).
  Ensuite la map est sauvegardée dans la place : le builder n'est pas un script du jeu (ne pas le laisser dans ServerScriptService).
- **Terrain** : `workspace.Terrain:FillBlock/FillBall/FillCylinder` (eau, sable, herbe) — îles, lagons, collines.
- Grille de gameplay lisible : zones claires (spawn, boutique d'œufs, arène, zone de montures), chemins larges,
  points de repère hauts (phare, épave géante) pour l'orientation.

## Ambiance (style cartoon lumineux des références)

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
