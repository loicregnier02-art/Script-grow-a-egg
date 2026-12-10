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

## RELL Seas — ce qu'on voit en jeu (captures de l'utilisateur + miniatures officielles RELL Games)

Images : `images/ref_rell_ingame_sheet.jpg` (captures en jeu : Rell et son second en costume, équipage sur le pont,
monture croco + lion à crinière), `images/ref_rell_key_art_sheet.jpg` (affiches des films / mises à jour : style
d'illustration du jeu), et les références de l'utilisateur `ref_char_r6_*.jpg`.
- **Corps R6 inchangés** : blocs biseautés, tête Roblox ronde. Toute la richesse vient des couches ajoutées.
- **Visages anime peints** (Decal) : yeux en amande, cils noirs épais, sourcils marqués ; barbes et moustaches en 3D.
- **Cheveux** : masses de grosses mèches épaisses et organiques, coiffées (raie, plaqué en arrière + queue, mi-long
  ondulé, en bataille), fibres peintes, reflets doux, pointes fourchues. Jamais de pics fins. → `rbx_hair.py`.
- **Vêtements surdimensionnés** : manches bouffantes plus larges que le bras (le bras disparaît dedans), grands
  manteaux/capes posés sur les épaules, cols en fourrure, gilets de cuir lacés, ceintures-écharpes nouées, bottes
  larges, chapeaux (tricorne, haut-de-forme, chapeau de cowboy), costumes rayés.
- **Peinture à la main** : chaque pièce a son ombre portée et un dégradé clair en haut / sombre en bas, couleurs
  chaudes et saturées (olive, rouge, cuir brun, crème) — pas de PBR gris. → lumière cuite de `Character`.
- **Créatures / montures** : crinières en mèches peintes (même technique que les cheveux), crocodile sculpté
  avec selle et sangles (voir `ref_mount_*.jpg`).
- **Décors** : pierre peinte façon Genshin, palmiers, ponts de navires en bois, palais de marbre ; lumière chaude,
  bloom léger, ciels bleus nuageux. Combat : fruits/pouvoirs (flammes, foudre, glace) en VFX stylisés épais.
Les films (RELL Seas: The Movie 1-3, Not Movie 3) sont en jeu (Roblox) : mêmes règles, caméra cinématique.

## RELL Seas — observations du round 6 (miniatures + images des vidéos YouTube et des films)

Sources : miniatures `i.ytimg.com` (maxres + images hq1/hq2/hq3) des vidéos officielles, des films RELL Seas
(Movie 1-3, Real Movie 3) et des showcases. Les pages YouTube elles-mêmes renvoient un CAPTCHA à
l'environnement, et le wiki et les guides sont bloqués : seules ces images étaient accessibles.
- **Manteaux énormes** : bien plus larges que le corps, pans jusqu'aux tibias, **plis peu nombreux, épais et
  durs**, galons dorés sur tous les bords. Souvent portés **ouverts sur un torse nu musclé** (pecs et abdos
  peints), ou **posés sur les épaules** sans enfiler les manches (amiraux, costume blanc à grande cape pâle).
- **Étoles de fourrure** chunky en grosses touffes (rose, rouge, crème) autour du cou et sur les épaules.
- **Chapeaux à large bord** (cowboy, capitaine), bords relevés, calotte creusée ; tricornes ; chapeaux de paille.
- **Ceintures-écharpes enroulées** (obi) avec noeud et pans ; **hakama / pantalons bouffants** à bandes dorées ;
  bottes larges ; ourlets de manteau déchirés chez les vagabonds.
- **Cheveux** en grosses mèches peintes, souvent à pointes avec perles ou anneaux ; visages anime peints.
- **VFX** : eau stylisée en **vagues enroulées** façon estampe (Hokusai), feu épais à cœur jaune, glace en éclats
  nets, haki/aura en ondes sombres. Formes épaisses et graphiques, jamais de fils fins.
- **Peinture** : aplats peints à la main, dégradés simples clair en haut / sombre en bas, 1 accent par perso.
- Les films incluent des **séquences en anime 2D** : plans très composés, contre-plongées, gros plans de visage.
Traduction dans le kit : `coat_skirt`, `mantle`, `fur_collar`, `wide_hat` et `sash_wrap` dans `rbx_r6kit.py`
(exemple `example_admiral.py`, aperçu `images/example_admiral_preview.png` ; forme de `mantle` : `images/example_mantle_shape.jpg`). Protocole d'analyse d'image : `reference-analysis.md`.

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

Outil : `scripts/blender/rbx_hair.py` (`hairdo`, `beard_locks`, `hair_mat`, ou `comb` + `lock` sur mesure).
La chevelure est un volume continu fait de mèches coiffées :
- cuir chevelu (scalp) ajusté au Head R6, fibres qui rayonnent de la raie ;
- masses primaires larges, 2-3 couches superposées (dessous plus sombre) ;
- mèches à sillons (sous-mèches) et pointes fourchues ;
- les mèches collent au crâne puis tombent avec la gravité, se posent sur les épaules, contournent le visage ;
- texture : dégradé racine→pointes, fibres le long des mèches, bords sombres, reflet anisotrope.

Interdire :
- cônes répétés, aiguilles, pics fins et uniformes, couronne de triangles ;
- racines qui dépassent du crâne ;
- mèches flottantes ou horizontales (qui sortent des épaules, qui barrent le visage) ;
- trous entre les morceaux.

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
