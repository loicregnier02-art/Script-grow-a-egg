# v7 — ÉVEIL dans la salle du trône (skill version E)

Personnages originaux « inspirés » : **Chevalier Écarlate** (`CrimsonKnight`) et **Mage d'ombre** (`ShadowMage`).

## Ordre suivi (règles du skill E)

1. **Analyse des références avant tout code.** `ref/FICHE.md` couvre la silhouette, les couches, les hex, les écarts avec la v6 et la correspondance avec le kit. Les planches `ref_compare analyze` sont dans `ref/` (Igris, Jin-Woo, et la salle en fond de la photo d'Igris).
2. **Modèles.** `knight.py` et `mage.py` donnent l'aperçu rapide (`QUICK=1`), puis le build final. Ensuite viennent 2 tours de `ref_compare compare` (`ref/compare_*`).
   - Mage : long manteau ouvert jusqu'aux chevilles avec traîne arrière (`coat_skirt` du kit), capuche dressée derrière la tête, frange.
   - Chevalier : palette rouge sang de la réf., panache en arche qui retombe dans le dos, épaulières en écailles, casque plus haut, boucle en ailes.
3. **Arène.** `arena.py` décrit une seule liste de pièces, qui produit :
   - le décor Blender de la cinématique ;
   - `roblox/luau/ArenaData.luau`, que `ArenaGen.luau` construit en jeu (Parts, matériaux, lumières, feux, Atmosphere).

   C'est une salle du trône gothique originale : nef à 2 x 6 piliers cerclés d'or, arcs brisés, hautes fenêtres, tapis rouge, escalier de 9 marches, trône à dossier en lames, braseros, statues de chevaliers agenouillés et portes monumentales. Aperçus : `ref/arena_*.png`.
4. **Animations.** `anims/make_anims.py` part des exemples `summon_caster` / `summon_soldier` du skill, refaits avec le lint, et ajoute une marche d'entrée de 4 pas. Le résultat passe le lint « qualite anim : OK » et le contrôle du sol. Les fichiers `.rbxmx` sont dans `roblox/anims/`.
5. **VFX d'ombre à l'encre** (`references/vfx.md`) : pas de cercle violet, pas d'éclairs fins, pas de flash blanc.
   - **Gather** : flaque d'encre qui s'étale, traînée qui relie le lanceur, volutes noires qui rampent, étalonnage froid et désaturé.
   - **Arise** : flash SOMBRE et impact frame (compositeur), fissures lumineuses, tentacules noires à liseré violet (`vfx_meshes tendrils`), pilier d'encre, gerbe de flammes et volutes noires, anneau de vent noir, éclats de dalles.
   - **Emerge** : flammes d'ombre accrochées au torse du chevalier.
   - **EyesGlow** : yeux et éclat.
6. **Mouvement secondaire** (`tools/rbx_dynamics.py`) : cheveux, manteau et capuche du mage ; panache, cape, mantelet et lambeaux du chevalier. Le vent suit les VFX : aspiration pendant Gather, souffle à Arise et Land.
7. **Son.** `sfx_synth.py --scene sfx/eveil_sfx.json` reprend la scène `summon_sfx` du skill décalée de 1,6 s, avec les pas, le tissu et les braseros. `--check` est lancé sur la vidéo finale.

## Commandes
```
blender -b --factory-startup -P mage.py   -- chars
blender -b --factory-startup -P knight.py -- chars
blender -b --factory-startup -P arena.py  -- ref          # aperçus + roblox/luau/ArenaData.luau
python3 anims/make_anims.py && python3 rbx_anim.py anims/Caster.json roblox/anims --sheet   (idem Knight.json)
blender -b --factory-startup -P cinematic.py -- frames     # 240 images 1280x720 (Eevee)
bash make_video.sh frames eveil_v7.mp4                     # titre + bande son + contrôle --check
```

## Dans Roblox Studio
1. Importer `chars/ShadowMage.fbx` et `chars/CrimsonKnight.fbx` avec le 3D Importer (pas en « single mesh »).
2. Uploader les 5 PNG de chaque perso et le visage du mage.
3. Appeler `R6Rig.build(model, {textures = {...}})`, puis ranger les modèles dans `ReplicatedStorage.Characters`.
4. Dans `ReplicatedStorage.Shared`, placer `ArenaGen`, `ArenaData`, `Secondary`, ainsi que `VFX`, `R6Rig` et `Config.Assets` du kit. Uploader les textures `vfx/*.png` et mettre leurs IDs dans `Config.Assets.Images`.
5. Publier les 2 `.rbxmx` et uploader `sfx/eveil.wav`, puis remplir `IDS` dans `EveilScene.client.luau` (StarterPlayerScripts).

Cela donne la cinématique en jeu : arène, anims, VFX sur les marqueurs, mêmes plans caméra et titre.
**Non testé dans Studio** : Studio ne tourne pas sous Linux et `luau-analyze` / `selene` ne s'installent pas dans cet environnement.
