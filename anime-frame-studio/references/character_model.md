# Modele de personnage (character.json) et regles de dessin

Exemple complet : `examples/character_hero.json` (personnage original de demonstration).

## 1. Pourquoi une construction en volumes

Un agent qui place des points a la main derive d'une image a l'autre (proportions,
volumes, perspective). Ici le personnage est un squelette 3D habille de volumes ;
chaque image est **redessinee** depuis la construction :
- silhouette = contour de l'union des volumes (trace, lisse, epaisseur variable) ;
- chevauchements internes = sauts de profondeur entre volumes (cuisse devant mollet…) ;
- ombres = normales 3D reelles × lumiere, seuillees en 2 tons (cel) + ombres portees ;
- details (coutures, ourlets, visage, plis) = courbes posees sur la surface, visibles
  seulement si elles font face a la camera.
C'est l'equivalent d'un animateur qui reconstruit son personnage (mannequin) a chaque
dessin. Ce n'est pas un cut-out : rien n'est deplace tel quel.

## 2. Schema

```jsonc
{
  "mirror": true,                 // tout ce qui finit par _L est duplique en _R (x inverse)
  "joints": [ {"name": "pelvis", "parent": null, "offset": [0,0,0]},
              {"name": "shoulder_L", "parent": "chest", "offset": [0.9, 0.7, -0.02]} ],
  "palette": { "skin": {"base": "#E8B48E", "shade": "#B9775F", "dark": "#4A2226"} },
  "face": { "eye_u": 22, "eye_v": -6, "eye_w": 15, "eye_h": 6.5, "iris": 0.3,
            "brow_v": 5, "nose_v": -24, "mouth_v": -38, "mouth_w": 15, "ear_u": 84,
            "neutral": {"brow": 0, "eye_open": 1, "mouth_open": 0, "gaze": [0,0]} },
  "style": { "ink_px": 2.6, "shade_th": 0.06 },          // optionnel : surcharge DEFAULT_STYLE
  "groups": [ {
      "name": "arm_L",
      "zbias": [0.12, 0, 0.05], "zbias_joint": "chest",  // ordre d'affichage dans le repere d'un os
      "shade_mul": 0.75, "line_mul": 1.0, "dark": true, "highlight": "#FFB070",
      "prims": [
        {"type": "ellipsoid", "joint": "shoulder_L", "offset": [..], "radii": [rx, ry, rz], "color": "jacket", "id": "delt"},
        {"type": "capsule", "a": "shoulder_L", "b": "elbow_L", "r": [r_debut, r_fin], "color": "jacket",
         "bulges": [{"t": 0.45, "w": 0.35, "amp": 0.06, "dir": [0,0,1]}]},     // biceps vers l'avant
        {"type": "scalp", "joint": "head", "radii": [..], "scale": 1.07, "hairline": [30, -42], "nape": -40},
        {"type": "spikes", "joint": "head", "radii": [..], "width": 0.1,
         "list": [{"uv": [u, v], "dir": [x,y,z], "len": 0.5, "curl": [x,y,z], "flex": 1}]}
      ],
      "details": [
        {"type": "ring",  "a": "shoulder_L", "b": "elbow_L", "t": 0.97, "r": 0.29, "droop": 0.04, "w": 1.2},
        {"type": "crease","a": "shoulder_L", "joint": "elbow_L", "b": "wrist_L", "r": 0.27, "min_bend": 30},
        {"type": "surf",  "prim": "ribcage", "uv": [[u,v], ...], "w": 1.0, "red": false},
        {"type": "patch", "prim": "ribcage", "u": [-26, 26], "v": [-90, 62], "color": "shirt"},
        {"type": "face",  "prim": "cranium"},
        {"type": "strands", "prim": "bangs"}
      ] } ]
}
```
Unites : 1 = hauteur de tete. (u, v) en degres sur un ellipsoide : u = 0 face avant,
u > 0 vers la gauche du personnage, v > 0 vers le haut.

## 3. Regles de design (a verifier sur le turnaround)

**Proportions** : adulte 7–8 tetes ; heroique/gekiga 7.5–8.5. Epaules 2–2.4 tetes de
large (homme athletique), bassin 1.4–1.6. Coude a la taille, poignet a l'entrejambe,
genou a mi-jambe. Mains ≈ 0.75 tete, pieds ≈ 1 tete.

