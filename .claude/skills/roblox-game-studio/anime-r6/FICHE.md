# Fiche de style — personnages anime R6 (workflow illustré)

Traduction complète de la fiche illustrée de l'utilisateur, *Anime R6 Character Modeling Workflow – Illustrated*
(13 pages). Les images sont dans `fiche/`, numérotées par page.
Elle s'applique à **tout personnage anime R6**, quelle que soit la méthode de construction :
- pipeline Ominia (photo → planche → projection), décrit dans `OMINIA.md` ;
- kit `rbx_r6kit` / `rbx_character` / `rbx_hair`, décrit dans `references/characters.md` (skill roblox-game-studio).

La fiche dit **à quoi le résultat doit ressembler et comment le relire**. Ominia et le kit disent **comment le construire**.

---

## 0. Les trois modèles de référence (p. 1-2)

![Megumin, Rudeus, Regalia](fiche/01-lineup-megumin-rudeus-regalia.jpg)

Megumin, Rudeus (visage neutre) et Regalia (blanc et or) définissent le style par défaut des personnages anime.
**Ouvre ce trio à côté de la référence du nouveau personnage avant de bloquer le modèle.**
- La référence du personnage fournit la ressemblance, le costume et la palette.
- Le trio montre comment traduire tout ça sur un R6.
- Compare-les toujours à la même hauteur de figure.

**Le style se garde à travers les trois passes :**
1. **Premier rendu : grands aplats de couleur.** Trouve la forme qui identifie le personnage de l'autre bout de la
   pièce et donne-lui de la place dans la silhouette.
2. **Deuxième passe : vue de 3/4.**
   - Donne assez d'épaisseur à la frange, aux cols et aux ourlets pour que leurs recouvrements se voient.
   - Laisse de larges zones de tissu calme autour de ces détails, pour que la figure se lise à la taille du jeu.
3. **Passe peinture : des ombres cel effilées qui suivent la forme.**
   - Garde les traits les plus nets et les accents les plus clairs là où l'œil doit tomber : cils du haut, fermoir,
     bijou, orbe du bâton.
   - Choisis les accents qui appartiennent au personnage.

| Modèle | Rôle | Ce qu'il enseigne |
|---|---|---|
| ![](fiche/02-megumin-silhouette.jpg) **Megumin** | silhouette | **Le personnage entier se lit à la taille du jeu.** Le bord du chapeau laisse les deux yeux visibles. Les longues mèches de devant encadrent le fermoir-crâne. La courbe ouverte du bâton se détache de la cape. → Les traits signature du nouveau personnage se repèrent-ils aussi facilement sur une miniature debout ? |
| ![](fiche/02-rudeus-likeness.jpg) **Rudeus** | ressemblance | **Garder la ressemblance du portrait jusqu'à la figure entière.** La frange séparée dégage les sourcils. Les iris olive sont sous des paupières détendues. Le grain de beauté est sur la même surface de peau continue que les joues. De loin, la capuche sombre, l'écharpe pâle et le manteau ouvert encadrent toujours ce visage calme. |
| ![](fiche/02-regalia-clothing.jpg) **Regalia** | finition des vêtements | **De loin**, la cape fendue et les épaules tournées font la silhouette. **À distance portrait**, les attaches dorées encadrent deux plis de la chemise. **De près**, la cravate a des plis effilés et la pierre violette est sertie. → Ces trois distances décident quels bords méritent de la géométrie et quels plis peuvent être peints. |

---

## 01 Ajustement au rig / 02 Référence (p. 3)

**Pars du vrai rig R6.**
- Travaille sur une copie du rig Blender d'origine (R6IKFIX dans la fiche ; ici `anime-r6/assets/standard_r6_rigged.blend`
  ou `assets/r6_base.glb` du kit).
- Garde intacts :
  - les six meshes du corps et la tête-bloc ;
  - les armatures de contrôle et de déformation ;
  - les contraintes et les métadonnées du rig.
