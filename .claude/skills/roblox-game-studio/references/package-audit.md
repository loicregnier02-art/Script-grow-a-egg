# Audit de package — état réel du skill (fusion v5)

Fusion de l'archive `roblox-game-studio-rell-seas-tools-final.zip` (basée sur la version 3 du skill + documents de
direction artistique + code non testé) avec la version 4 du dépôt (vêtements sculptés, 4 textures).

## Gardé du dépôt (testé, rendus relus)
- `rbx_r6kit.py` : `cloth()` sculpté (plis, tassement, évasement, bouffant, ouvertures), `hood`, `lapels`, `ring`,
  `strap`, `pouch_belt`, `scarf`, `face_plate` (panneaux), `band`, `angular_helm`.
- `rbx_character.py` : `Character.build()` = lumière cuite + bake haute→basse + **4 textures 1024** (Head/Torso/Arms/Legs)
  + **5e texture Hair** (nouveau) ; `R6Rig.luau` assigne `textures = {Head, Torso, Arms, Legs, Hair}`.
- `example_monarch.py` (manteau long à capuche), `example_captain.py`, `example_knight.py`, `example_brawler.py`.
- Animations (`rbx_anim.py`, membres qui se détachent/tournent), VFX, SFX, CityGen : inchangés.

## Nouveau dans cette version (testé, rendus relus)
- `rbx_hair.py` : cheveux sculptés (mèches à sillons + pointes fourchues, coiffage sur le crâne + gravité +
  collisions, peinture de fibres), styles `long`, `slick` (+ queue de cheval), `messy`, `swept`, `short`, barbes.
- `example_elder.py` (vieux marin style RELL Seas) ; captain/monarch/brawler passés aux nouveaux cheveux.

## Repris de l'archive
- `visual-direction-rell-solo-leveling.md` (complété : observations RELL Seas en jeu, section cheveux → `rbx_hair`),
  `quality-gates.md`, `cinematics.md`, `art-direction-sources.md`, règles d'implémentation (dans `characters.md`).

## Non repris de l'archive (et pourquoi)
- `premium_coat`, `_premium_panel_mesh`, `hair_premium`, `premium_materials`, `hood()` de `rbx_character.py` et
  `example_shadow_mage_premium.py` : jamais exécutés dans Blender ; le manteau était fait de panneaux plats + boîtes
  (`rbox`), ce qui donnait l'effet « 2D » refusé ; `hair_premium` reprenait les rubans plats (refusés). Remplacés par
  `cloth()`/`hood`/`lapels` (exemple `example_monarch.py`) et `rbx_hair.py`.
- `README-*.md`, `TECHNICAL-CHANGELOG.md` : contenus devenus faux (ex. « atlas unique ») — résumés ici.

## Si une autre archive arrive
1. Comparer les fichiers à ce dépôt (`diff -rq`), chercher les helpers annoncés dans le code.
2. Exécuter un exemple et relire les rendus avant d'adopter un nouvel outil.
3. Garder le plus récent testé, mettre à jour ce fichier.
