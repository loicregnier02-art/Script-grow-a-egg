# Timing et espacement

## 1. Bases

- **24 i/s.** Une seconde = 24 images. En anime TV, la plupart des dessins sont **en 2**
  (12 dessins/s) ; les actions rapides passent **en 1** ; les plans calmes **en 3** (8/s).
- **Timing** = combien d'images dure une action. **Espacement** = ou sont places les
  dessins entre deux cles. C'est l'espacement qui donne l'impression de vitesse,
  d'acceleration, de poids.
- **Densite saine** pour un plan d'action : 6–12 dessins/s en moyenne (impact compris).
  `qc.py timing` l'affiche.

## 2. Courbes d'espacement (`ease` dans shot.json)

| ease | Effet | Quand |
|---|---|---|
| `linear` | vitesse constante | mecanique, rare |
| `in` | depart lent, fin rapide | elan vers un impact, chute |
| `out` | depart rapide, arrivee douce | recuperation, retombee, regard qui se pose |
| `inout` | lent - rapide - lent | deplacement pose a pose standard |
| `in3` / `out3` | version marquee | coup tres violent / amorti tres long |
| `spacing: [..]` | positions explicites 0..1 | quand on veut une charte precise (ex. `[0.05, 0.2, 0.5, 0.85]`) |

La charte dessinee sur le genga correspond a ces fractions : barres serrees pres d'une
cle = ralenti sur cette cle (on dit « slow-in / slow-out »).

## 3. Outils de mouvement

- **Anticipation** : pose opposee a l'action, 4–12 images, amplitude ≥ 1.3x l'action.
- **Breakdown** (`via`) : pose dessinee a mi-parcours qui definit l'arc et le
  transfert de poids. Indispensable des que le trajet n'est pas une ligne droite
  (bras qui frappe, tete qui tourne, corps qui se releve).
- **Overlap / follow-through** (`drag`) : les parties souples et les extremites
  arrivent 1–2 dessins apres le corps (tete, mains libres, cheveux, pans de veste).
- **Smear** : 1 image en 1, membre etire 1.3–1.6x (`stretch`) + traits de vitesse.
  La position du smear doit etre SUR l'arc entre les dessins voisins (verifier avec
  `review.py arcs` : un aller-retour du point = pop).
- **Impact** : dessin de contact tenu 3–6 images ; 1–2 images d'impact ; tremblement
  8–14 images decroissant en 2 ; effets (fissures/poussiere) qui continuent pendant que
  le personnage est tenu → l'image reste vivante.
- **Tenue** (`hold`) : 6–12 images sur une pose forte. Au-dela de 24 images, ajouter
  une respiration ou un effet.
- **Appuis** : un pied/genou/main en contact ne glisse pas → `contacts` avec `pin: true`
  (la racine est compensee) puis controle `qc.py contacts`.

## 4. Tables par action (24 i/s)

| Action | Decoupage typique |
|---|---|
| Coup de poing au sol | anticipation tenue 8–12 / 1–2 intervalles en 2 (ease in) / smear 1 / contact 4 (2 d'impact) / recul 4 en 2 (out) / tenue 8 |
| Saut sur place | compression 4–6 / impulsion 2 en 1 / montee 6–8 en 2 (out) / sommet tenu 2–4 / descente 6 en 2 (in) / reception 2 en 1 / compression 4 / retour 6 |
| Course (cycle) | 8 images par pas en 1 (rapide) ou 12 en 2 (normal) : contact, passage bas, passage, poussee ; bras opposes aux jambes ; tete stable, cheveux en retard 1 dessin |
| Marche (cycle) | 12–16 images par pas en 2 : contact, descente, passage, montee |
| Tete qui tourne | 6–10 images en 2, breakdown avec la tete legerement plus basse (arc), clignement au milieu |
| Effondrement | 8–12 en 2 (inout), tete et bras en drag 1–2, puis tenue 12+ |
| Aura qui s'allume | effet en 2 ; flare x2–2.5 sur 8–10 images a l'impact |

## 5. Lecture des controles

- `review.py arcs` : points = dessins ; cercles = cles. Points regulierement espaces =
  vitesse constante ; resserres pres d'une cle = ralenti. La ligne doit former un arc
  continu, sans zigzag ni retour en arriere (sauf rebond voulu).
- `review.py onion` : rouge = dessins precedents, vert = suivants. Les volumes doivent
  garder la meme taille ; un membre qui « gonfle » ou « saute » = a corriger.
- `qc.py pops` : un saut > 3x la mediane est un defaut, sauf smear/impact voulus.
