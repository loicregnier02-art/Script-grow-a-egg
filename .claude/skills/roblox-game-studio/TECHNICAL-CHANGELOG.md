# RELL Seas Tools — modifications techniques

Cette version ajoute du code Blender réel, et pas uniquement des consignes.

## Ajouts
- Panneaux de tissu à plis géométriques : `_premium_panel_mesh`.
- Capuche avec ouverture faciale et doublure : `hood`.
- Manteau à pans séparés, revers et doublure : `premium_coat`.
- Cheveux en mèches larges et courbes : `hair_premium`.
- Matériaux dédiés tissu / doublure / métal / cuir / énergie : `premium_materials`.
- Exemple de génération du Mage d'ombre : `example_shadow_mage_premium.py`.
- Vérification syntaxique statique : `verify_syntax.py`.

## Limites déclarées
- Le ZIP n'a pas été exécuté dans Blender ici ; la syntaxe Python est vérifiable sans Blender, mais la géométrie doit être rendue dans Blender pour validation visuelle.
- `Character.build()` utilise toujours un atlas unique. Aucun système multi-atlas n'est revendiqué.
- Les pièces sont soudées à leurs parties R6. Les pans de manteau ne sont pas simulés en tissu dynamique ; une animation secondaire dédiée nécessitera un système supplémentaire.
- Le niveau de rendu final dépend aussi des matériaux, de l'éclairage, des textures et de la qualité des références.

## rbx_premium v2 (exécuté et inspecté dans Blender 4.0)
- Exécution réelle de `example_shadow_mage_premium.py` : ModuleNotFoundError (pas de sys.path) puis crash
  `'Curve' object has no attribute 'attributes'` (bord de capuche en Curve). Corrigés.
- `_premium_panel_mesh` : offset Y appliqué deux fois (pans à 1,3 stud du corps). Corrigé.
- Nouveau `rbx_premium.py` (v2, sur le R6 GLB) : coat_torso, lapels, coat_skirt (pans riggés aux jambes), sleeve,
  sneaker, hood_up (ouverture ovale exacte + ourlet), hood_down, hair_layered/fringe/side_locks/scalp_cap/lock,
  check_fit (repos + poses), check_contained, tuck_under.
- Nouveau `inspect_fbx.py` : réimport du FBX + contrôles d'export + limite texture 1024 px Roblox + 12 rendus.
- Pièges trouvés : Solidify `use_even_offset` crée des pointes de plusieurs studs sur les plis serrés (désactivé) ;
  Solidify offset=+1 → les faces d'origine sont DEHORS (slot 0 = tissu, slot 1 = doublure) ; tête R6 plus large que la
  profondeur du torse (trou de col ≥ 0,62) ; coins de super-ellipse n<12 rentrent dans les blocs R6.
