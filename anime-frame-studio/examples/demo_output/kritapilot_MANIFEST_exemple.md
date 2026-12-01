# Paquet KritaPilot : afs_C-01

Plan : 51 images a 24 i/s, 13 dessins, mode de trait : **ink**.
Ce dossier doit se trouver DANS le dossier de travail KritaPilot (`krita_status` donne son chemin).

## Ordre des appels (un appel `batch` par ligne)

| # | Appel | Contenu | ops |
|---|---|---|---|
| 1 | `batch(operations_file="afs_C-01/ops/00_setup.json")` | document 1280x720 24 i/s, calques REF_FINAL / COULEUR / GENGA_KAGE (sequences importees), calques de traits vides | 11 |
| 2 | `batch(operations_file="afs_C-01/ops/10_0000_A1.json")` | dessin A1 (key) a l'image 0 : traits ink_stroke + snapshot | 17 |
| 3 | `batch(operations_file="afs_C-01/ops/10_0010_A2.json")` | dessin A2 (inbetween) a l'image 10 : traits ink_stroke + snapshot | 17 |
| 4 | `batch(operations_file="afs_C-01/ops/10_0012_A3.json")` | dessin A3 (key) a l'image 12 : traits ink_stroke + snapshot | 15 |
| 5 | `batch(operations_file="afs_C-01/ops/10_0013_A4.json")` | dessin A4 (key) a l'image 13 : traits ink_stroke + snapshot | 13 |
| 6 | `batch(operations_file="afs_C-01/ops/10_0017_A5.json")` | dessin A5 (inbetween) a l'image 17 : traits ink_stroke + snapshot | 15 |
| 7 | `batch(operations_file="afs_C-01/ops/10_0019_A6.json")` | dessin A6 (inbetween) a l'image 19 : traits ink_stroke + snapshot | 15 |
| 8 | `batch(operations_file="afs_C-01/ops/10_0021_A7.json")` | dessin A7 (key) a l'image 21 : traits ink_stroke + snapshot | 15 |
| 9 | `batch(operations_file="afs_C-01/ops/10_0029_A8.json")` | dessin A8 (inbetween) a l'image 29 : traits ink_stroke + snapshot | 15 |
| 10 | `batch(operations_file="afs_C-01/ops/10_0031_A9.json")` | dessin A9 (inbetween) a l'image 31 : traits ink_stroke + snapshot | 13 |
| 11 | `batch(operations_file="afs_C-01/ops/10_0033_A10.json")` | dessin A10 (inbetween) a l'image 33 : traits ink_stroke + snapshot | 13 |
| 12 | `batch(operations_file="afs_C-01/ops/10_0035_A11.json")` | dessin A11 (inbetween) a l'image 35 : traits ink_stroke + snapshot | 11 |
| 13 | `batch(operations_file="afs_C-01/ops/10_0037_A12.json")` | dessin A12 (inbetween) a l'image 37 : traits ink_stroke + snapshot | 9 |
| 14 | `batch(operations_file="afs_C-01/ops/10_0039_A13.json")` | dessin A13 (key) a l'image 39 : traits ink_stroke + snapshot | 9 |
| 15 | `batch(operations_file="afs_C-01/ops/90_finish.json")` | enregistre le .kra, exporte les images, planche contact, video | 4 |

## Apres chaque appel
- Lire le resultat : `stop_on_error` arrete au premier echec ; noter l'operation fautive.
- Regarder le `canvas_snapshot` renvoye par chaque fichier de dessin (Read de l'image) ;
  comparer a `cels/<CEL>_genga.png` ; retoucher a la main (ink_stroke/brush_stroke) si besoin.
- Si `import_frames` a renomme/active un autre calque que prevu : `list_layers` puis `update_layer`.
- Mode `brush` : uniquement Krita >= 5.3 (en 5.2, `brush_stroke` echoue : paintAbility).
- Pelure d'oignon : `krita_action(name="toggle_onion_skin", layer="GENGA_CRAYON")`.
