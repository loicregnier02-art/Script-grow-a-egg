# « Le réveil » — scène originale (~53 s)

Une scène originale dans l'esprit des combats d'exorcistes en anime. Les personnages, les techniques, le décor et l'histoire sont inventés.

**Ren Kagura** a 19 ans et c'est un exorciste. Il se bat avec de l'**encre de calligraphie maudite** :
- des lames en coups de pinceau ;
- des sceaux ;
- une technique ultime, « Éclipse », avec un noyau noir et une couronne cyan.

Cheveux sarcelle avec une mèche blanche, yeux dorés, long manteau anthracite ouvert sur une chemise blanche, cordon de perles rouges au poignet.

**Le Fléau du Quai** est un fléau né d'une horloge de gare arrêtée. Il est longiligne, avec une peau couleur os et les côtes apparentes, une cape de contrôleur en lambeaux, des mains à trois griffes. Sa tête est un cadran fissuré, avec un œil unique au centre.

## Plans (24 i/s)

| Plan | Durée | Action |
|---|---|---|
| S01 | 6 s | Gare abandonnée, néons qui clignotent, poussière en suspension. Carton « Gare de Kōmyō — 23 h 47 ». |
| S02 | 3 s | Ren arrive, caméra au ras du sol, le manteau balance. |
| S03 | 3 s | L'horloge fait tic-tac, s'arrête, puis tourne à l'envers. Le verre se fend. |
| S04 | 4 s | Le Fléau se déplie depuis le plafond, la tête en bas. Son œil s'ouvre. |
| S05 | 2,5 s | Gros plan sur Ren, des gouttes d'encre lévitent : « Encore un retardataire. » |
| S06 | 4 s | Le Fléau bondit (multiples). Ren esquive. La griffe fend le mur (KRAK). |
| S07 | 6 s | Trois lames d'encre, trois blocages, puis la contre-attaque. |
| S08 | 3 s | Ren est projeté et glisse sur le quai (SKRRT). |
| S09 | 3 s | Ren, du sang à la lèvre : « Bon… j'arrête de me retenir. » Ses yeux s'allument. |
| S10 | 4 s | Ren trace un grand sceau à l'encre. Le Fléau hurle et charge. |
| S11 | 3 s | Ralenti, silence, battement de cœur : les deux foncent l'un vers l'autre (sur 3). |
| S12 | 2 s | **ÉCLIPSE** : la paume et le sceau frappent le cadran. Impact frames, les néons explosent. |
| S13 | 4 s | Le cadran éclate et le corps se dissout en cendres. |
| S14 | 6 s | L'horloge repart, Ren s'en va. Titre. |

## Rendu
```bash
blender -b -P build_station.py -- $PWD/plates     # décors de la gare
python3 run.py video                               # -> out/le_reveil.mp4
python3 run.py sheet S07 /tmp/s07.jpg 0 40 106     # planche de contrôle
```
Le moteur (rig, effets, caméra, son) est partagé avec `../../jjk256/anim`.
