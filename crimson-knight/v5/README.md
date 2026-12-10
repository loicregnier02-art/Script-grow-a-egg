# v5 — Mage d'ombre « premium » (outils du skill rell-seas-tools-final, testés puis réécrits)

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