- Travaille à l'échelle native du rig.
- Pose par défaut : debout, vue de face, bras baissés, pieds à plat, sauf si l'utilisateur demande autre chose.
- **Fais un rendu de base du rig nu.** Il sert à comparer plus tard la largeur d'épaules, l'attache des bras, la taille
  et la longueur des jambes.

| R6 nu, face | Rig habillé, même vue |
|---|---|
| ![](fiche/03-bare-r6-front.jpg) | ![](fiche/02-rudeus-likeness.jpg) |

**Utilise l'image choisie par l'utilisateur pour le trait qu'on révise.**
- Une capture de jeu montre comment une tenue tombe sur un R6.
- Un gros plan d'anime règle la frange ou les cils.
- Aligne la référence et le rendu de face à la même hauteur de tête ou de corps.
- Marque où finit le col, où la manche rencontre la main, et où l'ourlet croise les jambes.
- Pour les cheveux, marque le sommet du crâne, la raie, la mèche la plus basse, les pointes aux tempes et la nuque.
- Si une vue est cachée, prends la 2e référence ou note la forme déduite.

**Hauteur d'épaules approuvée de Broly.** Pour les futures révisions de Broly, garde la pose neutre d'origine (à gauche).
- Les bras pendent droit et les deltoïdes sculptés montent un peu au-dessus du torse rectangulaire.
- Le test de droite a baissé les deux contrôles de bras de 0,129 unité Blender pour aligner le haut des épaules sur le
  torse. C'est la silhouette de gauche qui est approuvée.
- Pour comparer des poses : rends les deux versions avec la même caméra, la même lumière, la même échelle et la même
  position des pieds, pour juger la ligne d'épaules et la hauteur des poignets ensemble.

