# Fiche d'analyse des références (v7, avant tout code)

Outil : `ref_compare.py analyze`. Les planches sont dans ce dossier : `igris_analysis.png`, `jinwoo_analysis.png`, `salle_analysis.png`.
On garde le STYLE ; les persos restent originaux : « Chevalier Écarlate » et « Mage d'ombre ».

## Chevalier Écarlate (photo « Igris »)

**A. Silhouette**
- Colonne étroite et haute, armure qui suit le corps.
- Deux masses sortent du corps :
  - un panache rouge énorme qui part du sommet du casque, monte, s'arque vers l'arrière et retombe jusqu'aux mollets ;
  - une longue cape noire et rouge, déchirée, qui traîne au sol.
- Les épaules NE sont PAS des boîtes larges. Ce sont des épaulières en écailles superposées, à peine plus larges que le bras.

**B. Couches**

| Couche | Forme | Volume | Matière | Couleur |
|---|---|---|---|---|
| Plastron | sculpté, arête centrale verticale, chevrons, côtes | colle (.05) | acier laqué | `#6f2629`, reflets `#d54147`, creux `#27080b` |
| Mantelet | tissu rouge déchiré en lambeaux pointus autour du cou et des épaules | décolle .15 | tissu | `#6f2629` / `#502024` |
| Agrafes | 2 étoiles-boussoles sur les clavicules | — | métal froid | `#635563` / `#868996` |
| Ceinture | noire, boucle ornée argent-bleu en forme d'ailes | — | — | `#000000`, boucle `#868996` |
| Hanche gauche | lambeaux de tissu rouge | — | tissu | — |
| Bras | brassards à lames superposées, coude pointu | — | — | — |
| Mains | gantelets à griffes | — | — | — |
| Jambes | 3 à 4 lames par segment, genouillère pointue, solerets | — | — | — |
| Cape | longue, intérieur noir, ourlet en flammes déchirées | — | tissu | `#502024`, intérieur noir |

**C. Accessoires**
- Épée : longue lame fine et DORÉE, garde sombre, poignée noire à fil argent.
- Tenue en main droite, pointe vers le bas et vers l'avant.

**D. Casque et yeux**
- Heaume pointu et haut, crête centrale, ailerons en flammes de chaque côté.
- Visière en pointe vers le bas, fente des yeux.
- Yeux blancs incandescents, sans pupille.

**E. Couleurs et valeurs**
- Valeurs : 77 % sombre, 16 % moyen, 7 % clair.
- Lecture : une masse rouge sombre, des reflets rouges vifs, un accent froid argent-bleu (agrafes, boucle) et un accent or (épée).
- Lumière de contre-jour froide (bleu-gris) avec des reflets spéculaires francs.

**Différences avec la v6**
- Le rouge est trop rose et trop clair : passer de `#c0…` à base `#6f2629`, ombre `#27080b`, reflet `#d54147`.
- Les épaulières sont des boîtes : les remplacer par des écailles superposées, plus fines.
- Le panache est un buisson vertical : il doit faire une arche vers l'arrière et retomber bas.
- Le casque doit être plus haut, la crête plus marquée.
- Ajouter la boucle de ceinture en ailes et les lambeaux de hanche à gauche.

**G. Correspondance avec le kit**
```
plastron        -> face_plate(panel) + chevron + arête (rbox fine)
mantelet        -> rbx_premium.capelet(tatter) [rouge sombre]
épaulières      -> 3 lames band()/face_plate empilées, en éventail, sur chaque bras
cape            -> rbx_premium.cape(tatter .5), intérieur noir
panache         -> rbx_hair.lock x N, en arche : racine sur le casque, contrôle haut-arrière, pointe basse dans le dos
lambeaux hanche -> coat_skirt(tatter) [en partie] / tasset
épée            -> slabs dorés
```

## Mage d'ombre (photo « Jin-Woo »)

**A. Silhouette**
- Triangle long. Le manteau ouvert descend aux CHEVILLES (z ≈ .3) et s'évase fortement vers l'arrière, comme des queues.
- La capuche est dressée derrière la tête, avec une pointe à hauteur du haut du crâne.
- Silhouette mesurée (largeur/hauteur, de haut en bas) : .10 .20 .24 .41 .35 .49 .50 .49 .10 .05. Le bas est large à cause du manteau.

**B. Couches**

