# Direction artistique — RELL Seas x dark fantasy anime

## Intention générale

Créer un jeu Roblox d'action-RPG dark fantasy avec une présentation premium, inspirée par :
- le niveau de finition et le souci du détail visibles dans les présentations publiques de RELL Seas ;
- l'atmosphère, les contrastes, les silhouettes de créatures et l'énergie cinématique de Solo Leveling ;
- les références propres au projet fournies par l'utilisateur.

Il s'agit d'une **direction artistique originale**, pas d'une reproduction exacte de RELL Seas, Solo Leveling, de leurs personnages, costumes, logos, interfaces ou effets iconiques.

## Important : définir correctement le mot « réaliste »

Ne pas viser le photoréalisme pur. Pour Roblox et le rig R6, viser un **réalisme stylisé / semi-réaliste anime** :
- proportions blocky R6 préservées ;
- géométrie riche et maîtrisée ;
- matériaux différenciés ;
- textures peintes à la main avec détails subtils ;
- ombres et lumières dramatiques mais lisibles ;
- animations avec poids, anticipation, inertie et impacts ;
- effets visuels spectaculaires mais propres.

Le rendu doit sembler plus travaillé, crédible et immersif qu'un avatar Roblox standard, sans perdre la lecture de jeu et sans transformer le R6 en humain réaliste.

## Ce que les références publiques de RELL Seas permettent d'inférer

Les informations publiques de développement consultées évoquent notamment :
- tenues peintes à la main ;
- retouches de textures et améliorations de boss, mobs et faune ;
- attention aux petits détails visuels et sonores ;
- animations et comportements propres aux montures, créatures et transformations ;
- effort d'optimisation en parallèle de la montée en qualité.

Ces éléments constituent des principes de production observables, pas une documentation complète du pipeline interne de RELL Games. Ne pas inventer leurs logiciels, leurs budgets exacts ou leurs techniques non publiées.

## Ce que les références Solo Leveling permettent d'inférer

Les contenus officiels de développement de Solo Leveling: ARISE décrivent :
- adaptation 3D détaillée d'un univers dessiné ;
- cel-shading et séparation de traitement entre personnages et environnements ;
- scènes cinématiques conçues avec storyboard, layout, animation, effets, éclairage et son ;
- recherche d'un équilibre entre fidélité à l'ambiance anime et rendu 3D immersif.

À traduire en principes généraux :
- personnages aux silhouettes fortes ;
- ombres structurées, highlights ciblés ;
- atmosphère sombre sans perdre les détails ;
- effets d'énergie et de magie construits en plusieurs couches ;
- transitions cinématiques lisibles ;
- sons synchronisés avec les événements visuels.

## Palette et ambiance

Palette de base possible, à adapter à chaque zone :
- noirs bleutés / charbon pour les ombres ;
- acier froid, argent vieilli et cuir sombre pour les équipements ;
- gris pierre, bruns désaturés et tissus usés pour les tenues ;
- une couleur d'énergie dominante par pouvoir (violet, cyan, bleu spectral, rouge sombre, etc.) ;
- accents lumineux très contrôlés.

Ne pas mettre du violet partout par défaut. Chaque faction, boss, élément ou compétence doit avoir sa propre palette.

## Personnages R6 : compromis artistique non négociable

Le rig R6 de l'utilisateur est le volume structurel de référence. Le modèle final doit être obtenu en habillant et en équipant ce rig :
- ne pas modifier la taille ou les proportions des six parties ;
- ne pas remplacer le Torso, Head, bras ou jambes par un corps anatomique ;
- ne pas ajouter de morphologie R15 ;
- créer vêtements, armures, cheveux et accessoires comme des couches distinctes attachées aux parties correspondantes ;
- permettre aux pièces de suivre les articulations R6 sans casser la silhouette.

La richesse doit venir des détails de surface, des coques, des plaques, des textures, des accessoires et de la présentation — pas d'une déformation du corps de base.

## Armures

Construire une armure crédible comme un assemblage fonctionnel :
1. sous-couche textile ou cuir ;
2. plaques principales ;
3. plaques secondaires et articulations ;
4. attaches, sangles, boucles et rivets ;
5. usure localisée, gravures et motifs ;
6. matériaux et variations de roughness.

