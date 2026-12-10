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

## Rendu de validation en 3 versions
1. **Model pass** : personnages et décor, sans VFX ni étalonnage dramatique.
2. **Lighting pass** : éclairage final, sans particules ni flashes.
3. **Final pass** : animation, caméra, VFX et SFX.

Comparer les trois. Si la scène ne fonctionne que grâce aux effets, reprendre les modèles ou l'éclairage.
