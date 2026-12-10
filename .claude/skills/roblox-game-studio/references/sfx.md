# SFX & musique

L'utilisateur a jugé les SFX « tout pourris » à deux reprises. La vidéo `eveil_v6` contenait des **rectangles de
bruit blanc** : du bruit statique large bande, plat pendant 2-3 s, avec des bords coupés net, fabriqué à la volée
avec ffmpeg. Règles : **choisis la bonne source**, **superpose**, **passe le contrôle `--check`**, **mixe la
scène avec `--scene`** et **cale sur les marqueurs**. Il est **interdit** de générer du son « vite fait » avec
ffmpeg (anoisesrc, sine…) ou avec un bout de numpy hors de `sfx_synth.py`.

## 1. Choisir la source (dans cet ordre)

1. **Connecteur SFX/audio dans la session** (recherche ou génération de bruitages, par exemple
   `search_sound_effects`, `generate_audio`, ElevenLabs sound effects…). C'est le meilleur rendu pour le
   réaliste : foule, nature, voix, ambiance, foley d'armure, vraies explosions. Il peut coûter : demande avant.
2. **Creator Store Roblox** (Audio, gratuit, licencié) : cherche les IDs toi-même avec
   ```
   python3 scripts/tools/sfx_search.py "sword slash" "shadow whoosh" --max 3 [--verified] [--official] [--json out.json]
   ```
   L'outil interroge l'API publique de la Toolbox (SoundEffect seulement). Il filtre par durée, écarte les
   rips de musique ou d'anime, trie par créateurs vérifiés puis par votes, et imprime `rbxassetid://ID`.
   `--official` garde seulement le compte Roblox, qui publie des milliers de bruitages pros. Range les IDs dans
   `Config/Assets.Sounds`. Jamais de son protégé hors licence.
3. **Synthèse locale** `scripts/tools/sfx_synth.py` (v3, numpy seulement). Elle fait des sons stylisés
   anime/battlegrounds, sans licence et réglables. C'est le défaut si rien d'autre n'est disponible.

## 2. Synthèse : `sfx_synth.py` v3

```
python3 scripts/tools/sfx_synth.py assets/sfx arise shadow_gather knight_kneel --sheet        # .ogg masterisés + planche
python3 scripts/tools/sfx_synth.py --check son.ogg video.mp4 ...                             # contrôle qualité de N'IMPORTE QUEL son
python3 scripts/tools/sfx_synth.py --scene cues.json OUT.wav [--mux video.mp4 OUT.mp4]       # mixe une scène entière
```

**Sons disponibles :**
- **Ombre / invocation** : `shadow_gather`, `shadow_rise`, `shadow_tendril`, `shadow_burst`,
  `arise` (boom posé à 0.6 s), `eye_shing`, `knight_kneel`, `aura_loop` (boucle sans couture), `ghost_whisper`,
  `dark_riser`, `summon_boom`.
- **Combat** : `punch_anime`, `kick_anime`, `black_flash`, `block`, `parry`, `hit_light`, `hit_heavy`,
  `sword_swing`, `sword_clash`, `sword_unsheathe`, `dash`, `body_fall`, `land_heavy`, `footstep`, `teleport`,
  `charge_up`.
- **Éléments** : `fire_whoosh`, `fire_burst`, `magma_burst`, `ice_shatter`, `lightning_strike`,
  `electric_crackle`, `haki_pulse`, `wind_burst`.
- **Mer** : `wave_crash`, `water_splash`, `ship_creak`, `cannon_fire`.
- **Foley** : `cloth_rustle`, `coat_swish`, `cape_flutter`, `armor_clank`, `rock_debris`.
- **UI** : `ui_click`, `ui_pop`, `coin`, `level_up`, `sparkle`.
- **Divers** : `explosion`, `portal`, `beam_charge`, `beam_fire`, `egg_crack`, `hatch_fanfare`…

**Ce qui change par rapport à v2.** Le bruit ne reste jamais plat :
- il est filtré dans le temps (STFT : `shape`, `sweep` résonant, `formant` voyelles) ;
- il est grené (`grains`) ;
- il porte une réverbération dont la queue dépend de la fréquence (`verb`).
Les couches tonales passent par `choir` (voix ou chœur sombre), `metal` (modes désaccordés), `thump` et `smack`
(corps grave et claque médium). Bug corrigé : les bruits rose et brun avaient un gain énorme vers 0 Hz, ce qui
saturait la distorsion en « briques » plates.

