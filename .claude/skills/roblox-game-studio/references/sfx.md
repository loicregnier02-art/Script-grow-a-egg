# SFX & musique

## Générer

`python3 scripts/tools/sfx_synth.py assets/sfx punch whoosh heavy_impact` -> `.ogg` normalisés.
Disponibles : punch, heavy_impact, whoosh, slash, beam_charge, beam_fire, explosion, sparkle, coin,
egg_crack, hatch_fanfare, ui_click, ui_pop, level_up, portal, grab_thud, ground_slam.
Variantes : `--seed 2`, `--seed 3`… et garder la meilleure ; en jeu, pitch aléatoire ±8 % (`Kit.sound`).
Nouveau son = nouvelle fonction de 3-6 lignes dans `sfx_synth.py` (ajouter le nom à la docstring `names:`),
en combinant `sine_sweep`, `noise`, `lp/hp/bp`, `env`, `dist`, `verb`, `mix`, `at`.

Vérifier sans écouter : `ffmpeg -i x.ogg -af astats -f null -` (pic proche de -1 dB, RMS -10 à -20 dB),
et `showspectrumpic` si besoin.

## Superposer pour l'impact (règle des 3 couches)

Chaque coup important = **transitoire** (click/crack aigu) + **corps** (thump grave) + **queue** (réverb/débris).
Ex. ultime : `beam_charge` -> `beam_fire` -> `heavy_impact` + `explosion` décalé de 0.05 s.

## Sources externes (optionnel)

Pour des sons réalistes (foule, ambiance, nature, voix), utiliser un connecteur de recherche/génération SFX
s'il existe dans la session (demander avant si payant) ou la bibliothèque audio Roblox (Creator Store, sons
libres de droits). Ne jamais utiliser de musique/sons protégés.

## Dans Roblox

- Upload `.ogg`/`.mp3` (Creator Hub ou Open Cloud `assetType: Audio`), ID dans `Config/Assets.Sounds`.
- Sons 3D : parent = `HumanoidRootPart`/Part (RollOff), sons UI : `SoundService`.
- `SoundGroup` "SFX"/"Music"/"UI" pour régler les volumes ; musique en boucle via un seul Sound client.
- Effets : `EqualizerSoundEffect`, `ReverbSoundEffect` sur le SoundGroup plutôt que par son.
