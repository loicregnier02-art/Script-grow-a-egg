# JJK chapitre 256 — dossier de production (fan animation)

## 1. Analyse

**Contexte (Shinjuku, combat final).** Sukuna (forme Heian, dans le corps de Megumi) vient de placer son **deuxième Rayon Noir** (Black Flash).
Les renforts prévus par Yuta, **Miguel et Larue**, sont arrivés. Larue vient d'encaisser le coup.
Les alliés comprennent que Sukuna peut **enchaîner** les Rayons Noirs et **récupérer son sort d'inversion**. Ils contre-attaquent avant qu'il ne se régénère.

| Personnage | Rôle dans la séquence | Émotion |
|---|---|---|
| **Sukuna** | Menace centrale, encaisse la contre-attaque | Assurance, amusement, puis surprise sous l'impact |
| **Miguel** (lunettes noires, casquette) | Réaction : « ça craint, il va les enchaîner » | Peur lucide |
| **Maki** | « En comptant celui qu'il m'a mis, c'est son 2e Rayon Noir » ; frappe finale | Choc → rage froide → sourire de combat |
| **Yuji** | « Il va peut-être récupérer son sort d'inversion comme maître Gojo » ; plaque Sukuna avec la **Corde Noire** | Détermination |
| **Choso** | « Si Yuji ne dit rien, ce sont des alliés, je dois les aider » ; coup de pied sauté | Résolution |

> Note honnête : je n'ai pas pu consulter de résumé détaillé du chapitre (le réseau bloque ces sites).
> La distribution des actions vient de **ma lecture des 4 pages fournies** et de ma connaissance de l'arc.
> Le porteur de la Corde Noire dans l'escalier et l'auteur du dernier coup sur la place sont mes interprétations.
> Les dialogues sont des **reformulations** courtes, pas la traduction officielle.

**Décors.** Un escalier de pierre avec un mur de blocs (pages 2-3), puis une place carrelée devant un bâtiment vitré avec un muret de pierre (page 4).
**Ambiance.** Fin de journée poussiéreuse, une fumée occulte sombre autour de Sukuna, et le rouge et noir du Rayon Noir.

## 2. Storyboard / feuille de timing (24 i/s)

| Plan | Durée | Cadrage / caméra | Action | Cadence | Son |
|---|---|---|---|---|---|
| **S01** | 72 i (3,0 s) | Plan taille en contre-plongée, lent travelling avant (×1,00 → 1,13) | Sukuna fini son coup : éclairs noir et rouge autour du poing, onde de choc. Il ramène le bras, se redresse et sourit. | Perso sur 2, FX sur 1, 2 impact frames | Boom grave, crépitement, drone |
| **S02** | 42 i | Gros plan de Miguel, fond sombre et traits obliques | Reflet sur les lunettes, goutte de sueur, réplique | Bouche sur 3 | Tension |
| **S03** | 48 i | Gros plan de Maki, lignes de concentration rouges | Les yeux s'écarquillent (snap), tremblement | Sur 2 | Sting |
| **S04** | 42 i | Gros plan de Yuji, léger travelling | Sueur, sourcils froncés | Bouche sur 3 | Tension |
| **S05** | 40 i | Très gros plan de Choso, onomatopée ドドド | Le regard se durcit, tremblement à chaque image | Sur 1 (tremble) | Pulsations ドドド |
| **S06** | 84 i (3,5 s) | Plan large en angle hollandais sur l'escalier, pano vers Sukuna | Choso : anticipation accroupie → saut en arc → coup de pied (multiples). Sukuna fracasse les marches (**PRSH**, éclats de cristal). Yuji charge au premier plan avec la Corde Noire. | Saut sur 1, reste sur 2 | Whoosh, éclats, impact, course |
| **S07** | 72 i (3,0 s) | Plan rapproché, mur de blocs, zooms en snap | Yuji plaque Sukuna au mur avec la Corde (**CRMBL**, fissures). Le talon de Choso s'écrase sur la tête de Sukuna (**ゴォ**). | Sur 1 pendant les impacts, puis sur 2 | Double impact, effondrement |
| **S08** | 26 i | Gros plan de Maki, poing au premier plan | Sourire carnassier, poing qui monte (overshoot) | Sur 1 | Craquement de phalanges |
| **S09** | 60 i (2,5 s) | Plan large sur la place, pano qui suit | Sukuna est projeté hors du passage, atterrit et glisse en position accroupie (**DSSH**). Ses yeux se relèvent. | Vol sur 1, glissade sur 2 | Whoosh, atterrissage, frottement |
| **S10** | 108 i (4,5 s) | Contre-plongée près du muret | Maki fonce (smear), coup de poing, **triple impact frame** (inversé / rouge / inversé). Sukuna est encastré dans le muret (**KRAKK**, ゴゴゴ). Poussière, puis les yeux rouges dans la poussière. Fondu au noir, carton titre. | Sur 1, puis sur 3 pour le poids | Gros impact, éboulement, drone de fin |

**Total : 594 images (24,75 s).**

## 3. Principes appliqués
- **Anticipation → action → réaction** à chaque coup : l'accroupi de Choso, l'élan de Maki, le recul de Sukuna.
- **Spacing non uniforme** : `snap` (1-(1-t)^8) pour les impacts, `out3` pour les glissades, `io` pour les mouvements de caméra.
- **Cadence variable** : FX et impacts sur 1, jeu d'acteur sur 2, poids final sur 3 (fonction `on(f, n)`, l'équivalent de la Xsheet).
- **Mouvements secondaires** : les cheveux, l'écharpe de Choso et les jambes du hakama suivent la vitesse du corps (`wind`).
- **Impacts** : impact frames N&B ou inversées, aberration chromatique, secousses de caméra amorties, ondes de choc, débris balistiques, poussière, fissures progressives.
- **Lisibilité** : les FX ne masquent jamais le contact. La fumée est translucide sur les plans d'action.
