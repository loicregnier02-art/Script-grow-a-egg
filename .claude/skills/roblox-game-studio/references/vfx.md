# VFX anime / battlegrounds

> Pour un effet construit dans Studio (Studio MCP), la méthode est `../vfx-pro/VFX.md` (lis `../vfx-pro/LESSONS.md`
> d'abord). Ce fichier reste valable pour le kit `luau/VFX.luau` et les textures `vfx_textures.py`.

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

Recettes incluses : `HitLight`, `HitHeavy`, `BlackFlash` (éclairs rouges/noirs + volute d'énergie + impact frame), `GroundSlam`,
et l'**invocation d'ombre** pilotée par marqueurs (`ShadowGather`, `ShadowArise`, `ShadowEmerge`, `ShadowEyes`, ou `Summon` qui
enchaîne tout, voir plus bas). Nouvelle capacité = nouvelle entrée `VFX.RECIPES` dans un module du jeu, **pas** un nouveau script.
Le serveur envoie un seul `FX` (`Net`) au marqueur d'anim ; chaque client appelle `VFX.play(nom, cf, ...)`.

## Ombre / invocation (round 6) : de l'ENCRE, pas un cercle violet

Retour de l'utilisateur sur `eveil_v6` : VFX « tout pourris ». Il y avait un cercle violet générique, des éclairs
fins et un flash blanc plein écran. La magie d'ombre lisible, c'est de l'**encre noire avec un liseré froid
fin** : on lit la forme par le noir, le liseré (violet ou bleu) ne fait que la découper. Les couches d'encre ont
`LightEmission 0`, sinon le noir disparaît. Seuls les fissures, les yeux et un halo faible sont additifs.

Textures (`vfx_textures.py`, palettes `purple`/`blue`/`dark`) :
- `ink_pool` : flaque aux doigts irréguliers ;
- `shadow_flame_flipbook` (4x4) et `shadow_wisp` : flammes et volutes d'encre ;
- `tendril_strip` : texture de Beam ;
- `shadow_cracks` : fissures lumineuses au sol ;
- `eye_glow` : yeux.
Mesh : `vfx_meshes.py tendrils` (griffes qui montent, se penchent puis se recourbent) et `ink_pillar`.

| Fonction | Usage |
|---|---|
| `VFX.inkPool(pos, radius, life, palette)` | flaque d'encre au sol qui s'étale puis se rétracte |
| `VFX.tendrils(pos, n, height, t, palette)` | tentacules en Beams (largeur/courbure animées) + mesh optionnel `Assets.Meshes.vfx_tendrils` |
| `VFX.shadowFlames(part, scale, palette)` | flammes d'encre + volutes sur une partie (soldat qui émerge), renvoie `stop()` |
| `VFX.eyes(head, palette, color)` | 2 yeux lumineux + PointLight + éclat, renvoie `stop()` |

Recettes, une par marqueur de l'anim (`anim_examples/summon_caster.json` / `summon_soldier.json`) :
- `Gather` (0.90 s) → `ShadowGather` : désaturation -0.4 et contraste +0.3, **sans teinte** (la teinte violette lavait
  `eveil_v7`), flaque, volutes qui rampent vers le lanceur ;
- `Arise` (2.62 s) → `ShadowArise` :
  - flash SOMBRE (-0.35), pas blanc ;
  - fissures, 7 tentacules, gerbe de flammes et de volutes d'encre, anneau de vent noir ;
  - impact frame sur le lanceur et shake ;
  - retour à la normale à 3.4 s ;
- `Emerge` → `ShadowEmerge` : flammes d'ombre sur le torse du soldat pendant 1.3 s ;
- `EyesGlow` (5.0 s) → `ShadowEyes`.
**Interdit** : scène entière teinte en violet (lumière : `lighting-look.md`), cercle runique violet générique, éclairs fins comme élément principal, flash blanc plein écran pour
de la magie d'ombre.

### Maquette avant Roblox : `scripts/blender/vfx_mock.py`
```
blender -b --factory-startup -P scripts/blender/vfx_mock.py -- scripts/anim_examples/arise_vfx_mock.json OUT.png TEXTURE_DIR
```
Rend une image fixe EEVEE : ciel, sol, mannequins R6 et calques (`decal` au sol, `billboard` face caméra avec
image de flipbook, `mesh` sombre avec liseré en coque inversée). Il sert à juger la composition, les valeurs et les
couleurs AVANT d'écrire le Luau. Résultat de référence : `images/vfx_arise_mock.png`. Si la maquette ne se lit
pas en noir et blanc (forme noire nette sur fond plus clair), le VFX ne marchera pas en jeu.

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
