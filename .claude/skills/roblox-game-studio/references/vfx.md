# VFX style anime / battlegrounds

## Les briques

| Brique | Asset | Roblox |
|---|---|---|
| Sparkles / étoiles 4 branches | `sparkle.png` | ParticleEmitter, LightEmission 1, Size 0.5->2->0, Lifetime .3-.6, couleurs rose/cyan/blanc |
| Glow / orbe | `glow.png` | ParticleEmitter LockedToPart, ou Billboard |
| Onde de choc | `ring.png`, `shockwave.png` / mesh `vfx_ring` | Emitter `Orientation = VelocityPerpendicular` OU MeshPart qui grossit + fade |
| Couronne de pics (impact) | mesh `vfx_crown` | MeshPart Neon noir/rouge/vert qui jaillit (Size Y 0 -> 1) en 0.08 s puis fade |
| Dôme d'explosion | mesh `vfx_dome` | ForceField/Neon blanc-cyan, Size x0.2 -> x1, Transparency 0 -> 1 en .3-.5 s |
| Pilier / colonne | mesh `vfx_pillar` | Neon rose, monte (Size Y) puis s'affine (X/Z -> 0) |
| Beam / laser | `streak.png` | `Beam` entre 2 Attachments, Width 3->0, TextureSpeed 3, LightEmission 1 ; + noyau blanc plus fin |
| Slash | mesh `vfx_slash` / `slash.png` | MeshPart orienté par coup, ou Trail sur l'arme |
| Tornade / vent | mesh `vfx_swirl` | tourne (CFrame) + fade, blanc 0.4 transparent |
| Speed lines | `speedlines.png` | ImageLabel plein écran (`VFX.speedLines`) |
| Fissures sol | `cracks.png` | Decal sur une Part plate au sol, fade 2-3 s |
| Fumée / poussière | `smoke_flipbook.png` | Emitter `FlipbookLayout Grid4x4`, `FlipbookMode OneShot`, LightEmission 0, gris |
| Débris | `shards.png` ou petites Parts | Emitter avec Acceleration (0,-60,0) |
| Impact frame | — | `VFX.impactFrame(chars)` : silhouettes Highlight noires/blanches + ColorCorrection saturée/inversée 2-4 frames |
| Flash / teinte | — | `VFX.flash(color, brightness, t)` |
| Secousse | — | `VFX.shake(amp, dur)` |

Générer : `python3 scripts/tools/vfx_textures.py assets/vfx sparkle ring speedlines` et
`blender -b --factory-startup -P scripts/blender/vfx_meshes.py -- assets/vfx crown dome ring`.
Ne génère que ce que les recettes utilisent.

Réglages ParticleEmitter clés : `Rate = 0` + `:Emit(n)` pour les bursts ; `LightEmission = 1` (additif, glow) ;
`LightInfluence = 0` ; `ZOffset` positif pour passer devant ; `Speed` élevé + `Drag` 5-10 pour une explosion
qui freine ; `SpreadAngle (180,180)` pour sphérique ; `Squash` pour étirer les étincelles ; `Brightness` 2-5 pour les cœurs.
Max ~ quelques centaines de particules actives par effet ; préférer des meshes qui grossissent (1 objet) aux nuées.

## Définir les templates (code, versionné dans Rojo)

Dans un module client du jeu (ex. `Client/FX.luau`), une fois :
```lua
local AssetService = game:GetService("AssetService")
VFX.TEMPLATES.vfx_ring = function()
  local m = AssetService:CreateMeshPartAsync(Assets.Meshes.vfx_ring)   -- MeshId n'est pas modifiable en script autrement
  m.Anchored, m.CanCollide, m.CanQuery, m.CanTouch, m.CastShadow = true, false, false, false, false
  m.Material, m.Color, m.Size = Enum.Material.Neon, Color3.fromRGB(255, 61, 127), Vector3.new(6, 0.2, 6)
  return m
end
VFX.TEMPLATES.HitSpark = function()
  local p = VFX.carrier()
  VFX.particles(p, { Texture = Assets.Images.sparkle, EmitCount = 12, Lifetime = NumberRange.new(.2, .4),
    Speed = NumberRange.new(20, 40), Drag = 8, SpreadAngle = Vector2.new(180, 180),
    Size = {{0, 1.5}, {1, 0}}, Color = Color3.fromRGB(255, 220, 240), Squash = {{0, 1}, {1, 1}} })
  return p
end
```
Puis `VFX.RECIPES.Nom = function(cf, ...) ... end` et `Net.listen("FX", VFX.play)`. Les templates Studio
(`ReplicatedStorage.Assets.VFX`) restent possibles si l'utilisateur préfère les régler à la main.

## Recette "Ultime" (décomposition de la vidéo de référence)

| t (s) | Événement | Implémentation |
|---|---|---|
| 0.00 | Charge : écran teinté rose désaturé, perso illuminé | `VFX.flash(Color3.fromRGB(255,170,190), 0.1, 0.8)` + ColorCorrection Saturation -0.6 |
| 0.05 | Lignes de vent blanches autour du perso + halo au-dessus de la tête | `vfx_swirl` qui tourne + `vfx_ring` horizontal rose au-dessus |
| 0.40 | Impact frame (postérisé vert/noir/blanc) | `VFX.impactFrame({char})` |
| 0.45 | Orbe chargé dans la main : glow rose + étincelles + anneau | emitter glow LockedToPart + sparkles + `vfx_ring` face caméra |
| 0.90 | Tir : laser orange-rouge vers l'horizon, speed lines, anneau blanc | `Beam` (streak) + `VFX.speedLines(0.6)` + `VFX.burst("vfx_ring", ...)` + son `beam_fire` |
| 1.40 | Flash inversé cyan | `VFX.flash(Color3.fromRGB(0,255,255), 0.6, 0.1)` |
| 1.50 | Explosion : dôme rose/rouge, flammes en anneau, noyau bleu, losanges | `vfx_dome` + `vfx_ring` x2 (rotation) + sparkles + `explosion` + `VFX.shake(4,.5)` |
| 1.90 | Couronne de pics colorés qui jaillit + impact frame noir/blanc | `vfx_crown` (Neon) + `VFX.impactFrame` |
| 2.30 | Dôme blanc/cyan géant (flash) | `vfx_dome` x3 taille, 0.25 s |
| 2.50 | Pilier de lumière rose avec anneaux, étincelles qui restent 1 s | `vfx_pillar` + 2 `vfx_ring` + sparkles lents |

Écris-le comme une entrée de `VFX.RECIPES` avec `task.delay(t, ...)` ; le serveur n'envoie qu'un seul `FX`.
Le son suit le même tableau (`beam_charge` à 0, `beam_fire` à 0.9, `heavy_impact`/`explosion` à 1.5, `ground_slam` à 1.9).

## Palette

Rose `#ff3d7f`, rouge `#ff2a2a`, cyan `#3dfcff`, bleu électrique `#3d5bff`, jaune `#fff23d`, blanc pur,
noir pur pour les impact frames. 2-3 couleurs par capacité maximum, une couleur signature par personnage.

## Performance

Tout VFX est client ; nettoyer avec `Debris`; pas plus de 31 `Highlight` simultanés ;
désactiver les effets lourds si `UserGameSettings().SavedQualityLevel` est bas ; réutiliser les templates (clone).
