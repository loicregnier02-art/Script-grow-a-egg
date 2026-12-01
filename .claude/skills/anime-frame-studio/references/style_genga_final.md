# Style cible : « genga vs final »

Analyse d'une video de reference (576x756, 30 i/s, 12.3 s, empilement vertical) et
conventions de production japonaises correspondantes. A relire avant chaque plan.

## 1. Mise en page de la video

- Deux panneaux 16:9 empiles : **haut = genga** (feuille blanche), **bas = final**,
  bandes noires au-dessus/au-dessous. Synchronisation image par image.
- Le genga montre l'etat « papier » du dessin correspondant a l'image finale : quand
  le final tient un dessin, le genga tient le meme dessin.
- Plans courts (1–4 s) enchaines : gros plan visage → plan moyen action → impact →
  retombee. Chaque plan a son propre numero de cut.
- Livrable par defaut : 1080x1920, 24 i/s (la reference est encodee a 30 i/s, mais les
  dessins changent a une cadence de 24 i/s en 2 ou en 3).

## 2. La feuille genga (haut)

| Element | Rendu | Role |
|---|---|---|
| Trait graphite | gris-bleute, fin (1–1.5 px a 720p), leger grain, epaisseur qui varie peu | dessin du personnage |
| Ombre 1 (kage) | **bleu clair** colorie au crayon (hachure lache) | zone qui sera peinte en ton d'ombre |
| Ombre 2 / aplat noir | **vert** colorie | ombre profonde ; en style gekiga devient noir/hachure |
| Trait rouge | crayon rouge | ligne qui sera de couleur et non noire (motifs, bord d'aura, limite de lumiere) — *iro-trace* |
| Contact au sol | petite tache verte/bleue sous l'appui | ombre portee de contact |
| Numero de dessin | `A12`, `G21`, `K1` en haut a droite ; **cercle** autour = cle | identification sur la feuille d'exposition |
| Charte de timing | trait vertical/horizontal avec barres (positions des intervalles) | indique au douga-man ou placer les dessins intermediaires (espacement) |
| Notes | « 中割 » (intervalle), « END », fleches de mouvement | consignes |
| Effets | sur feuille separee ou meme feuille, souvent en couleur (jaune pour un flash) | dessin d'effet |

Regles :
- Les traits de construction ne restent pas sur le genga propre ; seuls les traits utiles.
- Les zones d'ombre sont **des formes dessinees** (limite nette), pas un degrade.
- Un genga peut etre partiel (seule la partie qui bouge) : le reste est tenu.

## 3. Le plan final (bas)

- **Encre** : noir brun (#1D1418), epaisse (2–3 px a 720p), plus epaisse cote ombre et
  sur les contours exterieurs, plus fine sur les details internes.
- **Cel** : base + ombre 1 nette + ombre 2 sombre (rouge-brun sur la peau, presque noir
  ailleurs). Style gekiga : grandes masses noires + hachures dans les ombres du visage.
- **Reflets** : petites formes claires sur cheveux/cuir, cote lumiere.
- **Decor** : peint, desature, texture rocheuse (contraste plus faible que le personnage
  pour que la silhouette ressorte).
- **Effets dessines** : aura (halo colore anime en 2, contour + glow), fissures du sol qui
  s'ouvrent en quelques images, poussiere qui retombe, traits de vitesse.
- **Impact** : 1–2 images bichromes (fond sombre a rayons, personnage clair), puis
  tremblement de camera decroissant.

## 4. Correspondance avec les scripts

| Convention | Implementation |
|---|---|
| Trait graphite + grain | `compose.genga_layer` (pencil + grain papier) |
| Bleu / vert | `kage_shade` / `kage_dark` (seuils `shade_th`, `dark_th` sur n·l) |
| Trait rouge | details `"red": true` + aura genga (`fx.aura(genga=True)`) |
| Numero + cercle | `ink.cel_number(..., key=True)` |
| Charte | `ink.timing_chart` (fractions issues de `xsheet.expand`) |
| END | ajoute sur le dernier dessin |
| Final cel 3 tons | `rig.render_character` : base / shade / dark par materiau |
| Impact, shake, cracks, dust, aura | `fx.py` + bloc `fx` du `shot.json` |
| Video empilee | `compare.py --layout stack` |

## 5. Pieges observes

- Ombres a epaisseur constante le long du contour = ombre portee ratee : les ombres
  doivent suivre le volume (normales 3D), etre plus larges sur les grandes masses.
- Meches en etoile reguliere = rendu enfantin : masses groupees, asymetriques, qui
  suivent une direction de coiffage.
- Image d'impact faite en posterisant le decor = taches illisibles : utiliser la
  silhouette du personnage sur un fond graphique simple.
- Effets visibles a travers le personnage sur le genga : un dessin sur papier est
  opaque (remplir la silhouette de papier).