![Broly : épaules d'origine à gauche, test abaissé à droite](fiche/03-broly-shoulder-height.jpg)

---

## 03 Vêtements (p. 4-5)

### Ajuste le tissu, puis construis ses bords

1. **Ajuste d'abord les surfaces de dessous** (chemise, manches, pantalon) près du rig.
2. **Modélise ensuite les bords qui comptent** : ceux qui projettent une ombre, montrent un dessous ou changent le
   contour. Exemples : col retourné, manche déchirée, écharpe qui se chevauche, cape fendue, revers de botte.
   - Donne de l'épaisseur au bord libre et raccorde-le au vêtement.
3. **Peins les coutures fines**, les plis compressés et les plis secondaires sur la surface ajustée.
4. **Vérifie le personnage entier après chaque nouvelle couche extérieure.** Si un manteau élargit les épaules ou
   pince la taille au-delà de la référence, corrige sa coupe et son décalage avant d'affiner l'ombrage.

| Regalia : col retourné et fermoir | Gi de combat : empiècement, manches déchirées, ceinture |
|---|---|
| ![](fiche/04-regalia-collar-clasp.jpg) | ![](fiche/04-battle-gi-clay.jpg) |

- **Regalia.** La taille a été réparée avec une seule tunique continue, dans laquelle les deux plis drapés sont
  modelés.
  - Les quatre clous et les guirlandes d'or pendantes sont posés par-dessus. Ça a supprimé le patch rectangulaire
    visible derrière les attaches.
  - La lèvre d'épaule retournée et le bord de cape en diagonale portent la profondeur du vêtement, même sans texture.
- **Gi de combat.** Les manches déchirées ont marché une fois que le reste de la tenue avait une profondeur
  comparable.
  - L'empiècement d'épaule relie l'avant et l'arrière.
  - Les déchirures montrent un bord de tissu.
  - La ceinture fait le tour du corps avec un pli qui se chevauche.
  - Des ombres anguleuses peintes finissent ces formes.
  - **Bascule sur un matériau argile uni** pour voir quels bords et recouvrements le modèle fournit vraiment.
- **Correction du manteau (Rudeus).** Quand un manteau ou une cape ressemble à deux épaules rembourrées :
  - Compare-le de face au contour du R6 nu.
  - Rapproche le grand tissu du torse et des bras.
  - Garde une seule direction de plis continue sur la poitrine et les coutures d'épaules.
  - Couleur et ombre ajustées pour le grand drapé ; géométrie peu profonde réservée à l'ourlet retourné, au rabat
    qui se chevauche et au fermoir.
  - Revérifie l'encolure, la largeur d'épaules et le mouvement des bras de face et de 3/4.

### Peau de bête, nœud et revers de pantalon (Broly)

| Peau, devant ouvert | Nœud : les pans rentrent sous l'enroulement | Pantalon : revers séparés |
|---|---|---|
| ![](fiche/05-broly-pelt-open-front.jpg) | ![](fiche/05-broly-knot.jpg) | ![](fiche/05-broly-trouser-cuffs.jpg) |

- **Peau de bête.**
  - Pars d'une peau continue, froncée au nœud de devant.
  - Balaie ses bords ouverts à l'extérieur des cuisses et ramène l'arrière vers les mollets.
  - Montre le dessous en cuir sur les coins retournés.
  - Découpe quelques touffes dans l'ourlet, puis peins des grappes de traits plus courts dans le sens du poil.
  - Laisse assez de pantalon violet visible par l'ouverture pour lire les jambes à la taille du jeu.
- **Nœud de taille.**
  - Pince les deux bouts de daim sous un enroulement central en diagonale.
  - Le bout le plus long a une arête pliée et s'effile vers la gauche ; le plus court remonte à droite.
  - De 3/4, vérifie que les deux racines disparaissent sous l'enroulement et que le dessous du long pli se voit.
  - Parente les trois pièces au torse pour qu'elles suivent la peau froncée.
- **Pantalon.**
  - Une jambe de pantalon séparée par jambe R6.
  - Laisse de l'aisance à la cuisse et effile le tissu vers la botte.
  - Fais un pli en diagonale du genou extérieur vers le revers, de chaque côté, et arrête-le avant l'entrejambe.
    Un seul pli qui traversait les deux jambes les faisait paraître soudées.
  - Loge le tissu juste à l'intérieur de chaque revers blanc pour que le bord se lise sur tout le tour.
  - Vérifie le petit triangle sous le nœud en vue de 3/4. Sur Broly, prolonger le panneau haut du pantalon jusqu'à la
    séparation des jambes a fermé un trou couleur peau.

---

## 04 Cheveux (p. 6-7)

### Construis les cheveux de la silhouette vers l'intérieur

![Planche cheveux Mastermind : face, couches de frange, profil, dos](fiche/06-hair-sheet-mastermind.jpg)

Suis la séquence Mastermind.
1. **Fais une planche face / profil / dos** quand la coupe est un trait distinctif.
2. **Ajuste une calotte continue** sur la tête.
3. **Les grosses mèches de devant** se façonnent d'après leurs contours gauche et droit sur la planche.
   - Enterre leurs racines dans la calotte.
   - Laisse leur milieu ressortir.
   - Libère les pointes en pointes nettes et variées.
4. **Continue les mèches extérieures** vers la tempe et les couches de côté, puis tourne-les vers la nuque.
5. **Tourne la tête d'un quart de tour** : l'ouverture du front doit garder sa forme et la tempe doit se raccorder
   proprement à la frange.
6. **Seulement quand le contour marche**, ajoute les quelques reflets cel visibles.

| Face : ouverture du front | Profil : recouvrement des mèches | Dos : les couches vont vers la nuque |
|---|---|---|
| ![](fiche/06-hair-front-forehead.jpg) | ![](fiche/06-hair-profile.jpg) | ![](fiche/06-hair-rear-nape.jpg) |

### Garde le volume et assieds les racines

![Broly : cheveux en pics](fiche/07-broly-spiked-hair.jpg)

**Cheveux en pics.** Cas typique : l'utilisateur aime le volume mais voit les cheveux flotter.
- Garde en place les pointes extérieures approuvées.
- De 3/4, vérifie la raie centrale par rapport au front, puis suis la mèche la plus proche jusque sous la tempe.
- Ajuste les racines à la vraie tête et donne du volume au milieu de chaque mèche.
- Fais chevaucher les courtes mèches de tempe dans l'éventail de côté.

Sur Broly :
- enlever les deux grosses touffes latérales tombantes a dégagé la silhouette près des oreilles ;
- passer les racines visibles dans la même palette jaune-vert que les mèches voisines a évité qu'une tache sombre
  coupe la raie.

**Diagnostic magenta.** Si une tache verte plate se voit encore :
1. Donne temporairement au mesh du cuir chevelu un matériau magenta vif.
2. Vérifie face, profil, dos, 3/4 opposé, dessus et dessous. Le magenta visible = support exposé à rentrer ou à
   couvrir.
3. Si la tache reste verte, c'est une mèche visible : identifie-la et corrige sa forme ou sa peinture.
4. Remets le matériau des cheveux avant la livraison.

→ Dans ce skill : `head_check.py ... --magenta` peint la tête R6 en magenta et cache le visage ; tout magenta visible = trou
dans les cheveux. Avec `anime_head.py`, ajoute une mèche (`locks`) ou baisse la ligne de la calotte du preset.

---

## 05 Visage et matériau (p. 8-12)

### Place les traits sur la tête R6

Suis le brief du personnage pour le visage et les cheveux.
- Pour un portrait demandé, ajuste le dessin sur la tête R6 d'origine.
- Sers-toi de la référence pour placer, pour chaque œil :
  - les coins ;
  - la silhouette des cils du haut ;
  - le blanc visible ;
  - le reflet de l'iris.
- Place aussi le sourcil et la bouche.
- Vérifie combien la frange couvre à distance de vue normale.
- Garde le bas du visage sur le contour existant de la tête.
- Si un casque forme toute la tête, prolonge ses plaques sur les côtés et l'arrière et vérifie le profil par rapport
  au col.

| Visage avant la frange | Calotte ajustée à la tête | Visage sous les mèches finies |
|---|---|---|
| ![](fiche/08-rudeus-face-no-fringe.jpg) | ![](fiche/08-rudeus-crown-fitted.jpg) | ![](fiche/08-rudeus-face-under-locks.jpg) |

**Quand l'utilisateur fournit une meilleure image, elle devient la référence principale pour ce trait.** Garde
l'expression demandée.
- Pour Rudeus, l'image de face a précisé :
  - l'écart des yeux et le motif des iris olive ;
  - le nez ;
  - le grain de beauté sous le coin extérieur de son œil gauche (à droite pour le spectateur).
- Le brief demandait un visage au repos :
  - les paupières du haut couvrent le haut des iris ;
  - les sourcils sont détendus ;
  - la bouche est fermée.
- L'image de 3/4 sert à vérifier comment l'œil proche et le nez se lisent autour de la tête.

**Visage et cheveux = deux études séparées** (méthode Megumin).
- **La planche visage reste sans cheveux**, pour que les deux coins d'yeux, les pupilles et les sourcils soient
  visibles.
- Peins les traits sur fond transparent et laisse la peau d'origine du R6 apparaître sous les joues et la mâchoire.
  Un 2e patch couleur peau laisse une limite visible qui se lit comme un visage plus large ou un double menton.
- Construis la frange en géométrie séparée (planche cheveux de la section 04).
- Juge les proportions du visage avec cette frange visible.

→ Dans ce skill : `tools/anime_face.py` peint ce décal transparent, `tools/anime_head.py` le pose sur une fine coque
devant la tête R6 (avec les cheveux), et `tools/head_check.py` rend face, 3/4, profil, dos, dessus, dessous et la
figure entière (`--magenta` = diagnostic magenta).
Style par défaut = **RELL Seas** : grands yeux à iris profond, trait de cils épais avec une aile, pli de paupière,
sourcils épais ; cheveux en grosses mèches superposées aux pointes irrégulières, ombrage peint (pas d'aplats cel).
`--style anime` / `"style": "cel"` redonnent le look anime TV plus lisse.

### Vérifie le regard à deux distances

| Face : paupière et iris | 3/4 : regard sous la frange | Figure entière : expression au repos |
|---|---|---|
| ![](fiche/08-rudeus-face-under-locks.jpg) | ![](fiche/09-rudeus-three-quarter.jpg) | ![](fiche/02-rudeus-likeness.jpg) |

Pour une retouche du visage seul, pars d'une copie du personnage actuel et fais ces trois passes, chacune relue sur
un rendu :
1. **Place les traits.**
   - Aligne la référence et le rendu de face sur l'axe de la tête et la hauteur des yeux.
   - Compare :
     - l'écart entre les coins intérieurs ;
     - la largeur de chaque œil ;
     - les distances yeux → nez et nez → bouche.
   - Suis séparément l'iris et la peau visible autour de l'œil.
   - Si l'utilisateur veut plus de peau autour des yeux, ajuste les cheveux ou l'ouverture du masque (si c'est dans le
     périmètre). Le dessin de l'œil garde sa taille approuvée.
2. **Vérifie le regard sous la frange.**
   - Rends de face et de 3/4.
   - Compare, œil par œil :
     - le blanc visible de chaque côté de l'iris ;
     - l'endroit où la paupière du haut le croise ;
     - si une mèche cache une pupille.
   - Exemple Rudeus : l'iris à gauche pour le spectateur a un fin anneau intérieur, beaucoup moins visible dans l'autre
     œil. Dans la retouche visage seul, un petit déplacement vers l'intérieur a dégagé davantage les pupilles sous la
     frange existante.
3. **Lis le visage à la taille du jeu.**
   - Compare un rendu en pied et un portrait : le regard, la ligne de bouche et le grain de beauté doivent survivre en
     petit.
   - En gros plan, cherche :
     - un 2e ton de peau à la mâchoire ;
     - une arête de nez qui fait trop d'ombre ;
     - une bouche qui se lit comme une moue.
   - Sauve une version Blender séparée, rouvre-la et vérifie que le dessin du visage est empaqueté et que le mesh de
     tête d'origine et le rig sont intacts.

### Modèle le bras de l'avant vers l'arrière (Broly, musculature)

Prends Broly comme référence de muscles quand un personnage a un physique puissant et exposé. Le lustré que
l'utilisateur a aimé vient de **reflets chauds peints placés sur des formes modelées**. La finition du bras fixe la
palette de peau et la force des reflets pour la poitrine, les abdos, les flancs et le dos.

| Bras : reflet peint et bord inférieur | Arrière : transition des triceps | Figure entière |
|---|---|---|
| ![](fiche/10-broly-arm-highlight.jpg) | ![](fiche/10-broly-triceps-rear.jpg) | ![](fiche/10-broly-full-figure.jpg) |

1. **Modèle le bras en volume.**
   - Une seule surface musculaire continue sur chaque bras R6 natif.
   - Balaie le deltoïde en diagonale dans le haut du bras extérieur, avance le biceps et rétrécis la transition
     au-dessus du bracelet.
   - De dos, façonne les deux masses visibles des triceps autour d'un sillon peu profond.
   - Vérifie le contour extérieur de profil : un rendu de face peut cacher une épaule qui ressemble à une calotte ronde
     vue de côté.
2. **Peins les tournants du muscle.**
   - Un large reflet chaud sur le biceps et une ombre effilée sur son dessous. Casse l'accent le plus sombre avant
     qu'il fasse le tour du muscle.
   - Garde la même direction de lumière sur les clavicules et les pectoraux, avec des accents plus fins au sternum.
   - Chaque segment d'abdo a un reflet plus petit et un bord inférieur chaud. Adoucis la dernière paire près de la peau
     de bête.
   - Balaie les ombres des obliques en diagonale vers l'intérieur pour que les abdos se raccordent aux flancs.
3. **Vérifie toute la figure sous une seule lumière.**
   - De dos, suis les reflets du haut du dos de la colonne vers les épaules, et les ombres des dorsaux vers la taille.
   - Supprime les bandes de contour en double là où la peinture décrit déjà le même tournant.
   - Sur la poitrine, inspecte toute cicatrice croisée en pleine résolution. Donne à un trait un léger décalage en
     profondeur si les surfaces scintillent.
   - Empaquette les textures de peau, rouvre le fichier Blender et vérifie que la peinture suit le torse et les bras
     quand les contrôles R6 bougent.

| Face : la lumière des clavicules aux abdos | Dos : de la colonne aux épaules |
|---|---|
| ![](fiche/11-broly-torso-front-light.jpg) | ![](fiche/11-broly-back-light.jpg) |

### Ajuste la visière dans la coque (Zero, casque)

| Zero : costume et proportions approuvés | Casque : visière, revers violets, cravate |
|---|---|
| ![](fiche/12-zero-costume.jpg) | ![](fiche/12-zero-helmet-visor.jpg) |

Le Zero préféré a :
- un manteau peint ;
- une cape fendue ;
- un casque abaissé ;
- des revers violets bordés d'or.

Son rendu de face est la base des futures retouches du masque (l'agrandissement de 10 % du casque était une
expérience plus tardive).

**Ce qui n'allait pas :**
- Le masque ne correspondait toujours pas à la référence : la visière semblait montée devant le crâne.
- Une tentative de reconstruction joue + menton montrait la cravate blanche à travers la mâchoire en 3/4.
- La forme des pics, la finition du verre et la hauteur du casque ont changé d'un build à l'autre, si bien qu'on ne
  savait plus quel changement aidait.

**Règle :** travaille sur une copie du build préféré.
- **Un seul changement de casque à la fois**, posé à côté du rendu sauvegardé, au même angle et à l'échelle de la
  figure entière.
- Garde un changement s'il améliore la ressemblance et colle toujours au look que l'utilisateur aimait.

1. **Établis la silhouette.**
   - Mets le rendu du modèle préféré à côté du dessin, au même angle.
   - Aligne la pointe du crâne et le menton pour comparer les formes de casque.
   - Marque :
     - le pic central ;
     - les pointes des pics extérieurs ;
     - le haut et le bas de la visière ;
     - la pointe du menton.
   - Compare la largeur de la visière à celle de la coque, puis les figures entières à hauteur égale pour juger la
     taille du casque sur le R6.
   - Pour Zero, le coin bordeaux visible entre chaque tempe et chaque pointe de col est une bonne mesure de
     l'ajustement.
2. **Ajuste la visière dans la mâchoire.**
   - Travaille sur le mesh du costume par-dessus la tête R6 d'origine.
   - Façonne ensemble l'orbite, les plans des joues et le menton en matériau uni.
   - Tourne de face → 3/4 → profil, avec le col et la cravate visibles.
   - Suis le bord proche dans la joue jusqu'au menton.
   - Si du tissu blanc se voit à travers la mâchoire, ou si le verre semble flotter devant la joue, corrige la
     profondeur et la jonction avant d'ajouter le galon.
   - Vérifie la miniature en pied autant que le gros plan.
3. **Peins le verre une fois que la forme se lit.**
   - Dans la référence de Zero :
     - le bas du verre reste sombre ;
     - un seul reflet violet discret décrit la courbe ;
     - l'éclat vertical étroit s'estompe vers le milieu.
   - Coupe le reflet et le galon doré : l'orbite, la crête centrale et le menton pointu doivent rester reconnaissables.
   - Garde le casque préféré comme version Blender séparée.
   - Si l'utilisateur demande un changement d'échelle, mets l'ensemble à l'échelle autour d'une ancre explicite (le
     menton à la cravate).
   - Juge les proportions et la ressemblance séparément.

---

## 06 Révision et livraison (p. 13)

### Relis chaque changement sur un rendu

**Garde une copie de la version que l'utilisateur a aimée.**
- À chaque révision, change le trait nommé et compare-le avec la même caméra, la même échelle et la même lumière.
- Une demande « enlève les orteils » garde les chaussures et les plis de pantalon approuvés.
- Une demande « affûte la frange » est une retouche de cheveux.
- Si un nouveau traitement perd la ressemblance, repars de la version préférée.

**Au moins trois vraies passes de révision avant de présenter un personnage.**
1. Pars d'un rendu de base.
2. Après chaque passe :
   - rends le changement ;
   - compare-le à la référence et à la passe précédente ;
   - choisis un défaut visible précis pour diriger la retouche suivante.
3. Ordre typique des passes :
   - silhouette et ajustement ;
   - construction et recouvrement des couches ;
   - ombrage et nettoyage en gros plan.

Trois vues d'un même build = **une seule** relecture.

| Taille du jeu : lire la silhouette | Portrait : vérifier la ressemblance | Détail : tissu et accessoires |
|---|---|---|
| ![](fiche/02-megumin-silhouette.jpg) | ![](fiche/08-rudeus-face-under-locks.jpg) | ![](fiche/04-regalia-collar-clasp.jpg) |

**Relecture finale** : mets le rendu debout à côté d'un modèle de référence, à hauteur de figure égale.
- **En miniature** : la tête, le costume et l'accessoire signature se lisent-ils ensemble aussi clairement que chez
  Megumin ?
- **En portrait** : compare le visage à sa référence sous les cheveux ajustés, comme dans l'étude Rudeus.
- **En détail** : inspecte la jonction de vêtement la plus visible par rapport à la finition de Regalia.
- Si une comparaison échoue, révise ce trait et refais la même vue.

**Place chaque ombre là où la matière plie ou là où une couche en recouvre une autre.**
- Sur un tissu pâle : un large plan de lumière, une ombre effilée et un bord retourné net.
- Sur Regalia, des tirets gris venaient de pixels sombres de la source étirés sur ce bord. Repeindre la lèvre ivoire
  et reconstruire l'ombre en V sous la cravate a corrigé le vrai défaut.
- Même diagnostic pour une couture floue : inspecte le bord de texture, l'étirement des UV et les surfaces qui se
  chevauchent **avant** de toucher à la lumière.

**Avant livraison**, inspecte :
- la vue de face debout à la taille du jeu ;
- les deux vues de 3/4 ;
- le profil ;
- le dos.

Puis :
- Recadre la jonction la plus difficile et compare-la directement à la référence.
- **Tourne temporairement chaque membre R6** pour attraper les revers qui flottent, les traversées, ou un vêtement qui
  suit le mauvais os. Puis remets la pose neutre.
- Rouvre le fichier Blender sauvegardé et vérifie les textures empaquetées et le rig.
- Pour donner un nombre de triangles, compte les meshes évalués et dis ce que le compte inclut.

---

## Résumé opérationnel (à appliquer à chaque personnage anime R6)

- [ ] Trio Megumin / Rudeus / Regalia ouvert à côté de la référence ; rendu du R6 nu fait.
- [ ] Passe 1 : aplats, silhouette distinctive.
- [ ] Passe 2 : 3/4, épaisseur des bords (frange, cols, ourlets), tissu calme autour.
- [ ] Passe 3 : ombres cel effilées, accents nets là où l'œil doit tomber.
- [ ] Vêtements :
  - [ ] surfaces ajustées d'abord ;
  - [ ] bords modélisés seulement là où ils font ombre ou contour ;
  - [ ] bascule argile pour vérifier ;
  - [ ] pas de manteau en « deux épaules rembourrées ».
- [ ] Cheveux :
  - [ ] planche face / profil / dos si la coupe est distinctive ;
  - [ ] calotte, racines enterrées, pointes variées ;
  - [ ] quart de tour ;
  - [ ] diagnostic magenta.
- [ ] Visage :
  - [ ] décal sans cheveux, sur fond transparent ;
  - [ ] jamais de 2e patch de peau ;
  - [ ] regard vérifié de face, de 3/4 et en pied.
- [ ] Un seul changement à la fois sur une copie de la version préférée ; même caméra, même lumière.
- [ ] 3 passes de révision minimum.
- [ ] Livraison :
  - [ ] face, 3/4 ×2, profil, dos ;
  - [ ] membres tournés pour le test ;
  - [ ] fichier rouvert ;
  - [ ] triangles comptés sur les meshes évalués.
