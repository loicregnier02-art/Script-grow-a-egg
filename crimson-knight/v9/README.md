# v9 — Mage d'ombre & Chevalier écarlate (skill roblox-game-studio, fiche anime-r6)

Personnages originaux « inspirés ». **Écrits, non testés dans Roblox Studio.**

## Mage d'ombre (`mage/`) — méthode Ominia
- Cheveux refaits selon la fiche (04, séquence Mastermind) et la note `anime-hair.md` : calotte ajustée sur la vraie tête R6,
  ~60 grosses mèches à section triangulaire (frange avec écarts, mèches de tempe qui descendent puis repartent vers
  l'arrière, couronne partant d'un seul point en haut à l'arrière, couches arrière qui suivent la gravité, pointes de nuque),
  atlas peint façon RELL (`jinwoo_hair.py`, `make_hair_atlas.py`). 5,5k triangles au lieu de 38k.
- Build : `blender -b --factory-startup --python build_mage.py` (Blender 5.2+). `MAGENTA=1` = diagnostic cuir chevelu.
- Vérifs : `check_magenta.png` (7 passes), `check_limbs.png`, `check_join_sweep.jpg`, `preview_hair.png`,
  `preview_delivery.png` (face, 3/4 ×2, profil, dos). 86 006 triangles évalués, aucun MeshPart > 20k (manches 19 520).

## Chevalier écarlate (`knight/`) — kit rbx_r6kit
- Construction d'après la capture de jeu (`references/style-reference.png`) ; ressemblance et traits signature d'après
  `references/character-manhwa.jpg` (panache en grand arc dans le dos, casque à lame et ailerons, mantelette déchirée,
  fermoirs étoilés bleu acier). 6 passes de révision : `REF_ANALYSIS.md`.
- Build : `blender -b --factory-startup -P knight_v9.py -- out` (FAST=1 : aperçu de forme).
- Vérifs : `check_ref_compare.png`, `check_limbs.png`, `preview_delivery.png` ; FBX rouvert : 5 textures, 36 376 triangles.