Règles :
- les plaques doivent épouser les volumes R6 sans les remplacer ;
- épaisseur visible sur les bords ;
- biseaux fins, pas de bevel exagéré ;
- chevauchements cohérents avec la construction ;
- articulations protégées mais libres ;
- asymétrie intentionnelle possible ;
- éviter les cubes lisses empilés, les gros volumes gonflés et les ornements aléatoires.

Une armure peut avoir un style réaliste dans ses matériaux et sa construction, tout en restant clairement R6 dans sa silhouette globale.

## Cheveux

La chevelure doit être sculptée comme un volume continu :
- calotte ajustée au Head R6 ;
- masses primaires larges ;
- mèches secondaires superposées ;
- pointes contrôlées seulement si la coiffure le demande ;
- transitions douces entre racines, masse et pointes ;
- texture et reflets suivant le sens de coiffage.

Interdire :
- cônes répétés ;
- aiguilles ;
- pics fins et uniformes ;
- mèches flottantes ;
- trous entre les morceaux ;
- silhouette en couronne de triangles.

Les cheveux peuvent être stylisés anime, mais doivent paraître construits et sculptés, pas générés par dispersion aléatoire.

## Vêtements et tissus

- volumes adaptés aux blocs R6 ;
- couches visibles : chemise, veste, manteau, ceinture, sangles, accessoires ;
- plis orientés selon la gravité, les attaches et les mouvements ;
- coutures, ourlets, revers et bords travaillés ;
- textures peintes à la main avec variations subtiles ;
- éviter le bruit procédural uniforme et les motifs trop répétitifs.

Ne pas simuler des plis partout : placer les plis là où le tissu se comprime, se tend ou pend.

## Créatures et boss

- silhouette immédiatement identifiable ;
- anatomie stylisée cohérente ;
- masses primaires propres avant les détails ;
- plaques, cornes, griffes, ailes, nageoires ou appendices intégrés à la structure ;
- yeux et zones focales lisibles ;
- matériaux adaptés à la peau, carapace, os, métal, tissu ou énergie ;
- animation prévue dès la conception des articulations ;
- versions de contrôle sans accessoires ni VFX.

Ne pas construire une créature par simple accumulation de sphères. Les transitions doivent être sculptées et les jonctions masquées ou anatomiquement justifiées.

## Éclairage et rendu

Trois passes obligatoires :
1. **Neutral pass** : fond neutre, lumière douce, aucune brume ou VFX ; vérifie les formes et matériaux.
2. **Presentation pass** : lumière artistique et rim light ; montre la qualité du modèle.
3. **Gameplay pass** : distance réelle de caméra, éclairage et lisibilité dans le jeu.

Contrôler :
- exposition et détails dans les ombres ;
- reflets non brûlés ;
- silhouettes détachées du fond ;
- roughness distincte entre métal, cuir, tissu, peau et cheveux ;
- pas de bloom qui efface les formes ;
- lisibilité sur écran mobile.

## Animation et sensation de poids

Les mouvements doivent être stylés mais crédibles :
- anticipation avant les actions fortes ;
- accélération et décélération ;
- inertie des cheveux, capes, accessoires et appendices ;
- poses clés lisibles ;
- contacts au sol et transferts de poids ;
- impacts avec réaction corporelle ;
- récupération après attaque ;
- transitions sans pop ni glissement involontaire.

Les animations ne doivent pas être simplement rapides. Le timing, la pose, l'espacement et le suivi (follow-through) donnent le poids.

## VFX

Construire les effets en couches :
1. signal de départ (flash, rune, particules) ;
2. forme principale (arc, onde, aura, projectile) ;
3. détail secondaire (étincelles, fragments, traînées) ;
4. impact ou expansion ;
5. dissipation.

Les VFX doivent renforcer l'action, pas la cacher. Éviter les écrans entièrement blancs, les traits trop fins et les particules permanentes sans raison.

## Contrôle de qualité

Avant livraison, demander :
- Est-ce que la silhouette est bonne sans texture ?
- Est-ce que les vêtements et plaques suivent le rig R6 ?
- Est-ce que les matériaux se distinguent sans éclairage dramatique ?
- Est-ce que les cheveux forment une masse continue ?
- Est-ce que le modèle reste lisible à la distance de jeu ?
- Est-ce que l'animation fonctionne sans VFX ?
- Est-ce que les VFX fonctionnent sans cacher l'animation ?
- Est-ce que le résultat reste performant dans Roblox ?

Si une réponse est non, corriger avant d'ajouter davantage de détails.
