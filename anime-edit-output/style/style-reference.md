# Bible de style — v2 (6 edits de référence)

Analyse du 2026-12-04. Elle remplace la v1, archivée dans `style-reference-v1.md`, qui ne portait que sur la vidéo V6.

**Légende de confiance**
- **Observé** : vu sur les planches ou mesuré.
- **Estimé** : déduit des mesures, approximatif.
- **Inconnu** : impossible à déterminer avec les outils disponibles.

**Comment les mesures ont été faites** (`scripts/style_analyze.py`)
- Mouvement de caméra : suivi de points image par image (Lucas-Kanade), puis similarité estimée par RANSAC.
- Shake : partie rapide de la trajectoire (trajectoire moins sa moyenne glissante sur 0,23 s).
- Zooms : variation d'échelle d'une image à l'autre.
- Flou : netteté (variance du laplacien) comparée à la médiane du plan.
- Flashs : sauts de luminance.
- Musique : attaques (flux spectral) et tempo par autocorrélation.
- Les découpages de plans viennent des planches à une image sur deux.
- Mesures brutes : `measures-v2/`. Planches : `contact-sheets/v2-*`.

| Code | Fichier | Auteur (filigrane) |
|---|---|---|
| V1 | `snaptik_7693297870308412704_v3.mp4` | INASTRATTO (dessin animé, coyote et oiseau du désert) |
| V2 | `snaptik_7691819901425683745_v3.mp4` | INASTRATTO (manga, combattants) |
| V3 | `snaptik_7698139045385342241_v3.mp4` | INASTRATTO (anime, personnage qui marche) |
| V4 | `snaptik_7715252755203378471_v3.mp4` | INASTRATTO (manga, personnage aux macarons) |
| V5 | `export_1796409044618.mov` | IZEY (export TikTok avec carton de fin TikTok) |
| V6 | `snaptik_7711156489938947361_hd.mp4` | INASTRATTO (la référence déjà reproduite en v5) |

---

## 1. Résumé du style

Les 6 vidéos se rangent en **deux familles**. La famille **A, « INASTRATTO »** (V1, V2, V3, V4, V6) est le style principal à reproduire. La famille **B, « IZEY »** (V5) est une variante plus agressive.

**Famille A**
- **Structure fixe en 3 parties** (Observé sur les 5) :
  1. une accroche « mème » de 4,7 à 8 s : une image presque fixe avec une phrase en légende ;
  2. un **drop** sur un temps fort, puis un edit rythmé de 5 à 9 s ;
  3. la **même sortie** à chaque fois : flash ovale blanc, puis ligne horizontale (extinction TV), puis 1,2 à 1,5 s de noir.
- **Une frappe par temps** (Observé, mesuré) :
  - un shake fort arrive toutes les 0,55 à 0,7 s, soit 17 à 21 images à 30 i/s ;
  - c'est un temps à 85–110 BPM ;
  - une image nouvelle arrive toutes les 1 à 3 frappes. Une même image peut encaisser jusqu'à 4 frappes.
- **Le shake type** (mesures médianes) :
  - déplacement crête de **4 à 5,4 % de la largeur** du cadre, 7 à 9 % pour les plus forts ;
  - durée **0,27 à 0,37 s**, oscillation **≈ 5 Hz** (nouvelle position toutes les 3 images à 30 i/s) ;
  - rotation **≈ 1°**, axes X et Y mêlés ;
  - toujours accompagné de **flou de mouvement**.
- **Zoom « punch »** à l'entrée d'un plan : 25 à 45 % d'échelle en 0,4 à 0,47 s, **qui freine à la fin** (ease-out). Plus souvent **arrière** (on entre serré, on recule), puis le plan dérive lentement.
- **Finition** :
  - 27 à 32 % des images de l'edit sont floues de mouvement ;
  - environ 1 flash blanc par seconde, de 1 à 3 images ;
  - glitch par étirement vertical sur certains changements de plan ;
  - glow, contraste, une dominante de couleur par plan ;
  - parfois un passage noir et blanc en trame inversée, ou une teinte unie bleue ou violette sur une frappe.

**Famille B (V5)** : même énergie mais d'autres outils.
- Un zoom avant ou arrière **de 60 à 100 % en 0,23 s à chaque temps** (123 BPM).
- Des flashs noir et blanc stroboscopiques (59 images-flash).
- Des images négatives au trait, des flous radiaux en tunnel, de la typographie animée, des pictogrammes en surimpression.
- Des shakes plus petits (≈ 2,5 % du cadre).

