# Production dessinée à la main dans Krita : guide et feuille d'exposition

Chaque plan (*cut*) est un fichier Krita prêt à dessiner, dans `krita/kra/` :
format 1920×1080, 24 images/s, timeline déjà à la durée du plan.
Les fichiers ont été générés et vérifiés avec Krita 5.2.2.

## Pile de calques (de haut en bas)

| Calque | Contenu | Règle |
|---|---|---|
| **FX / FX - line, FX - couleur** | Vides : Rayon Noir, fumée, débris, poussière, ondes de choc, traînées | Effets **dessinés** à la main |
| **PERSONNAGES / LINE - clean-up** | Vide : le trait final | Trait noir, épaisseur variable |
| **PERSONNAGES / OMBRES** | Vide, mode Produit (multiply) | Ombres en aplat sur la couleur |
| **PERSONNAGES / COULEUR** | Vide : les aplats | Palettes : `docs/model_sheet.png` |
| **PERSONNAGES / ROUGH (bleu)** | Vide : les roughs et les poses clés | À masquer une fois le clean-up fait |
| **REF - layout v1** | Ma version 1 à 35 %, verrouillée | **Guide seulement** : placement, échelle, timing. À masquer avant l'export |
| **BG - decor (Blender)** | Décor avec la caméra, verrouillé | À masquer avant l'export (je le recompose) |

Le décor et la référence sont animés **sur 2** (une image clé toutes les 2 images).
Les secousses de caméra sur 1 sont réappliquées au compositing.

## Méthode conseillée
1. Active l'**onion skin** (Settings → Dockers → Onion Skin) : 2 images avant et 2 après, avant en rouge et après en vert.
2. Dans **ROUGH**, dessine d'abord les **poses clés** de la feuille ci-dessous, puis les intervalles (sur 2 en général, sur 1 pour les impacts et les smears).
3. Fais le clean-up dans **LINE**, puis remplis **COULEUR** (outil de remplissage en référence « tous les calques ») et **OMBRES**.
4. Dessine les **FX** dans le groupe FX, en suivant le timing de la référence.
5. Pour une **impact frame**, dessine-la directement : silhouette N&B ou inversée.
   Mon script ajoute aussi l'inversion automatique aux mêmes images, donc dessine ces images en couleurs normales.

## Export (le retour vers moi)
- Masque **BG** et **REF**.
- File → Render Animation → **Image Sequence**, format **PNG** avec alpha, toutes les images.
- Nom de base = le nom du plan, par exemple `S07_Pin_`, dans le dossier `krita/drawn/S07_Pin/`.
- Ensuite, `python3 -m anim.composite` recompose : décor, tes dessins, impact frames, grain, son, puis `out/jjk256_drawn.mp4`.
  Un plan non livré garde la version 1, donc on peut livrer plan par plan.

## Feuille d'exposition : poses clés par plan (numéros d'image locaux au plan)

| Plan | Durée | Poses clés et événements | Cadence |
|---|---|---|---|
| **S01_King** : Sukuna après le Rayon Noir | 72 | **0** fin du coup, bras tendu, éclairs noir et rouge. **18** début du retour du bras. **44** debout, regard vers la caméra. **58** sourire. Rayon Noir de 0 à 34. Impact frames 0-1. Onde de choc de 0 à 14. | Perso sur 2, FX sur 1 |
| **S02_Miguel** : réaction | 42 | Reflet sur les lunettes de 6 à 14. Il parle de 6 à 34 (bouche sur 3). Goutte de sueur de 10 à 40. | Sur 3 |
| **S03_Maki** : « 2e Rayon Noir » | 48 | **0** paupières mi-closes, **6** yeux écarquillés (snap). Tremblement de 0 à 14. Elle parle de 10 à 40. | Sur 2 |
| **S04_Yuji** : « sort d'inversion » | 42 | Il parle de 4 à 34. Sueur de 4 à 36. Léger glissement de la tête. | Sur 3 |
| **S05_Choso** : décision | 40 | **0** regard neutre, **16** sourcils froncés, yeux plissés. Tremblement sur 1. ドドド à 0, 3 et 6. | Sur 1 |
| **S06_Stairs** : l'escalier | 84 | **Choso** : 0-6 accroupi (anticipation), 10 impulsion, 10-34 saut en arc, **34 contact**, 34-48 recul. **Sukuna** : 0 garde, 16 armé, **26 frappe les marches** (PRSH, éclats), 34 blocage, 44 repoussé. **Yuji** entre à 30 et court sur 2 avec la Corde Noire. Impact frame 34. | Saut sur 1, reste sur 2 |
| **S07_Pin** : le mur | 72 | **Yuji** : 0-8 il fonce, **8 plaque Sukuna** (impact frames 8-9, CRMBL à 9). 12-34 Sukuna coincé, il lutte. **Choso** : 22-36 plongeon, **36 talon sur la tête** (impact frames 36-37). 38 la tête part en arrière. Il se pose jusqu'à 72. | Sur 1 de 0 à 14, puis sur 2 |
| **S08_MakiFist** : poing | 26 | 0-8 le poing monte (overshoot), sourire de 0 à 8. | Sur 1 |
| **S09_Plaza** : projection | 60 | 0-16 Sukuna vole (multiples). **16 atterrissage** (DSSH). 16-38 glissade. 38-60 accroupi. 44-50 il lève les yeux. | Vol sur 1, puis sur 2 |
| **S10_Rubble** : coup final | 108 | **Maki** : 0-8 dash (smear), 8 armé, **14 coup de poing** (impact frames 14 à 16). **Sukuna** : 14-22 projeté dans le muret, 22-60 s'immobilise dans les débris. Yeux rouges de 70 à 92. Fondu au noir à 88, titre à 94. | Sur 1 de 0 à 26, puis sur 3 |

Fiches personnages (silhouette, coiffure, marques, palettes) : `docs/model_sheet.png` et `anim/characters.py`.
Storyboard complet : `docs/STORYBOARD.md`.
