# Analyser une image de référence AVANT de modéliser (obligatoire)

Retour de l'utilisateur : « quand je montre une image, je veux qu'il réfléchisse bien, qu'il ait une vraie
analyse de l'image ». Ses vêtements « ne ressemblaient pas trop à RELL Seas ». La cause : le modèle était
construit sur une impression vague (« un manteau, des cheveux longs »). La règle : **on ne touche pas à Blender
avant d'avoir écrit la fiche ci-dessous**. Ensuite, on compare le rendu à l'image, avec des chiffres, et on
itère.

## 1. Regarder (outil, 1 min)

```
python3 scripts/tools/ref_compare.py analyze REF.png -o /tmp/ref_analysis.png [--crop x0,y0,x1,y1]
```

L'outil donne :
- l'image agrandie avec une grille 3x3. **Lis chaque case** : col, épaule, ceinture, ourlet, mains, bottes, dos ;
- la palette du sujet en hex, avec la part de chaque couleur et sa luminance L ;
- la répartition des valeurs (sombre / moyen / clair) et la saturation ;
- si le fond est uni, le profil de silhouette : largeur / hauteur à 10 hauteurs.

Si le fond est chargé, recadre (`--crop`) sur le personnage. Pour une capture de vidéo, prends 2-3 images qui
montrent d'autres angles.

## 2. Écrire la fiche (dans la réponse ou un fichier, AVANT tout code)

Écris tout, même ce qui paraît évident. Une fiche vide = pas d'analyse.

**A. Silhouette (vue de face, profil, dos)**
- Forme générale en une phrase. Exemples : « triangle large : chapeau + fourrure + manteau évasé jusqu'aux
  tibias », « colonne étroite », « épaules énormes ».
- Proportions en unités R6 : le torse fait 2 x 1 x 2 et la tête 1.2. Où finit l'ourlet (genou = z 1, tibia =
  0.5) ? Quelle largeur aux épaules (bras = x ±2) ? Le bord du chapeau dépasse-t-il les épaules ?
- Ce qui sort du corps : pans, cape, fourrure, manches, cheveux, armes. Ça fait le style RELL.

**B. Couches, de la peau vers l'extérieur**, une ligne par couche :
`couche | forme | volume (colle / décolle de N studs) | matière | couleur hex | bords (galon, déchiré, fourrure) | plis (nombre, dureté)`
Exemple : `manteau | long, ouvert devant sur torse nu | décolle .2, évasé .5 à l'ourlet | laine épaisse | #1f2640 | galon or .12 sur tous les bords | 7 gros plis durs`.

**C. Accessoires** : chapeau (bord, courbure, creux de la calotte), ceinture ou écharpe (noeud de quel côté ?
pans ?), boutons, sangles, bijoux, armes (où sont-elles portées ?).

**D. Cheveux, visage** : style `rbx_hair` le plus proche (long, slick, messy, swept, short), raie, frange,
longueur, couleurs racine / milieu / pointe. Visage : forme des yeux, iris, sourcils, bouche, cicatrices, barbe.

**E. Couleur et lumière** : 3-5 couleurs principales avec hex (palette de l'outil). Contraste des valeurs : un
personnage RELL a toujours une masse sombre, une moyenne et UN accent (or, rouge, blanc). D'où vient la lumière ?

**F. Si c'est une scène ou une vidéo** : pose, caméra (angle, focale, hauteur), VFX en couches (cœur, halo,
particules, distorsion, ombre ou encre), timing en secondes, sons entendus.

**G. Correspondance avec le kit** : une ligne par élément, avec la fonction et les paramètres.
```
manteau (haut)   -> cloth(T, inflate .13, open_front 1.05, folds .55) + lapels(gold)
pans du manteau  -> coat_skirt(length 1.8, flare .5, open_hem 1.5, n_folds 7, trim=gold)
col de fourrure  -> fur_collar(radius (1.14,.78), tube .42) + hair_mat crème
chapeau          -> wide_hat(brim (1.6,1.45), curl .34, dent .14, band rouge)
écharpe          -> sash_wrap(knot .45 à gauche, 2 pans)
```
Si un élément n'a pas de fonction, dis-le et choisis l'approximation la plus proche (rbox, face_plate,
_sheet). Ne l'oublie pas en silence.

## 3. Construire, puis comparer (boucle obligatoire, 2 tours minimum)

```
blender -b --factory-startup -P mon_perso.py -- OUT
python3 scripts/tools/ref_compare.py compare REF.png OUT/<Nom>_preview_0.png OUT/<Nom>_preview_1.png -o OUT/compare.png
```

Si la référence est **recadrée** (buste, mi-cuisse), recadre le rendu sur la même portion de figure avant
`compare` : sinon les largeurs par hauteur comparent un corps entier à un buste (Chevalier écarlate v9 : « render
wider » à 75-95 % venait uniquement du cadrage).

Ouvre `compare.png` avec Read. L'outil imprime une liste **DIFF** :
- couleurs de la référence absentes du rendu ;
- valeurs trop sombres ou trop claires ;
- saturation ;
- silhouette plus large ou plus étroite, et à quelle hauteur.

Ajoute tes propres différences, vue par vue, en phrases concrètes. Par exemple : « ourlet trop court de .4 »,
« plis trop fins, il en faut 7 gros », « la fourrure est une couronne de pétales, il faut des touffes couchées »,
« le chapeau flotte au-dessus de la tête ». Corrige, rebuild, recompare. Le rendu est accepté quand la liste
ne contient plus de point majeur. Montre la planche finale à l'utilisateur.

Astuce : pour itérer sur la FORME, inutile de cuire les textures (6-7 min). Fais un rendu rapide des pièces
avec des matériaux unis et une lumière rasante : 20 s par essai, voir `characters.md` (« Itérer vite »).

## 4. Pièges déjà rencontrés

- Plis : beaucoup de petites rides fines donnent un rendu plastique. RELL = **peu de plis, épais et durs**
  (tubes arrondis et creux nets). Les creux pointent vers l'intérieur.
- Vêtements collés au corps (« coque gonflée ») : pas RELL. Les pans, capes, manches et fourrures **décollent**.
- Galons oubliés : presque chaque bord RELL a un galon contrasté (or, blanc, rouge). Paramètre `trim=` partout.
- Couleur : grise ou trop saturée. Prends les hex de la palette de la référence ; ne les invente pas.
- Copier : on garde le STYLE, pas le personnage. Pas de logo, pas de costume iconique identique, et on change
  le nom, les couleurs et les détails (voir le garde-fou IP dans `characters.md`).