**Mastering automatique** :
- passe-haut à 28 Hz, puis compression ;
- les 50 ms les plus fortes sont normalisées à -10 dBFS, puis passent un limiteur ;
- stéréo ;
- **queue de 30 ms puis fondu**, donc jamais de coupure sèche.
Règle le mix dans Roblox (Volume, SoundGroup), pas en régénérant.

**Contrôle qualité automatique** (`--check`, et à chaque génération) :

| Drapeau | Signifie | Corrige par |
|---|---|---|
| `NOISE_BLOCK` | bruit stationnaire, spectre figé pendant > 0.6 s (le défaut de `eveil_v6`) | filtre qui bouge, grains, enveloppe |
| `HARD_CUT` | fin, milieu ou bande qui s'arrête net (chute de 30 dB) | `tail()`, fondu, rampe |
| `NO_BODY` | impact sans grave (< 12 % entre 20 et 250 Hz) | `thump` |
| `PHONE_DEAD` | < 30 % d'énergie pondérée A entre 300 et 8000 Hz : inaudible sur téléphone | `smack`, médium |
| `HARSH` | > 30 % au-dessus de 8 kHz | `lpf` |
| `CLIP` | écrêtage | gain |
| `SILENT_GAP` | trou > 0.35 s dans un son | resserrer |

**Aucun son livré avec un drapeau.** Passe aussi `--check` sur la **vidéo finale** (piste audio du mux).

La planche (`--sheet`) montre une ligne de spectrogramme par son, avec ses drapeaux. Comment la lire :
- un coup punchy = un trait vertical vif à t=0, puis un grave dense qui meurt en moins de 0.3 s ;
- une invocation = une montée qui se resserre, un impact plein spectre, puis une queue qui évolue ;
- un rectangle gris uniforme = raté.

## 3. Mixer une scène : `--scene`

Le fichier `cues.json` décrit la scène (exemple : `scripts/anim_examples/summon_sfx.json`, une invocation de
6.6 s). Chaque cue indique : `t` (secondes), `sound` (nom du synthé) ou `file`, `gain` (dB), `pitch`, `seed`, et
`anchor`. `anchor` est l'instant fort à l'intérieur du son, à caler sur `t` : par exemple `arise` porte
`anchor .6`, donc son boom tombe pile sur le marqueur. Options : `ambience` et `fade_out`.
La sortie passe le contrôle qualité. Le mixeur imprime la planche, et `--mux` remplace l'audio d'une vidéo de
prévisualisation.

Règle des 3 couches : chaque coup important = **transitoire** (snap ou crack) + **corps** (thump ou thwack) +
**queue** (réverb ou débris). Une invocation = une **montée** (gather, whisper) + un **impact** (arise) +
des **détails** qui suivent l'anim (tendrils, claquement de cape, armure qui touche le sol, genou à terre,
« shing » des yeux) + une **nappe** (`aura_loop`, -20 dB).

| Beat (marqueur) | Son | Remarque |
|---|---|---|
| anticipation | `dash` / `sword_swing` / `charge_up` / `coat_swish` | sur la clé d'anticipation |
| `Hit` léger | `punch_anime` (pitch 0.95-1.15) | |
| `Hit` final / `launch` | `kick_anime` ou `black_flash` + `rock_debris` | `black_flash` aspire pendant 0.45 s : lance-le 0.45 s avant |
| `Gather` | `dark_riser` + `shadow_gather` + `ghost_whisper` | |
| `Arise` | `arise` (anchor .6) + 2 `shadow_tendril` | |
| `Land` / `Kneel` / `EyesGlow` | `armor_clank`, `knight_kneel` (anchor .3), `eye_shing` (anchor .25) | |

## 4. Dans Roblox

- Upload les `.ogg` (Creator Hub ou Open Cloud `assetType: Audio`), puis mets l'ID dans `Config/Assets.Sounds`.
- Sons 3D : parent = `HumanoidRootPart` ou une Part, `RollOffMaxDistance` 80-150. Sons UI : `SoundService`.
- Crée des `SoundGroup` "SFX", "Music" et "UI". Sur "SFX", ajoute un `CompressorSoundEffect` (Threshold -18,
  Ratio 3). Pitch aléatoire ±8 %. La musique baisse de 30 % (ducking) pendant les ultimes.
- Hit-stop : joue le son AVANT le gel d'anim. Les sons d'une cinématique se lancent depuis les marqueurs de l'anim
  (`GetMarkerReachedSignal`), avec les mêmes temps que `cues.json`.
