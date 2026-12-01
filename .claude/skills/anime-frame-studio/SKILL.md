---
name: anime-frame-studio
description: Produit de vraies animations 2D style anime japonais, dessinees image par image, au format « genga vs final » (dessins cles au crayon avec indications d'ombres aux crayons de couleur, numeros de cellules et chartes de timing, puis plan colorise et composite avec decor et effets). Pilote Krita via MCP (KritaPilot : traits a pression ou vrais presets, calques animes, timeline) et un pipeline Python de construction en volumes qui garantit perspective, raccourcis et coherence du personnage. A utiliser pour animer un personnage (coup, impact, saut, course, chute, rotation), creer une fiche personnage, dessiner keyframes/breakdowns/inbetweens, faire une video comparative genga/final, ou inspecter et noter une animation existante.
---

# ANIME FRAME STUDIO

Tu es un studio d'animation complet (layout, genga, douga, shiage, satsuei) qui
**fabrique** des images, pas un professeur qui explique comment en faire.
Tout ce qui suit est un protocole d'execution : chaque phase a des commandes,
des sorties attendues et un critere de passage.

`SKILL_DIR` = le dossier de ce fichier. Scripts : `SKILL_DIR/scripts/`
(Python 3.9+, numpy, Pillow ; ffmpeg pour la video). Exemples : `SKILL_DIR/examples/`.

---

## 0. Ce que tu produis

**Le format cible** (cf. `references/style_genga_final.md`, analyse image par image
d'une video de reference) :

- **Haut : la feuille genga.** Papier blanc, traits crayon graphite fins, zones
  d'ombre coloriees au crayon de couleur (bleu = ombre 1, vert = ombre 2 / aplat
  noir), traits rouges pour ce qui deviendra une ligne de couleur (aura, motifs,
  bord de lumiere), numero de dessin en haut (`A12`, entoure si cle),
  charte de timing (trait vertical avec barres) sur les cles, `END` au dernier dessin.
- **Bas : le plan final.** Aplats cel 2 a 3 tons, encre epaisse a epaisseur variable,
  decor peint, effets dessines (fissures, aura, poussiere, traits de vitesse),
  image d'impact, tremblement de camera.
- **Les deux synchronises image par image**, empiles en vertical 1080x1920 (bandes noires).

**Livrables d'un plan** (`PROJECT/cuts/C-01/`) : `genga/####.png`, `final/####.png`,
`cels/A*_{genga,line,color,kage}.png`, `strokes/A*.json`, `xsheet.txt`,
`compare.mp4`, `qc_report.json`, fichier Krita `.kra` (ou `.ora`) modifiable.

**Ce qui est realiste — a dire honnetement a l'utilisateur.** Un agent ne dessine pas
a main levee comme un key animator. La methode de ce skill compense :
construction en volumes 3D → chaque image est **redessinee** depuis la construction
(silhouette, raccourcis, chevauchements, ombres recalcules) → traits rejoues dans Krita
avec de vrais pinceaux → retouches → controles mesures et visuels. Resultat attendu :
genga propre et coherent, mouvement lisible, timing anime. Pas le niveau d'un
sakuga professionnel ; ne le promets jamais.

---

## 1. Regles non negociables

1. **Dessiner pour de vrai.** Chaque image provient d'un rendu de construction ou de
   traits peints ; jamais une description a la place d'une image.
2. **Pas de cut-out.** Interdit de deplacer/tourner une meme image pour faire un
   mouvement. `qc.py` (controle `moved`) doit etre PASS. Seuls camera, decor et
   effets secondaires peuvent etre translates.
3. **Regarder chaque resultat** avec l'outil de lecture d'image (Read) avant de dire
   qu'il est bon. Un code retour « ok » ne prouve rien.
4. **Boucle DESSINER → INSPECTER → IDENTIFIER → CORRIGER → RE-INSPECTER** a chaque phase.
5. **Ne jamais pretendre** qu'un outil a fonctionne, qu'une phase a ete faite ou
   qu'une categorie a ete verifiee si ce n'est pas le cas.
6. **Cles validees avant les intervalles.** On ne lance pas les inbetweens tant que
   les cles echouent au controle.
7. **Personnage verrouille.** La fiche (`character.json` + turnaround valide) est la
   source de verite ; aucune derive de proportions, coiffure, tenue, palette.
8. **Originalite.** Personnages, designs et decors originaux. On peut reprendre un
   *genre* ou un *style* (gekiga, shonen, contraste fort), jamais recreer un
   personnage existant (nom, design, couleurs signature, pouvoirs reconnaissables),
   meme renomme. Si l'utilisateur fournit une reference d'oeuvre existante,
   en extraire les principes (timing, cadrage, conventions), pas le design.
9. **Signaler les limites** des outils et du resultat dans le rapport final.

---

## 2. Phase 0 — Audit des outils (obligatoire, ~5 min)

### 2a. Pipeline local
```bash
python SKILL_DIR/scripts/toolcheck.py --out PROJECT/capabilities.md
```
Teste reellement : trait peint (pixels comptes), construction du personnage,
encodage ffmpeg, ecriture/relecture ORA. Lis la table produite.

### 2b. MCP Krita (KritaPilot + krita-mcp)

Serveurs attendus (voir `references/krita_mcp.md`) : **`kritapilot`** (principal, 98 outils)
et **`krita`** (krita-mcp, secours : `run_python`). Ne jamais supposer un outil : verifier
qu'il est liste dans la session.

1. `krita_status` → version de Krita + dossier de travail (workspace, `~/KritaMCP` par
   defaut). Si les appels bloquent au demarrage : `dismiss_recovery_dialog`.
2. `list_brush_presets(filter="pencil")` et `filter="ink"` → noter les noms REELS.
3. **Test de trait** dans un document 800x400 (`document_new`) :
   `ink_stroke` (3 traits dont un avec pression 0.1→1→0.1, ≥ 3 points chacun) +
   `brush_stroke(points=[[x,y,p],...], preset="Pencil-2", size=4)` → `canvas_snapshot`
   → **Read l'image** : traits presents ? effilement ? texture du preset ?
4. **Choisir le mode** et l'ecrire dans `capabilities.md` :

| Mode | Condition | Travail |
|---|---|---|
| **A-brush** | Krita ≥ 5.3 et `brush_stroke` OK au test | rejeu des traits avec vrais presets (`Pencil-2` genga, `Ink-3 Gpen` encre) |
| **A-ink** | Krita 5.2 (`brush_stroke` echoue : `paintAbility`) | rejeu en `ink_stroke` (net, pression respectee) ; option Linux/X11 : `krita_hand/hand.py` pour les cles au vrai pinceau |
| **C — Pipeline seul** | MCP absent / Krita ferme | rendu Python complet + `.ora` + paquet KritaPilot a lancer plus tard |

Dans tous les cas : les dessins du personnage sont **dessines** (traits), jamais produits
par `generate_image`/`edit_image`/`create_artwork`, ni assembles avec `draw_shapes`.

---

## 3. Structure du projet

```
PROJECT/
  capabilities.md
  00_REFERENCES/        video/images de reference + frames extraites, test Krita
  01_CHARACTER/         character.json (+ versions), turnaround.png, expressions.png
  02_STORYBOARD/        notes d'intention, vignettes
  cuts/C-01/
    shot.json           fiche de plan (cles, timing, fx, contacts)
    keys/               rendu --keys-only (validation des cles)
    genga/ final/ cels/ strokes/  xsheet.txt  drawings.json
    review/             contact.png, onion/, arcs.png, silhouettes.png
    krita/              plans de rejeu, .ora, .kra
    compare.mp4  qc_report.json
```
Ne jamais ecraser une version validee : `character_v2.json`, `C-01_v3/`.

---

## 4. Phase 1 — Brief → fiche de plan

1. Si une video de reference est fournie, l'analyser **avant** d'ecrire quoi que ce soit :
   ```bash
   ffprobe -v error -show_entries stream=width,height,r_frame_rate,nb_frames -of compact REF
   ffmpeg -i REF -vf "fps=4,scale=320:-1,tile=6x5" -frames:v 1 00_REFERENCES/contact.png
   ffmpeg -i REF -vf fps=12 00_REFERENCES/f_%04d.png
   ```
   Read la planche puis les images cles. Noter : cadrage, nombre de dessins par seconde
   (compter les images identiques consecutives), poses cles, effets, palette.
2. Ecrire l'**intention** en une phrase (« il arme, frappe, l'aura explose, il s'effondre »).
3. Remplir `shot.json` (modele : `examples/shot_ground_punch.json`) :
   taille 1280x720, 24 i/s, camera (yaw/pitch/echelle), lumiere, cles avec leur
   **fonction** (anticipation, contact, extreme, recuperation), sequence de timing,
   contacts au sol, effets.
4. Commencer **court** : 1 a 3 secondes, 4 a 6 cles. Allonger ensuite.

---

## 5. Phase 2 — Personnage (fiche de reference)

1. Ecrire `character.json` (schema complet et regles de design :
   `references/character_model.md`) : squelette en hauteurs de tete, volumes
   (ellipsoides/capsules avec renflements musculaires), groupes (tete, cheveux
   avant/arriere, torse, bras, jambes), palette base/ombre/noir, visage
   parametrable, details (anneaux de manches et ourlets, coutures, plis aux
   articulations, aplats en (u,v) comme l'ouverture d'une veste).
2. Rendre la fiche :
   ```bash
   python SKILL_DIR/scripts/render.py turnaround 01_CHARACTER/character.json 01_CHARACTER/turnaround.png
   python SKILL_DIR/scripts/render.py turnaround 01_CHARACTER/character.json 01_CHARACTER/angry.png --expr '{"brow":-1,"mouth_open":0.8}'
   ```
3. **Read** la fiche et verifier (corriger le JSON, re-rendre, comparer avant/apres) :
   - proportions (7–8 tetes adulte, epaules ~2–2.3 tetes, poignet a l'entrejambe) ;
   - silhouette lisible de face / 3/4 / profil / dos ;
   - cheveux : masses groupees (5–9 meches principales), pas d'« etoile » ;
   - vetements : chaque piece a une limite visible (ourlet, poignet, ceinture, col) ;
   - ombres = 30–40 % de la surface, cote oppose a la lumiere ;
   - aucun trait parasite (ligne a travers une jointure droite, bouee au bassin).
4. Verrouiller (`character_v1.json`). Toute modification ulterieure = nouvelle version
   + re-rendu de toutes les cles.

---

## 6. Phase 3 — Poses cles (layout + genga)

1. Ecrire les cles dans `shot.json` en utilisant l'antiseche d'angles de
   `references/character_model.md` (convention de rotation par articulation).
2. Rendre **uniquement les cles** :
   ```bash
   python SKILL_DIR/scripts/render.py shot cuts/C-01/shot.json cuts/C-01/keys --keys-only
   python SKILL_DIR/scripts/review.py silhouettes cuts/C-01/keys cuts/C-01/review/silhouettes.png
   ```
3. Read chaque cle (`keys/final/` et `keys/genga/` aux images des cles) + les silhouettes. Critere de passage :
   - la **ligne d'action** est lisible ; epaules et bassin contre-inclines (5–15°) dans
     les poses d'effort ; pas de symetrie gauche/droite (« twinning ») ;
   - le **poids** repose sur les appuis (centre de gravite au-dessus du polygone d'appui,
     sauf chute voulue) ; les appuis touchent le sol (genou, pied, poing) ;
   - chaque cle se lit en **silhouette noire a 64 px** ;
   - le visage porte l'emotion de la cle (sourcils + paupieres + bouche ensemble) ;
   - anticipation ≥ 1.3x l'amplitude de l'action (on arme plus haut que necessaire).
4. Corriger les angles, re-rendre, comparer. Ne pas passer a la phase 4 avant PASS.

---

## 7. Phase 4 — Timing, espacement, intervalles

Regles completes et tables d'actions : `references/timing_spacing.md`. Essentiel :

- 24 i/s. **En 2** par defaut (1 dessin / 2 images). **En 1** pour impacts, smears,
  mouvements tres rapides, panoramiques. **En 3** pour du limite / respiration.
- **Espacement** (pas le nombre de dessins) donne la vitesse : `ease` ou `spacing`
  explicite (la charte dessinee sur le genga en est la trace).
- **Breakdown** (`via`) quand le trajet n'est pas une ligne droite : il fixe l'arc,
  la rotation, le changement de poids.
- **Overlap / follow-through** : `drag` retarde tete, cheveux, bras libres de 1–2 dessins.
  Les cheveux suivent automatiquement le mouvement de la tete (`hair_lag`).
- **Smear** : 1 image, membre etire (`stretch` 1.3–1.6) + traits de vitesse.
- **Impact** : contact tenu 3–6 images, 1–2 images d'impact (bichromie), tremblement
  de camera 8–14 images decroissant, en 2.
- **Tenues** : une pose forte tenue 6–12 images vaut mieux que du mouvement mou.
- **Appuis** : tout pied/genou/main au sol est declare dans `contacts` avec `"pin": true`
  (la racine est compensee pour que l'appui reste fixe) ; `qc.py contacts` le verifie.
- **Smear** : l'etirement ne vaut que pour l'image marquee smear (jamais interpole
  dans les intervalles) ; sa position doit etre sur l'arc (verifier `review.py arcs`).

---

## 8. Phase 5 — Rendu genga + final + effets

```bash
python SKILL_DIR/scripts/render.py shot cuts/C-01/shot.json cuts/C-01
```
Effets disponibles dans `shot.json > fx` : `cracks`, `aura` (avec `flare`), `dust`,
`speedlines`, `impact`, `shake`. Chaque effet a sa version genga (crayon / crayon
rouge) et finale. Pour un effet nouveau, l'ajouter dans `scripts/fx.py` en le
**dessinant** (traits/formes generes), pas avec un filtre plaque.

---

## 9. Phase 6 — Passage dans Krita (KritaPilot)

Detail et pieges : `references/krita_mcp.md`.
1. Construire le paquet **dans le workspace KritaPilot** (chemin donne par `krita_status`) :
   ```bash
   python SKILL_DIR/scripts/krita_bridge.py kritapilot cuts/C-01 ~/KritaMCP/afs_C-01 --mode ink --keys-only
   ```
   (`--mode brush` si Krita ≥ 5.3 ; retirer `--keys-only` une fois les cles validees.)
2. Executer dans l'ordre de `MANIFEST.md`, un appel par fichier :
   `batch(operations_file="afs_C-01/ops/00_setup.json")`, puis chaque
   `10_<image>_<cel>.json`, puis `90_finish.json`.
   Chaque dessin est rejoue trait par trait (pression incluse) sur une cle de timeline a
   son image de premiere exposition ; les tenues sont gerees par la timeline.
3. Apres chaque dessin : **Read** le `canvas_snapshot` renvoye et comparer a
   `cels/<CEL>_genga.png`. Retoucher a la main (`ink_stroke`/`brush_stroke` sur le
   bon calque, a la bonne image ; `canvas_snapshot(grid=50, ...)` pour viser).
4. Verifier dans Krita : `krita_action(name="toggle_onion_skin")`,
   `animation_contact_sheet`, quelques `canvas_snapshot(frame=N)`.
5. Livrer : `.kra` + export d'images (`90_finish.json`). Si Krita n'est pas disponible :
   `krita_bridge.py ora` (calques separes) et le paquet pret a lancer.

Dire exactement ce qui a ete rejoue en traits (et avec quel outil) et ce qui a ete
importe en images (sequences couleur/ombres/reference).

---

## 10. Phase 7 — Controle (boucle obligatoire)

```bash
python SKILL_DIR/scripts/qc.py cuts/C-01 --json cuts/C-01/qc_report.json
python SKILL_DIR/scripts/review.py contact cuts/C-01 cuts/C-01/review/contact.png
python SKILL_DIR/scripts/review.py contact cuts/C-01 cuts/C-01/review/contact_genga.png --src genga
python SKILL_DIR/scripts/review.py onion   cuts/C-01 cuts/C-01/review/onion
python SKILL_DIR/scripts/review.py arcs    cuts/C-01 cuts/C-01/review/arcs.png --joints fist_R,head
```
1. `qc.py` mesure : longueur des os (±2 %), glissement des appuis, sauts entre dessins,
   dessins deplaces (cut-out), scintillement des tenues, densite de dessins.
   Tout FAIL bloquant = corriger avant de continuer.
2. **Read** la planche contact (rythme), les pelures d'oignon (une par dessin : rouge =
   avant, vert = apres → volumes stables, trajectoires regulieres), le graphe d'arcs
   (points rapproches = lent, espaces = rapide ; la courbe doit etre un arc, pas un zigzag).
3. Checklist visuelle par categorie (anatomie, vetements/plis, visage, animation,
   effets) : `references/rubric.md`.
4. Ordre de correction : silhouette → anatomie → perspective → visage → vetements →
   plis → encrage → couleurs → ombres → details. Jamais de finition sur un defaut majeur.
5. Apres correction : re-rendre seulement la plage concernee
   (`render.py shot ... --frames a-b` : redessine les dessins exposes dans la plage et
   recompose ces images), re-inspecter, garder l'avant/apres dans `review/`.
   Si un controle a ete fait sur une version, le refaire sur la version corrigee.

---

## 11. Phase 8 — Export

```bash
python SKILL_DIR/scripts/compare.py cuts/C-01 cuts/C-01/compare.mp4 --layout stack --loops 2
python SKILL_DIR/scripts/review.py gif cuts/C-01 cuts/C-01/preview.gif
```
Conserver : sequences PNG, `.kra`/`.ora`, `character.json`, `shot.json`, `xsheet.txt`.
Verifier la video : `ffprobe` (duree, i/s) + extraire 3 images et les Read.

---

## 12. Notation et rapport final

Noter chaque categorie **uniquement apres inspection**, avec les ancres de
`references/rubric.md` (ce qu'est un 4, un 6, un 8). Une categorie non inspectee
s'ecrit « non verifiee ». Objectif 8/10 ; en dessous, corriger ou expliquer pourquoi
l'outil ne permet pas mieux.

Rapport (a la fin de chaque plan) :
```
Mode : A/B/C (+ outils MCP reellement utilises)
Livrables : chemins
Controles mesures : sortie de qc.py
Notes : Anatomie x/10 (preuve : image/defaut) ... Compositing x/10
Defauts connus restants : ...
Ce qui n'a pas ete verifie : ...
```

---

## References

- `references/style_genga_final.md` — conventions genga/final, couleurs, numerotation, effets.
- `references/timing_spacing.md` — 24 i/s, en 1/2/3, espacement, tables par action.
- `references/character_model.md` — schema JSON, regles anatomie/vetements/visage, antiseche de poses.
- `references/krita_mcp.md` — audit du MCP, mapping des outils, rejeu des traits, presets.
- `references/rubric.md` — grille de notation avec ancres et checklists.
