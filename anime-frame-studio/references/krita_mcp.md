# Krita via MCP

Les MCP Krita existants n'exposent pas tous les memes outils ni les memes noms. **Ne
jamais supposer un nom d'outil** : lister ceux de la session, puis remplir cette table.

## 1. Table d'audit (a recopier dans PROJECT/capabilities.md)

| Capacite | Outil MCP trouve | Teste ? | Resultat |
|---|---|---|---|
| Creer / ouvrir un document | | | |
| Lister les presets de pinceau | | | |
| Choisir un preset | | | |
| Taille / opacite / couleur du pinceau | | | |
| **Trait libre (liste de points)** | | | |
| Pression par point | | | |
| Creer / nommer / selectionner un calque | | | |
| Remplissage (pot de peinture / selection) | | | |
| Importer une image comme calque | | | |
| **Lire le canevas (capture / export → image)** | | | |
| Timeline : creer une image cle / aller a l'image N | | | |
| Pelure d'oignon | | | |
| Executer du Python dans Krita | | | |
| Exporter PNG / sequence / enregistrer .kra | | | |

Un outil n'est « disponible » qu'apres un **test reel** dont le resultat a ete regarde
(Read de l'image exportee). Un message « success » ne suffit pas.

## 2. Test de trait (protocole)

1. Document 800x400, fond blanc, calque `test`.
2. Lister les presets ; en choisir un de type crayon et un de type encre **dans la
   liste renvoyee** (noms Krita 5 courants : `b) Pencil-2`, `c) Pen Ink Inking-2`,
   `b) Basic-5 Size` — a confirmer).
3. Six traits : horizontale, verticale, courbe en C, courbe en S, trait fin, trait
   epais ; si la pression existe : un trait avec pression 0.1 → 1 → 0.1.
4. Exporter/capturer → Read. Verifier : traits presents, lisses, epaisseurs differentes,
   effilement visible si pression.
5. Noter les defauts (ex. coordonnees decalees, pression ignoree, lissage absent).

## 3. Rejouer un dessin (mode A)

```bash
python scripts/krita_bridge.py plan cuts/C-01/strokes/A4.json cuts/C-01/krita/A4_plan.json --max-points 48
```
Le plan contient, par calque (`A4_pencil`, `A4_red`, `A4_ink`) : couleur, presets
conseilles, et une liste de traits `{points: [[x,y]...], pressure: [...], max_width_px}`
en pixels du canevas (meme taille que le plan : 1280x720 par defaut).

Boucle :
1. Document a la taille du plan (ou ouvrir le `.kra` du plan). Image de timeline = image
   de premiere exposition du dessin (voir `xsheet.txt`).
2. Creer le calque, choisir le preset, regler la couleur.
3. Pour chaque trait : taille du pinceau = `max_width_px` (crayon : ×1, encre : ×1),
   envoyer les points ; si l'outil accepte la pression, envoyer `pressure`, sinon
   decouper le trait en 2–3 segments de tailles decroissantes vers les extremites.
4. Si l'outil limite le nombre de points par appel, decouper en morceaux qui se
   chevauchent d'un point. Regrouper plusieurs traits par appel si l'outil le permet.
5. Formes pleines (`fills` : iris, bouche, sourcils) : selection polygonale + remplissage,
   ou importer `cels/A4_line.png`.
6. Couleur/ombres : importer `cels/A4_color.png` et `cels/A4_kage.png` comme calques
   sous les traits (ou remplissage par zone si l'import n'existe pas).
7. Capturer → Read → comparer a `cels/A4_genga.png` et `cels/A4_line.png`. Corriger.
8. Retouches artistiques au pinceau la ou `qc.py`/l'inspection signalent un defaut :
   mains, plis, meches, expression. Garder l'avant/apres.

Volume : un dessin = 150–400 traits. Commencer par les **cles** ; pour les intervalles,
rejouer seulement si le temps le permet, sinon importer les PNG (le dire dans le rapport).

## 4. Assembler l'animation

- **Avec Python dans Krita** :
  ```bash
  python scripts/krita_bridge.py script cuts/C-01 cuts/C-01/krita/import.py --kra /chemin/C-01.kra
  ```
  puis executer le contenu du fichier via l'outil MCP. Il cree le document, regle les
  i/s et la plage, importe `final/` et `genga/` comme calques animes
  (`Document.importAnimation`), puis enregistre. Verifier la sortie (`print`) et la
  presence des calques.
- **Sans Python** : creer une image cle par dessin (aux images de l'X-sheet) et y peindre
  ou importer le dessin ; les images tenues n'ont pas de nouvelle image cle.
- **Pelure d'oignon** : activer sur le calque genga (icone ampoule), 2 images avant
  (rouge) et 2 apres (vert), puis parcourir la timeline et capturer quelques images.
- **Export** : sequence PNG (Rendu de l'animation) + `.kra`. Si le MCP ne sait pas
  exporter de video, utiliser `scripts/compare.py` sur les PNG.

## 5. Ce qu'il ne faut pas faire

- Inventer un nom d'outil ou de preset.
- Dessiner le personnage avec des rectangles/ellipses parce que c'est le seul outil
  disponible : passer en mode C et le signaler.
- Declarer « dessine dans Krita » si les images ont ete importees en PNG : dire
  precisement ce qui a ete peint au pinceau et ce qui a ete importe.