## 2. Fiche technique des médias (Observé, ffprobe)

| | V1 | V2 | V3 | V4 | V5 | V6 |
|---|---|---|---|---|---|---|
| Résolution | 576 × 576 | 576 × 720 | 576 × 720 | 576 × 576 | 1080 × 1350 | 1080 × 1080 |
| Ratio | 1:1 | 4:5 | 4:5 | 1:1 | 4:5 | 1:1 |
| Images/s | 30 | 30 | 30 | 30 | 30 (moyenne 30,0) | 60 |
| Durée | 18,10 s | 17,03 s | 15,47 s | 14,00 s | 26,33 s (dont ≈ 4,2 s de carton TikTok) | 14,00 s |
| Vidéo | H.264 High, 0,8 Mb/s | H.264, 1,6 Mb/s | H.264, 1,8 Mb/s | H.264, 1,2 Mb/s | HEVC Main, 4,1 Mb/s | HEVC Main, 1,4 Mb/s |
| Audio | AAC HE-v2 32 kb/s | idem | idem | idem | AAC LC 114 kb/s | AAC HE-v2 64 kb/s |
| Couleur | BT.709 | BT.709 | BT.709 | BT.709 | BT.709 | BT.709 |

- V1 à V4 sont des versions TikTok réduites en 576 px. Leur finesse n'est **pas** une cible.
- Pour produire, viser au moins le format de V6 : 1080 px, 60 i/s ou 30 i/s.
- Ratio : **1:1 ou 4:5**. Aucune vidéo n'est en 9:16.

## 3. Timelines plan par plan

Les temps viennent des planches à une image sur deux (Observé, ±0,07 s). Abréviations :
- **GP / TGP** : gros plan / très gros plan ;
- **PM / PL** : plan moyen / plan large ;
- **Fr.** : nombre de frappes (shakes) dans le plan.

### V1 (≈ 166 ou 83 BPM, Estimé)

| Début–fin (s) | Plan | Mouvement / effet | Entrée | Fr. |
|---|---|---|---|---|
| 0–4,0 | Dessin minimaliste d'une porte (mème) | fixe | — | 0 |
| 4,0–5,3 | Même dessin, un personnage entre | zoom avant de 15 à 23 % en 0,1 s | coupe | 1 |
| 5,3–7,9 | Horloge orange, flou | zoom arrière lent (−78 % en 1,6 s) | coupe | 0 |
| 7,93–8,1 | Flash bleu-blanc, flou | **drop** | flash | — |
| 8,13–8,83 | TGP carte de visite | shake | flou fouetté | 1 |
| 8,87–9,57 | GP visage du coyote | zoom-punch avant de 74 % | flou | 1 |
| 9,6–10,97 | PM panneau « BEEP BEEP » | dérive, l'objet bouge | flou | 2 |
| 11,0–13,77 | PM coyote, formules, lumière chaude | zooms alternés −53 / +42 / +51 % | flou | 4 |
| 13,8–14,5 | TGP oiseau | shake | flou | 1 |
| 14,53–15,3 | PL fusée dans le ciel | zoom arrière de 44 % | flou + flash | 1 |
| 15,33–15,9 | TGP coyote | zoom-punch avant de 47 % | flou | 1 |
| 15,93–16,57 | PM oiseau et main | shake | flou | 1 |
| 16,6–18,1 | Flash ovale → ligne → noir | extinction TV | flash | — |

### V2 (≈ 110 BPM, Estimé)

| Début–fin (s) | Plan | Mouvement / effet | Entrée | Fr. |
|---|---|---|---|---|
| 0–0,4 | Noir | — | — | — |
| 0,4–6,5 | Accroche : image avec légende « … IN THE ANIME » | presque fixe | coupe | 0 |
| 6,5–6,73 | **Drop** : glitch à étirement vertical | glitch | glitch | — |
| 6,73–8,73 | Planche manga, plan d'ensemble | dérive lente | — | 1 |
| 8,8–9,63 | Personnage qui attaque | zoom arrière de 40 % très rapide | flou fouetté | 2 |
| 9,67–9,7 | Flash blanc et rose inversé | flash | flash | — |
| 9,73–10,97 | GP visage | shake vertical fort (y 16 %) | coupe | 2 |
| 11,0–13,03 | PM personnage sur un bateau | zooms +49 / −48 / +31 % | flou | 4 |
| 13,07–13,7 | GP visage aux tresses | dérive | flou | 1 |
| 13,73–14,83 | PL saut dans le ciel | glitch vertical à 14,27 s | flou | 2 |
| 14,87–15,53 | PM personnage doré | zoom arrière de 24 % | flou | 1 |
| 15,57–17,03 | Flash ovale → ligne → noir | extinction TV | flash | — |

