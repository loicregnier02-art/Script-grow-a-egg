# v5 — Mage d'ombre + Chevalier Écarlate « premium » (outils du skill rell-seas-tools-final, testés puis réécrits)

- `mage_premium.py` — construit le perso PAR-DESSUS le R6 de base (assets/r6_base.glb) avec `tools/rbx_premium.py`.
  `blender -b --factory-startup -P mage_premium.py -- chars up` (capuche relevée) ou `... -- chars down` (capuche baissée).
- `tools/rbx_premium.py` — générateurs v2 (manteau, revers, pans riggés aux jambes, manches, baskets, capuche
  relevée/baissée, cheveux) + contrôles `check_fit`, `check_contained`, `tuck_under`. Copié dans le skill.
- `tools/inspect_fbx.py` — réimporte le FBX exporté, vérifie ce que Roblox Studio recevra (noms, parties R6, tris,
  UV, texture, limite 1024 px) et rend 8 angles + 4 gros plans.
- `chars/` — FBX (17 MeshParts chacun), atlas 2048 + `*_roblox1024.png` (à uploader), visage, rapports `*_fit.json`.
- `renders/` — `avant_apres.png`, planches d'inspection, `*_export_check.json`.

Roblox Studio : importer le FBX (3D Importer, pas « single mesh »), mettre la texture `*_roblox1024.png` en TextureID,
ajouter le visage en Decal (Face=Front) sur Head, puis `R6Rig.build(model, {texture = "rbxassetid://…"})`.
Les pans du manteau sont soudés aux jambes (`Left Leg__coat_skirt`) : ils suivent la marche.

## Chevalier Écarlate (CrimsonKnight)
- `knight_premium.py` — armure `rbx_r6kit` (plastron, ceinture + gemme, brassards, gantelets, cuissards, genouillères,
  jambières, solerets, heaume + yeux lumineux, panache) + nouvelles pièces `rbx_premium` : épaulières en dôme à 3 lames
  (`pauldron`), pèlerine déchirée (`capelet`), cape longue déchirée (`cape`), tassette déchirée riggée aux jambes
  (`coat_skirt(tatter=…)`). `blender -b --factory-startup -P knight_premium.py -- chars`
- `renders/CrimsonKnight_inspection.png` — 8 angles + 4 gros plans du FBX réimporté.
- Limite connue : la cape est soudée au Torso → en marche les jambes la traversent (~0,3 stud) ; au genou à terre les
  jambes doivent être déboîtées (`pos`) dans l'anim, comme dans la cinématique.

## Cinématique ÉVEIL v5
`cd ../v2 && CHARS_DIR=../v5/chars ANIMS_DIR=../v4/anims KNIGHT_KEY=700 CHAR_ROUGH=.7 CHAR_METAL=0 CHAR_SPEC=.25 \
blender -b --factory-startup -P cinematic.py -- ../v5/frames` puis `bash make_video.sh ../v5/frames ../v5/eveil_v5.mp4`.
