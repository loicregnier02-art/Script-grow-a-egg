# VFX anime / battlegrounds

Regarde d'abord `images/ref_vfx_ultimate_frames.jpg`, `images/ref_anim_r6_boxing_sheet.jpg` (vent blanc, impact
frames blancs), `images/ref_anim_vfx_sheet_2.jpg`, `images/ref_anim_vfx_sheet_3.jpg`, et l'anti-référence
`images/antiref_bad_output_sheet.jpg`.

## Pourquoi l'ancien rendu était moche (à ne JAMAIS refaire)

- **Sphères/polyèdres facettés pour la fumée** ("ronds bizarres") → la fumée = flipbook texturé (`smoke_flipbook`), LightEmission 0.
- **Tubes fins / Beams fins pour du vent ou de l'énergie** ("petits fils") → traits de vent = sprites `wind` / `wind_ring`
  larges et translucides, qui tournent et grossissent.
- **Un seul élément Neon plein** → toujours 3-6 **couches texturées** : flash cœur blanc (0.05 s) + forme colorée
  (slash/impact/anneau) + secondaire (étincelles étirées, vent) + résidu (fumée, poussière, fissures, braises).
- **Pas de timing** → arrivée en 0.03-0.08 s, sortie lente 0.3-0.8 s, échelle qui dépasse puis se pose, tout s'efface.

## Textures : `scripts/tools/vfx_textures.py`

```
python3 vfx_textures.py assets/vfx --palette purple slash impact magic_circle aura_flipbook lightning
python3 vfx_textures.py assets/vfx wind wind_ring shock_soft smoke_flipbook dust cracks glow sparkle speedlines
python3 vfx_textures.py /tmp/check --sheet      # planche de contrôle (Read dessus)
```
Colorées (palette `red blue purple gold green white dark fire` : bord sombre → corps saturé → cœur blanc) :
`slash` (croissant effilé, bord brillant), `impact` (étoile irrégulière), `spark` (étincelle étirée), `lightning`,
`magic_circle` (cercle runique), `fire_flipbook`, `aura_flipbook` (4x4), `energy_flipbook` (4x4 : volutes d'énergie
à **contour d'encre noir** et cœur blanc, style "Black Flash" ; LightEmission 0 sinon le noir disparaît). Blanches à teinter : `wind`, `wind_ring`,
`shock_soft`, `smoke_flipbook` (4x4), `dust`, `glow`, `sparkle`, `ring`, `speedlines`, `cracks` (sombre, sol), `blood`, `spiral`.
Nom de fichier = clé dans `Config.Assets.Images` (ex. `slash_purple`, `wind`). Ne génère que ce que les recettes utilisent.

## Runtime : `luau/VFX.luau` (client)

| Fonction | Usage |
|---|---|
| `VFX.sprite(cf, tex, {life,size,alpha,rot,spin,facing,light,bright})` | **1 particule plate** dans le plan normal à `cf.UpVector` (`VelocityPerpendicular`) : slash, anneau au sol, cercle magique, onde. `facing=true` → face caméra (étoile d'impact). Pas de mesh à uploader. |
| `VFX.emit(preset, cf, overrides)` | presets `sparks` (VelocityParallel + Squash), `smoke` (flipbook), `dust`, `fire`, `wind`, `blood` (gravité), `embers` |
| `VFX.slash(cf, palette, size, angle)` | croissant coloré + cœur blanc qui tournent |
| `VFX.dome(cf, color, size, t)` | coque ForceField translucide qui gonfle (dôme de vent / onde de choc) |
| `VFX.crater(pos, radius, n, debris)` | anneau de rochers (matériau du sol) qui jaillit + débris physiques + fissures |
| `VFX.aura(part, tex, color, dark)` | aura continue (flipbook), renvoie `stop()` |
| `VFX.energyFist(limb, palette)` | énergie qui enveloppe le poing/pied (bas du membre) pendant l'anticipation, renvoie `stop()` ; à couper au marqueur `Hit` puis `VFX.play("BlackFlash", cf, chars, palette)` |
| `VFX.impactFrame(chars)` | 2 frames silhouettes noires/blanches + scène brûlée |
| `VFX.grade(sat, tint, contrast, t)` / `resetGrade` / `flash` | étalonnage (désaturé gris, violet sombre…) |
| `VFX.titleCard(text, sub, color)` | bandes noires + titre qui claque ("ARISE", nom de l'attaque) |
| `VFX.speedLines`, `VFX.shake`, `VFX.hitStop` | lignes de vitesse écran, secousse, gel des tracks |

Recettes incluses : `HitLight`, `HitHeavy`, `BlackFlash` (éclairs rouges/noirs + volute d'énergie + impact frame), `GroundSlam`, `Summon` (invocation d'ombre : désaturation violette,
cercle runique qui tourne, aura sombre, fumée noire, éclairs, puis à 1.4 s impact frame + dôme + onde au sol + braises +
title card + shake). Nouvelle capacité = nouvelle entrée `VFX.RECIPES` dans un module du jeu, **pas** un nouveau script.
Le serveur envoie un seul `FX` (`Net`) au marqueur d'anim ; chaque client appelle `VFX.play(nom, cf, ...)`.

## Réglages qui font "pro"

- Couleurs : 2-3 par capacité + blanc. Additif (`LightEmission 1`) pour l'énergie, **0** pour fumée/poussière/sang.
- Étincelles : `Orientation VelocityParallel`, `Squash` 3→1, `Speed` 40-120, `Drag` 5-8 (freinent net).
- Fumée : flipbook Grid4x4 OneShot, `Rotation` aléatoire, `RotSpeed` ±40, `Size` qui grossit, gris/noir/violet foncé.
- Vent blanc (réf. boxe) : sprites `wind` 0.3-0.4 s qui tournent (RotSpeed 200-400) et grossissent 3→18 + `wind_ring` au sol.
- Impact : étoile face caméra 0.12-0.18 s + onde au sol + étincelles + (lourd) dôme + impact frame + hit-stop + shake.
- Sol : `crater` + `dust` + fissures qui restent 2-3 s. Scène désaturée (`grade(-0.6, ...)`) pendant les ultimes.
- Toujours accompagné du son (sfx.md) et de la secousse proportionnelle.

## Meshes optionnels (`scripts/blender/vfx_meshes.py`)

crown, ring, dome, swirl, slash, pillar, spikes → seulement pour des formes 3D que les sprites ne rendent pas (couronne de
pics, pilier). Les texturer (`TextureID` = texture du kit), jamais en Neon plein uni. `AssetService:CreateMeshPartAsync(id)`
pour les créer en code.

## Performance

Tout VFX est client ; `Debris` partout ; < 300 particules actives par effet ; ≤ 31 `Highlight` simultanés ;
alléger si `UserGameSettings().SavedQualityLevel` est bas.
