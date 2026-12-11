# Cinématiques — protocole de mise en scène et de validation

## Avant la production
Créer un beat sheet concis :

| Temps | Plan caméra | Action acteur A | Action acteur B | VFX | SFX |
|---|---|---|---|---|---|

Chaque beat doit communiquer une information ou une sensation. Supprimer les plans décoratifs qui ralentissent l'action.

## Règles de lisibilité
- Montrer clairement le personnage qui déclenche l'action.
- Montrer la cause avant l'effet, sauf intention de surprise.
- Garder une silhouette distincte pour chaque acteur.
- Ne pas laisser un cercle magique, une aura ou des particules masquer les pieds et les articulations pendant les poses importantes.
- Prévoir une lumière neutre de validation puis une lumière cinématique.
- Limiter le nombre de couleurs dominantes ; une couleur d'accent doit guider le regard.

## Cas de la scène `eveil_v4` — observations à utiliser comme garde-fous
La planche `eveil_v4_sheet.jpg` montre une scène d'invocation avec un personnage bleu, un cercle runique violet, un chevalier rouge et des effets d'éveil.

Défauts visibles à surveiller lors d'une nouvelle itération :
- Le personnage bleu reste visuellement très simple par rapport au chevalier invoqué : harmoniser leur niveau de finition ou assumer clairement le contraste narratif.
- Le chevalier rouge lit encore comme un assemblage de gros blocs/plaques rectangulaires ; renforcer les volumes, les transitions entre pièces, les détails de construction et la silhouette sans perdre le langage R6.
- La scène est très sombre ; le modèle perd des informations dans les ombres. Prévoir une lumière de contour et un fill doux, sans éclaircir toute l'ambiance.
- Le cercle magique est très lumineux et attire parfois plus l'œil que les personnages. Réduire son intensité ou sa taille dans les plans où le personnage doit être le point focal.
- L'éclair isolé apparaît comme un trait très fin et très blanc ; donner une forme plus construite, une épaisseur variable et une durée brève.
- Le flash blanc/noir doit être un accent de quelques frames, pas une image longue qui rend l'action illisible.
- Le texte de titre doit rester dans la zone sûre de l'image, avec contraste et durée de lecture suffisants.
- Les plans doivent mieux montrer la transition entre invocation, apparition, pose finale et réaction du lanceur.

Ces observations viennent de la planche d'images disponible ; elles ne remplacent pas une inspection de la vidéo complète ni un test dans Roblox Studio.

## Cas de la scène `eveil_v6` (round 6), corrigé dans le kit
- **Caméra derrière le lanceur pendant l'invocation** : on ne voit ni le visage ni le geste. Les gestes clés se
  filment de **3/4 face, en légère contre-plongée** (caméra à hauteur de taille, qui regarde vers le haut, focale
  30-35 mm). L'invoqué se filme de face, en contre-plongée, quand il se relève. Ne filme jamais de dos un geste
  qu'on doit lire.
- **Marche raide, genou à terre qui ressemble à « assis »** : refaits (`summon_*.json`, `KnightKneel`), avec le
  lint d'anim.
- **VFX génériques** (cercle violet, éclairs fins, flash blanc) : remplacés par l'encre d'ombre (`vfx.md`).
- **Son en rectangles de bruit** : `sfx_synth.py --scene` + `--check` (`sfx.md`).

Beat sheet de référence (invocation de 6 s) :

| t | Plan | Lanceur | Invoqué | VFX | SFX |
|---|---|---|---|---|---|
| 0-0.9 | 3/4 face, plan moyen | Idle, tête qui plonge | — | — | `dark_riser` |
| 0.9-2.35 | contre-plongée basse | `ShadowGather` (moving hold) | sous terre | `ShadowGather` | `shadow_gather`, `ghost_whisper` |
| 2.35-2.62 | gros plan buste | `AriseLoad` → `AriseApex` | — | — | `coat_swish` |
| 2.62-3.4 | plan large, contre-plongée | overshoot, `AriseHold` | émerge, atterrit | `ShadowArise`, `ShadowEmerge` | `arise`, `shadow_tendril` x2, `armor_clank` |
| 3.4-5.0 | face sur l'invoqué | dérive | `RiseTall` → `KnightKneel` | flammes d'ombre | `knight_kneel` |
| 5.0-6.0 | gros plan casque | `SovereignStand` | tête relevée | `ShadowEyes` | `eye_shing`, `aura_loop` |

## Cas de la scène `eveil_v7` (round 7) : « doit encore plus ressembler à RELL »
Ce qui a progressé :
- tentacules d'encre ;
- image d'impact noir et blanc ;
- chevalier à genoux, yeux qui s'allument ;
- son sans défaut au contrôle `--check`.

Ce qui reste refusé, et sa correction :
- **Toute la vidéo baigne dans un brouillard violet.** 19 images sur 20 sont signalées `TINT_WASH` + `FLAT`
  (voir `lighting-look.md`). Correction : `Look.apply("hall")` (soleil chaud par les fenêtres, torches chaudes,
  ambiance neutre), puis `Look.moment("shadow")` seulement pendant l'invocation, et `Look.release` après.
- **Héros trop simple** : manteau violet uni, chemise blanche plate, aucun galon, visage plat. Correction :
  modèle `example_shadow_hunter.py` (col relevé galonné, harnais, ceinture, gants, bottes à sangles, pans) et
  visage `decals.py --style rell`.
- **Plan final par-dessus l'épaule** : le bras flou du héros occupe un tiers du cadre et cache la révélation.
  Correction : épaule au premier plan à 25 % du cadre au plus, ou plan de face sur le chevalier avec le héros
  de 3/4 sur le côté.
- **Armure du chevalier en « boudins »** : épaulières faites de rouleaux arrondis empilés, étoiles-shuriken
  plaquées. Correction : plaques nettes à arêtes, avec un liseré métal clair (`face_plate`, `band`), voir
  `characters.md`.

## Rendu de validation en 3 versions
1. **Model pass** : personnages et décor, sans VFX ni étalonnage dramatique.
2. **Lighting pass** : éclairage final, sans particules ni flashes.
3. **Final pass** : animation, caméra, VFX et SFX.

Comparer les trois. Si la scène ne fonctionne que grâce aux effets, reprendre les modèles ou l'éclairage.