**Anatomie en volumes** : crane (ellipsoide) + machoire (ellipsoide avant-bas) +
joues ; cage thoracique (gros ellipsoide) + abdomen (capsule) + bassin (ellipsoide)
qui pivotent separement (colonne `spine`/`chest`) ; deltoides en ellipsoides ;
renflements musculaires orientes (`bulges.dir`) : biceps avant, triceps arriere,
avant-bras exterieur haut, quadriceps avant, mollet arriere haut.

**Vetements** :
- chaque piece a une limite dessinee (`ring` aux manches, ourlets, chevilles, col) ;
- couches : la piece du dessus deborde (`r` plus grand) et recouvre celle du dessous ;
- ouvertures et motifs : `patch` (aplat en u,v) + `surf` (bord dessine) ;
- plis : `crease` aux articulations (nombre ∝ flexion : 1 pli / 35°). Les plis naissent
  de la compression (interieur du coude/genou), de la tension (diagonales depuis
  un point d'appui), de la gravite (drape vers le bas), de l'inertie (retard en
  mouvement), du contact (tissu ecrase au sol). En retouche Krita, varier les plis
  d'un dessin a l'autre sans les faire « bouillir ».
- matieres : coton = plis souples nombreux ; jean = plis gros et peu nombreux, coutures
  doubles ; cuir = plis rares, reflets nets (`highlight`) ; tissu leger = `drag` +2.

**Cheveux** : 5–9 grosses meches + 3–6 meches de detail ; direction de coiffage
commune ; asymetrie ; frange devant le visage (`hair_front`), masse derriere
(`hair_back`, `zbias` negatif dans le repere de la tete). Eviter l'etoile reguliere.

**Visage** : yeux sur la ligne mediane de la tete (v ≈ -5), ecart ≈ 1 largeur d'oeil ;
nez a mi-chemin yeux-menton ; bouche au tiers inferieur. Expression = sourcils +
paupieres + bouche **ensemble** :

| Emotion | brow | eye_open | mouth_open | mouth_curve | autres |
|---|---|---|---|---|---|
| Colere / effort | -1 | 0.8–1.0 | 0.3–1.0 | -0.3 | gaze vers la cible |
| Surprise | +1 | 1.25 | 0.5 | 0 | |
| Concentration | -0.5 | 0.7 | 0 | -0.2 | |
| Fatigue | +0.3 | 0.45 | 0.2 | -0.2 | tete basse |
| Determination | -0.7 | 0.9 | 0 | -0.1 | |

## 4. Antiseche de poses (rotation [rx, ry, rz] en degres)

| Articulation | rx | ry | rz |
|---|---|---|---|
| spine / chest | > 0 penche en avant (0–45) | > 0 torsion vers la gauche du perso | > 0 inclinaison vers sa droite |
| neck / head | > 0 baisse la tete | > 0 tourne vers sa gauche | > 0 penche vers sa droite |
| shoulder_L | < 0 bras vers l'avant/haut (-90 horizontal, -170 au-dessus) ; > 0 vers l'arriere | rotation du bras | > 0 ecarte (90 = bras en T) |
| shoulder_R | idem | idem | **< 0** ecarte |
| elbow | **< 0** plie (0 a -145) | | |
| hip_L / hip_R | < 0 cuisse vers l'avant (-90 = assis) ; > 0 vers l'arriere | rotation | hip_L > 0 / hip_R < 0 ecarte |
| knee | **> 0** plie (0 a 150) | | |
| ankle | > 0 pointe le pied ; < 0 releve la pointe | | |
| root.rot | inclinaison globale | orientation du perso | |

Poses utiles (personnage de l'exemple, racine en hauteurs de tete) :
- **Debout** : root.pos y = 0 ; shoulder_L [0,0,12], shoulder_R [0,0,-12], elbow -15.
- **Un genou au sol** : root.pos y ≈ -1.6 ; hip_L [-80,8,6] + knee_L [86] (jambe avant) ;
  hip_R [12,-6,-6] + knee_R [98] + ankle_R [-40] (genou arriere au sol).
- **Poing arme au-dessus de la tete** : shoulder_R [-165,0,-25], elbow_R [-105].
- **Poing au sol devant** : spine [34], shoulder_R [-28,0,-6], elbow_R [-6].

Toujours verifier une pose en rendu `--keys-only` : une convention mal lue donne
un bras qui part sur le cote au lieu de monter.

## 5. Limites connues de la construction (a retoucher dans Krita)

- Mains : poings en volumes simples ; mains ouvertes/doigts a dessiner a la main
  (ou ajouter des capsules par phalange).
- Plis complexes, tissu qui flotte, cheveux longs souples : a completer au pinceau.
- Le visage de 3/4 dos ou en contre-plongee forte peut perdre des traits : verifier.