### V3 (≈ 103 BPM, Estimé : un temps = 17,4 images à 30 i/s)

| Début–fin (s) | Plan | Mouvement / effet | Entrée | Fr. |
|---|---|---|---|---|
| 0–0,47 | Noir | — | — | — |
| 0,5–4,7 | Accroche : « WHERE IS HE GOING? » | presque fixe | coupe | 0 |
| 4,73–7,1 | PM personnage de dos qui marche (extrait animé) | zooms −34 / +45 / −47 / +29 % | flou fouetté | 4 |
| 7,13–8,3 | Noir et blanc, trame inversée, bottes | shake vertical fort (y 20 %) | coupe sèche | 2 |
| 8,33–8,83 | Trame inversée, personnage qui marche | zoom arrière de 49 % | flou | 1 |
| 8,87–9,43 | Personnage au contour blanc | shake fort avec rotation de 4° | flou | 1 |
| 9,47–10,03 | Champ ensoleillé | flash blanc et glitch à l'entrée | flash | 1 |
| 10,07–10,63 | Teinte bleue, bulle de texte | glitch à la sortie | glitch | 1 |
| 10,67–11,17 | Couloir | shake | flou | 1 |
| 11,2–11,7 | Parc jaune | flash à l'entrée | flash | 1 |
| 11,73–14,03 | Rue au soleil couchant, deux personnages | zooms −52 / −12 / +28 % | flou | 4 |
| 14,07–15,47 | Flash ovale → ligne → noir | extinction TV | flash | — |

### V4 (≈ 103 BPM, Estimé)

