# SFX & musique

L'utilisateur a jugé les premiers SFX "pas bons". Les règles ci-dessous existent pour ça : **choisis la bonne
source**, **superpose**, **vérifie le spectrogramme**, **cale sur les marqueurs**.

## 1. Choisir la source (dans cet ordre)

1. **Connecteur SFX/audio dans la session** (recherche ou génération de bruitages, ex. outils `search_sound_effects`,
   `generate_audio`, ElevenLabs sound effects…) : meilleur rendu pour le réaliste (foule, nature, voix, ambiance,
   foley d'armure, explosions réelles). Coût éventuel : demander avant.
2. **Creator Store Roblox (Audio, gratuit, licencié)** : des milliers de sons pros utilisables en jeu. Donne à
   l'utilisateur 2-3 mots-clés précis par son ("punch impact heavy", "sword clash metal", "anime teleport") et range
   les IDs choisis dans `Config/Assets.Sounds`. Jamais de sons/musiques protégés hors licence.
3. **Synthèse locale** `scripts/tools/sfx_synth.py` : sons **stylisés anime/battlegrounds** (coups, whoosh, énergie,
   UI), sans licence, réglables. C'est le défaut si rien d'autre n'est disponible.

## 2. Synthèse : `sfx_synth.py`

```
python3 scripts/tools/sfx_synth.py assets/sfx punch_anime black_flash block --sheet     # .ogg stéréo masterisés + _spectro.png
```
- **Battlegrounds (nouveaux, à préférer)** : `punch_anime` (snap + "thwack" médium saturé + sub + craquement),
  `kick_anime` (whoosh + punch + sub), `black_flash` (aspiration inversée → crack électrique + chute sub + grésillement),
  `block` (coup bloqué : knock étouffé), `parry` (tintement métal brillant), `body_fall`, `footstep`, `land_heavy`,
  `teleport`, `charge_up` (montée d'énergie 1.6 s).
- Combat/cinéma : hit_light, hit_heavy, dash, sword_swing, sword_clash, armor_clank, wind_burst, dark_riser,
  summon_boom, electric_crackle, fire_burst, blood_splat, cape_flutter, rock_debris.
- Divers/UI : punch, heavy_impact, whoosh, slash, beam_charge, beam_fire, explosion, sparkle, coin, egg_crack,
  hatch_fanfare, ui_click, ui_pop, level_up, portal, grab_thud, ground_slam.
- **Mastering automatique** : compresseur (transitoire gardé, corps remonté), les 50 ms les plus fortes normalisées
  à -10 dBFS RMS, limiteur doux -1 dBFS, petite pièce stéréo décorrélée (mono pour l'UI). Tous les sons ont donc
  le même niveau perçu : règle le mix dans Roblox (Volume, SoundGroup), pas en regénérant.
- **Tu n'entends pas : regarde `--sheet`** (spectrogramme 40 Hz-16 kHz par son + pic/RMS/centroïde) :
  - coup punchy = trait vertical vif à t=0 + bande grave dense qui meurt en < 0.3 s ;
  - **trait vertical isolé au milieu/à la fin = clic** (couche coupée net) : passe-la par `mix()` / `tail()` ;
  - bouillie = tache grise uniforme sans transitoire ; sifflement = bande claire tout en haut ;
  - centroïde < 200 Hz = inaudible sur téléphone (ajoute du médium 300-2000 Hz) ; > 6 kHz = criard.
- Variantes : `--seed 2`, `--seed 3`… ; en jeu, pitch aléatoire ±8 % pour ne jamais répéter le même son.
- Nouveau son = fonction de 3-8 lignes (ajoute son nom à la docstring `names:`). Briques : `thump` (corps de kick
  à chute de pitch : base de tout impact), `pink` (bruit rose, plus plein que `noise`), `lpf/hpf/bpf` (filtres raides
  FFT), `lp/hp` (filtres balayés), `env`, `dist` (saturation = mordant), `verb`, `metal`, `reverse_swell`, `mix`, `at`.

## 3. Superposer (règle des 3 couches) et caler sur l'anim

Chaque coup important = **transitoire** (snap/crack aigu) + **corps** (thump/thwack) + **queue** (réverb/débris).
Les sons suivent le **même tableau de temps** que l'anim et les VFX (une ligne par marqueur) :

| Beat (marqueur) | Son | Délai |
|---|---|---|
| anticipation | `dash` / `sword_swing` / `charge_up` | lancé à la clé d'anticipation |
| `Hit` léger | `punch_anime` (pitch 0.95-1.15) | 0 |
| `Hit` bloqué | `block` (+ `parry` si parade parfaite) | 0 |
| `Hit` final / `launch` | `kick_anime` ou `black_flash` + `rock_debris` | `black_flash` commence par 0.45 s d'aspiration : lance-le 0.45 s AVANT |
| chute de la victime | `body_fall` | au contact sol |
| invocation | `dark_riser` (Circle) → `summon_boom` (0.7 s avant `Arise`) → `armor_clank` (Land) → `cape_flutter` | |

Ex. combo `anim_examples/brawler_*` : `dash` 0.12 s, `punch_anime` 0.20, `punch_anime` (pitch 0.85) 0.48,
`black_flash` lancé à 0.29 pour tomber sur `launch` 0.74, `body_fall` 1.35.

## 4. Dans Roblox

- Upload `.ogg` (Creator Hub ou Open Cloud `assetType: Audio`), ID dans `Config/Assets.Sounds`.
- Sons 3D : parent = `HumanoidRootPart`/Part, `RollOffMaxDistance` 80-150 ; sons UI : `SoundService`.
- `SoundGroup` "SFX"/"Music"/"UI" ; sur "SFX" un `CompressorSoundEffect` (Threshold -18, Ratio 3) pour que les
  combos rapides ne saturent pas ; musique en boucle via un seul Sound client, baissée (ducking) de 30 % pendant les ultimes.
- Hit-stop : joue le son AVANT le gel d'anim (le son porte l'impact pendant que l'image est figée).
