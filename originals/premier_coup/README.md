# « Premier coup » — scène originale (12,9 s)

Enzo Bellacqua contre Vito Sarre : deux personnages originaux, dans un style inspiré des shōnen flamboyants.

**Dessins clés faits dans Krita** (via KritaPilot, trait par trait à l'encre, aplats et ombres peints) : `cels/`
- `enzo_full` : la fiche du personnage ;
- `enzo_face_CU_v1` : le gros plan d'Enzo ;
- `vito_face_CU_v1` : le gros plan de Vito qui hurle ;
- `enzo_punch_v1` : le coup de poing ;
- `vito_hit_v1` : Vito projeté.

Les fichiers de traits sont dans `../krita_dessin/ops/`.

**Compositing** (`scene.py`) : le script place les dessins et anime la caméra (panoramique fouetté avec vrai flou de mouvement, zoom brutal, travelling qui finit sur le poing, orbite au ralenti, secousses). Il ajoute les impact frames, les traînées, les éclats, les fissures, la poussière, les onomatopées et le son. Il ne dessine aucun personnage.

| Plan | Durée | Action |
|---|---|---|
| S1 | 1,7 s | Panoramique fouetté puis zoom brutal sur Enzo, ゴゴゴ |
| S2 | 1,7 s | Gros plan d'Enzo, reflet dans les yeux : « Tu as déjà perdu, Vito. » |
| S3 | 1,25 s | Gros plan de Vito, angle penché, tremblement : « LA FERME !! » |
| S4 | 1,5 s | Élan d'Enzo en travelling latéral, traînées, zoom sur le poing |
| S5 | 0,4 s | Impact : triple impact frame, « DOGOOM!! » |
| S6 | 2 s | Ralenti en orbite : Vito est projeté au loin, éclats |
| S7 | 1,7 s | Vito s'écrase dans le mur, fissures, « KRAKK!! » |
| S8 | 2,75 s | Pose finale d'Enzo, aura, titre |

```bash
python3 scene.py video                       # -> out/premier_coup.mp4
python3 scene.py sheet S4 /tmp/s4.jpg 0 20 34
```
