# SFX & musique

## Générer

`python3 scripts/tools/sfx_synth.py assets/sfx punch whoosh heavy_impact` -> `.ogg` normalisés.
Disponibles : punch, heavy_impact, whoosh, slash, beam_charge, beam_fire, explosion, sparkle, coin,
egg_crack, hatch_fanfare, ui_click, ui_pop, level_up, portal, grab_thud, ground_slam,
**combat/cinéma (déjà en couches)** : hit_light, hit_heavy (whoosh + crack + corps + sub + tintement + réverb),
dash, sword_swing, sword_clash (métal modal), armor_clank, wind_burst, dark_riser (montée 2.4 s),
summon_boom (aspiration inversée + boom + choeur), electric_crackle, fire_burst, blood_splat, cape_flutter, rock_debris.
Variantes : `--seed 2`, `--seed 3`… et garder la meilleure ; en jeu, pitch aléatoire ±8 % (`Kit.sound`).
Nouveau son = nouvelle fonction de 3-6 lignes dans `sfx_synth.py` (ajouter le nom à la docstring `names:`),
en combinant `sine_sweep`, `noise`, `lp/hp/bp`, `env`, `dist`, `verb`, `mix`, `at`.

Vérifier sans écouter : `ffmpeg -i x.ogg -af astats -f null -` (pic proche de -1 dB, RMS -10 à -20 dB),
et `showspectrumpic` si besoin.

## Superposer pour l'impact (règle des 3 couches)

Chaque coup important = **transitoire** (click/crack aigu) + **corps** (thump grave) + **queue** (réverb/débris).
Ex. ultime : `beam_charge` -> `beam_fire` -> `heavy_impact` + `explosion` décalé de 0.05 s.
Ex. combo boxe : `dash`/`whoosh` à l'anticipation, `hit_light` à chaque `Hit`, `hit_heavy` + `rock_debris` au dernier.
Ex. invocation : `dark_riser` dès le marqueur `Circle` (finit à 1.4 s), `summon_boom` calé pour que le boom tombe sur
`Arise` (il commence par 0.7 s d'aspiration : lance-le 0.7 s avant), `electric_crackle` à 0.9 s, `armor_clank` à `Land`,
`cape_flutter` quand l'invoqué se relève.
Les sons suivent le **même tableau de temps** que l'anim et les VFX (une ligne par beat).

## Sources externes (optionnel)

Pour des sons réalistes (foule, ambiance, nature, voix), utiliser un connecteur de recherche/génération SFX
s'il existe dans la session (demander avant si payant) ou la bibliothèque audio Roblox (Creator Store, sons
libres de droits). Ne jamais utiliser de musique/sons protégés.

## Dans Roblox

- Upload `.ogg`/`.mp3` (Creator Hub ou Open Cloud `assetType: Audio`), ID dans `Config/Assets.Sounds`.
- Sons 3D : parent = `HumanoidRootPart`/Part (RollOff), sons UI : `SoundService`.
- `SoundGroup` "SFX"/"Music"/"UI" pour régler les volumes ; musique en boucle via un seul Sound client.
- Effets : `EqualizerSoundEffect`, `ReverbSoundEffect` sur le SoundGroup plutôt que par son.