| Début–fin (s) | Plan | Mouvement / effet | Entrée | Fr. |
|---|---|---|---|---|
| 0–0,37 | Noir | — | — | — |
| 0,37–5,73 | Accroche : « JOJO REFERENCE IN GTA VI » (capture de jeu, détail entouré en rouge) | zoom avant lent de 11 % | coupe | 0 |
| 5,73–8,1 | PM personnage et pétales | zoom arrière de 73 % | **flash blanc** | 4 |
| 8,13–10,37 | PM personnage à moto, teinte alternée violet/orange | zoom arrière lent de 120 % en 2 s | flash et flou | 4 |
| 10,4–11,57 | PM personnage assis | glitch vertical à 11,0 s | flash | 2 |
| 11,6–12,67 | PM personnage avec pancarte (pancarte de l'auteur) | glitch à 12,2 s | flash | 2 |
| 12,7–14,0 | Flash ovale → ligne → noir | extinction TV | flash | — |

### V6 (60 i/s) : voir `style-reference-v1.md` et `reconstruction-v5.md`

- Accroche 0–7,85 s.
- Edit 7,87–12,95 s : 4 plans de 1,1 à 1,3 s, avec 2 glitchs longs (image 508, image 663) et un zoom-through.
- Sortie identique aux autres (flash ovale, ligne, noir).

### V5 (famille B, 30 i/s, ≈ 123 BPM, Estimé)

| Début–fin (s) | Section | Ce qui se passe |
|---|---|---|
| 0–6,9 | Ouverture | Gros plans du visage et de l'œil, petits zooms et shakes, flash. |
| 6,9–9,0 | Stroboscope | Images négatives noir et blanc au trait, noir et blanc en alternance, flous radiaux. Coupes toutes les 3 à 9 images. |
| 9,0–11,0 | Typographie | « SCARY MONSTER » lettre par lettre sur un TGP de l'œil jaune. Une image pixelisée bleue de transition. |
| 11,0–19,9 | Pulsations de zoom | **Zoom avant ou arrière à chaque temps** : 60 à 100 % en 0,2 à 0,3 s, à une vitesse crête de 20 à 26 % par image. Entre deux : flous radiaux en tunnel, images négatives et cercles noirs. Pictogramme de rotation animé de 14,5 à 14,8 s. |
| 19,9–22,1 | Retombée | Noir, blanc, puis silhouette sombre lente. |
| 22,1–26,3 | Carton de fin TikTok | Ce n'est pas du style : c'est l'export TikTok. |

## 4. Shakes (sections edit, mesuré)

Seuls les shakes moyens et forts sont comptés. L'amplitude est en % de la largeur du cadre, le pic étant mesuré sur la partie rapide du mouvement.

| | Nb | Par seconde | Écart médian entre frappes | Durée du temps musical | Pic médian | Pic p90 | Durée médiane | Rotation médiane | Oscillation | Axes (X / Y / XY) | Évolution (décroît / constant / croît) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 | 12 | 1,37 | 21 im. (0,70 s) | 10,8 im. → ×2 | 4,3 % | 6,8 % | 0,27 s | 1,2° | 5,3 Hz | 4 / 2 / 6 | 5 / 3 / 4 |
| V2 | 12 | 1,32 | 17 im. (0,57 s) | 16,4 im. | 5,2 % | 7,7 % | 0,33 s | 1,0° | 4,8 Hz | 3 / 5 / 4 | 1 / 9 / 2 |
| V3 | 15 | 1,61 | 17,5 im. (0,58 s) | 17,4 im. | 5,4 % | 8,1 % | 0,37 s | 1,1° | 5,4 Hz | 3 / 2 / 10 | 4 / 8 / 3 |
| V4 | 9 | 1,29 | 16,5 im. (0,55 s) | 17,4 im. | 3,9 % | 9,3 % | 0,27 s | 0,7° | 5,5 Hz | 4 / 1 / 4 | 1 / 6 / 2 |
| V6 | 8 | 1,56 | 34 im. à 60 i/s (0,57 s) | (tempo mal estimé) | 4,8 % | 8,9 % | 0,23 s | 1,0° | 6,3 Hz | 3 / 1 / 4 | 4 / 4 / 0 |
| V5 | 12 | 0,78 | 29 im. (0,97 s) | 14,6 im. | 2,5 % | 3,8 % | 0,20 s | 0,6° | 4,8 Hz | 1 / 4 / 7 | 1 / 10 / 1 |

**Lecture (famille A)**
- **Un shake à chaque temps** (V2, V3, V4, V6) ou tous les 2 temps quand le tempo est rapide (V1). Ce sont des rafales courtes, pas un tremblement continu.
- Une rafale dure environ 8 à 11 images à 30 i/s, avec une position nouvelle toutes les 3 images. Ces positions alternent : une image nette, une image floue (Observé sur les planches).
- **L'amplitude est forte au début**. Elle tient sur la rafale (« constant ») ou décroît, puis tout s'arrête net. Le plan reste ensuite fixe ou dérive lentement jusqu'à la frappe suivante.
- Les shakes **démarrent sur une attaque musicale** dans 50 à 71 % des cas (V1–V4), avec une tolérance de ±2,5 images. Le reste tombe sur des contretemps ou des sons peu marqués.

## 5. Zooms et mouvements de caméra (sections edit, mesuré)

| | Zooms marqués (> 8 %) | Amplitude médiane | Durée médiane | Sens (avant / arrière) | Profil (freine / milieu / accélère) | Rotation p95 par image |
|---|---|---|---|---|---|---|
| V1 | 10 | 43 % | 0,42 s | 6 / 4 | 5 / 1 / 4 | 2,3° |
| V2 | 9 | 24 % | 0,40 s | 2 / 7 | 5 / 3 / 1 | 2,0° |
| V3 | 10 | 35 % | 0,47 s | 3 / 7 | 9 / 0 / 1 | 2,0° |
| V4 | 3 | 73 % | 0,63 s | 1 / 2 | 3 / 0 / 0 | 1,5° |
| V6 | 2 | 38 % | 0,12 s (zoom-through) | 2 / 0 | 0 / 0 / 2 | 0,5° |
| V5 | 23 | 62 % | 0,23 s | 13 / 10 | 17 / 4 / 2 | 1,3° |

**Mouvements types de la famille A** (Observé + mesuré)
1. **Punch à l'entrée** : le plan démarre trop serré, ou plus large, et rattrape son cadrage en 0,4 s avec ease-out. Le sens arrière domine (V2, V3).
2. **Dérive lente** entre deux frappes : quelques % de zoom par seconde, ou un pan très lent (dans V6 : −10 % en 1 s).
3. **Zoom-through** de sortie : accélère (ease-in) avec flou radial, parfois avec une bascule de 5 à 6° (V6). Il sert à passer au plan suivant.
4. **Zoom arrière long** pour un plan « respiration » : −78 % en 1,6 s (V1, accroche) ou −120 % en 2 s (V4).
5. **Aucun mouvement 3D** : pas de parallaxe de caméra mesurable. Le mouvement interne vient des extraits animés (V1, V3) ou des calques des dessins (V1 : panneau, V6).

**Famille B (V5)** : zooms « élastiques » à chaque temps, alternant avant et arrière, très courts (0,23 s) et qui freinent fort. Vitesse crête de 20 à 26 % par image.

## 6. Palette, effets et finition

| | Luminosité moyenne (0–1) | Saturation (0–1) | Images floues | Flashs (images) | Dominantes (Observé) |
|---|---|---|---|---|---|
| V1 | 0,53 | 0,28 | 31 % | 6 | Ciel cyan, désert orange, éclat chaud au centre |
| V2 | 0,44 | 0,43 | 32 % | 5 | Coucher de soleil rouge et orange, ciel bleu, or |
| V3 | 0,38 | 0,32 | 29 % | 11 | Violet nuit, noir et blanc en trame, bleu froid, rose orangé |
| V4 | 0,59 | 0,32 | 27 % | 9 | Blanc et rose pastel, violet et orange en alternance, bleu clair |
| V6 | 0,47 | 0,32 | 22 % | 6 | Lavande, rose et violet, couchant, orange et teal |
| V5 | 0,35 | 0,24 | 6 % | 59 | Vert-de-gris et brun désaturés, noir et blanc, jaune vif ponctuel |

**Effets de la famille A** (Observé)
- **Flou de mouvement directionnel** à chaque frappe et à chaque entrée de plan (flou « fouetté »), sur environ 30 % des images.
- **Flash blanc** de 1 à 3 images sur certaines coupes. Parfois un flash coloré ou inversé (V2 : blanc et rose).
- **Glitch par étirement vertical** : des colonnes étirées et surexposées, sur 3 à 10 images, à un changement de plan (V2, V3, V4, V6).
- **Changements de traitement par plan** :
  - noir et blanc en trame inversée (V3, environ 1,6 s) ;
  - teinte unie bleue (V3) ;
  - alternance violet et orange sur les frappes (V4).
- **Glow et bloom** sur les hautes lumières, contraste en S, netteté accentuée.
- **Light leak** chaud ou rose en haut du cadre (V1, V6).
- **Accroche** : un seul texte, en majuscules, blanc avec contour noir, en bas au centre, lisible pendant 4 à 6 s. Il disparaît au drop.
- **Sortie** :
  - flash ovale blanc, 2 à 3 images à 30 i/s ;
  - ligne horizontale blanche qui se rétracte, 0,1 à 0,5 s ;
  - noir de 1,2 à 1,5 s.
- **Filigrane** discret de l'auteur, en bas au centre, lettres espacées.

**Effets de la famille B** (V5, Observé)
- Stroboscope noir et blanc.
- Images négatives au trait, à seuil fort.
- Flou radial en tunnel.
- Pixelisation et tramage de couleur.
- Cercles noirs en surimpression.
- Pictogrammes animés (flèche de rotation).
- Typographie lettre par lettre.

## 7. Musique et synchronisation

| | Tempo estimé | Coupes sur une attaque | Coupes sur une attaque forte | Shakes sur une attaque | Flashs sur une attaque |
|---|---|---|---|---|---|
| V1 | 166,7 (ou 83) BPM | 100 % | 83 % | 61 % | 88 % |
| V2 | 110 BPM | 83 % | 33 % | 71 % | 57 % |
| V3 | 103 BPM | 83 % | 83 % | 57 % | 92 % |
| V4 | 103 BPM | 100 % | 67 % | 50 % | 67 % |
| V5 | 123 BPM | 52 % | 24 % | 46 % | 67 % |
| V6 | 92 BPM (peu fiable) | 44 % | 11 % | 38 % | 55 % |

- **Estimé :** les coupes de la famille A tombent sur les attaques. L'accroche est calme ; le drop tombe sur une attaque forte, après un silence ou un noir.
- La coupe vers la sortie (flash ovale) tombe sur la dernière attaque forte.
- **Inconnu :** le titre des musiques. Il ne faut pas les extraire. Il faut une piste que l'utilisateur possède, ou une piste libre de droits, au même tempo (85–110 BPM, montée puis drop).

## 8. Règles à reproduire (famille A, style par défaut)

1. **Format** : 1:1 ou 4:5, 1080 px, 30 ou 60 i/s, 14 à 18 s.
2. **Accroche** : 4,5 à 8 s, une image presque fixe, une phrase en majuscules en bas.
   - Au plus un zoom lent (≤ 15 % en 5 s) ou un zoom-punch unique.
   - Elle finit sur un noir ou un flou blanc juste avant le drop.
3. **Drop** : la première image de l'edit tombe sur l'attaque forte, avec une entrée violente : flash blanc, glitch vertical ou flou fouetté, plus un shake de 5 à 7 %.
4. **Grille de frappes** : posée sur le temps (0,55 à 0,7 s ; 17 à 21 images à 30 i/s ; 34 à 42 à 60 i/s). Chaque frappe donne :
   - un **shake** de 0,25 à 0,37 s, avec une nouvelle position toutes les 3 images à 30 i/s ;
   - un pic de 4 à 6 % du cadre (jusqu'à 9 % pour un accent) et une rotation de 0,7 à 1,5° ;
   - les axes X et Y mêlés ;
   - un **flou de mouvement** sur les images en déplacement.
5. **Plans** :
   - une nouvelle image toutes les 1 à 3 frappes, soit des plans de 0,55 à 2,7 s ;
   - au moins un plan long qui encaisse 3 à 4 frappes, pour laisser respirer ;
   - alterner GP / TGP et PM / PL.
6. **Zoom d'entrée** : 25 à 45 % en 0,4 à 0,47 s, qui freine à la fin. Plutôt arrière. Puis une dérive lente jusqu'à la frappe suivante.
7. **Accents** :
   - environ 1 flash blanc de 1 à 3 images par seconde, sur les attaques ;
   - 1 ou 2 **glitchs verticaux** par edit, sur un changement de plan ;
   - 1 ou 2 changements de traitement (trame noir et blanc, teinte unie) sur une section de 1 à 2 s.
8. **Couleur** : une dominante par plan, glow sur les hautes lumières, contraste en S, saturation modérée (0,28 à 0,43).
9. **Sortie** :
   - flash ovale blanc de 3 images ;
   - ligne horizontale qui se rétracte vers le centre ;
   - noir de 1,2 à 1,5 s ;
   - la musique continue dans le noir.
10. **Calques** : sur les dessins fixes, animer légèrement les parties (cheveux, vêtement, objet tenu, iris). Les mouvements internes restent petits devant ceux de la caméra.

**Variante B** (si l'utilisateur veut l'énergie de V5)
- Remplacer le shake par un **zoom élastique à chaque temps** : avant ou arrière de 60 à 100 % en 0,23 s, qui freine fort.
- Ajouter :
  - 1 à 2 flashs stroboscopiques noir et blanc par temps dans les sections fortes ;
  - des images négatives au trait ;
  - un flou radial en tunnel entre les plans ;
  - des coupes toutes les 3 à 9 images dans les montées.

## 9. À ne pas copier littéralement

- Les filigranes **INASTRATTO** et **IZEY**, et le carton de fin TikTok de V5.
- Les pancartes et textes qui font la promotion d'un auteur (V4 : « FOLLOW … »).
- Les phrases d'accroche telles quelles : écrire les siennes, dans la même forme (question ou constat, en majuscules).
- Les musiques des vidéos.
- Les images et extraits d'anime de ces vidéos. Le style se reproduit avec les images fournies par l'utilisateur.

## 10. Limites de l'analyse

- **Coupes :**
  - la détection automatique en manque beaucoup, parce que les coupes de ce style sont cachées dans des flous fouettés ;
  - les timelines viennent donc des planches à une image sur deux (±1 image à 30 i/s) ;
  - les comptes de plans des JSON (`n_shots`) sont des minimums.
- **Mouvement :**
  - il est mesuré sur toute l'image ;
  - dans les extraits animés (V1, V3), le mouvement du personnage peut se mêler à celui de la caméra ;
  - les images très floues ou les flashs n'ont pas de mesure.
- **Shakes :** la partie rapide de la trajectoire capte aussi les coupes à l'intérieur d'un flou. Les amplitudes p90 peuvent donc inclure des sauts de plan.
- **Tempo :**
  - il est estimé par autocorrélation, avec un doute possible du simple au double (V1 : 166 ou 83 BPM) ;
  - pour V6, l'estimation (92 BPM) ne colle pas à l'écart mesuré entre frappes (0,57 s, soit environ 105 BPM).
- **Qualité :** V1 à V4 sont en 576 px et fortement compressées. Les détails fins (grain, aberration chromatique) n'y sont pas mesurables.
- **V5 :**
  - c'est un export TikTok (« export_… .mov ») avec son carton de fin ;
  - l'auteur (IZEY) diffère de celui des autres vidéos ;
  - ses mesures décrivent un style voisin, pas le style principal.
