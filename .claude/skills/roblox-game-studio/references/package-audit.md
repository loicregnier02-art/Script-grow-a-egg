# Audit de package — base de travail et vérification des capacités

Ce document décrit l'archive `roblox-game-studio.zip` inspectée lors de la préparation de cette version fusionnée. Si Claude reçoit ultérieurement un ZIP plus récent, il doit refaire cet audit : ne pas supposer que le contenu est identique.

## Ce qui est présent dans l'archive inspectée
- `scripts/blender/rbx_r6kit.py` : `cloth()`, `ring()`, `strap()`, `pouch_belt()`, `scarf()`, plaques d'armure, calotte et helpers de mèches.
- `scripts/blender/rbx_character.py` : `coat()`, `sleeve()`, `cape()`, épaulières, casque, assemblage `Character`, export FBX, atlas et vues de contrôle.
- `luau/R6Rig.luau` : construction du rig R6 et soudure des pièces nommées selon la convention documentée.
- `scripts/blender/example_knight.py`, `example_captain.py`, `example_brawler.py`, `example_crab_mount.py`.
- Guides d'animation, VFX, sons, environnement et pipeline.

## Ce qui n'a pas été confirmé dans cette archive inspectée
- Un exemple `example_monarch.py` ou `monarch`.
- Un helper de capuche dédié nommé `hood()`.
- Un système générant automatiquement quatre atlas 1024 par personnage.
- Une assignation multi-textures dans `R6Rig.luau`.

L'archive contient bien des helpers de vêtements et de manteaux, ainsi que des fonctions de plis peints dans le matériau `toon()`. Cela ne prouve pas à lui seul que tous les plis sont sculptés en géométrie ou que le pipeline exporte plusieurs textures.

## Consigne si un package plus récent est fourni par l'utilisateur
1. Inspecter le manifeste ZIP et comparer les scripts au package actuel.
2. Chercher les helpers et exemples annoncés dans le code.
3. Exécuter un exemple et inspecter les rendus.
4. Fusionner les outils les plus récents avec les consignes artistiques de ce package.
5. Mettre à jour ce fichier d'audit pour refléter les fonctionnalités réellement présentes.

Ne jamais présenter une capacité non vérifiée comme existante.