| Couche | Forme | Volume | Matière | Couleur | Bords |
|---|---|---|---|---|---|
| T-shirt | blanc ample, col large | colle | coton | `#ebebf2` | — |
| Manteau, haut | ouvert devant, largeur d'ouverture ≈ torse/2 | décolle .1 | lainage | `#343753` / `#3f4260` | pas de galon sur la réf. (liseré à peine plus clair) |
| Manteau, bas | aux chevilles, ouvert devant (jambes visibles), traîne vers l'arrière | décolle .7 à l'ourlet | lainage | même | 6 gros plis souples |
| Manches | retroussées au milieu de l'avant-bras, bourrelet épais | — | — | — | — |
| Pantalon | slim | — | — | `#242234` | — |
| Baskets | montantes, bleu-gris, semelle et lacets blancs | — | — | `#595861`, `#aca8ac`, blanc | — |

**C. Accessoire**
- Dague dentelée rouge sombre aux dents oranges, garde et pommeau dorés en crochets.

**D. Cheveux et visage**
- Cheveux noirs bleutés, `messy` court-moyen, frange qui tombe sur le front, mèches qui se dressent au sommet.
- Yeux étroits, iris bleu-gris, sourcils calmes, bouche fine.

**E. Couleurs et valeurs**
- Valeurs : 84 % sombre (bleu nuit), 7 % clair (t-shirt blanc et peau).
- Le t-shirt blanc est L'accent de valeur ; la dague rouge est l'accent de couleur.

**Différences avec la v6**
- Le manteau v6 s'arrête au tibia et forme une cloche : il doit descendre aux chevilles, ouvert devant, avec la traîne en arrière (`drape`).
- La capuche v6 est un petit sac plat : elle doit se dresser derrière la tête.
- La frange est trop courte : plus de volume au sommet.

**G. Correspondance avec le kit**
```
manteau haut -> rbx_premium.coat_torso(opening) (validé v6)
manteau bas  -> rbx_r6kit.coat_skirt(length 2.0, flare .65, open_front .5, open_hem 1.9, drape .55, n_folds 6, trim liseré)
capuche      -> pièce sur mesure : coque relevée derrière la tête (_surface), sommet en pointe
manches      -> rbx_premium.sleeve(wrist 2.72, cuff)
baskets      -> rbx_premium.sneaker
cheveux      -> hairdo('messy', fringe=True, volume 1.2)
```

## La salle (fond de la photo « Igris ») = arène de l'éveil

- Grande salle du trône gothique : piliers très hauts encadrés de bandeaux dorés (`#a08680` / `#cbc0be` au soleil) et grandes fenêtres bleu-gris (`#495566`).
- Un escalier large monte vers un trône au dossier en ogive sculptée.
- Sol et marches rouge-brun (`#601812`, `#6c4f54`), brume au sol, lumière froide qui tombe des fenêtres.
- Valeurs : 42 % sombre, 47 % moyen. La salle est plus claire que le chevalier : il s'en détache en masse sombre.

Version originale :
- salle carrée, colonnade de 2 x 6 piliers à chapiteaux dorés, vitraux hauts ;
- estrade de 9 marches et trône à dossier en lames ;
- tapis rouge, braseros, statues de chevaliers agenouillés le long du tapis ;
- portes monumentales au fond ;
- le cercle d'invocation se trouve au pied de l'escalier.

## v7b — modèles refaits (demande : « ne garde pas les mêmes modèles »)

Chevalier :
- cuirasse **bombée** (coque `cloth` sculptée autour du torse) au lieu de plaques plates ;
- pectoraux et abdos en volumes arrondis, omoplates, arête dorsale ;
- lames de bras qui entourent le membre, coudières rondes avec pointe ;
- cuissards en 3 lames enveloppantes, genouillères rondes + plaque pointue ;
- pointes en flammes sur les épaulières, griffes plus longues ;
- heaume : cornes de sourcil balayées vers l'arrière, flammes de crête à l'arrière ;
- panache de 32 mèches (au lieu de 24) qui tombe jusqu'aux mollets, bague argent à la racine ;
- 7 lambeaux de tissu déchirés qui pendent de la ceinture côté droit (simulés avec les tassettes).

Mage :
- vrai t-shirt 3D avec plis souples, pantalon slim froncé au-dessus des baskets ;
- revers épais sur le manteau ouvert ;
- cheveux : 8 épis couchés vers l'arrière + 4 mèches de frange sur le front ;
- dague : dents orange en scie, poignée bandée or/noir, pommeau en croc ;
- visage : yeux fins, iris bleu froid, sourcils calmes, bouche droite.
